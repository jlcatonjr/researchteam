"""Core logic for ``researchteam x-discourse`` — workspace materialization, static integrity
checks, Pass 1 / Pass 2 double-audit verification, and key-scrubbed opt-in worker selftest."""
from __future__ import annotations

import datetime as _dt
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .._manifest import X_DISCOURSE_WORKER_RELPATH, X_DISCOURSE_WORKER_SHA256

PROJECT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_BIB_LEAK_RE = re.compile(
    r"(?<![a-z0-9.-])(?:https?://)?(?:www\.|mobile\.)?"
    r"(?:x\.com|twitter\.com|t\.co|fxtwitter\.com|vxtwitter\.com|fixupx\.com)"
    r"(?::\d+)?(?=[/?#\s}),\"']|$)",
    re.IGNORECASE,
)
_FENCED_CODE_RE = re.compile(r"```.*?```", re.DOTALL)
_PASS1_HEADING_RE = re.compile(r"^##+\s+[^\n]*\bPass\s+1\b[^\n]*$", re.IGNORECASE | re.MULTILINE)
_PASS2_HEADING_RE = re.compile(r"^##+\s+[^\n]*\bPass\s+2\b[^\n]*$", re.IGNORECASE | re.MULTILINE)
_LEAK_SCAN_RE = re.compile(r"(?:XAI_API_KEY\s*=\s*\S+|/(?:Users|home)/[A-Za-z0-9._-]+)")
_ALLOWED_ENV_EXACT: frozenset[str] = frozenset({
    "PATH",
    "LANG",
    "TMPDIR",
    "TEMP",
    "TMP",
    "SYSTEMROOT",
    "WINDIR",
})

# Template filename -> rendered workspace relative path
TEMPLATE_FILE_MAP: dict[str, str] = {
    "00-scoping-and-component-specs.template.md": "00-scoping-and-component-specs.md",
    "01-x-discourse-and-lead-inventory.template.md": "01-x-discourse-and-lead-inventory.md",
    "02-verified-literature-synthesis.template.md": "02-verified-literature-synthesis.md",
    "03-manuscript-framing-implications.template.md": "03-manuscript-framing-implications.md",
    "04-outreach-and-amplifier-directory.template.md": "04-outreach-and-amplifier-directory.md",
    "AUDIT_LOG.template.md": "AUDIT_LOG.md",
    "references/bibliography.template.bib": "references/bibliography.bib",
    "bus/budget_ledger.template.json": "bus/budget_ledger.json",
    "bus/xsearch.config.template.json": "bus/xsearch.config.json",
}

# Files that hold user-owned state and must NEVER be overwritten on re-init/update.
USER_OWNED_PATHS: frozenset[str] = frozenset({
    "denylist.txt",
    "bus/budget_ledger.json",
})

_SKIP_DISCOVERY_DIRS: frozenset[str] = frozenset({
    ".git",
    ".venv",
    ".venv-xsearch",
    "__pycache__",
    "tmp",
    "templates",
    "node_modules",
    "_site",
})


class XDiscourseError(ValueError):
    """Fail-closed validation or governance refusal for x-discourse workflows."""


def validate_project_slug(slug: str) -> str:
    """Validate project slug against ``^[a-z0-9][a-z0-9_-]{0,63}$``."""
    if not isinstance(slug, str) or not PROJECT_SLUG_RE.fullmatch(slug):
        raise XDiscourseError(
            f"invalid project_slug {slug!r}: must match ^[a-z0-9][a-z0-9_-]{{0,63}}$"
        )
    return slug


def validate_project_name(name: str) -> str:
    """Validate project display name (single-line printable text, no CR/LF or control chars)."""
    if not isinstance(name, str):
        raise XDiscourseError("invalid project_name: must be a string")
    stripped = name.strip()
    if not stripped or len(stripped) > 200 or not stripped.isprintable() or "\n" in name or "\r" in name:
        raise XDiscourseError(
            f"invalid project_name {name!r}: must be 1-200 printable single-line characters"
        )
    return stripped


def validate_hard_cap_usd(cap: float) -> float:
    """Validate hard_cap_usd as a finite float strictly in (0, 100.0]."""
    if isinstance(cap, bool) or not isinstance(cap, (int, float)):
        raise XDiscourseError(f"invalid hard_cap_usd {cap!r}: must be a number in (0, 100.0]")
    val = float(cap)
    if not math.isfinite(val) or val <= 0.0 or val > 100.0:
        raise XDiscourseError(f"invalid hard_cap_usd {cap!r}: must be finite and in (0, 100.0]")
    return val


