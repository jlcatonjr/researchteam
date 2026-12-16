"""``survey-basis <project> [--max-share <fraction>] [--out <file>]`` (design note
``docs/design/survey-basis-tally.design-note.md``, sections 2, 3, 4 and 8; operator rulings Q1a to Q5a): for each
outcome whose source is an evidence attribute, count its counted rows by ``basis`` and its ``reported`` rows by
``reporter``.

- **Selection** (Q4a): outcomes with ``source.kind == "evidence-attribute"``; evidence rows of that attribute in a
  counted tier. Codes outcomes are not tallied.
- **Evidence checks first** (rule 1.2): every row file's checks run, as ``survey_evidence.check_row_files`` has them,
  and any finding refuses. This module keeps no copy of the rules ``counted-basis``, ``reported-reporter`` and
  ``own-reporter``. In a ``legacy`` study a listed breach does not fail (4.1); its row is tallied under its basis as
  recorded, an empty one included, and counted apart as a legacy exception.
- **Share** (Q3a): a reporter's share is of all counted rows of the outcome, ``own`` rows included; the report says so.
- **Threshold** (Q2a): there is no default. Without ``--max-share`` shares are reported and none is judged. With it,
  a reporter whose share exceeds it (strictly) is printed ``WARN: dominant reporter``.
- **Exit codes** (Q5a): 0 when the report is printed, warnings included; 1 when refused; 2 on a usage error.
- ``--out`` names a JSON file inside the study's folder, written as canonical JSON with its record (4.6) as the
  top-level ``provenance`` field. An existing file with other bytes is refused; the same bytes are "unchanged".
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_core import (  # noqa: E402
    SurveyUsageError, canonical_json, parse_args, print_findings, q, read_capped, reason, refuse, safe, split_flags,
    usage_exit,
)
from survey_evidence import COLUMNS as EVIDENCE_COLUMNS, EXCEPTION_COLUMNS, check_row_files  # noqa: E402
from survey_final import locate_in_study  # noqa: E402
from survey_finalize import hash_inputs  # noqa: E402
from survey_provenance import (  # noqa: E402
    MAX_INPUT_BYTES, WriteRefused, check_output_target, make_record, write_all,
)
from survey_spec import load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_basis.py"
TOOL = "survey-basis"
USAGE = f"usage: {PROG} [--root DIR] <project> [--max-share <fraction>] [--out <file>]"
SHARE_ERROR = "--max-share is a number from 0 to 1"
#: What a share is of (ruling Q3a), stated in the report and in the output.
DENOMINATOR = "all counted rows of the outcome"


def parse(argv: list) -> tuple:
    rest, found = split_flags(argv, ("--max-share", "--out"), (), USAGE)
    max_share = None
    if "--max-share" in found:
        try:
            max_share = float(found["--max-share"])
        except ValueError:
            raise SurveyUsageError(SHARE_ERROR) from None
        if not math.isfinite(max_share) or not 0 <= max_share <= 1:
            raise SurveyUsageError(SHARE_ERROR)
    root, project, _extra = parse_args(rest, PROG)
    return root, project, max_share, found.get("--out")


def evidence_outcomes(spec: dict) -> list:
    """``[(key, attribute)]`` of the outcomes whose source is an evidence attribute, in declared order."""
    return [(o["key"], o["source"]["attribute"]) for o in spec["outcomes"]
            if o["source"]["kind"] == "evidence-attribute"]


def tally(spec: dict, rows: list, excepted: set, max_share: float | None) -> list:
    """The tally of each evidence-attribute outcome (pure). *rows* are the evidence rows as read; *excepted* the ids
    the legacy exceptions file lists. Each basis and reporter is read as recorded; nothing is derived."""
    counted_tiers = set(spec["evidence"]["counted_tiers"])
    out = []
    for key, attribute in evidence_outcomes(spec):
        chosen = [r for r in rows if r["attribute_kind"] == attribute and r["tier"] in counted_tiers]
        total = len(chosen)
        basis: dict = {}
        reporters: dict = {}
        for r in chosen:
            basis[r["basis"]] = basis.get(r["basis"], 0) + 1
            if r["basis"] == "reported":
                reporters[r["reporter"]] = reporters.get(r["reporter"], 0) + 1
        listed = []
        for name, count in sorted(reporters.items(), key=lambda kv: (-kv[1], kv[0])):
            share = count / total
            listed.append({"reporter": name, "rows": count, "share": round(share, 6),
                           "dominant": max_share is not None and share > max_share})
        out.append({"outcome": key, "attribute": attribute, "rows": total,
                    "basis": dict(sorted(basis.items())), "reporters": listed,
                    "legacy_exceptions": sum(1 for r in chosen if r["id"] in excepted)})
    return out


def report_lines(tallies: list, max_share: float | None) -> list:
    lines = [f"share: of {DENOMINATOR}; " + (f"--max-share {max_share:g}" if max_share is not None
                                              else "no --max-share: no share is judged")]
    for t in tallies:
        counts = ", ".join(f"{q(b) if b == '' else b} {n}" for b, n in t["basis"].items()) or "none"
        lines.append(f"{t['outcome']} ({t['attribute']}): {t['rows']} counted row(s); basis: {counts}; "
                     f"legacy exceptions: {t['legacy_exceptions']}")
        for r in t["reporters"]:
            name = r["reporter"] if r["reporter"] != "" else "(no reporter)"
            lines.append(f"  reporter {name}: {r['rows']} of {t['rows']} ({r['share']:.4f})")
            if r["dominant"]:
                lines.append(f"  WARN: dominant reporter {name} in {t['outcome']}: share {r['share']:.4f} exceeds "
                             f"{max_share:g}")
    return lines


def main(argv=None) -> int:
    try:
        root, project, max_share, out_arg = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed; run survey-validate")
    spec = study.spec
    if not evidence_outcomes(spec):
        return refuse("no outcome has an evidence-attribute source; nothing to tally")
    if spec["evidence"]["format"] == "plugin":
        return refuse('evidence format "plugin": its reader plug-in is not loaded by this version, so basis and '
                      "reporter cannot be read; not defaulted")
    out_rp = None
    if out_arg is not None:
        out_rp, errors = locate_in_study(study, out_arg, "output")
        if errors:
            print_findings(errors)
            return refuse(f"{out_arg} is outside the study's folder")
        if not out_rp.repo_rel.endswith(".json"):
            return refuse(f"{out_rp.repo_rel} is not a .json file; the output is JSON with its provenance field (4.6)")
    data: dict = {}
    inputs, guards, error = hash_inputs(root, study, data)
    if error:
        return refuse(error)
    report = check_row_files(study, citations=False)
    if report.findings:
        print_findings(report.findings)
        return refuse(f"the evidence file fails its checks ({len(report.findings)} findings); run survey-validate")
    ev_rel = study.paths["/evidence/file"].repo_rel
    if ev_rel not in data:
        return refuse(f"{ev_rel} does not exist; nothing to tally")
    evidence, _s = rows_from_bytes(data[ev_rel], ev_rel, EVIDENCE_COLUMNS, "columns")
    problems = list(evidence.findings)
    excepted: set = set()
    exc_rp = study.paths.get("/evidence/legacy_exceptions")
    if exc_rp is not None and exc_rp.repo_rel in data:
        listed, _s = rows_from_bytes(data[exc_rp.repo_rel], exc_rp.repo_rel, EXCEPTION_COLUMNS, "exceptions-columns")
        problems += listed.findings
        excepted = {r["id"] for _n, r in listed.rows}
    if problems:
        print_findings(problems)
        return refuse("a row file changed while it was read; nothing was written")
    tallies = tally(spec, [r for _n, r in evidence.rows], excepted, max_share)
    for line in report_lines(tallies, max_share):
        print(safe(line))
    if out_rp is None:
        return 0
    rel = out_rp.repo_rel
    doc = {"tool": TOOL, "study": spec["id"], "share_of": DENOMINATOR, "max_share": max_share,
           "outcomes": tallies,
           "provenance": make_record(study, rel, TOOL, inputs, {}, plugins=[], legacy_exceptions=report.exceptions)}
    body = canonical_json(doc)
    path = root.joinpath(*rel.split("/"))
    try:
        check_output_target(study, rel)
    except WriteRefused as exc:
        return refuse(f"{exc}; nothing was written")
    if os.path.lexists(path):
        try:
            existing = read_capped(path, MAX_INPUT_BYTES)
        except OSError as exc:
            return refuse(f"{rel} cannot be read: {reason(exc)}; nothing was written")
        if existing != body:
            return refuse(f"{rel} exists with other bytes; nothing was written")
        print(safe(f"unchanged: {rel}"))
        return 0
    try:
        guards[rel] = None
        write_all(root, [(rel, body)], guards)
    except WriteRefused as exc:
        return refuse(f"{exc}; nothing was written")
    except OSError as exc:
        return refuse(f"the write did not complete: {reason(exc)}")
    print(safe(f"wrote: {rel}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
