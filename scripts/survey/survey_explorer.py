"""``survey-explorer <project> <final file> --rollup <rollup file> --out <dir>`` (contract section 9, lines 963-985;
section 10, step 5; section 7, lines 938-939): project a passage or work study's rows to the bibliography explorer's
input tables at explorer contract 1.1 (``templates/bibliography-explorer/CONTRACT.md``, section 3), each with a
provenance record beside it (4.6).

What it writes into ``--out`` (a folder inside the study's folder), and from what:

- ``evidence.csv``: one explorer row per survey evidence row, in file order (line 969). The first thirteen columns of
  4.1 are copied, then ``basis``, ``reporter`` and ``note`` as they are (lines 971-973); ``unit_id`` is dropped
  (line 968); a row's ``downgraded_from`` is appended to its ``audit`` as ``downgraded from: <value>`` (lines
  969-970). A ``person_id`` that the overrides file merged into another person is written as that person, as the
  rollup and the frame read it (operator ruling D, 2026-11-25): the registry holds no row for a merged id.
- ``persons.csv``: one row per registry row (lines 978-979): ``id`` and ``display_name`` from the registry; ``kind``
  the person's ``author_kind`` in the attribution file (4.3); ``period_id`` the explorer period whose ``label`` is the
  survey period's label (``periods.labels``), the period worked out by the frame's rule (4.7, lines 623-633) over the
  person's counted passages, or the explorer's one unestablished period when no year places the person.
  ``sort_name``, ``aliases``, ``period_year`` and ``year_basis`` are empty: the survey gives no value for them.
- ``codes.csv``: one row per rollup row and rolled-up outcome (lines 976-977), from the rollup file, which must be
  current and exactly what ``survey-rollup`` gives from the study's inputs. ``label`` is the outcome's label;
  ``value_label`` the level's label, or the code itself for the missing value and ``mixed``; ``established`` is
  ``false`` for the outcome's missing value only (line 977); ``evidence_ids`` the final rows' evidence behind the
  value (those whose code is the value; every level code's for ``mixed``), in the final file's order, each once;
  ``basis`` is empty (a rolled-up value has no single basis). ``<outcome>__types`` has no explorer column and is not
  carried.

``explorer.json`` is not written. It holds the explorer's vocabularies, labels and periods, which the survey contract
does not give, so it stays the project's file. It is read from ``--out`` (where the exporter reads it) and listed
among the inputs of every record. It is also where this tool takes its period ids from.

Refuses, and writes nothing, where the projection could only guess, or where the result would misstate a count:

- an author study (version 1 has no rollup or frame there, 4.2 line 403, 4.7 line 579);
- ``unit.rollup_by`` declared: explorer 1.1 allows one code per person and key, and a rollup split by a passage
  attribute gives several (contract 1.2, ruling C2, adds ``split``);
- an evidence format that is a plug-in, or an identity source this version does not load;
- the rollup file not current, or not what ``survey-rollup`` gives from the study's inputs (as ``load_final`` holds
  the final file);
- ``explorer.json`` missing or unreadable; a declared tier missing from its ``vocab.tiers``, or one whose
  ``establishes`` differs from whether the study counts it (``counted_tiers``): the explorer would then call a value
  established that the study does not count, or the reverse;
- a survey period label that names no explorer period, or more than one; an explorer period with that label whose
  years are not the survey's (a year equal to a cut begins the later period, 4.8); a person no year places when
  the explorer has no unestablished period;
- a registry person with no ``author_kind`` in the attribution file; a rollup person the registry does not hold;
- an evidence row the explorer must refuse that the survey allows: an empty ``value``, or neither ``source_id`` nor
  ``citation`` (explorer contract section 4);
- an established code with no evidence.

The records list gate S5 (the stage rests on the final codes and the rollup, whose records list S5), every file
read and the legacy exceptions. An existing output is never appended to: identical bytes are "unchanged", anything
else is refused. Not a refusing stage: a gate's state is recorded, not enforced (as the rollup, D6).

Exit 0 when written (or unchanged), 1 when refused, 2 on a usage error.
"""
from __future__ import annotations

