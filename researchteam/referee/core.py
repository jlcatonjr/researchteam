"""The referee template catalog: stores, a template's record, lookup, and the single write path.

Contract: ``researchteam/referee/catalog/CONTRACT.md``. Standard library only. Nothing here reads the network, the
clock, the environment or the terminal: the command layer (``_cmd.py``) passes in the date, the environment and the
user's answer.
"""
from __future__ import annotations

import datetime as _dt
import difflib
import hashlib
import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

LAYERS = ("L0", "L1", "L2", "L3", "L4", "L5")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
TEMPLATE_SCHEMA = "researchteam.referee-template"
SCHEMA_VERSION = "1.0"
DEFAULT_FRESHNESS_DAYS = 90
RECORD = "template.json"
LOCAL_PROVENANCE = "provenance.local.json"
HISTORY = ".history"
RULINGS = "rulings.jsonl"
ENV_PATH = "RESEARCHTEAM_TEMPLATE_PATH"
CAPTURE_LAYERS = ("L2", "L3")
_NOT_CONTENT = {RECORD, LOCAL_PROVENANCE}
_KEY_NAMES = {"journal", "issn", "siblings", "publisher", "field", "subfield", "article_type", "review_model",
              "venue"}
_INSTANCE_ANY_LAYER = ("manuscript.", "claims-register.", "pre-briefing", "attestation.json")
_INSTANCE_OUTSIDE_L5 = ("referee-report.", "decision-letter.")


class RefereeError(Exception):
    """A refusal the command layer prints and turns into exit code 2."""


# ---------------------------------------------------------------------------------------------------------------
# Stores
# ---------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Store:
    """One place templates are read from. ``root`` holds the layer folders (L0 ... L5)."""
    root: Path
    kind: str            # "user" or "bundled"
    label: str           # how it is named in reports: never an absolute path for the bundled catalog

    @property
    def base(self) -> Path:
        """The store folder itself: the parent of ``referee/`` for a user store."""
        return self.root.parent if self.kind == "user" else self.root


def bundled_root() -> Path:
    return Path(__file__).resolve().parent / "catalog"


def user_config(home: Path) -> dict:
    path = home / ".researchteam" / "config.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RefereeError(f"the user config {path} cannot be read as JSON: {exc}")
    if not isinstance(data, dict):
        raise RefereeError(f"the user config {path} is not a JSON object")
    return data


def freshness_days(config: dict) -> int:
    value = config.get("freshness_days", DEFAULT_FRESHNESS_DAYS)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise RefereeError("freshness_days in the user config must be a whole number of days, 1 or more")
    return value


def stores(env: dict, home: Path) -> list[Store]:
    """Every store in reading order: environment, user config, default user store, bundled catalog."""
    config = user_config(home)
    folders: list[Path] = []
    for raw in (env.get(ENV_PATH) or "").split(os.pathsep):
        if raw.strip():
            folders.append(Path(raw).expanduser())
    configured = config.get("template_path", [])
    if isinstance(configured, str):
        configured = [configured]
    if not isinstance(configured, list) or not all(isinstance(item, str) for item in configured):
        raise RefereeError("template_path in the user config must be a folder or a list of folders")
    folders.extend(Path(item).expanduser() for item in configured)
    folders.append(home / ".researchteam" / "templates")
    out: list[Store] = []
    seen: set[Path] = set()
    for folder in folders:
        resolved = folder.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        out.append(Store(resolved / "referee", "user", store_label(resolved, home)))
    out.append(Store(bundled_root(), "bundled", "bundled"))
    return out


def store_label(folder: Path, home: Path) -> str:
    """How a user store is named in reports and rulings: ``~/...`` under the home folder, otherwise ``store-`` and
    eight characters of the hash of its path. Never an absolute path: a lookup result is copied into a run's plan,
    and plans are tracked."""
    try:
        return "~/" + folder.relative_to(home.resolve()).as_posix()
    except ValueError:
        return "store-" + hashlib.sha256(str(folder).encode("utf-8")).hexdigest()[:8]


