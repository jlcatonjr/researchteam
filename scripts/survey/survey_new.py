"""``survey-new <project> --unit passage|work|author --ledger <folder>`` (docs/design/survey-agents-and-template.
design-note.md, section 6; operator rulings, 2026-12-16): start a study with a draft specification that
``survey-validate`` passes before a word of it is edited.

It writes ``Projects/<project>/study.json`` (contract version 2, status ``draft``) and the folders it names, each with
a ``.gitkeep`` where it holds nothing yet. It never overwrites a file. ``--ledger`` names an existing ledger folder,
relative to the repository's root: the folder is checked as ``survey-validate`` checks it and nothing in it is
written, because its keys and approvers are trust roots. Texts and codes the author must write start with
``REPLACE``; the other values are examples to review.

Exit 0 when the new study validates; 1 when refused, files already in the project that would make it fail included,
and then nothing is left behind (rule 1.2); 2 on a usage error. A draft that validates is
well-formed; it is not a design, and no gate is cleared.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_core import (  # noqa: E402
    MAX_JSON_BYTES, REPO_PREFIX, Finding, SurveyUsageError, inside, load_json_strict, parse_args, print_findings, q,
    read_capped, reason, refuse, safe, split_flags, symlink_components, usage_exit,
)
from survey_ledger import LEDGER_PREFIX, check_ledger  # noqa: E402
from survey_provenance import WriteRefused, under, write_all  # noqa: E402
from survey_spec import PROJECT_NAME, Study, locate  # noqa: E402
from survey_validate import validate  # noqa: E402

PROG = "survey_new.py"
USAGE = f"usage: {PROG} [--root DIR] <project> --unit passage|work|author --ledger <folder>"
UNITS = ("passage", "work", "author")
TODO = "REPLACE"
KEEP = ".gitkeep"

BUCKET_TABLES = ("tables/place.csv", "tables/role.csv")
QUERY_PLAN = "plans/query-plan.json"
CODEBOOK = "codebooks/position.md"
ANALYSIS_PLAN = "analysis/plan.md"


def study_id(project: str) -> str:
    """The project's name as a slug (section 3): the id the study's sign-offs name."""
    return re.sub(r"[^a-z0-9_-]+", "-", project.lower()).strip("-")


def _gate(*covers: str) -> dict:
    return {"covers": list(covers), "enforce": "blocking", "mode": "prospective"}


def template(project: str, unit: str, ledger: str) -> dict:
    """The draft specification. An author study has no attribution units (13.13), and no corpus to search."""
    author = unit == "author"
    enumeration = {"id": "main", "label": f"{TODO}: where the sources are looked for",
                   "window": {"from": None, "to": None}}
    if author:
        enumeration["seeds"] = ["REPLACE-source"]  # a closed-list round's candidates are exactly these (4.4)
    else:
        enumeration["query_plan"] = QUERY_PLAN
    enumeration["log"] = "rows/enumeration-log.csv"
    enumeration["stopping_rule"] = {"kind": "closed-list" if author else "exhaustive-corpus"}
    spec = {
        "schema_version": "2",
        "id": study_id(project),
        "title": f"{TODO}: the study's title",
        "question": f"{TODO}: the one question every unit is coded on",
        "status": "draft",
    }
    if not author:
        spec["corpus"] = {"text": "corpus/text"}
    spec["identity"] = {"registry": "rows/registry.csv", "overrides": "rows/overrides.csv"}
    spec["unit"] = {"kind": unit}
    if not author:
        spec["unit"]["attribution"] = {"file": "rows/attribution.csv", "statuses": ["firm", "doubtful"],
                                       "counted_statuses": ["firm"]}
    spec["enumerations"] = [enumeration]
    spec["evidence"] = {
        "file": "rows/evidence.csv", "format": "survey-evidence-0",
        "tiers": ["quoted", "paraphrased", "not-established"], "counted_tiers": ["quoted", "paraphrased"],
        "not_established_tier": "not-established", "receipts": "rows/receipts",
        "attribute_kinds": ["position", "work_date", "life_dates", "place", "role"],
    }
    spec["outcomes"] = [{
        "key": "position", "label": f"{TODO}: the position coded",
        "source": {"kind": "codes", "codes_file": "rows/codes-position.csv",
                   "adjudications": "rows/adjudications-position.csv"},
        "codebook": CODEBOOK, "scale": "nominal",
        "levels": [{"code": "REPLACE-a", "label": f"{TODO}: first level"},
                   {"code": "REPLACE-b", "label": f"{TODO}: second level"}],
        "na_codes": ["NA"], "rollup": "mixed-if-conflict",
    }]
    spec["attributes"] = [
        {"key": "place", "label": f"{TODO}: a category, one value each", "kind": "categorical",
         "source_attributes": ["place"],
         "bucketer": {"kind": "table", "table": BUCKET_TABLES[0], "match": "first", "fallback": "other"},
         "levels": ["REPLACE-c", "other"]},
        # A flags attribute says match "all": the default, "first", is refused for it (4.8).
        {"key": "role", "label": f"{TODO}: flags, any number each", "kind": "flags", "source_attributes": ["role"],
         "bucketer": {"kind": "table", "table": BUCKET_TABLES[1], "match": "all"},
         "flags": ["REPLACE-d", "REPLACE-e"]},
        # A period attribute has no bucket table: its periods are periods.cuts (section 3).
        {"key": "period", "label": "Period", "kind": "period", "bucketer": {"kind": "period"}},
    ]
    spec["periods"] = {"basis": ["work_date", "life_dates"], "cuts": [1800],
                       "labels": [f"{TODO}: before the first cut", f"{TODO}: from the first cut"]}
    spec["frame_rules"] = {
        "exclude": [{"rule": "not-on-question", "reason": "a cell with no code says nothing on the question"}],
        "change_log": "rows/frame-changes.jsonl"}
    spec["analysis"] = {"plan": ANALYSIS_PLAN}
    s0 = BUCKET_TABLES if author else (*BUCKET_TABLES, QUERY_PLAN)
    spec["signoffs"] = {"ledger": f"{LEDGER_PREFIX}{REPO_PREFIX}{ledger}",
                        "gates": {"S0": _gate(*s0), "S5": _gate(CODEBOOK), "S6": _gate(ANALYSIS_PLAN)}}
    return spec


def folders(unit: str) -> list:
    """The folders the template names, relative to the study's folder, parents first."""
    out = ["analysis", "codebooks", "rows", "rows/receipts", "tables"]
    return out if unit == "author" else sorted([*out, "corpus", "corpus/text", "plans"])