import os
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_cells import cell_period, frame_outcomes, is_counted, quoted_csv  # noqa: E402
from survey_core import (  # noqa: E402
    Finding, SurveyUsageError, load_json_strict, parse_args, print_findings, q, read_capped, reason, safe,
    sha256_bytes, symlink_components, usage_exit,
)
from survey_evidence import COLUMNS as EVIDENCE_COLUMNS, REGISTRY_COLUMNS  # noqa: E402
from survey_final import authors, csv_bytes, locate_in_study, merged_persons, roll_up, rollup_columns  # noqa: E402
from survey_finalize import load_final, overrides_bytes, write_outputs  # noqa: E402
from survey_identity import identity_refusals  # noqa: E402
from survey_provenance import (  # noqa: E402
    ABSENT, MAX_INPUT_BYTES, check_current, gate_entries, make_record, record_bytes, record_rel,
)
from survey_spec import load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_explorer.py"
TOOL = "survey-explorer"
ROLLUP_TOOL = "survey-rollup"
#: The gates every output's record lists: the stage rests on the final codes and the rollup (D6).
GATES = ("S5",)
#: Explorer contract 1.1, section 3: the input tables this tool writes, with their columns in the exporter's order.
EXPLORER_EVIDENCE = ("id", "person_id", "attribute_kind", "value", "tier", "source_id", "citation", "locator", "quote",
                     "url", "access", "via", "audit", "basis", "reporter", "note")
EXPLORER_PERSONS = ("id", "kind", "display_name", "sort_name", "aliases", "period_id", "period_year", "year_basis")
EXPLORER_CODES = ("person_id", "key", "label", "value_label", "established", "basis", "evidence_ids")
CONFIG = "explorer.json"
MIXED = "mixed"
DOWNGRADED = "downgraded from: "


def refuse(msg: str) -> int:
    print(safe(f"REFUSED: {msg}"))
    return 1


def parse(argv: list) -> tuple:
    args = list(argv)
    usage = f"usage: {PROG} [--root DIR] <project> <final file> --rollup <rollup file> --out <dir>"
    found = {}
    for flag in ("--rollup", "--out"):
        if args.count(flag) != 1 or args.index(flag) == len(args) - 1:
            raise SurveyUsageError(usage)
        i = args.index(flag)
        found[flag] = args[i + 1]
        del args[i:i + 2]
    root, project, extra = parse_args(args, PROG, ("final file",))
    return root, project, extra[0], found["--rollup"], found["--out"]


# --------------------------------------------------------------------------- the projection (pure)
def project_evidence(evidence: list, persons: dict) -> tuple:
    """``(rows, findings)``: one explorer row per survey row, in file order (section 9, lines 967-975)."""
    rows, findings = [], []
    for n, r in evidence:
        where = f"evidence row {n} ({q(r['id'])})"
        if r["value"].strip() == "":
            findings.append(Finding("explorer-evidence-value", where, "the value is empty; the explorer requires one "
                                    "(explorer contract, section 4), and the projection fills nothing in"))
        if r["source_id"] == "" and r["citation"] == "":
            findings.append(Finding("explorer-evidence-source", where, "neither source_id nor citation is given; the "
                                    "explorer requires one (explorer contract, section 4)"))
        row = {c: r[c] for c in EXPLORER_EVIDENCE}
        row["person_id"] = persons.get(r["person_id"], r["person_id"])
        if r["downgraded_from"] != "":
            label = DOWNGRADED + r["downgraded_from"]
            row["audit"] = f"{r['audit']}; {label}" if r["audit"] != "" else label
        rows.append(row)
    return rows, findings


def explorer_periods(spec: dict, config: dict, where: str) -> tuple:
    """``({survey period number: explorer period id}, unestablished id or None, findings)``. Each survey period is
    the explorer period with the same label; its years must be the survey's (4.8: period ``i`` runs from cut ``i-1``
    to the year before cut ``i``)."""
    cuts, labels = spec["periods"]["cuts"], spec["periods"]["labels"]
    periods = config.get("periods") if isinstance(config.get("periods"), list) else []
    periods = [p for p in periods if isinstance(p, dict)]
    out, findings = {}, []
    for i, label in enumerate(labels, start=1):
        named = [p for p in periods if p.get("label") == label and p.get("established") is True]
        if len(named) != 1:
            findings.append(Finding("explorer-period", where, f"the survey period {q(label)} names "
                                    f"{'no' if not named else 'more than one'} established explorer period by its "
                                    "label; the projection does not guess which"))
            continue
        p = named[0]
        start = cuts[i - 2] if i > 1 else None
        end = cuts[i - 1] - 1 if i <= len(cuts) else None
        if p.get("start_year") != start or p.get("end_year") != end:
            findings.append(Finding("explorer-period-years", where, f"the explorer period {q(p.get('id'))} runs "
                                    f"{p.get('start_year')} to {p.get('end_year')}; the survey's {q(label)} runs "
                                    f"{start} to {end} (4.8)"))
            continue
        out[i] = p.get("id")
    loose = [p.get("id") for p in periods if p.get("established") is False]
    return out, (loose[0] if len(loose) == 1 else None), findings