def _refuse_symlink(path: Path, stop_at: Path) -> None:
    """Refuse to write through a symlink anywhere between ``stop_at`` and ``path``."""
    cur = path
    while True:
        if cur.is_symlink():
            raise XDiscourseError(f"refusing to write through symlink: {cur}")
        if cur == stop_at or cur.parent == cur:
            break
        cur = cur.parent


def sha256_file(path: Path) -> str:
    """Compute lowercase hex SHA-256 of a file using fixed-size streaming reads."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def resolve_template_dir(repo_root: Path | None = None) -> Path:
    """Locate ``templates/x-discourse-review`` from repo_root or the package checkout."""
    candidates: list[Path] = []
    if repo_root is not None:
        candidates.append(repo_root / "templates" / "x-discourse-review")
    pkg_parent = Path(__file__).resolve().parents[2]
    candidates.append(pkg_parent / "templates" / "x-discourse-review")
    for cand in candidates:
        if (cand / "CONTRACT.md").is_file():
            return cand
    raise XDiscourseError(
        "templates/x-discourse-review/ bundle not found; run from a ResearchTeam repository "
        "or pass --template-dir."
    )


def resolve_worker_source(explicit_path: Path | None = None) -> Path | None:
    """Locate the upstream ``x-discourse-worker.py`` from an explicit path or installed agentteams."""
    if explicit_path is not None:
        resolved = explicit_path.expanduser().resolve()
        if not resolved.is_file():
            raise XDiscourseError(f"worker source not found: {resolved}")
        return resolved

    spec = importlib.util.find_spec("agentteams")
    if spec and spec.origin:
        candidate = Path(spec.origin).resolve().parent / "data" / "x-discourse-worker.py"
        if candidate.is_file():
            return candidate
    return None


def _render_placeholders(text: str, mapping: dict[str, str]) -> str:
    """Replace exact ``{KEY}`` placeholders without interpreting Python format specs."""
    out = text
    for key, value in mapping.items():
        out = out.replace("{" + key + "}", value)
    return out


def init_workspace(
    project_slug: str,
    *,
    projects_dir: Path,
    project_name: str | None = None,
    hard_cap_usd: float = 5.0,
    template_dir: Path | None = None,
    worker_source: Path | None = None,
    expected_worker_sha256: str | None = None,
    require_worker: bool = False,
    force: bool = False,
    today: str | None = None,
) -> dict[str, Any]:
    """Materialize a project-local X-discourse review workspace."""
    slug = validate_project_slug(project_slug)
    cap = validate_hard_cap_usd(hard_cap_usd)
    display_name = validate_project_name(project_name) if project_name is not None else slug
    tpl_dir = template_dir if template_dir is not None else resolve_template_dir()
    if not (tpl_dir / "CONTRACT.md").is_file():
        raise XDiscourseError(f"invalid template directory (missing CONTRACT.md): {tpl_dir}")

    pinned_sha = (
        X_DISCOURSE_WORKER_SHA256 if expected_worker_sha256 is None else expected_worker_sha256
    )

    resolved_worker = resolve_worker_source(worker_source)
    if resolved_worker is None and require_worker:
        raise XDiscourseError(
            "x-discourse-worker.py not found in installed agentteams package; "
            "install the pinned agentteams release or pass --worker-source."
        )

    worker_sha = "unpinned"
    worker_bytes: bytes | None = None
    if resolved_worker is not None:
        actual_sha = sha256_file(resolved_worker)
        if pinned_sha and actual_sha != pinned_sha:
            raise XDiscourseError(
                f"worker SHA-256 mismatch (refusing to copy): got {actual_sha}, "
                f"expected pinned {pinned_sha}"
            )
        worker_sha = actual_sha
        worker_bytes = resolved_worker.read_bytes()

    target = projects_dir / slug
    if target.is_symlink():
        raise XDiscourseError(f"refusing to initialize symlink workspace: {target}")
    target.mkdir(parents=True, exist_ok=True)
    for subdir in ("references", "bus", "scripts"):
        sub = target / subdir
        _refuse_symlink(sub, target)
        sub.mkdir(parents=True, exist_ok=True)

    date_str = today or _dt.date.today().isoformat()
    placeholders = {
        "PROJECT_NAME": display_name,
        "PROJECT_SLUG": slug,
        "DATE": date_str,
        "HARD_CAP_USD": f"{cap:.2f}",
        "WORKER_SHA256": worker_sha,
    }

    written: list[str] = []
    preserved: list[str] = []
    template_hashes: dict[str, str] = {}

    for src_rel, dst_rel in TEMPLATE_FILE_MAP.items():
        src_path = tpl_dir / src_rel
        if not src_path.is_file():
            raise XDiscourseError(f"missing template file: {src_path}")
        template_hashes[src_rel] = sha256_file(src_path)
        dst_path = target / dst_rel
        _refuse_symlink(dst_path, target)
        if dst_path.exists() and (dst_rel in USER_OWNED_PATHS or not force):
            preserved.append(dst_rel)
            continue
        rendered = _render_placeholders(src_path.read_text(encoding="utf-8"), placeholders)
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        dst_path.write_text(rendered, encoding="utf-8")
        written.append(dst_rel)

    denylist_path = target / "denylist.txt"
    _refuse_symlink(denylist_path, target)
    if not denylist_path.exists():
        denylist_path.write_text(
            "# Outbound IP scrubber denylist (one unpublished title, slug, or sensitive term per line)\n"
            f"# {slug}\n",
            encoding="utf-8",
        )
        written.append("denylist.txt")
    else:
        preserved.append("denylist.txt")

    worker_dst = target / X_DISCOURSE_WORKER_RELPATH
    _refuse_symlink(worker_dst, target)
    if worker_bytes is not None:
        if worker_dst.exists() and not force:
            preserved.append(X_DISCOURSE_WORKER_RELPATH)
            worker_sha = sha256_file(worker_dst)
        else:
            worker_dst.parent.mkdir(parents=True, exist_ok=True)
            worker_dst.write_bytes(worker_bytes)
            written.append(X_DISCOURSE_WORKER_RELPATH)
    elif worker_dst.is_file():
        worker_sha = sha256_file(worker_dst)

    prov_path = target / "bus" / "x-discourse-provenance.json"
    _refuse_symlink(prov_path, target)
    if prov_path.exists() and not force:
        preserved.append("bus/x-discourse-provenance.json")
    else:
        provenance = {
            "project_slug": slug,
            "project_name": display_name,
            "initialized_at": date_str,
            "worker_relpath": X_DISCOURSE_WORKER_RELPATH,
            "worker_sha256": worker_sha,
            "pinned_worker_sha256": pinned_sha,
            "template_hashes": template_hashes,
        }
        prov_path.write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        written.append("bus/x-discourse-provenance.json")

    return {
        "workspace": str(target),
        "project_slug": slug,
        "worker_sha256": worker_sha,
        "written": written,
        "preserved": preserved,
    }


def check_worker_integrity(
    worker_path: Path,
    expected_sha256: str | None = None,
) -> tuple[str, str]:
    """Static SHA-256 verification of a workspace worker script.

    Returns ``(status, actual_sha256)`` where ``status`` is one of:
    ``"ok"``, ``"missing"``, ``"unpinned"``, or ``"drift"``.
    """
    pinned = X_DISCOURSE_WORKER_SHA256 if expected_sha256 is None else expected_sha256
    if not worker_path.is_file():
        return ("missing", "")
    actual = sha256_file(worker_path)
    if not pinned:
        return ("unpinned", actual)
    if actual != pinned:
        return ("drift", actual)
    return ("ok", actual)


def check_bib_leakage(bib_path: Path) -> list[str]:
    """Scan a BibTeX file for leaked X/Twitter URLs (Constitutional Rule 5).

    Strips ``%`` comment lines, collapses BibTeX bracing ``{}`` and line wraps, and matches
    anchored hostnames (including ``x.com``, ``twitter.com``, ``t.co``, and common mirrors)
    without false-matching unrelated domains like ``dropbox.com`` or ``latex.com``.
    """
    if not bib_path.is_file():
        return []
    leaks: list[str] = []
    non_comment_lines: list[tuple[int, str]] = []
    for idx, line in enumerate(bib_path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("%"):
            continue
        non_comment_lines.append((idx, stripped))
        debraced = stripped.replace("{", "").replace("}", "")
        if _BIB_LEAK_RE.search(debraced):
            leaks.append(f"line {idx}: {stripped[:120]}")

    if not leaks and non_comment_lines:
        # Catch URLs split across consecutive wrapped lines inside an entry.
        joined = "".join(text.replace("{", "").replace("}", "") for _, text in non_comment_lines)
        match = _BIB_LEAK_RE.search(joined)
        if match:
            leaks.append(f"wrapped entry: {match.group(0)}")
    return leaks


def check_workspace_leaks(workspace: Path) -> list[str]:
    """Statically scan workspace text files for XAI_API_KEY assignments or machine-local home paths."""
    leaks: list[str] = []
    for dirpath, dirnames, filenames in os.walk(workspace):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DISCOVERY_DIRS)
        for fname in sorted(filenames):
            if fname == "CONTRACT.md":
                continue
            fpath = Path(dirpath) / fname
            if fpath.is_symlink() or not fpath.is_file():
                continue
            if fpath.suffix.lower() not in {".md", ".json", ".bib", ".txt", ".yml", ".yaml"}:
                continue
            try:
                text = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            match = _LEAK_SCAN_RE.search(text)
            if match:
                rel = fpath.relative_to(workspace)
                leaks.append(f"{rel}: {match.group(0)[:60]}")
    return leaks


def _extract_pass_section(
    text: str,
    heading_re: re.Pattern[str],
    *,
    exclude_span: tuple[int, int] | None = None,
) -> tuple[bool, str, tuple[int, int] | None]:
    """Return ``(found, status, heading_span)`` for a Pass 1 or Pass 2 section."""
    for match in heading_re.finditer(text):
        span = match.span()
        if exclude_span is not None and span == exclude_span:
            continue
        rest = text[match.end():]
        next_heading = re.search(r"^##+\s+", rest, re.MULTILINE)
        section_body = rest[: next_heading.start()] if next_heading else rest
        statuses = [
            m.group(1).upper()
            for m in re.finditer(
                r"\*\*(?:Status|Final Closeout Verdict):\*\*\s*`?([A-Za-z0-9_-]+)`?",
                section_body,
                re.IGNORECASE,
            )
        ]
        if not statuses:
            return (True, "UNSPECIFIED", span)
        if any(s == "FAIL" for s in statuses):
            return (True, "FAIL", span)
        if all(s == "PASS" for s in statuses):
            return (True, "PASS", span)
        if any(s == "PENDING" for s in statuses):
            return (True, "PENDING", span)
        return (True, statuses[0], span)
    return (False, "MISSING", None)


def check_audit_log(audit_log_path: Path) -> dict[str, Any]:
    """Verify that ``AUDIT_LOG.md`` contains distinct Pass 1 and Pass 2 double-audit sections."""
    if not audit_log_path.is_file():
        return {
            "exists": False,
            "pass1_present": False,
            "pass1_status": "MISSING",
            "pass2_present": False,
            "pass2_status": "MISSING",
        }
    raw = audit_log_path.read_text(encoding="utf-8", errors="replace")
    stripped = _FENCED_CODE_RE.sub("", raw)
    p1_present, p1_status, p1_span = _extract_pass_section(stripped, _PASS1_HEADING_RE)
    p2_present, p2_status, _ = _extract_pass_section(
        stripped, _PASS2_HEADING_RE, exclude_span=p1_span
    )
    return {
        "exists": True,
        "pass1_present": p1_present,
        "pass1_status": p1_status,
        "pass2_present": p2_present,
        "pass2_status": p2_status,
    }


def discover_x_discourse_workspaces(root: Path) -> list[Path]:
    """Discover project-local X-discourse workspaces under ``root`` without executing code."""
    workspaces: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DISCOVERY_DIRS)
        current = Path(dirpath)
        if current.name == "bus" and (
            "xsearch.config.json" in filenames or "x-discourse-provenance.json" in filenames
        ):
            workspaces.append(current.parent)
    return sorted(set(workspaces))


def scrub_env(env: dict[str, str] | None = None) -> dict[str, str]:
    """Return a minimal allowlisted environment stripped of all keys, tokens, secrets, and
    loader/Python injection variables."""
    source = dict(os.environ) if env is None else dict(env)
    cleaned: dict[str, str] = {}
    for key, val in source.items():
        upper = key.upper()
        if upper in _ALLOWED_ENV_EXACT or upper.startswith("LC_"):
            cleaned[key] = val
    return cleaned


def run_worker_selftest(
    worker_path: Path,
    *,
    expected_sha256: str | None = None,
    python_exe: str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[bool, str]:
    """Run ``<python> -B -I <worker> --self-test`` ONLY after exact SHA-256 verification,
    in a minimal allowlisted environment."""
    pinned = X_DISCOURSE_WORKER_SHA256 if expected_sha256 is None else expected_sha256
    status, actual = check_worker_integrity(worker_path, expected_sha256=pinned)
    if status != "ok":
        return (
            False,
            f"refusing --run-worker-selftest for {worker_path}: worker status is {status} "
            f"(actual={actual or 'missing'}, pinned={pinned or 'unpinned'})",
        )
    exe = python_exe or sys.executable
    try:
        proc = subprocess.run(
            [exe, "-B", "-I", str(worker_path), "--self-test"],
            env=scrub_env(env),
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return (False, f"worker --self-test failed to execute: {exc}")
    if proc.returncode != 0:
        detail = ((proc.stderr or proc.stdout).strip().splitlines() or ["(no output)"])[-1]
        return (False, f"worker --self-test exited {proc.returncode}: {detail[:200]}")
    return (True, (proc.stdout or "self-test passed").strip())


def verify_workspace(
    workspace: Path,
    *,
    expected_worker_sha256: str | None = None,
    require_pass: bool = False,
) -> dict[str, Any]:
    """Run static governance & double-audit checks against one X-discourse workspace."""
    findings: list[str] = []
    warnings: list[str] = []

    cfg_path = workspace / "bus" / "xsearch.config.json"
    if not cfg_path.is_file():
        findings.append("missing bus/xsearch.config.json")
    else:
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if not isinstance(cfg, dict):
                raise XDiscourseError("bus/xsearch.config.json must be a JSON object")
            validate_project_slug(cfg.get("project_slug", ""))
            validate_hard_cap_usd(cfg.get("hard_cap_usd"))
        except (OSError, ValueError) as exc:
            findings.append(f"invalid bus/xsearch.config.json: {exc}")

    worker_path = workspace / X_DISCOURSE_WORKER_RELPATH
    w_status, w_sha = check_worker_integrity(worker_path, expected_sha256=expected_worker_sha256)
    if w_status == "drift":
        findings.append(f"DRIFT: {X_DISCOURSE_WORKER_RELPATH} SHA-256 {w_sha} does not match pinned hash")
    elif w_status == "missing":
        warnings.append(f"{X_DISCOURSE_WORKER_RELPATH} not installed in workspace")
    elif w_status == "unpinned":
        warnings.append(f"{X_DISCOURSE_WORKER_RELPATH} present ({w_sha[:12]}…) but manifest pin is unset")

    bib_leaks = check_bib_leakage(workspace / "references" / "bibliography.bib")
    for leak in bib_leaks:
        findings.append(f"Rule 5 citation segregation breach in references/bibliography.bib ({leak})")

    for ws_leak in check_workspace_leaks(workspace):
        findings.append(f"Rules S-1/S-8 credential or local-path leak ({ws_leak})")

    audit = check_audit_log(workspace / "AUDIT_LOG.md")
    if not audit["exists"]:
        findings.append("missing AUDIT_LOG.md")
    else:
        if not audit["pass1_present"]:
            findings.append("AUDIT_LOG.md is missing Pass 1 Audit section")
        if not audit["pass2_present"]:
            findings.append("AUDIT_LOG.md is missing Pass 2 Audit section")
        if audit["pass1_status"] == "FAIL":
            findings.append("Pass 1 Audit recorded FAIL")
        if audit["pass2_status"] == "FAIL":
            findings.append("Pass 2 Audit recorded FAIL")
        if require_pass:
            if audit["pass1_status"] != "PASS":
                findings.append(f"Pass 1 Audit is not PASS (current: {audit['pass1_status']})")
            if audit["pass2_status"] != "PASS":
                findings.append(f"Pass 2 Audit is not PASS (current: {audit['pass2_status']})")

    return {
        "workspace": str(workspace),
        "ok": len(findings) == 0,
        "worker_status": w_status,
        "worker_sha256": w_sha,
        "audit": audit,
        "findings": findings,
        "warnings": warnings,
    }
