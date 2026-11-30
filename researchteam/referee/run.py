"""Run-folder checks and harvest: the standing check, input hashing, generated launch prompts, sanitising.

Contract: ``researchteam/referee/catalog/CONTRACT.md`` sections 7, 8 and 10. Every write stays inside the run
folder, which is always resolved to an absolute path first (protocol rule F5).
"""
from __future__ import annotations

import datetime as _dt
import json
import re
import unicodedata
from pathlib import Path

from .core import (RECORD, LOCAL_PROVENANCE, SCHEMA_VERSION, RefereeError, Store, Template, content_files,
                   first_user_store, inside_git_worktree, instance_names, sha256_file, symlinks_in, templates_in)

ATTESTATION = "attestation.json"
ATTESTATION_SCHEMA = "researchteam.referee-attestation"
STATUSES = ("own-work", "authors-permission", "preprint-or-published", "under-reviewer-duty", "unknown")
REFUSED_STATUSES = ("under-reviewer-duty", "unknown")
HASHES = "inputs/hashes.txt"
PROMPTS = "inputs/run-prompts.md"
DEVIATIONS = "inputs/run-deviations.md"
DENY_LIST = "deny-list.txt"
QUOTE_LIMIT = 300
# Outputs of a run, and the two files that change while it runs: not inputs, so not hashed.
_NOT_INPUT_DIRS = ("reports", "audit")
_NOT_INPUT_FILES = (HASHES, DEVIATIONS, "consolidated-report.md")


def run_folder(raw: str | Path) -> Path:
    """The run folder as an absolute path. It must exist and hold real files only."""
    folder = Path(raw).expanduser().resolve()
    if not folder.is_dir():
        raise RefereeError(f"{folder} is not a folder")
    links = symlinks_in(folder)
    if links:
        raise RefereeError("a run folder holds real files only. Symbolic links: " + ", ".join(links[:10]))
    return folder


def _write_new(folder: Path, rel: str, text: str) -> Path:
    """Create ``rel`` inside the run folder. Never follows a link and never replaces a file."""
    target = folder / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    resolved_parent = target.parent.resolve()
    if resolved_parent != folder and folder not in resolved_parent.parents:
        raise RefereeError(f"{target} is outside the run folder {folder}")
    try:
        with open(target, "x", encoding="utf-8") as handle:
            handle.write(text)
    except FileExistsError:
        raise RefereeError(f"{target} already exists and is never rewritten")
    return target


def _inside(folder: Path, raw: str | Path) -> Path:
    path = Path(raw).expanduser()
    path = (path if path.is_absolute() else folder / path).resolve()
    if folder != path and folder not in path.parents:
        raise RefereeError(f"{path} is outside the run folder {folder}")
    return path


# ---------------------------------------------------------------------------------------------------------------
# The standing check (contract section 7)
# ---------------------------------------------------------------------------------------------------------------