def same_id(root: Path, project: str, wanted: str) -> tuple:
    """``(project, notes)``: another project whose study already has this id, or ``""``. A request file and a HALT name
    a study by its id (6.2), so two studies must not share one. A specification that cannot be read is noted."""
    base, notes = root / "Projects", []
    for name in sorted(os.listdir(base)) if base.is_dir() else []:
        path = base / name / "study.json"
        if name == project or not os.path.lexists(path):
            continue
        real = os.path.realpath(path)  # a link inside the repository is a specification too (load_study)
        try:
            data = read_capped(Path(real), MAX_JSON_BYTES) if inside(real, os.path.realpath(root)) else None
        except OSError:
            data = None
        doc, errors = load_json_strict(data, name) if data is not None else (None, [])
        if errors or not isinstance(doc, dict):
            notes.append(f"the id of the study in Projects/{name} could not be read, so it was not compared")
        elif doc.get("id") == wanted:
            return name, notes
    return "", notes


def ledger_findings(root: Path, project: str, spec: dict) -> list:
    """The ledger's own findings, before anything is written."""
    study = Study(project, root, locate(project), b"", spec)
    return [Finding(f.rule, f.where.replace(f"{study.spec_rel}#/signoffs/ledger", "--ledger"), f.message)
            for f in check_ledger(study).findings]


def holds_a_file(folder: Path) -> bool:
    return any(files for _dir, _subs, files in os.walk(folder))


def undo(root: Path, files: list, dirs: list) -> str:
    """Remove what this run made, newest first, and say what is left. A file is removed only while it still holds the
    bytes this run wrote; a folder only when it is empty."""
    left = []
    for rel, data in reversed(files):
        path = root / rel
        try:
            if read_capped(path, MAX_JSON_BYTES) == data:
                path.unlink()
            else:
                left.append(f"{rel} (changed since)")
        except FileNotFoundError:
            pass
        except OSError as exc:
            left.append(f"{rel} ({reason(exc)})")
    for rel in reversed(dirs):
        try:
            (root / rel).rmdir()
        except FileNotFoundError:
            pass
        except OSError:
            left.append(rel)
    return "left behind: " + ", ".join(left) if left else "nothing was left behind"


