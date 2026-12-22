#!/usr/bin/env python3
"""check_explorer_feature_sync.py — Fail-closed Obsidian Signal feature-tab & exposure gate (P3).

Delegates to :mod:`agentteams.explorer_sync` when ``agentteams`` is installed, and falls back
to a stdlib-only fail-closed implementation with identical invariants when run in minimal CI
environments (such as ``docs.yml`` / ``docs-sync-on-merge.yml``) that do not install ``agentteams``.

    python3 scripts/check_explorer_feature_sync.py --check
    python3 scripts/check_explorer_feature_sync.py --json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

_VIEW_ATTR_RE = re.compile(r"""data-view\s*=\s*["']([A-Za-z0-9_-]+)["']""")
_VIEW_ID_RE = re.compile(r"""id\s*=\s*["']view-([A-Za-z0-9_-]+)["']""")
_ARIA_VIEW_RE = re.compile(r"""aria-controls\s*=\s*["']view-([A-Za-z0-9_-]+)["']""")
_SAFE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_EXPOSURE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("macos-home", re.compile(r"/Users/[A-Za-z0-9_-]+")),
    ("linux-home", re.compile(r"/home/[A-Za-z0-9_-]+")),
    ("windows-home", re.compile(r"C:\\\\?Users\\\\?[A-Za-z0-9_-]+")),
    ("github-pat", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("api-sk-token", re.compile(r"sk-[A-Za-z0-9]{20,}")),
)


def _fallback_check(project_root: Path, manifest_rel: str = "docs_src/explorer-features.json") -> dict[str, Any]:
    root = project_root.resolve()
    manifest_path = (root / manifest_rel).resolve()
    report: dict[str, Any] = {
        "ok": False,
        "project_root": str(root),
        "manifest_path": str(manifest_path),
        "explorer_entry": "",
        "package_name": "",
        "declared_tabs": [],
        "html_views": [],
        "missing_tab_views": [],
        "missing_integrated_targets": [],
        "unregistered_modules": [],
        "stale_module_refs": [],
        "exposure_hits": [],
        "errors": [],
    }
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        report["errors"].append(f"unreadable manifest ({manifest_rel}): {exc}")
        return report

    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        report["errors"].append("explorer-features.json must be a JSON object with schema_version == 1")
        return report

    entry_rel = str(manifest.get("explorer_entry") or "").strip()
    if not entry_rel:
        report["errors"].append("explorer-features.json must declare non-empty 'explorer_entry'")
        return report
    report["explorer_entry"] = entry_rel
    entry_path = (root / entry_rel).resolve()
    try:
        html_text = entry_path.read_text(encoding="utf-8")
    except OSError as exc:
        report["errors"].append(f"unreadable explorer_entry {entry_rel!r}: {exc}")
        return report

    html_views = set(_VIEW_ATTR_RE.findall(html_text)) | set(_VIEW_ID_RE.findall(html_text)) | set(_ARIA_VIEW_RE.findall(html_text))
    report["html_views"] = sorted(html_views)

    pkg_name = str(manifest.get("package_dir") or "researchteam").strip().rstrip("/")
    pkg_dir = (root / pkg_name).resolve()
    if not (pkg_dir / "__init__.py").is_file():
        report["errors"].append(f"package_dir {pkg_name!r} has no __init__.py")
        return report
    report["package_name"] = pkg_name

    def _mod_exists(mod_ref: str) -> bool:
        parts = mod_ref.strip().split(".")
        if not parts or any(p in {"", ".."} for p in parts):
            return False
        base = pkg_dir.joinpath(*parts[1:]) if parts[0] == pkg_name else root.joinpath(*parts)
        return base.with_suffix(".py").is_file() or (base / "__init__.py").is_file()

    covered: set[str] = set()
    for idx, tab in enumerate(manifest.get("tabs") or []):
        if not isinstance(tab, dict):
            report["errors"].append(f"tabs[{idx}] must be an object")
            continue
        tid = str(tab.get("id") or "").strip()
        label = str(tab.get("label") or "").strip()
        if not _SAFE_ID_RE.fullmatch(tid) or not label:
            report["errors"].append(f"tabs[{idx}] must define valid 'id' and non-empty 'label'")
            continue
        report["declared_tabs"].append(tid)
        if tid not in html_views:
            report["missing_tab_views"].append(tid)
        mods = tab.get("modules") or []
        clis = tab.get("cli_groups") or []
        if not mods and not clis:
            report["errors"].append(f"tabs[{idx}] ({tid!r}) must list at least one module or cli_group")
            continue
        for m in mods:
            covered.add(m)
            if not _mod_exists(m):
                report["stale_module_refs"].append(m)

    for idx, feat in enumerate(manifest.get("integrated_features") or []):
        if not isinstance(feat, dict):
            report["errors"].append(f"integrated_features[{idx}] must be an object")
            continue
        fname = str(feat.get("feature") or "").strip()
        target = str(feat.get("integrated_in_tab") or "").strip()
        mods = feat.get("modules") or []
        if not fname or not _SAFE_ID_RE.fullmatch(target) or not mods:
            report["errors"].append(f"integrated_features[{idx}] invalid")
            continue
        if target not in html_views:
            report["missing_integrated_targets"].append(f"{fname}->{target}")
        for m in mods:
            covered.add(m)
            if not _mod_exists(m):
                report["stale_module_refs"].append(m)

    exempt = set(manifest.get("exempt_internal_modules") or [])
    public_mods: set[str] = set()
    for py in pkg_dir.glob("*.py"):
        if not py.is_symlink() and py.stem != "__init__" and not py.stem.startswith("_"):
            public_mods.add(f"{pkg_name}.{py.stem}")
    for sub in pkg_dir.iterdir():
        if sub.is_dir() and not sub.is_symlink() and not sub.name.startswith("_") and (sub / "__init__.py").is_file():
            public_mods.add(f"{pkg_name}.{sub.name}")
    for pub in sorted(public_mods):
        if pub not in covered and pub not in exempt:
            report["unregistered_modules"].append(pub)

    asset_paths = [manifest_path, entry_path] + [
        p for p in sorted(entry_path.parent.iterdir())
        if p.is_file() and not p.is_symlink() and p.suffix in {".html", ".mjs", ".js", ".json", ".css"}
    ]
    for path in asset_paths:
        rel = str(path.relative_to(root))
        text = path.read_text(encoding="utf-8")
        for label, pat in _EXPOSURE_PATTERNS:
            m = pat.search(text)
            if m:
                report["exposure_hits"].append(f"{rel} [{label}]: {m.group(0)}")

    report["ok"] = not (
        report["errors"]
        or report["missing_tab_views"]
        or report["missing_integrated_targets"]
        or report["unregistered_modules"]
        or report["stale_module_refs"]
        or report["exposure_hits"]
    )
    return report


def _fallback_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Validate docs_src/explorer-features.json (stdlib fallback).")
    parser.add_argument("--project", default=str(_REPO_ROOT))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    report = _fallback_check(Path(args.project))
    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        status = "OK" if report["ok"] else "FAIL"
        print(
            f"[explorer-sync] {status} package={report['package_name']} "
            f"tabs={len(report['declared_tabs'])} views={len(report['html_views'])} "
            f"unregistered={len(report['unregistered_modules'])} stale={len(report['stale_module_refs'])} "
            f"exposure={len(report['exposure_hits'])}"
        )
        for key in ("errors", "missing_tab_views", "missing_integrated_targets", "unregistered_modules", "stale_module_refs", "exposure_hits"):
            for item in report[key]:
                print(f"  {key}: {item}", file=sys.stderr)
    return 0 if report["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        from agentteams.explorer_sync import main as agentteams_main  # type: ignore[import-not-found]
    except ImportError:
        return _fallback_main(args)
    return int(agentteams_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