def check_tiers(spec: dict, config: dict, where: str) -> list:
    """Each declared tier is in ``vocab.tiers``, and ``establishes`` there is whether the study counts it."""
    vocab = config.get("vocab") if isinstance(config.get("vocab"), dict) else {}
    tiers = {t.get("id"): t for t in vocab.get("tiers", []) if isinstance(t, dict)} \
        if isinstance(vocab.get("tiers"), list) else {}
    counted = set(spec["evidence"]["counted_tiers"])
    findings = []
    for tier in spec["evidence"]["tiers"]:
        t = tiers.get(tier)
        if t is None:
            findings.append(Finding("explorer-tier", where, f"the study's tier {q(tier)} is not in vocab.tiers"))
        elif t.get("establishes") is not (tier in counted):
            verb = "counts" if tier in counted else "does not count"
            findings.append(Finding("explorer-tier-establishes", where, f"tier {q(tier)} has establishes "
                                    f"{t.get('establishes')!r}, but the study {verb} it; the explorer would misstate "
                                    "what is established"))
    return findings


def project_persons(spec: dict, registry: list, attribution: dict, evidence: list, persons: dict, periods: dict,
                    unplaced: str | None, author_of: dict, kind_of: dict) -> tuple:
    """``(rows, findings)``: one explorer person per registry row, in registry order. *author_of* and *kind_of* are
    what ``authors`` gives."""
    findings = []
    counted_tiers = set(spec["evidence"]["counted_tiers"])
    person_of = lambda pid: persons.get(pid, pid)  # noqa: E731
    rows = []
    for n, r in registry:
        pid = r["person_id"]
        where = f"registry row {n} ({q(pid)})"
        kind = kind_of.get(pid)
        if kind is None:
            findings.append(Finding("explorer-person-kind", where, "the person has no author_kind in the attribution "
                                    "file (4.3); the explorer needs a kind, and the projection does not supply one"))
            continue
        passages = {u for u, a in attribution.items() if author_of[u] == pid and is_counted(spec, a)}
        number = cell_period(spec, pid, passages, evidence, counted_tiers, person_of)
        period = periods.get(number) if number else unplaced
        if period is None:
            if number:
                continue  # the period itself was refused (explorer_periods)
            findings.append(Finding("explorer-period-unplaced", where, "no year places the person and the explorer has "
                                    "no single unestablished period"))
            continue
        rows.append({"id": pid, "kind": kind, "display_name": r["display_name"], "sort_name": "", "aliases": "",
                     "period_id": period, "period_year": "", "year_basis": ""})
    return rows, findings


def project_codes(spec: dict, rollup: list, final_rows: list, attribution: dict, author_of: dict, known: set) -> tuple:
    """``(rows, findings)``: one explorer code per rollup row and rolled-up outcome (section 9, lines 976-977).
    *author_of* is what ``authors`` gives."""
    outcomes = frame_outcomes(spec)
    behind: dict = {}  # (person, outcome) -> [(code, evidence ids)] in final-file order
    for r in final_rows:
        a = attribution.get(r["unit_id"])
        if r["pass"] != "final" or r["outcome"] not in outcomes or a is None or not is_counted(spec, a):
            continue
        behind.setdefault((author_of[r["unit_id"]], r["outcome"]), []).append(
            (r["code"], [e for e in r["evidence_ids"].split(";") if e != ""]))
    rows, findings = [], []
    for r in rollup:
        pid = r["person_id"]
        if pid not in known:
            findings.append(Finding("explorer-code-person", f"rollup person {q(pid)}", "the registry does not hold "
                                    "this person"))
            continue
        for key, o in outcomes.items():
            value = r[key]
            missing = o.get("missing", "NE")
            labels = {lv["code"]: lv["label"] for lv in o["levels"]}
            skipped = set(o.get("na_codes", [])) | {missing}  # the codes the rollup itself sets aside (roll_up)
            established = value != missing
            ids: list = []
            if established:
                for code, evs in behind.get((pid, key), []):
                    if code == value or (value == MIXED and code not in skipped):
                        ids += [e for e in evs if e not in ids]
                if not ids:
                    findings.append(Finding("explorer-code-evidence", f"person {q(pid)}, outcome {q(key)}",
                                            f"the value {q(value)} has no evidence behind it"))
                    continue
            rows.append({"person_id": pid, "key": key, "label": o["label"], "value_label": labels.get(value, value),
                         "established": "true" if established else "false", "basis": "",
                         "evidence_ids": ";".join(ids)})
    return rows, findings