def first_user_store(all_stores: list[Store]) -> Store:
    return next(store for store in all_stores if store.kind == "user")


def inside_git_worktree(path: Path) -> Path | None:
    """The worktree root that contains ``path``, or None. A user store may not be inside one (contract 5)."""
    probe = path.resolve()
    for candidate in (probe, *probe.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


# ---------------------------------------------------------------------------------------------------------------
# A template
# ---------------------------------------------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def content_files(folder: Path) -> list[str]:
    """Relative POSIX paths of a template's content files: everything but the record, the local provenance record,
    the history folder and dot-files (a file manager's ``.DS_Store`` is not part of a template)."""
    out = []
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder)
        if any(part.startswith(".") for part in rel.parts) or path.is_symlink() or not path.is_file():
            continue
        if len(rel.parts) == 1 and rel.name in _NOT_CONTENT:
            continue
        out.append(rel.as_posix())
    return out


def symlinks_in(folder: Path) -> list[str]:
    """Symbolic links under ``folder``. A template and a run folder hold real files only: a link could read from,
    or write to, somewhere else."""
    return [path.relative_to(folder).as_posix() for path in sorted(folder.rglob("*")) if path.is_symlink()]


def _is_date(value) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        _dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate_record(record) -> list[str]:
    """Every way ``record`` breaks contract section 3. An empty list means well-formed."""
    if not isinstance(record, dict):
        return ["the record is not a JSON object"]
    errors = []
    if record.get("schema") != TEMPLATE_SCHEMA:
        errors.append(f"schema must be {TEMPLATE_SCHEMA!r}")
    if record.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION!r}")
    layer = record.get("layer")
    if layer not in LAYERS:
        errors.append("layer must be one of " + ", ".join(LAYERS))
    if not isinstance(record.get("id"), str) or not ID_RE.fullmatch(record["id"]):
        errors.append("id must match ^[a-z0-9][a-z0-9-]*$")
    if not isinstance(record.get("title"), str) or not record["title"].strip():
        errors.append("title is required")
    version = record.get("version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        errors.append("version must be a whole number, 1 or more")
    keys = record.get("keys", {})
    if not isinstance(keys, dict):
        errors.append("keys must be an object")
        keys = {}
    for name in sorted(set(keys) - _KEY_NAMES):
        errors.append(f"keys.{name} is not a key this contract defines")
    for name in ("journal", "publisher", "field", "subfield", "article_type"):
        if name in keys and (not isinstance(keys[name], str) or not keys[name].strip()):
            errors.append(f"keys.{name} must be a non-empty string")
    if "issn" in keys and not _is_issn_list(keys["issn"]):
        errors.append("keys.issn must be a list of ISSNs (NNNN-NNNC)")
    if "review_model" in keys and keys["review_model"] not in ("single", "double", "open"):
        errors.append("keys.review_model must be single, double or open")
    if "venue" in keys and keys["venue"] not in ("journal", "conference"):
        errors.append("keys.venue must be journal or conference")
    siblings = keys.get("siblings", [])
    if not isinstance(siblings, list):
        errors.append("keys.siblings must be a list")
        siblings = []
    for index, sibling in enumerate(siblings):
        if not isinstance(sibling, dict) or not isinstance(sibling.get("journal"), str) or not sibling["journal"].strip():
            errors.append(f"keys.siblings[{index}] needs a journal name")
        elif "issn" in sibling and not _is_issn_list(sibling["issn"]):
            errors.append(f"keys.siblings[{index}].issn must be a list of ISSNs")
    if layer == "L1" and "field" not in keys:
        errors.append("an L1 template needs keys.field")
    if layer == "L2" and "publisher" not in keys:
        errors.append("an L2 template needs keys.publisher")
    if layer == "L3" and "journal" not in keys:
        errors.append("an L3 template needs keys.journal")
    if layer == "L4" and "field" not in keys:
        errors.append("an L4 template needs keys.field")
    parents = record.get("parents", [])
    if not isinstance(parents, list) or not all(
            isinstance(item, str) and re.fullmatch(r"L[0-5]/[a-z0-9][a-z0-9-]*", item) for item in parents):
        errors.append("parents must be a list of <layer>/<id> names")
    captures = record.get("captures", [])
    if not isinstance(captures, list):
        errors.append("captures must be a list")
        captures = []
    if layer in CAPTURE_LAYERS and not captures:
        errors.append(f"an {layer} template needs at least one capture")
    for index, capture in enumerate(captures):
        where = f"captures[{index}]"
        if not isinstance(capture, dict):
            errors.append(f"{where} must be an object")
            continue
        if not isinstance(capture.get("url"), str) or not re.match(r"https?://", capture["url"]):
            errors.append(f"{where}.url must be an http or https URL")
        if not _is_date(capture.get("captured")):
            errors.append(f"{where}.captured must be a date, YYYY-MM-DD")
        if "retrieved" in capture and not _is_date(capture["retrieved"]):
            errors.append(f"{where}.retrieved must be a date, YYYY-MM-DD")
        elif _is_date(capture.get("captured")) and capture.get("retrieved", capture["captured"]) < capture["captured"]:
            errors.append(f"{where}.retrieved is earlier than the page version it read")
        if capture.get("state") not in ("live", "archived"):
            errors.append(f"{where}.state must be live or archived")
        if capture.get("state") == "archived" and not isinstance(capture.get("archive_url"), str):
            errors.append(f"{where}.archive_url is required for an archived capture")
        if "covers" in capture and capture["covers"] not in ("journals", "books", "both", "unstated"):
            errors.append(f"{where}.covers must be journals, books, both or unstated")
    files = record.get("files", [])
    if not isinstance(files, list) or not all(
            isinstance(item, dict) and isinstance(item.get("path"), str)
            and isinstance(item.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
            for item in files):
        errors.append("files must be a list of {path, sha256}")
    return errors


def _is_issn_list(value) -> bool:
    return (isinstance(value, list) and bool(value)
            and all(isinstance(item, str) and re.fullmatch(r"\d{4}-\d{3}[\dXx]", item) for item in value))


@dataclass
class Template:
    store: Store
    folder: Path
    record: dict
    problems: list[str] = field(default_factory=list)

    @property
    def layer(self) -> str:
        return self.folder.parent.name

    @property
    def id(self) -> str:
        return self.folder.name

    @property
    def name(self) -> str:
        return f"{self.layer}/{self.id}"

    @property
    def keys(self) -> dict:
        keys = self.record.get("keys") if isinstance(self.record, dict) else None
        return keys if isinstance(keys, dict) else {}

    def newest_capture(self) -> str | None:
        dates = [capture["captured"] for capture in self.record.get("captures", [])
                 if isinstance(capture, dict) and _is_date(capture.get("captured"))]
        return max(dates) if dates else None

    def last_checked(self) -> str | None:
        """The newest date a source was read. For a live page that is its capture date. For an archived capture it
        is the day the archive was read, which can be long after the capture: the freshness window counts from
        here, because reading the same archive again the next day would find nothing new."""
        dates = [capture.get("retrieved", capture["captured"]) for capture in self.record.get("captures", [])
                 if isinstance(capture, dict) and _is_date(capture.get("captured"))
                 and _is_date(capture.get("retrieved", capture["captured"]))]
        return max(dates) if dates else None

    def content_hash(self) -> str:
        return content_hash(self.record, self.folder)


def content_hash(record: dict, folder: Path) -> str:
    """One hash for "the same template": the record without its version and file list, plus the files on disk."""
    core = {key: value for key, value in record.items() if key not in ("version", "files")}
    digest = hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    for rel in content_files(folder):
        digest.update(b"\0" + rel.encode("utf-8") + b"\0" + sha256_file(folder / rel).encode("ascii"))
    return digest.hexdigest()


def load_template(store: Store, folder: Path) -> Template:
    """Read one template folder and check it against its own record (contract 3, last bullet)."""
    record_path = folder / RECORD
    if folder.is_symlink() or folder.parent.is_symlink():
        return Template(store, folder, {}, ["the template or its layer folder is a symbolic link"])
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        # The error's own text holds the absolute path, and a lookup result is copied into a tracked plan.
        return Template(store, folder, {}, [f"{RECORD} is missing or is not JSON ({type(exc).__name__})"])
    problems = validate_record(record)
    if problems:
        return Template(store, folder, record if isinstance(record, dict) else {}, problems)
    if record["layer"] != folder.parent.name or record["id"] != folder.name:
        problems.append(f"the record names {record['layer']}/{record['id']} but the folder is "
                        f"{folder.parent.name}/{folder.name}")
    for rel in symlinks_in(folder):
        problems.append(f"symbolic link: {rel}")
    listed = {item["path"]: item["sha256"] for item in record.get("files", [])}
    on_disk = content_files(folder)
    for rel in on_disk:
        if rel not in listed:
            problems.append(f"unlisted file: {rel}")
        elif sha256_file(folder / rel) != listed[rel]:
            problems.append(f"changed file: {rel}")
    for rel in sorted(set(listed) - set(on_disk)):
        problems.append(f"missing file: {rel}")
    return Template(store, folder, record, problems)


def templates_in(store: Store) -> list[Template]:
    out = []
    for layer in LAYERS:
        layer_dir = store.root / layer
        if not layer_dir.is_dir():
            continue
        for folder in sorted(layer_dir.iterdir()):
            if folder.is_dir() and not folder.name.startswith("."):
                out.append(load_template(store, folder))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Rulings
# ---------------------------------------------------------------------------------------------------------------

def read_rulings(store: Store) -> list[dict]:
    path = store.base / RULINGS
    if not path.is_file():
        return []
    out = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            raise RefereeError(f"{path} line {number} is not JSON")
    return out


def append_ruling(store: Store, ruling: dict) -> None:
    path = store.base / RULINGS
    worktree = inside_git_worktree(store.base)
    if store.kind != "user" or worktree is not None:
        raise RefereeError(f"rulings are kept in a user store outside every repository, not in {store.base}")
    if path.is_symlink() or store.base.is_symlink():
        raise RefereeError(f"{path} is a symbolic link: a store holds real files only")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(ruling, sort_keys=True, ensure_ascii=False) + "\n")


def _collision_winner(rulings: list[dict], name: str, hashes: dict[str, str]) -> str | None:
    """The store label a recorded ruling chose for ``name``, while every hash is still what it was."""
    for ruling in reversed(rulings):
        if ruling.get("kind") == "collision" and ruling.get("template") == name and ruling.get("hashes") == hashes:
            winner = ruling.get("winner")
            return winner if winner in hashes else None
    return None


# ---------------------------------------------------------------------------------------------------------------
# Lookup
# ---------------------------------------------------------------------------------------------------------------

def _norm(text) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").casefold()).strip()


def _issns(values) -> set[str]:
    return {str(value).upper() for value in values} if isinstance(values, list) else set()


def _journal_match(keys: dict, query: dict) -> bool:
    wanted_issn, wanted_name = _issns(query.get("issn")), _norm(query.get("journal"))
    venues = [keys] + [sibling for sibling in keys.get("siblings", []) if isinstance(sibling, dict)]
    for venue in venues:
        if wanted_issn and wanted_issn & _issns(venue.get("issn")):
            return True
    if wanted_issn and any(_issns(venue.get("issn")) for venue in venues):
        # The template states ISSNs and none matches: a like-named journal is a different journal.
        return False
    return bool(wanted_name) and any(_norm(venue.get("journal")) == wanted_name for venue in venues)


def _matches(layer: str, template: Template, query: dict) -> bool:
    keys = template.keys
    if layer == "L0":
        return True
    if layer == "L1":
        return bool(query.get("field")) and _norm(keys.get("field")) == _norm(query["field"])
    if layer == "L2":
        return bool(query.get("publisher")) and _norm(keys.get("publisher")) == _norm(query["publisher"])
    if layer == "L3":
        return _journal_match(keys, query)
    if layer == "L4":
        if not query.get("field") or _norm(keys.get("field")) != _norm(query["field"]):
            return False
        return _journal_match(keys, query) if ("journal" in keys or "issn" in keys) else True
    article_type = keys.get("article_type")                  # L5
    return article_type is None or _norm(article_type) == _norm(query.get("article_type"))


def _damaged_may_match(layer: str, template: Template, query: dict) -> bool:
    """Whether a damaged copy blocks this lookup. Its keys may be the damaged part, so anything that cannot be
    shown not to match counts as a match."""
    keys = template.keys
    if not keys:
        return True
    try:
        if _matches(layer, template, query):
            return True
        # Its ISSNs may be the damaged part, so a journal of the same name counts too.
        venues = [keys] + [s for s in keys.get("siblings", []) if isinstance(s, dict)]
        wanted = _norm(query.get("journal"))
        return bool(wanted) and layer in ("L3", "L4") and any(_norm(v.get("journal")) == wanted for v in venues)
    except (TypeError, AttributeError, ValueError):
        return True


def _narrow(layer: str, found: list[Template], query: dict) -> list[Template]:
    """Prefer the closer match where the contract says "then": a subfield over a field, an article type over the
    default layout."""
    if layer == "L1" and query.get("subfield"):
        exact = [t for t in found if _norm(t.keys.get("subfield")) == _norm(query["subfield"])]
        return exact or [t for t in found if "subfield" not in t.keys] or found
    if layer == "L5":
        exact = [t for t in found if t.keys.get("article_type") is not None]
        return exact or found
    return found


def lookup(query: dict, all_stores: list[Store], today: _dt.date, window_days: int) -> dict:
    """Contract section 4: what the catalog holds for ``query``, layer by layer."""
    rulings = read_rulings(first_user_store(all_stores))
    by_name: dict[str, list[Template]] = {}
    for store in all_stores:
        for template in templates_in(store):
            by_name.setdefault(template.name, []).append(template)

    layers = {}
    for layer in LAYERS:
        entries, states = [], set()
        candidates: list[Template] = []
        for name in sorted(by_name):
            copies = by_name[name]
            if copies[0].layer != layer:
                continue
            damaged = [t for t in copies if t.problems]
            usable = [t for t in copies if not t.problems]
            for template in damaged:
                # A damaged copy that may have matched blocks the layer, even beside a usable copy.
                if _damaged_may_match(layer, template, query):
                    entries.append({"template": name, "store": template.store.label, "state": "damaged",
                                    "problems": template.problems})
                    states.add("damaged")
            if not usable or not _matches(layer, usable[0], query):
                continue
            hashes = {t.store.label: t.content_hash() for t in usable}
            if len(set(hashes.values())) > 1:
                winner = _collision_winner(rulings, name, hashes)
                if winner is None:
                    entries.append({"template": name, "state": "collision", "stores": sorted(hashes),
                                    "hashes": hashes})
                    states.add("collision")
                    continue
                candidates.append(next(t for t in usable if t.store.label == winner))
            else:
                candidates.append(usable[0])
        for template in _narrow(layer, candidates, query):
            entry = {"template": template.name, "store": template.store.label, "state": "found",
                     "version": template.record.get("version", 1), "title": template.record["title"]}
            newest, checked = template.newest_capture(), template.last_checked()
            if newest and checked:
                entry["newest_capture"] = newest
                entry["last_checked"] = checked
                age = (today - _dt.date.fromisoformat(checked)).days
                if age < 0:
                    # A check dated in the future would keep the template fresh for ever.
                    entry["state"], entry["note"] = "stale", "its last check is dated in the future"
                elif layer in CAPTURE_LAYERS and age > window_days:
                    entry["state"] = "stale"
                oldest = min(c["captured"] for c in template.record["captures"])
                if oldest != newest:
                    entry["oldest_capture"] = oldest
            if "journal" in template.keys or "issn" in template.keys:
                entry["journal_specific"] = True
            entries.append(entry)
            states.add(entry["state"])
        personas_only = [e for e in entries if e["state"] in ("found", "stale") and not (
            layer == "L4" and e.get("journal_specific"))]
        if "damaged" in states or "collision" in states:
            state = "damaged" if "damaged" in states else "collision"
        elif not personas_only:
            state = "missing"       # an L4 addendum alone does not supply the field's personas
        elif "stale" in states:
            state = "stale"
        else:
            state = "found"
        layers[layer] = {"state": state, "templates": entries}

    states = {info["state"] for info in layers.values()}
    code = 2 if states & {"collision", "damaged"} else 1 if states & {"missing", "stale"} else 0
    return {"schema": "researchteam.referee-lookup", "schema_version": SCHEMA_VERSION,
            "query": {key: value for key, value in query.items() if value},
            "date": today.isoformat(), "freshness_days": window_days,
            "stores": [store.label for store in all_stores], "layers": layers, "exit": code}


# ---------------------------------------------------------------------------------------------------------------
# Writing (contract section 6)
# ---------------------------------------------------------------------------------------------------------------

CHOICES = ("keep", "replace", "version")


@dataclass
class Pending:
    """A write that needs the user's answer: what differs, and the hash an answer must quote."""
    template: str
    diff: str
    diff_sha256: str


@dataclass
class Written:
    template: str
    action: str               # "created", "unchanged", "kept", "replaced", "versioned"
    version: int
    folder: Path


def instance_names(layer: str, files: list[str]) -> list[str]:
    """Files whose names mark them as one run's material, which is never a template (contract rules 1.5, 8)."""
    bad = []
    for rel in files:
        name = Path(rel).name.casefold()
        if name.startswith(_INSTANCE_ANY_LAYER) or (layer != "L5" and name.startswith(_INSTANCE_OUTSIDE_L5)):
            bad.append(rel)
    return bad


def _read_source(source: Path) -> tuple[dict, list[str]]:
    if not source.is_dir():
        raise RefereeError(f"{source} is not a folder")
    try:
        record = json.loads((source / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RefereeError(f"{source / RECORD} cannot be read: {exc}")
    if not isinstance(record, dict):
        raise RefereeError(f"{source / RECORD} is not a JSON object")
    if (source / HISTORY).exists():
        raise RefereeError(f"{source} holds a {HISTORY} folder: register a template's files, not a stored template")
    links = symlinks_in(source)
    if links or source.is_symlink():
        raise RefereeError("a template holds real files only. Symbolic links: " + ", ".join(links or [str(source)]))
    files = content_files(source)
    record = dict(record)
    record["files"] = [{"path": rel, "sha256": sha256_file(source / rel)} for rel in files]
    record.setdefault("version", 1)
    errors = validate_record(record)
    if errors:
        raise RefereeError("the template record is not well-formed:\n  - " + "\n  - ".join(errors))
    if not files:
        raise RefereeError("the template has no files beside its record")
    bad = instance_names(record["layer"], files)
    if bad:
        raise RefereeError("these files belong to one run and are never a template: " + ", ".join(bad))
    return record, files


def _text(path: Path) -> list[str] | None:
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None


def describe_differences(existing: Template, record: dict, source: Path) -> str:
    """A plain-text account of how the offered template differs from the stored one. It ends with the content hash
    of each side, so the hash of this text binds an answer to exactly these two contents: a file changed on either
    side after the question was put makes the answer stale, even where only a file's name is shown."""
    lines: list[str] = []
    old_record = {key: value for key, value in existing.record.items() if key not in ("version", "files")}
    new_record = {key: value for key, value in record.items() if key not in ("version", "files")}
    if old_record != new_record:
        lines.extend(difflib.unified_diff(
            json.dumps(old_record, indent=2, sort_keys=True, ensure_ascii=False).splitlines(),
            json.dumps(new_record, indent=2, sort_keys=True, ensure_ascii=False).splitlines(),
            f"stored/{RECORD}", f"offered/{RECORD}", lineterm=""))
    old_files, new_files = set(content_files(existing.folder)), set(content_files(source))
    for rel in sorted(old_files - new_files):
        lines.append(f"removed file: {rel}")
    for rel in sorted(new_files - old_files):
        lines.append(f"added file: {rel}")
    for rel in sorted(old_files & new_files):
        if sha256_file(existing.folder / rel) == sha256_file(source / rel):
            continue
        old_text, new_text = _text(existing.folder / rel), _text(source / rel)
        if old_text is None or new_text is None:
            lines.append(f"changed file (not text): {rel}")
        else:
            lines.extend(difflib.unified_diff(old_text, new_text, f"stored/{rel}", f"offered/{rel}", lineterm=""))
    lines.append(f"stored content:  {content_hash(existing.record, existing.folder)}")
    lines.append(f"offered content: {content_hash(record, source)}")
    return "\n".join(lines) + "\n"


def _copy_in(source: Path, files: list[str], record: dict, target: Path) -> None:
    target.mkdir(parents=True)
    for rel in files:
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, target / rel)
    if (source / LOCAL_PROVENANCE).is_file():
        shutil.copyfile(source / LOCAL_PROVENANCE, target / LOCAL_PROVENANCE)
    (target / RECORD).write_text(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                                 encoding="utf-8")


def register(source: Path, store: Store, *, today: _dt.date, answer: str | None = None,
             diff_sha256: str | None = None, new_id: str | None = None,
             from_terminal: bool = False) -> Written | Pending:
    """Write one template into ``store``. Returns ``Pending`` when an existing template differs and no valid answer
    was given: the caller shows the differences and asks. Nothing is replaced without an answer bound to the exact
    differences, and a replaced version is moved to the template's history first."""
    if store.kind != "user":
        raise RefereeError("register never writes to the bundled catalog")
    worktree = inside_git_worktree(store.base)
    if worktree is not None:
        raise RefereeError(f"the user store {store.base} is inside the git worktree {worktree}: a store may not "
                           "be inside a repository (contract section 5)")
    if source.is_symlink():
        raise RefereeError(f"{source} is a symbolic link: give the template folder itself")
    source = source.resolve()
    record, files = _read_source(source)
    name = f"{record['layer']}/{record['id']}"
    target = store.root / record["layer"] / record["id"]
    _refuse_links_on_the_way(store, target)
    staging = target.parent / f".{target.name}.staging"
    retired = target.parent / f".{target.name}.old"
    if staging.exists() or retired.exists():
        raise RefereeError(
            f"an earlier replace of {name} was interrupted. Do not delete {retired.name}: it is the stored version "
            f"and its {HISTORY}. To recover, in {target.parent}: if {target.name} is missing, rename "
            f"{retired.name} back to {target.name}; if {target.name} is there, it is the new version, so move "
            f"{retired.name}/{HISTORY} (if any) into it and then move {retired.name} to "
            f"{target.name}/{HISTORY}/v<its version>. {staging.name}, if present, holds only a copy of the "
            "version that was being written and can be removed. Then run register again.")

    if not target.exists():
        record["version"] = 1
        _copy_in(source, files, record, target)
        return Written(name, "created", 1, target)

    existing = load_template(store, target)
    if not existing.problems and existing.content_hash() == content_hash(record, source):
        return Written(name, "unchanged", existing.record.get("version", 1), target)

    diff = describe_differences(existing, record, source)
    if existing.problems:
        diff = ("the stored template fails its own check:\n  - " + "\n  - ".join(existing.problems) + "\n") + diff
    sha = hashlib.sha256(diff.encode("utf-8")).hexdigest()
    if answer is None:
        return Pending(name, diff, sha)
    if answer not in CHOICES:
        raise RefereeError("the answer must be one of: " + ", ".join(CHOICES))
    if diff_sha256 != sha:
        raise RefereeError("the answer does not match the differences as they are now. Run register again without "
                           "--answer, show the differences and ask again.")

    old_version = existing.record.get("version", 1) if isinstance(existing.record.get("version", 1), int) else 1
    ruling = {"kind": "overwrite", "date": today.isoformat(), "template": name, "choice": answer,
              "diff_sha256": sha, "terminal": from_terminal}
    if answer == "keep":
        append_ruling(store, ruling)
        return Written(name, "kept", old_version, target)

    if answer == "version":
        if not new_id or not ID_RE.fullmatch(new_id):
            raise RefereeError("saving as a version needs a new id matching ^[a-z0-9][a-z0-9-]*$")
        new_target = store.root / record["layer"] / new_id
        _refuse_links_on_the_way(store, new_target)
        if new_target.exists():
            raise RefereeError(f"{record['layer']}/{new_id} already exists: choose another id")
        record["id"], record["version"] = new_id, 1
        _copy_in(source, files, record, new_target)
        append_ruling(store, {**ruling, "saved_as": f"{record['layer']}/{new_id}"})
        return Written(f"{record['layer']}/{new_id}", "versioned", 1, new_target)

    # replace: write the new version beside the stored one, then swap with two renames. At every point the stored
    # version is whole, in one folder: an interruption leaves `retired`, which the check above reports.
    record["version"] = old_version + 1
    _copy_in(source, files, record, staging)
    target.rename(retired)
    staging.rename(target)
    history = target / HISTORY
    if (retired / HISTORY).is_dir():
        (retired / HISTORY).rename(history)
    history.mkdir(exist_ok=True)
    slot = history / f"v{old_version}"
    while slot.exists():                                  # never write over an earlier kept version
        slot = slot.with_name(slot.name + "-again")
    retired.rename(slot)
    append_ruling(store, {**ruling, "kept_as": f"{HISTORY}/{slot.name}"})
    return Written(name, "replaced", record["version"], target)


def _refuse_links_on_the_way(store: Store, target: Path) -> None:
    """A store is real folders all the way down: a linked layer or template folder would send the write somewhere
    else, past the worktree check."""
    for path in (store.base, store.root, target.parent, target):
        if path.is_symlink():
            raise RefereeError(f"{path} is a symbolic link: a store holds real folders only")
    base = store.base.resolve()
    if base not in target.resolve().parents:
        raise RefereeError(f"{target} is outside the store {base}")


def record_collision_ruling(all_stores: list[Store], name: str, winner: str, *, today: _dt.date,
                            from_terminal: bool) -> dict:
    """Record which store ``lookup`` uses for a template two stores hold differently (contract 4 and 6)."""
    copies = [t for store in all_stores for t in templates_in(store) if t.name == name and not t.problems]
    hashes = {t.store.label: t.content_hash() for t in copies}
    if len(set(hashes.values())) < 2:
        raise RefereeError(f"{name} is not in collision: nothing to rule on")
    if winner not in hashes:
        raise RefereeError("the winner must be one of: " + ", ".join(sorted(hashes)))
    ruling = {"kind": "collision", "date": today.isoformat(), "template": name, "winner": winner,
              "hashes": hashes, "terminal": from_terminal}
    append_ruling(first_user_store(all_stores), ruling)
    return ruling
