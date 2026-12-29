"""``researchteam x-discourse``: CLI subcommand layer (mirrors ``researchteam/referee/_cmd.py``).

Exit codes: 0 ok, 1 verification finding, 2 refusal or usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import core


def add_parser(sub) -> None:
    parser = sub.add_parser(
        "x-discourse",
        help="Initialize, inspect, and verify governed X-discourse review workspaces",
    )
    cmds = parser.add_subparsers(dest="x_discourse_command", metavar="<x-discourse command>")
    cmds.required = True

    init_p = cmds.add_parser(
        "init",
        help="Materialize a project-local X-discourse review workspace from templates/x-discourse-review/",
    )
    init_p.add_argument("project_slug", help="Project slug matching ^[a-z0-9][a-z0-9_-]{0,63}$")
    init_p.add_argument(
        "--projects-dir",
        default="Projects",
        help="Parent directory for the project workspace (default: Projects)",
    )
    init_p.add_argument("--name", default=None, help="Human-readable project title (default: slug)")
    init_p.add_argument(
        "--hard-cap-usd",
        type=float,
        default=5.0,
        help="Fail-closed spend ceiling in USD, in (0, 100.0] (default: 5.0)",
    )
    init_p.add_argument(
        "--template-dir",
        default=None,
        help="Explicit path to templates/x-discourse-review/ bundle",
    )
    init_p.add_argument(
        "--worker-source",
        default=None,
        help="Explicit path to integrity-pinned x-discourse-worker.py",
    )
    init_p.add_argument(
        "--require-worker",
        action="store_true",
        help="Fail closed if x-discourse-worker.py cannot be resolved",
    )
    init_p.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing rendered deliverables (still preserves user-owned denylist/ledger unless removed)",
    )
    init_p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    ver_p = cmds.add_parser(
        "verify",
        help="Verify worker SHA-256 integrity, Rule 5 .bib segregation, and Pass 1 / Pass 2 audit log",
    )
    ver_p.add_argument("workspace", help="Path to the X-discourse project workspace")
    ver_p.add_argument(
        "--require-pass",
        action="store_true",
        help="Require both Pass 1 and Pass 2 Audit statuses to be PASS (not PENDING)",
    )
    ver_p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")

    st_p = cmds.add_parser(
        "status",
        help="Show read-only worker pin integrity, Pass 1 / Pass 2 audit state, and budget ledger summary",
    )
    st_p.add_argument("workspace", help="Path to the X-discourse project workspace")
    st_p.add_argument("--json", action="store_true", help="Emit machine-readable JSON")


def main(args: argparse.Namespace) -> int:
    try:
        return _dispatch(args)
    except core.XDiscourseError as exc:
        print(f"[researchteam x-discourse] refused: {exc}", file=sys.stderr)
        return 2


def _dispatch(args: argparse.Namespace) -> int:
    handlers = {
        "init": _init,
        "verify": _verify,
        "status": _status,
    }
    return handlers[args.x_discourse_command](args)


def _init(args: argparse.Namespace) -> int:
    result = core.init_workspace(
        args.project_slug,
        projects_dir=Path(args.projects_dir),
        project_name=args.name,
        hard_cap_usd=args.hard_cap_usd,
        template_dir=Path(args.template_dir) if args.template_dir else None,
        worker_source=Path(args.worker_source) if args.worker_source else None,
        require_worker=args.require_worker,
        force=args.force,
    )
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"[researchteam x-discourse] initialized {result['workspace']}")
        print(f"  worker sha256: {result['worker_sha256']}")
        print(f"  written: {len(result['written'])} file(s), preserved: {len(result['preserved'])} file(s)")
    return 0


def _verify(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace)
    if not workspace.is_dir():
        raise core.XDiscourseError(f"workspace directory not found: {workspace}")
    report = core.verify_workspace(workspace, require_pass=args.require_pass)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        for warn in report["warnings"]:
            print(f"  [warn] {warn}")
        for finding in report["findings"]:
            print(f"  [FAIL] {finding}", file=sys.stderr)
        if report["ok"]:
            print(f"[researchteam x-discourse] verify OK: {workspace}")
        else:
            print(
                f"[researchteam x-discourse] verify FAILED ({len(report['findings'])} finding(s)): {workspace}",
                file=sys.stderr,
            )
    return 0 if report["ok"] else 1


def _status(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace)
    if not workspace.is_dir():
        raise core.XDiscourseError(f"workspace directory not found: {workspace}")
    report = core.verify_workspace(workspace, require_pass=False)
    ledger_path = workspace / "bus" / "budget_ledger.json"
    ledger: dict = {}
    if ledger_path.is_file():
        try:
            loaded = json.loads(ledger_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise core.XDiscourseError(f"corrupt or unreadable bus/budget_ledger.json: {exc}") from exc
        if not isinstance(loaded, dict):
            raise core.XDiscourseError("bus/budget_ledger.json must be a JSON object")
        ledger = loaded
    payload = {
        "workspace": report["workspace"],
        "worker_status": report["worker_status"],
        "worker_sha256": report["worker_sha256"],
        "pass1_status": report["audit"]["pass1_status"],
        "pass2_status": report["audit"]["pass2_status"],
        "cumulative_spend_usd": ledger.get("cumulative_spend_usd"),
        "hard_cap_usd": ledger.get("hard_cap_usd"),
        "findings": report["findings"],
        "warnings": report["warnings"],
    }
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"X-Discourse workspace: {payload['workspace']}")
        print(f"  worker: {payload['worker_status']} ({payload['worker_sha256'][:12] or 'none'})")
        print(f"  Pass 1 Audit: {payload['pass1_status']}")
        print(f"  Pass 2 Audit: {payload['pass2_status']}")
        if payload["hard_cap_usd"] is not None:
            print(f"  budget: ${payload['cumulative_spend_usd']} / ${payload['hard_cap_usd']} USD")
    return 0