# --------------------------------------------------------------------------- the command
def read_input(root: Path, rel: str) -> tuple:
    """``(bytes or None, error)``: a file the stage reads beside the final codes."""
    path = root.joinpath(*rel.split("/"))
    if not os.path.lexists(path):
        return None, f"{q(rel)} does not exist"
    try:
        data = read_capped(path, MAX_INPUT_BYTES)
    except OSError as exc:
        return None, f"{q(rel)} cannot be read: {reason(exc)}"
    if data is None:
        return None, f"{q(rel)} is larger than {MAX_INPUT_BYTES} bytes"
    return data, ""


def main(argv=None) -> int:
    try:
        root, project, final_arg, rollup_arg, out_arg = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed; nothing was written")
    spec = study.spec
    if spec["unit"]["kind"] not in ("passage", "work"):
        return refuse("the projection reads the rollup, which version 1 has for passage and work studies only (4.2, "
                      "line 403); this is an author study; nothing was written")
    if spec["unit"].get("rollup_by"):
        return refuse("the study declares unit.rollup_by: the rollup then gives several codes per person and outcome, "
                      "and explorer contract 1.1 allows one per person and key (its contract 1.2 adds split); nothing "
                      "was written")
    if spec["evidence"]["format"] != "survey-evidence-0":
        return refuse("the evidence is in a plug-in format, which this version does not project; nothing was written")
    stops = identity_refusals(study)
    if stops:
        print_findings(stops)
        return refuse("the identity source is one this version does not load; nothing was written")
    folder, errors = locate_in_study(study, out_arg, "output")
    rollup_rp, r_errors = locate_in_study(study, rollup_arg, "rollup-file")
    if errors or r_errors:
        print_findings(errors + r_errors)
        return refuse("a path is not allowed; nothing was written")
    out_rels = [f"{folder.repo_rel}/{name}" for name in ("persons.csv", "evidence.csv", "codes.csv")]
    config_rel = f"{folder.repo_rel}/{CONFIG}"
    rollup_rel, rollup_rec = rollup_rp.repo_rel, record_rel(rollup_rp.repo_rel)
    fold = lambda p: unicodedata.normalize("NFC", p).casefold()  # noqa: E731  (as load_final compares paths)
    if fold(rollup_rel) in {fold(p) for p in out_rels + [config_rel]}:
        return refuse(f"the rollup file {q(rollup_rel)} would be an output or explorer.json; nothing was written")
    for rel in (rollup_rec, config_rel):
        links = symlink_components(root, rel)
        if links:
            return refuse(f"a component of {q(rel)} is a symbolic link ({', '.join(map(q, links))}); nothing was "
                          "written")
    loaded, code = load_final(root, study, final_arg, out_rels + [rollup_rel])
    if loaded is None:
        return code
    # The rollup: current, and exactly what survey-rollup gives from the inputs load_final hashed.
    rollup_data, error = read_input(root, rollup_rel)
    if rollup_data is None:
        return refuse(f"{error}; run survey-rollup first; nothing was written")
    rec_data = None
    if os.path.lexists(root.joinpath(*rollup_rec.split("/"))):
        rec_data, error = read_input(root, rollup_rec)
        if rec_data is None:
            return refuse(f"{error}; nothing was written")
    persons, merge_findings = merged_persons(study, overrides_bytes(study, loaded))
    if merge_findings:
        print_findings(merge_findings)
        return refuse("the overrides file's merges cannot be read; nothing was written")
    rolled = roll_up(study, loaded.rows, loaded.attribution, persons)
    if rolled.findings or csv_bytes(rollup_columns(spec), rolled.rows) != rollup_data:
        print_findings(rolled.findings)
        return refuse(f"{q(rollup_rel)} is not what survey-rollup gives from the study's inputs: run survey-rollup "
                      "again; nothing was written")
    current = check_current(root, rollup_rec, expect_tool=ROLLUP_TOOL, expect_schema_version=spec["schema_version"])
    if not current.built:
        for why in current.reasons:
            print(safe(f"note: {why}"))
        if spec["status"] != "draft":
            return refuse(f"{q(rollup_rel)} is not a current output of survey-rollup; run it again first (4.6, lines "
                          "566-567); nothing was written")
        print(safe(f"reported: the record of {q(rollup_rel)} does not match its inputs; a draft study runs the stage "
                   "all the same (4.6, line 568)"))
    # explorer.json: the project's vocabularies and periods.
    config_data, error = read_input(root, config_rel)
    if config_data is None:
        return refuse(f"{error}: the projection reads the project's explorer.json (vocabularies and periods) from the "
                      "output folder; nothing was written")
    config, errs = load_json_strict(config_data, config_rel)
    if errs or not isinstance(config, dict):
        print_findings(errs)
        return refuse(f"{q(config_rel)} is not a JSON object; nothing was written")
    findings = check_tiers(spec, config, config_rel)
    periods, unplaced, period_findings = explorer_periods(spec, config, config_rel)
    findings += period_findings
    # The rows, parsed from the bytes load_final hashed.
    ev_rel = study.paths["/evidence/file"].repo_rel
    reg_rp = study.paths.get("/identity/registry")
    evidence, _sha = rows_from_bytes(loaded.data.get(ev_rel, b""), ev_rel, EVIDENCE_COLUMNS, "columns")
    registry, _sha = rows_from_bytes(loaded.data.get(reg_rp.repo_rel, b"") if reg_rp else b"",
                                     reg_rp.repo_rel if reg_rp else "registry", REGISTRY_COLUMNS, "registry-columns")
    if evidence.findings or registry.findings:
        print_findings(evidence.findings + registry.findings)
        return refuse("the evidence file or the registry cannot be read; nothing was written")
    author_of, kind_of, a_findings = authors(loaded.attribution, persons)
    ev_rows, ev_findings = project_evidence(evidence.rows, persons)
    person_rows, p_findings = project_persons(spec, registry.rows, loaded.attribution, [r for _n, r in evidence.rows],
                                              persons, periods, unplaced, author_of, kind_of)
    code_rows, c_findings = project_codes(spec, rolled.rows, loaded.rows, loaded.attribution, author_of,
                                          {r["person_id"] for _n, r in registry.rows})
    findings += ev_findings + a_findings + p_findings + c_findings
    if findings:
        print_findings(findings)
        return refuse("the rows cannot be projected to explorer contract 1.1 without a guess; nothing was written")
    inputs = list(loaded.inputs) + [(rollup_rel, sha256_bytes(rollup_data)),
                                    (rollup_rec, sha256_bytes(rec_data) if rec_data is not None else ABSENT),
                                    (config_rel, sha256_bytes(config_data))]
    guards = dict(loaded.guards)
    guards[rollup_rel] = sha256_bytes(rollup_data)
    guards[rollup_rec] = sha256_bytes(rec_data) if rec_data is not None else None
    guards[config_rel] = sha256_bytes(config_data)
    gates = gate_entries(study, GATES)
    outputs = [(out_rels[0], quoted_csv(EXPLORER_PERSONS, person_rows)),
               (out_rels[1], quoted_csv(EXPLORER_EVIDENCE, ev_rows)),
               (out_rels[2], quoted_csv(EXPLORER_CODES, code_rows))]
    items = [(rel, data, record_bytes(make_record(study, rel, TOOL, inputs, gates, plugins=[],
                                                  legacy_exceptions=loaded.exceptions))) for rel, data in outputs]
    code = write_outputs(root, study, items, guards, TOOL)
    if code == 0:
        print(safe(f"explorer tables (contract 1.1): {len(person_rows)} person(s), {len(ev_rows)} evidence row(s), "
                   f"{len(code_rows)} code(s)"))
    return code


if __name__ == "__main__":
    sys.exit(main())