def attest(folder: Path, manuscript: str | Path, status: str, statement: str, today: _dt.date) -> Path:
    """Record the requester's declaration about the manuscript. ``status`` and ``statement`` are the requester's:
    the caller must not supply them on the requester's behalf."""
    if status not in STATUSES:
        raise RefereeError("status must be one of: " + ", ".join(STATUSES))
    if not statement or not statement.strip():
        raise RefereeError("the requester's statement is required")
    path = _inside(folder, manuscript)
    if not path.is_file():
        raise RefereeError(f"the manuscript {path} is not a file")
    relative = path.relative_to(folder)
    if relative.parts[0].casefold() in _NOT_INPUT_DIRS or relative.as_posix().casefold() in _NOT_INPUT_FILES:
        raise RefereeError(f"{relative.as_posix()} is where a run writes its output, so it is not hashed as an "
                           "input. Put the manuscript under submissionDocs/.")
    target = folder / ATTESTATION
    if target.exists() or target.is_symlink():
        raise RefereeError(f"{target} already exists. An attestation is not rewritten: start a new run folder, or "
                           "remove it yourself if it was recorded in error.")
    record = {"schema": ATTESTATION_SCHEMA, "schema_version": SCHEMA_VERSION,
              "manuscript": relative.as_posix(), "manuscript_sha256": sha256_file(path),
              "date": today.isoformat(), "status": status, "statement": statement.strip()}
    return _write_new(folder, ATTESTATION, json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n")


def check_attestation(folder: Path) -> list[str]:
    """Why a run in ``folder`` may not start. An empty list means the standing check holds."""
    target = folder / ATTESTATION
    if not target.is_file():
        return [f"no {ATTESTATION}: run `researchteam referee attest` first"]
    try:
        record = json.loads(target.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"{ATTESTATION} is not JSON: {exc}"]
    if not isinstance(record, dict) or record.get("schema") != ATTESTATION_SCHEMA:
        return [f"{ATTESTATION} is not a {ATTESTATION_SCHEMA} record"]
    reasons = []
    status = record.get("status")
    if status not in STATUSES:
        reasons.append(f"{ATTESTATION} has no valid status")
    elif status in REFUSED_STATUSES:
        reasons.append(f"the manuscript's declared status is {status!r}: it is not reviewed")
    if not isinstance(record.get("statement"), str) or not record["statement"].strip():
        reasons.append(f"{ATTESTATION} has no statement from the requester")
    manuscript = record.get("manuscript")
    try:
        path = _inside(folder, manuscript) if isinstance(manuscript, str) else None
    except RefereeError:
        path = None
    if path is None or not path.is_file():
        reasons.append("the attested manuscript is not in the run folder")
    elif sha256_file(path) != record.get("manuscript_sha256"):
        reasons.append("the manuscript has changed since it was attested")
    return reasons


# ---------------------------------------------------------------------------------------------------------------
# Input hashing (contract section 10)
# ---------------------------------------------------------------------------------------------------------------

def input_files(folder: Path) -> list[str]:
    out = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(folder)
        if rel.parts[0].casefold() in _NOT_INPUT_DIRS or rel.as_posix().casefold() in _NOT_INPUT_FILES:
            continue
        out.append(rel.as_posix())
    return out


def _current_hashes(folder: Path) -> dict[str, str]:
    return {rel: sha256_file(folder / rel) for rel in input_files(folder)}


def _read_hashes(folder: Path) -> dict[str, str]:
    path = folder / HASHES
    if not path.is_file():
        raise RefereeError(f"no {HASHES}: run `researchteam referee hash` before the run")
    out = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match:
            raise RefereeError(f"{HASHES} line {number} is not `<sha256>  <path>`")
        out[match.group(2)] = match.group(1)
    return out


def write_hashes(folder: Path) -> Path:
    """Fix the inputs before the run. The file is written once and never rewritten."""
    target = folder / HASHES
    if target.exists() or target.is_symlink():
        raise RefereeError(f"{target} already exists: the inputs of this run are fixed. Use --verify to compare.")
    hashes = _current_hashes(folder)
    if not hashes:
        raise RefereeError("the run folder has no input files")
    return _write_new(folder, HASHES, "".join(f"{digest}  {rel}\n" for rel, digest in sorted(hashes.items())))


def verify_hashes(folder: Path) -> list[str]:
    """Every input that was changed, removed or added since the hashes were written."""
    recorded, current = _read_hashes(folder), _current_hashes(folder)
    out = [f"changed: {rel}" for rel in sorted(recorded) if rel in current and current[rel] != recorded[rel]]
    out += [f"removed: {rel}" for rel in sorted(set(recorded) - set(current))]
    out += [f"added: {rel}" for rel in sorted(set(current) - set(recorded))]
    return out


# ---------------------------------------------------------------------------------------------------------------
# Generated launch prompts (protocol rule F3)
# ---------------------------------------------------------------------------------------------------------------

def prompt_sections(text: str) -> dict[str, str]:
    """``## <id>`` sections of the prompts file. The body is returned exactly as written."""
    sections: dict[str, str] = {}
    current, body = None, []
    for line in text.splitlines(keepends=True):
        match = re.fullmatch(r"## +(\S.*?)\s*", line.rstrip("\n"))
        if match:
            if current is not None:
                sections[current] = "".join(body)
            current, body = match.group(1), []
            if current in sections:
                raise RefereeError(f"{PROMPTS} has two sections named {current!r}")
        elif current is not None:
            body.append(line)
    if current is not None:
        sections[current] = "".join(body)
    return sections


def launch_prompt(folder: Path, prompt_id: str) -> str:
    """The launch prompt ``prompt_id``, byte for byte from the hashed prompts file. Refused when the standing check
    fails, when the inputs were never hashed, or when the prompts file changed after hashing."""
    reasons = check_attestation(folder)
    if reasons:
        raise RefereeError("the run may not start:\n  - " + "\n  - ".join(reasons))
    recorded = _read_hashes(folder)
    if recorded.get(ATTESTATION) != sha256_file(folder / ATTESTATION):
        raise RefereeError(f"{ATTESTATION} is not among the hashed inputs, or changed after hashing. Attest first, "
                           "then hash: the standing check is one of the run's fixed inputs.")
    path = folder / PROMPTS
    if not path.is_file():
        raise RefereeError(f"no {PROMPTS}")
    if recorded.get(PROMPTS) != sha256_file(path):
        raise RefereeError(f"{PROMPTS} is not the file that was hashed before the run. A prompt is never edited "
                           f"after hashing: record the change in {DEVIATIONS} and start a new run folder.")
    sections = prompt_sections(path.read_text(encoding="utf-8"))
    if prompt_id not in sections:
        raise RefereeError(f"no prompt {prompt_id!r} in {PROMPTS}. It has: " + ", ".join(sorted(sections)))
    return sections[prompt_id]


# ---------------------------------------------------------------------------------------------------------------
# Harvest (contract section 8)
# ---------------------------------------------------------------------------------------------------------------

# An absolute or home-relative path: ~/x, ~name/x, /a/b, a known root after anything but a host name, a drive
# letter, a UNC share, $HOME, %USERPROFILE%, file:/. The path of a URL with its host is not one: the look-behind
# refuses a slash that follows a host name, a scheme or another slash.
_LOCAL_PATH = re.compile(
    r"(?<![\w/.:~-])(?:~/|~[A-Za-z][\w.-]*/|/(?:[\w.-]+/)+[\w.-]+)"
    r"|(?<![\w/.~-])/(?:Users|home|private|tmp|var|opt|srv|mnt|root|Volumes)\b"
    r"|(?<!\w)[A-Za-z]:[\\/](?!/)|\\\\[\w.-]+\\|\$\{?HOME\b|%(?:USERPROFILE|HOMEPATH|APPDATA|LOCALAPPDATA)%|(?<!\w)file:/",
    re.I)
_CURLY = re.compile("\N{LEFT DOUBLE QUOTATION MARK}[^\N{LEFT DOUBLE QUOTATION MARK}\N{RIGHT DOUBLE QUOTATION MARK}]*"
                    "\N{RIGHT DOUBLE QUOTATION MARK}")


def _long_quotations(text: str) -> list[int]:
    """Line numbers of quotations longer than the limit. Marks are paired within a paragraph: straight quotes in
    order (first with second, third with fourth), curly quotes open to close."""
    lines_out, offset = [], 0
    for paragraph in re.split(r"(\n[ \t]*\n)", text):
        straight = [match.start() for match in re.finditer('"', paragraph)]
        spans = list(zip(straight[0::2], straight[1::2]))
        spans += [(match.start(), match.end() - 1) for match in _CURLY.finditer(paragraph)]
        for start, end in sorted(spans):
            if end - start - 1 > QUOTE_LIMIT:
                lines_out.append(text.count("\n", 0, offset + start) + 1)
        offset += len(paragraph)
    return lines_out


def read_deny_list(store: Store) -> list[str]:
    path = store.base / DENY_LIST
    terms = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            term = "" if line.lstrip().startswith("#") else _fold(line)
            if term:
                terms.append(term)
    if not terms:
        raise RefereeError(f"no deny list: {path} is missing or empty. Harvest fails closed without it. Write one "
                           "term per line: titles, names, venues and anything else that must not be published.")
    return terms


def _fold(text: str) -> str:
    """Text as the deny list compares it: compatibility-normalised, case-folded, format characters (zero-width
    spaces and joiners) dropped, and every run of anything but letters and digits as one space. A term broken
    across lines, wrapped in emphasis marks, hyphenated, or typed with a curly apostrophe or a combining accent is
    still found."""
    text = unicodedata.normalize("NFKC", text).casefold()
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    return re.sub(r"[\W_]+", " ", text).strip()


def _blockquote_runs(text: str) -> list[tuple[int, int]]:
    """(first line number, characters) of each run of ``>`` lines."""
    runs, start, size = [], None, 0
    for number, line in enumerate(text.splitlines() + [""], 1):
        if line.lstrip().startswith(">"):
            start = start or number
            size += len(line.lstrip()[1:].strip()) + 1
        elif start is not None:
            runs.append((start, size))
            start, size = None, 0
    return runs


def sanitising_findings(template: Template, deny_terms: list[str]) -> tuple[list[str], list[str]]:
    """The mechanical check of contract section 8, as (findings that fail the template, notes that do not). Deny
    terms are reported by their place in the deny list, never printed. A clean result is not the ``@security``
    review."""
    findings, notes = list(template.problems), []
    files = content_files(template.folder)
    for rel in instance_names(template.layer, files):
        findings.append(f"{rel}: an instance file name")
    names = _fold(" / ".join([template.name] + files))
    for index, term in enumerate(deny_terms, 1):
        if term in names:
            findings.append(f"the template's id or a file name holds deny-list term #{index}")
    if (template.folder / LOCAL_PROVENANCE).exists():
        notes.append(f"{LOCAL_PROVENANCE}: kept in the store and left out of any bundled copy")
    for rel in [RECORD] + files:
        path = template.folder / rel
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            findings.append(f"{rel}: not readable as text, so it cannot be checked")
            continue
        folded = _fold(text)
        lines = [_fold(line) for line in text.splitlines()]
        for index, term in enumerate(deny_terms, 1):
            if term not in folded:
                continue
            line = next((number for number, content in enumerate(lines, 1) if term in content), None)
            where = f"{rel}:{line}" if line else f"{rel} (across lines)"
            findings.append(f"{where}: deny-list term #{index}")
        for match in _LOCAL_PATH.finditer(text):
            findings.append(f"{rel}:{text.count(chr(10), 0, match.start()) + 1}: a local path")
        for line in _long_quotations(text):
            findings.append(f"{rel}:{line}: a quotation longer than {QUOTE_LIMIT} characters")
        for start, size in _blockquote_runs(text):
            if size > QUOTE_LIMIT:
                findings.append(f"{rel}:{start}: a block quotation longer than {QUOTE_LIMIT} characters")
    return findings, notes


def harvest(all_stores: list[Store]) -> dict:
    """Every user-store template that is not bundled at the same content, with its mechanical check. Reads only."""
    user = first_user_store(all_stores)
    deny_terms = read_deny_list(user)
    bundled = {t.name: t for store in all_stores if store.kind == "bundled"
               for t in templates_in(store) if not t.problems}
    rows, seen = [], set()
    for store in all_stores:
        if store.kind != "user":
            continue
        for template in templates_in(store):
            if template.name in seen:
                continue                 # an earlier store shadows this one; lookup reports any collision
            seen.add(template.name)
            twin = bundled.get(template.name)
            if twin and not template.problems and twin.content_hash() == template.content_hash():
                continue
            findings, notes = sanitising_findings(template, deny_terms)
            venue = template.layer in ("L3", "L4") and ("journal" in template.keys or "issn" in template.keys)
            rows.append({"template": template.name, "store": store.label,
                         "bundled": "different" if twin else "absent",
                         "check": "fail" if findings else "pass", "findings": findings, "notes": notes,
                         "names_a_venue": venue})
    code = 1 if any(row["check"] == "fail" for row in rows) else 0
    return {"schema": "researchteam.referee-harvest", "schema_version": SCHEMA_VERSION, "templates": rows,
            "exit": code}


def refuse_tracked_run_folder(folder: Path, is_ignored) -> None:
    """A run folder is outside every repository or in an ignored path (contract section 7). ``is_ignored`` asks
    git whether a path inside a worktree is ignored."""
    worktree = inside_git_worktree(folder)
    if worktree is not None and not is_ignored(worktree, folder):
        raise RefereeError(f"the run folder {folder} is inside the repository {worktree} and is not ignored. A "
                           "run holds a manuscript: keep it outside every repository or in an ignored path.")
