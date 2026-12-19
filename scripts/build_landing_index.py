#!/usr/bin/env python3
"""Build the JSON index (`docs_src/landing/api-cli-index.json`) for the Obsidian Signal landing page.

Extracts:
  - Package metadata (version, description, license, URLs) from `pyproject.toml` and git tags.
  - Documented CLI subcommands from `docs_src/cli-reference.md`.
  - Documented bridge commands from `docs_src/bridge-reference.md`.
  - Documented API modules and symbols from `docs_src/api-reference/*.md`.

Stdlib only. Location-agnostic: resolves paths from this script's own location.

    python3 scripts/build_landing_index.py          # write
    python3 scripts/build_landing_index.py --check  # exit 1 if out of date
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS_SRC = REPO_ROOT / "docs_src"
API_DIR = DOCS_SRC / "api-reference"
CLI_DOC = DOCS_SRC / "cli-reference.md"
BRIDGE_DOC = DOCS_SRC / "bridge-reference.md"
OUT_PATH = DOCS_SRC / "landing" / "api-cli-index.json"
REPO_URL = "https://github.com/jlcatonjr/researchteam"
SITE_URL = "https://jlcatonjr.github.io/researchteam/"
AGENTTEAMS_SITE_URL = "https://jlcatonjr.github.io/agentteams/"

_TABLE_ROW_RE = re.compile(
    r"^\|\s*\[`([^`]+)`\]\(([^)]+\.md)\)\s*\|\s*(.+?)\s*\|$"
)
_SOURCE_RE = re.compile(r">\s*\*Sources?:\s*`([^`]+)`")
_H2_RE = re.compile(r"^##\s+(.+?)\s*$")
_H2_CODE_RE = re.compile(r"^##\s+`([^`]+)`\s*$")
_H3_CODE_RE = re.compile(r"^###\s+`([^`]+)`(?:\s*/\s*`([^`]+)`)?.*$")
_SYM_TABLE_RE = re.compile(r"^\|\s*`([^`]+)`(?:,\s*`[^`]+`)*\s*\|\s*(.+?)\s*\|$")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")

# Modules present in mkdocs.yml nav / docs_src/api-reference/ that may not appear in index.md tables.
_EXTRA_MODULE_META: dict[str, tuple[str, str, str]] = {
    "referee.md": (
        "referee",
        "Commands",
        "Referee template catalog and run checks for the Referee Simulation Protocol.",
    ),
    "frozen-snapshot.md": (
        "_frozen_snapshot",
        "Safety and drift",
        "Frozen AGENTS.md snapshot verification and restoration checks.",
    ),
}


def _clean_md(text: str) -> str:
    """Strip inline markdown formatting to concise plain text."""
    text = _MD_LINK_RE.sub(r"\1", text)
    text = text.replace("\\|", "|")
    text = text.replace("`", "").replace("**", "").replace("*", "")
    return " ".join(text.split())


def _resolve_version(pyproject: dict[str, Any]) -> str:
    """Resolve package version from pyproject.toml, CHANGELOG.md, or the latest vX.Y.Z git tag."""
    project = pyproject.get("project", {})
    static_ver = project.get("version")
    if isinstance(static_ver, str) and static_ver.strip():
        return static_ver.strip()
    changelog = REPO_ROOT / "CHANGELOG.md"
    if changelog.is_file():
        versions = [
            tuple(int(p) for p in m.groups())
            for m in re.finditer(r"^## (\d+)\.(\d+)\.(\d+) \(tag `v\1\.\2\.\3`", changelog.read_text(encoding="utf-8"), re.M)
        ]
        if versions:
            return "%d.%d.%d" % max(versions)
    try:
        res = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0", "--match", "v[0-9]*"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        tag = res.stdout.strip()
        if res.returncode == 0 and tag:
            return tag[1:] if tag.startswith("v") else tag
    except OSError:
        pass
    return "1.7.0"


def _infer_kind(section: str, raw_sig: str) -> str:
    """Infer symbol kind from the parent section heading and signature."""
    sec = section.lower()
    name = raw_sig.split("(", 1)[0].strip()
    if "exception" in sec or "error" in sec or name.endswith(("Error", "Exception")):
        return "exception"
    if "class" in sec or "dataclass" in sec or "type" in sec:
        return "class"
    if "constant" in sec or "data" in sec or "variable" in sec:
        return "constant"
    if name.endswith(".py"):
        return "script"
    if name[:1].isupper() and not name.isupper():
        return "class"
    if "function" in sec or "method" in sec or "helper" in sec or "(" in raw_sig:
        return "function"
    if name.isupper() and "_" in name:
        return "constant"
    return "function"


def _extract_first_paragraph(lines: list[str], start: int) -> str:
    """Extract the first prose paragraph starting at line index `start`."""
    para: list[str] = []
    i = start
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            if para:
                break
            i += 1
            continue
        if s.startswith((">", "#", "---", "```", "|", "![", "<")):
            if para:
                break
            if s.startswith("```"):
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    i += 1
            i += 1
            continue
        if s.startswith(("**Args", "**Returns", "**Raises", "**Behavior", "- ")):
            if para:
                break
            i += 1
            continue
        para.append(s)
        i += 1
    return _clean_md(" ".join(para))[:260]


def _extract_first_code_block(lines: list[str], start: int) -> str:
    """Extract the first fenced code block immediately following a heading."""
    i = start
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith("## "):
            return ""
        if s.startswith("```"):
            i += 1
            buf: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip())
                i += 1
            return "\n".join(buf).strip()
        i += 1
    return ""


def _parse_api_module(slug_md: str, mod_name: str, group: str, role: str) -> dict[str, Any]:
    """Parse one `docs_src/api-reference/<slug>.md` file into an index entry."""
    path = API_DIR / slug_md
    slug = slug_md[:-3]
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    lines = text.splitlines()

    src_match = _SOURCE_RE.search(text)
    source_path = src_match.group(1) if src_match else ""
    if source_path and not (REPO_ROOT / source_path).exists():
        source_path = ""

    symbols: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    current_section = ""

    for idx, line in enumerate(lines):
        m2_code = _H2_CODE_RE.match(line)
        if m2_code and slug == "scripts":
            script_name = m2_code.group(1).strip()
            if script_name not in seen_names:
                seen_names.add(script_name)
                summary = _extract_first_paragraph(lines, idx + 1)
                sp = f"scripts/{script_name}"
                if not (REPO_ROOT / sp).exists():
                    sp = source_path
                symbols.append({
                    "name": script_name,
                    "signature": f"python3 scripts/{script_name}" if script_name.endswith(".py") else script_name,
                    "kind": "script",
                    "summary": summary or role,
                    "doc_href": f"./api-reference/{slug}/",
                    "source_url": f"{REPO_URL}/blob/main/{sp}" if sp else "",
                })
            current_section = script_name
            continue

        m2 = _H2_RE.match(line)
        if m2:
            current_section = m2.group(1).strip()
            continue

        m3 = _H3_CODE_RE.match(line)
        if m3:
            raw_sig = m3.group(1).strip()
            sym_name = raw_sig.split("(", 1)[0].strip()
            if not sym_name or sym_name.startswith("--") or sym_name in seen_names:
                continue
            seen_names.add(sym_name)
            kind = _infer_kind(current_section, raw_sig)
            summary = _extract_first_paragraph(lines, idx + 1)
            symbols.append({
                "name": sym_name,
                "signature": raw_sig,
                "kind": kind,
                "summary": summary or role,
                "doc_href": f"./api-reference/{slug}/",
                "source_url": f"{REPO_URL}/blob/main/{source_path}" if source_path else "",
            })

    # Fallback for table-documented modules (e.g. referee.md)
    if not symbols:
        current_section = ""
        for line in lines:
            m2 = _H2_RE.match(line)
            if m2:
                current_section = m2.group(1).strip()
                continue
            mt = _SYM_TABLE_RE.match(line.strip())
            if mt and current_section and not current_section.lower().startswith("see also"):
                raw_sig = mt.group(1).strip()
                desc = _clean_md(mt.group(2).strip())
                sym_name = raw_sig.split("(", 1)[0].strip()
                if sym_name and sym_name not in seen_names and not sym_name.startswith("-"):
                    seen_names.add(sym_name)
                    symbols.append({
                        "name": sym_name,
                        "signature": raw_sig,
                        "kind": _infer_kind(current_section, raw_sig),
                        "summary": desc[:260] or role,
                        "doc_href": f"./api-reference/{slug}/",
                        "source_url": f"{REPO_URL}/blob/main/{source_path}" if source_path else "",
                    })

    if not symbols:
        symbols.append({
            "name": mod_name,
            "signature": f"researchteam.{mod_name.replace('-', '_')}",
            "kind": "module",
            "summary": role,
            "doc_href": f"./api-reference/{slug}/",
            "source_url": f"{REPO_URL}/blob/main/{source_path}" if source_path else "",
        })

    display_mod = "scripts/*" if slug == "scripts" else f"researchteam.{mod_name.replace('-', '_')}"
    return {
        "module": display_mod,
        "slug": slug,
        "group": group,
        "role": role,
        "doc_href": f"./api-reference/{slug}/",
        "source_path": source_path,
        "source_url": f"{REPO_URL}/blob/main/{source_path}" if source_path else "",
        "symbols": symbols,
    }


def _parse_api_index() -> list[dict[str, Any]]:
    """Parse `docs_src/api-reference/index.md` plus any additional module pages."""
    text = (API_DIR / "index.md").read_text(encoding="utf-8")
    modules: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()
    current_group = "General"

    for line in text.splitlines():
        m2 = _H2_RE.match(line)
        if m2:
            current_group = m2.group(1).strip()
            continue
        mr = _TABLE_ROW_RE.match(line.strip())
        if mr:
            mod_name = mr.group(1).strip()
            slug_md = mr.group(2).strip()
            role = _clean_md(mr.group(3).strip())
            if slug_md in seen_slugs or not (API_DIR / slug_md).is_file():
                continue
            seen_slugs.add(slug_md)
            modules.append(_parse_api_module(slug_md, mod_name, current_group, role))

    for slug_md, (mod_name, group, role) in _EXTRA_MODULE_META.items():
        if slug_md not in seen_slugs and (API_DIR / slug_md).is_file():
            seen_slugs.add(slug_md)
            modules.append(_parse_api_module(slug_md, mod_name, group, role))

    return modules


def _parse_cli_commands() -> dict[str, Any]:
    """Extract documented CLI subcommands from `docs_src/cli-reference.md`."""
    text = CLI_DOC.read_text(encoding="utf-8")
    lines = text.splitlines()
    symbols: list[dict[str, Any]] = []
    seen: set[str] = set()

    for idx, line in enumerate(lines):
        m2 = _H2_CODE_RE.match(line)
        if not m2:
            continue
        cmd = m2.group(1).strip()
        if cmd in seen:
            continue
        seen.add(cmd)
        usage = _extract_first_code_block(lines, idx + 1)
        first_usage = usage.splitlines()[0].strip() if usage else f"researchteam {cmd}"
        summary = _extract_first_paragraph(lines, idx + 1)
        anchor = cmd.lstrip("-").lower()
        symbols.append({
            "name": f"researchteam {cmd}",
            "signature": first_usage,
            "kind": "cli-cmd",
            "summary": summary or f"CLI command: researchteam {cmd}.",
            "doc_href": f"./cli-reference/#{anchor}" if anchor else "./cli-reference/",
            "source_url": f"{REPO_URL}/blob/main/researchteam/cli.py",
        })

    return {
        "module": "researchteam CLI",
        "slug": "cli-reference",
        "group": "CLI Reference",
        "role": "Supported researchteam console commands (researchteam/cli.py).",
        "doc_href": "./cli-reference/",
        "source_path": "researchteam/cli.py",
        "source_url": f"{REPO_URL}/blob/main/researchteam/cli.py",
        "symbols": symbols,
    }


def _parse_bridge_commands() -> dict[str, Any]:
    """Extract documented in-repo bridge commands from `docs_src/bridge-reference.md`."""
    text = BRIDGE_DOC.read_text(encoding="utf-8")
    lines = text.splitlines()
    symbols: list[dict[str, Any]] = []
    seen: set[str] = set()

    for line in lines:
        mt = _SYM_TABLE_RE.match(line.strip())
        if not mt:
            continue
        raw_cmd = mt.group(1).strip()
        cmd_name = raw_cmd.split()[0]
        if cmd_name in seen or cmd_name in ("Command",):
            continue
        seen.add(cmd_name)
        desc = _clean_md(mt.group(2).strip())[:260]
        symbols.append({
            "name": cmd_name,
            "signature": f"bash scripts/claude_researchteam_bridge.sh {raw_cmd}",
            "kind": "bridge-cmd",
            "summary": desc or f"Bridge command: {cmd_name}.",
            "doc_href": "./bridge-reference/",
            "source_url": f"{REPO_URL}/blob/main/scripts/claude_researchteam_bridge.sh",
        })

    return {
        "module": "Bridge CLI",
        "slug": "bridge-reference",
        "group": "Bridge Reference",
        "role": "In-repo research checks, term-index, survey toolkit, and library commands (scripts/claude_researchteam_bridge.sh).",
        "doc_href": "./bridge-reference/",
        "source_path": "scripts/claude_researchteam_bridge.sh",
        "source_url": f"{REPO_URL}/blob/main/scripts/claude_researchteam_bridge.sh",
        "symbols": symbols,
    }


def _load_pyproject_meta() -> dict[str, Any]:
    """Read basic project metadata from pyproject.toml (works on Python 3.10+)."""
    raw = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    if tomllib is not None:
        return tomllib.loads(raw)
    name_m = re.search(r'^name\s*=\s*"([^"]+)"', raw, re.MULTILINE)
    desc_m = re.search(r'^description\s*=\s*"([^"]+)"', raw, re.MULTILINE)
    lic_m = re.search(r'^license\s*=\s*\{\s*text\s*=\s*"([^"]+)"\s*\}', raw, re.MULTILINE)
    return {
        "project": {
            "name": name_m.group(1) if name_m else "researchteam",
            "description": desc_m.group(1) if desc_m else "Agent-based research workflow framework with auto-updating infrastructure",
            "license": {"text": lic_m.group(1) if lic_m else "MIT"},
        }
    }


def build_index() -> dict[str, Any]:
    """Assemble the full JSON payload for the landing page explorer."""
    pyproject = _load_pyproject_meta()
    project = pyproject["project"]
    version = _resolve_version(pyproject)
    cli_module = _parse_cli_commands()
    bridge_module = _parse_bridge_commands()
    api_modules = _parse_api_index()
    modules = [cli_module, bridge_module, *api_modules]

    total_symbols = sum(len(m["symbols"]) for m in modules)
    return {
        "name": project["name"],
        "version": version,
        "description": project["description"],
        "license": project.get("license", {}).get("text", "MIT"),
        "repo_url": REPO_URL,
        "site_url": SITE_URL,
        "companion_url": AGENTTEAMS_SITE_URL,
        "stats": {
            "api_modules": len(api_modules),
            "cli_commands": len(cli_module["symbols"]),
            "bridge_commands": len(bridge_module["symbols"]),
            "total_symbols": total_symbols,
        },
        "modules": modules,
    }


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for generating or checking `docs_src/landing/api-cli-index.json`."""
    parser = argparse.ArgumentParser(description="Build docs_src/landing/api-cli-index.json")
    parser.add_argument("--check", action="store_true", help="Exit 1 if the index is missing or stale.")
    args = parser.parse_args(argv)

    payload = build_index()
    rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"

    if args.check:
        if not OUT_PATH.is_file():
            print(f"MISSING: {OUT_PATH.relative_to(REPO_ROOT)}", file=sys.stderr)
            return 1
        current = OUT_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print(
                f"STALE: {OUT_PATH.relative_to(REPO_ROOT)} — run python3 scripts/build_landing_index.py",
                file=sys.stderr,
            )
            return 1
        print(
            f"OK: {OUT_PATH.relative_to(REPO_ROOT)} is current "
            f"({payload['stats']['api_modules']} API modules, {payload['stats']['cli_commands']} CLI cmds, "
            f"{payload['stats']['bridge_commands']} bridge cmds, {payload['stats']['total_symbols']} symbols)"
        )
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(rendered, encoding="utf-8")
    print(
        f"Wrote {OUT_PATH.relative_to(REPO_ROOT)} "
        f"({payload['stats']['api_modules']} API modules, {payload['stats']['cli_commands']} CLI cmds, "
        f"{payload['stats']['bridge_commands']} bridge cmds, {payload['stats']['total_symbols']} symbols)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