def new_study(root: Path, project: str, unit: str, ledger: str) -> int:
    spec_rel = locate(project)
    home = spec_rel.rsplit("/", 1)[0]
    made = [f"{home}/{f}" for f in folders(unit)]
    if os.path.lexists(root / spec_rel):
        return refuse(f"{spec_rel} already exists; nothing was written")
    for rel in [home, *made]:
        links = symlink_components(root, rel)
        if links:
            return refuse(f"{rel} is reached through a symbolic link ({', '.join(links)}); nothing was written")
        if os.path.lexists(root / rel) and not os.path.isdir(root / rel):
            return refuse(f"{rel} exists and is not a folder; nothing was written")
    spec = template(project, unit, ledger)
    twin, notes = same_id(root, project, spec["id"])
    if twin:
        return refuse(f"the study in Projects/{twin} already has the id {q(spec['id'])}, and request files and "
                      "HALTs name a study by its id; choose another project name. Nothing was written")
    found = ledger_findings(root, project, spec)
    if found:
        print_findings(found)
        return refuse("the ledger folder has errors; nothing was written. A new ledger, its verify keys and its "
                      "approvers are added by a reviewed pull request, never by this command (6.2)")
    home_in = [rel for rel in [home, *made] if under(root, rel, root / ledger)]
    if home_in:
        return refuse(f"{home_in[0]} lies in the ledger folder, where this command writes nothing; keep the ledger in "
                      "a folder of its own. Nothing was written")
    files, dirs = [], []
    try:
        for rel in ["Projects", home, *made]:
            if not os.path.lexists(root / rel):
                (root / rel).mkdir()
                dirs.append(rel)
        outputs = [(f"{rel}/{KEEP}", b"") for rel in made if not holds_a_file(root / rel)]
        outputs.append((spec_rel, (json.dumps(spec, indent=2, ensure_ascii=False) + "\n").encode("utf-8")))
        write_all(root, outputs, exclusive=True)  # creates, never replaces; removes its own files on a failure
        files = outputs
        _study, findings, unavailable, _rows = validate(root, project)
    except (OSError, WriteRefused, SurveyUsageError) as exc:
        return refuse(f"{reason(exc) if isinstance(exc, OSError) else exc}; {undo(root, files, dirs)}")
    except BaseException:  # an interrupt too: the next run must not find half a study
        undo(root, files, dirs)
        raise
    if findings:
        print_findings(findings)
        return refuse(f"with files already in the repository the study has {len(findings)} error(s), listed above; "
                      f"correct them first; {undo(root, files, dirs)}")
    for note in [*notes, *(f"the gates read UNAVAILABLE: {why}" for why in unavailable)]:
        print(safe(f"note: {note}"))
    print(safe(f"wrote: {spec_rel}"))
    rows = [spec["evidence"]["file"], spec["outcomes"][0]["source"]["codes_file"]]
    if unit != "author":
        rows.append(spec["unit"]["attribution"]["file"])
    print("OK: the draft is well-formed. Next:")
    print(f"- replace every {TODO} in it;")
    print("- review the values that carry no mark, which are only examples: the tiers and which count, the attribution "
          "statuses, the scale, NA code and rollup, the stopping rule and window, the attributes, periods.basis and "
          "periods.cuts, and the exclusion rule;")
    print("- declare gate S8, with the files it covers, before the report is built;")
    print("- write the files its gates cover, then run survey-validate, set status to active and ask for the S0 "
          "sign-off. An active study also needs " + ", ".join(rows) + ".")
    return 0


def parse(argv: list) -> tuple:
    rest, found = split_flags(argv, ("--unit", "--ledger"), (), USAGE)
    if set(found) != {"--unit", "--ledger"}:
        raise SurveyUsageError(USAGE)
    root, project, _ = parse_args(rest, PROG)
    if not PROJECT_NAME.fullmatch(project):
        raise SurveyUsageError(f"{q(project)} is not a project name (a directory name under Projects/)")
    if found["--unit"] not in UNITS:
        raise SurveyUsageError(f"--unit is one of {', '.join(UNITS)}")
    ledger = found["--ledger"].rstrip("/")
    if not ledger or ledger.startswith((LEDGER_PREFIX, REPO_PREFIX)):
        raise SurveyUsageError("--ledger is the ledger folder's path from the repository's root, with no prefix")
    return root, project, found["--unit"], ledger


def main(argv=None) -> int:
    try:
        return new_study(*parse(sys.argv[1:] if argv is None else argv))
    except SurveyUsageError as exc:
        return usage_exit(exc)


if __name__ == "__main__":
    sys.exit(main())
