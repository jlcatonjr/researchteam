"""Build the bundled catalog's two generated files: ``catalog.json`` (the index of its templates) and
``FILES.sha256`` (every file of the catalog, paths relative to it). Contract section 5: neither is edited by hand.

Run ``python -m researchteam.referee._index`` after a reviewed change to the bundled templates. A test compares the
committed files with what this module produces, so they cannot drift from the templates.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .core import SCHEMA_VERSION, Store, bundled_root, sha256_file, templates_in

INDEX = "catalog.json"
MANIFEST = "FILES.sha256"


def catalog_index(root: Path) -> str:
    """The index text: one entry per template, from its own record. No dates of its own, so the same templates give
    the same bytes."""
    entries = []
    for template in templates_in(Store(root, "bundled", "bundled")):
        if template.problems:
            raise SystemExit(f"{template.name} fails its own check: " + "; ".join(template.problems))
        record = template.record
        entry = {"template": template.name, "title": record["title"], "version": record.get("version", 1),
                 "keys": record.get("keys", {}), "parents": record.get("parents", [])}
        if template.newest_capture():
            entry["newest_capture"] = template.newest_capture()
            entry["last_checked"] = template.last_checked()
        entries.append(entry)
    index = {"schema": "researchteam.referee-catalog", "schema_version": SCHEMA_VERSION, "templates": entries}
    return json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def files_manifest(root: Path) -> str:
    """``<sha256>  <path>`` for every file of the catalog but the manifest itself, sorted by path."""
    lines = []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue                      # a file manager's or an interpreter's leftovers are not catalog files
        if path.is_file() and path.name != MANIFEST:
            lines.append(f"{sha256_file(path)}  {path.relative_to(root).as_posix()}\n")
    return "".join(lines)


def main() -> int:
    root = bundled_root()
    (root / INDEX).write_text(catalog_index(root), encoding="utf-8")
    (root / MANIFEST).write_text(files_manifest(root), encoding="utf-8")
    print(f"wrote {INDEX} and {MANIFEST} in the bundled catalog")
    return 0


if __name__ == "__main__":
    sys.exit(main())
