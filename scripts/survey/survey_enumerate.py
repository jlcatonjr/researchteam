"""``survey-enumerate <project> <enumeration id>`` and, to record a round, ``--date <date>`` with one of
``--candidates <file> --method <text> [--queries <text>]``, ``--candidates <file> --closed-list`` or ``--run-plan``,
and ``--note <text>`` (contract section 7, line 939; 4.4, lines 451-465; 6.1, line 797): record an enumeration round
in the enumeration's log and report the stopping rule.

- **The log** is the file the enumeration's ``log`` names (line 456): CSV, every cell quoted, lines ending in LF, the
  columns ``enumeration, round, date, method, queries, candidates, new, new_share, new_ids, note`` (line 453). A log
  that is not exactly in that form, or whose rows do not add up (``round`` 1, 2, ...; ``new`` the number of
  ``new_ids``; ``new_share`` ``new / candidates`` to four decimals; an id new in one round only), is refused
  (``enumeration-log-columns``, ``enumeration-log-form``, ``enumeration-log-row``) and nothing is written.
- **A round** is appended as one row, in the same guarded write as every other survey output (``write_outputs``,
  with the log as its one unrecorded file, as the frame-change log is). The tool supplies ``round``, ``candidates``,
  ``new``, ``new_share`` and ``new_ids``; the author gives ``date`` (rule 1.5: the tool never reads the clock),
  ``method``, ``queries`` and ``note``. A candidate is *new* when no earlier round of this enumeration listed it in
  ``new_ids``. A round with no candidates is refused and not logged (line 458).
- **Gate S0** must let the stage run (6.1, line 797: enumeration refuses without it; ``require_gate``). Reporting
  without recording reads no gate and writes nothing.
- **The stopping rule** is computed from the log's rows only (line 457), and printed: ``saturation`` from the last
  ``rounds_without_new`` rows' ``new_share``; ``exhaustive-corpus`` from a row whose ``method`` is the one running the
  query plan now would write; ``closed-list`` from a row recorded with ``--closed-list``; ``legacy-unrecorded``
  always (line 465).
- ``--run-plan`` runs the enumeration's query plan over the local text store (``survey_queryplan``) and records its
  candidates as the round; ``method`` is then ``query-plan plan-sha256:<plan> corpus-sha256:<corpus>`` and
  ``queries`` the plan's query ids. ``--closed-list`` records a round whose candidates are exactly the enumeration's
  ``seeds``, with ``method`` ``closed-list``. Neither method may be given by hand (``enumeration-method-reserved``):
  a stopping rule cannot be met by assertion (line 457).

Exit 0 when the round is written (or when only reporting), 1 when refused, 2 on a usage error.
"""
from __future__ import annotations

import csv
import io
import os
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_core import (  # noqa: E402
    Finding, SurveyUsageError, parse_args, print_findings, q, read_capped, reason, safe, sha256_bytes,
    symlink_components, unsafe_chars, usage_exit,
)
from survey_final import locate_in_study  # noqa: E402
from survey_finalize import write_outputs  # noqa: E402
from survey_gates import REFUSES, cleared_bytes, require_gate  # noqa: E402
from survey_provenance import MAX_INPUT_BYTES  # noqa: E402
from survey_queryplan import load_plan, plan_method, read_plan, run_plan  # noqa: E402
from survey_spec import load_study  # noqa: E402

PROG = "survey_enumerate.py"
TOOL = "survey-enumerate"
GATE = "S0"
COLUMNS = ("enumeration", "round", "date", "method", "queries", "candidates", "new", "new_share", "new_ids", "note")
CLOSED_LIST = "closed-list"
QUERY_PLAN = "query-plan"
VALUE_FLAGS = ("--date", "--candidates", "--method", "--queries", "--note")
SWITCHES = ("--closed-list", "--run-plan")


def refuse(msg: str) -> int:
    print(safe(f"REFUSED: {msg}"))
    return 1


def parse(argv: list) -> tuple:
    """``(root, project, enumeration id, round)``: *round* is None (report only) or the flags given."""
    args = list(argv)
    usage = (f"usage: {PROG} [--root DIR] <project> <enumeration id> [--date <date> (--candidates <file> "
             "(--method <text> [--queries <text>] | --closed-list) | --run-plan) [--note <text>]]")
    found = {}
    for flag in VALUE_FLAGS:
        if flag not in args:
            continue
        if args.count(flag) != 1 or args.index(flag) == len(args) - 1:
            raise SurveyUsageError(usage)
        i = args.index(flag)
        found[flag] = args[i + 1]
        del args[i:i + 2]
    for flag in SWITCHES:
        if args.count(flag) > 1:
            raise SurveyUsageError(usage)
        if flag in args:
            found[flag] = True
            args.remove(flag)
    root, project, extra = parse_args(args, PROG, ("enumeration id",))
    if not found:
        return root, project, extra[0], None
    plan, closed, cands = "--run-plan" in found, "--closed-list" in found, "--candidates" in found
    ok = "--date" in found and (
        (plan and not (cands or closed or "--method" in found or "--queries" in found))
        or (cands and closed and not ("--method" in found or "--queries" in found))
        or (cands and not closed and not plan and "--method" in found))
    if not ok:
        raise SurveyUsageError(usage)
    return root, project, extra[0], found


# --------------------------------------------------------------------------- the log (4.4, lines 451-458)
def share(new: int, candidates: int) -> str:
    """``new / candidates`` to four decimals, rounded half up (line 455; the rounding is this tool's choice)."""
    scaled = Fraction(new, candidates) * 10000
    whole = int(scaled + Fraction(1, 2))
    return f"{whole // 10000}.{whole % 10000:04d}"


def log_bytes(rows: list) -> bytes:
    """The log as written: every cell quoted, LF (line 451)."""
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(COLUMNS)
    for r in rows:
        writer.writerow([r[c] for c in COLUMNS])
    return buf.getvalue().encode("utf-8")


def _whole(text: str) -> int | None:
    return int(text) if text.isascii() and text.isdigit() and str(int(text)) == text else None


def read_log(data: bytes | None, rel: str, enumeration: str) -> tuple:
    """``(rows, findings)``. Absent (None) is a log with no rounds (section 3 lets it be absent)."""
    if data is None:
        return [], []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [], [Finding("enumeration-log-form", rel, f"not UTF-8: {reason(exc)}")]
    try:
        parsed = list(csv.reader(io.StringIO(text, newline="")))
    except csv.Error as exc:
        return [], [Finding("enumeration-log-form", rel, f"not CSV: {reason(exc)}")]
    if not parsed or tuple(parsed[0]) != COLUMNS:
        return [], [Finding("enumeration-log-columns", rel, f"the columns are exactly {', '.join(COLUMNS)} (4.4)")]
    if any(len(r) != len(COLUMNS) for r in parsed[1:]):
        return [], [Finding("enumeration-log-columns", rel, "a row does not have the log's ten cells")]
    rows = [dict(zip(COLUMNS, r)) for r in parsed[1:]]
    if log_bytes(rows) != data:
        return [], [Finding("enumeration-log-form", rel, "the log is not in the form this tool writes: every cell "
                            "quoted, lines ending in LF, nothing else (4.4, line 451)")]
    findings, seen = [], set()
    for n, r in enumerate(rows, start=1):
        at = f"{rel}:{n + 1}"
        bad = lambda msg: findings.append(Finding("enumeration-log-row", at, msg))  # noqa: E731
        if r["enumeration"] != enumeration:
            bad(f"the row is for enumeration {q(r['enumeration'])}, not {q(enumeration)}; each enumeration writes "
                "its own log (line 456)")
            continue
        rnd, cand, new = _whole(r["round"]), _whole(r["candidates"]), _whole(r["new"])
        if rnd != n:
            bad(f"round is {q(r['round'])}; rounds are numbered 1, 2, ... in order")
        if cand is None or cand < 1 or new is None or new > cand:
            bad("candidates is a whole number of at least 1 and new a whole number no greater than it (line 458)")
            continue
        if r["new_share"] != share(new, cand):
            bad(f"new_share is {q(r['new_share'])}, not new / candidates to four decimals ({share(new, cand)})")
        ids = r["new_ids"].split(";") if r["new_ids"] else []
        if len(ids) != new or len(set(ids)) != len(ids) or ids != sorted(ids) or "" in ids:
            bad("new_ids lists exactly new distinct ids, in code-point order")
        again = sorted(set(ids) & seen)
        if again:
            bad(f"{q(again)} were new in an earlier round already")
        seen.update(ids)
        if r["date"] == "" or r["method"] == "":
            bad("date and method are given in every row")
    return rows, findings


def known_ids(rows: list) -> set:
    return {i for r in rows for i in (r["new_ids"].split(";") if r["new_ids"] else [])}


# --------------------------------------------------------------------------- the stopping rule (lines 460-465)
def stopping_rule(enumeration: dict, rows: list, plan_method_now: str | None, why_no_plan: str) -> tuple:
    """``(met, explanation)``, from the log's rows only (line 457), and for ``exhaustive-corpus`` the ``method`` a
    run of the plan would write now (None, with *why_no_plan*, when the plan or the corpus cannot be read)."""
    rule = enumeration["stopping_rule"]
    kind = rule["kind"]
    if kind == "legacy-unrecorded":
        return True, "legacy-unrecorded: met; it records that no log was kept (line 465)"
    if kind == "saturation":
        k, limit = rule["rounds_without_new"], Fraction(Decimal(str(rule["min_new_share"])))
        last = rows[-k:]
        met = len(rows) >= k and all(Fraction(Decimal(r["new_share"])) <= limit for r in last)
        shares = ", ".join(r["new_share"] for r in last) or "none"
        return met, (f"saturation: {'met' if met else 'not met'}; the last {k} round(s) need new_share no greater "
                     f"than {rule['min_new_share']}; {len(rows)} round(s) recorded, the last {min(k, len(rows))}: "
                     f"{shares}")
    if kind == "exhaustive-corpus":
        if plan_method_now is None:
            return False, f"exhaustive-corpus: not met; the query plan cannot be run now ({why_no_plan})"
        hit = [r["round"] for r in rows if r["method"] == plan_method_now]
        return bool(hit), ("exhaustive-corpus: " + (f"met by round {hit[0]}, which ran the whole query plan, as it "
                           "is now, over the corpus as it is now" if hit else "not met; no round ran the query plan "
                           "as it is now over the corpus as it is now (line 463)"))
    hit = [r["round"] for r in rows if r["method"] == CLOSED_LIST]
    return bool(hit), ("closed-list: " + (f"met by round {hit[0]}, which went through the whole list" if hit else
                       "not met; no round went through the whole list (line 464)"))


# --------------------------------------------------------------------------- candidates
def read_candidates(study, declared: str) -> tuple:
    """``(rel, data, ids, findings)`` from a file inside the study's folder: one id per line (CR LF read as LF), blank
    lines skipped. An id is not empty, has no ``;`` (the separator of ``new_ids``), no white space at either end and
    no control, format or line-separator character, and is listed once."""
    rp, errors = locate_in_study(study, declared, "candidates")
    if errors:
        return None, None, [], errors
    try:
        data = read_capped(study.repo_root.joinpath(*rp.repo_rel.split("/")), MAX_INPUT_BYTES)
    except OSError as exc:
        return None, None, [], [Finding("enumeration-candidates", rp.repo_rel, f"cannot be read: {reason(exc)}")]
    if data is None:
        return None, None, [], [Finding("enumeration-candidates", rp.repo_rel, f"larger than {MAX_INPUT_BYTES} bytes")]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return None, None, [], [Finding("enumeration-candidates", rp.repo_rel, f"not UTF-8: {reason(exc)}")]
    ids, findings, seen = [], [], set()
    for n, line in enumerate(text.split("\n"), start=1):
        line = line[:-1] if line.endswith("\r") else line
        if line == "":
            continue
        at = f"{rp.repo_rel}:{n}"
        if ";" in line or line != line.strip() or unsafe_chars(line):
            findings.append(Finding("enumeration-candidate-id", at, f"{q(line)} is not a candidate id: no ';', no "
                                    "white space at either end, no control or format character"))
        elif line in seen:
            findings.append(Finding("enumeration-candidate-duplicate", at, f"{q(line)} is listed twice"))
        else:
            seen.add(line)
            ids.append(line)
    return rp.repo_rel, data, sorted(ids), findings


def check_facts(found: dict) -> list:
    out = []
    for flag in ("--date", "--method", "--queries", "--note"):
        value = found.get(flag)
        if value is None:
            continue
        if flag in ("--date", "--method") and value == "":
            out.append(Finding("enumeration-fact", flag, f"{flag} is empty; the author gives it (rule 1.5)"))
        elif unsafe_chars(value):
            out.append(Finding("enumeration-fact", flag, f"{flag} holds a control, format or line-separator "
                               "character; a log row is one line"))
    method = found.get("--method", "")
    if method == CLOSED_LIST or method.startswith(QUERY_PLAN):
        out.append(Finding("enumeration-method-reserved", "--method", f"{q(method)} is written by the tool only "
                           "(--closed-list, --run-plan): a stopping rule is not met by assertion (line 457)"))
    return out


# --------------------------------------------------------------------------- the command
def main(argv=None, verifier=None) -> int:
    try:
        root, project, enum_id, found = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed; nothing was written")
    spec = study.spec
    index = next((i for i, e in enumerate(spec["enumerations"]) if e["id"] == enum_id), None)
    if index is None:
        print_findings([Finding("enumeration-unknown", f"{study.spec_rel}#/enumerations",
                                f"the study declares no enumeration {q(enum_id)}")])
        return refuse("no such enumeration; nothing was written")
    enumeration = spec["enumerations"][index]
    log_rp = study.paths[f"/enumerations/{index}/log"]
    log_path = root.joinpath(*log_rp.repo_rel.split("/"))
    links = symlink_components(root, log_rp.repo_rel)
    if links:
        return refuse(f"a component of {q(log_rp.repo_rel)} is a symbolic link; nothing was written")
    try:
        log_data = read_capped(log_path, MAX_INPUT_BYTES) if os.path.lexists(log_path) else None
    except OSError as exc:
        return refuse(f"{q(log_rp.repo_rel)} cannot be read: {reason(exc)}; nothing was written")
    if log_data is None and os.path.lexists(log_path):
        return refuse(f"{q(log_rp.repo_rel)} is larger than {MAX_INPUT_BYTES} bytes; nothing was written")
    rows, findings = read_log(log_data, log_rp.repo_rel, enum_id)
    if findings:
        print_findings(findings)
        return refuse("the enumeration log is malformed (4.4, lines 451-458); correct it first; nothing was written")

    if found is None:
        return report(study, index, enumeration, rows)

    if enumeration["stopping_rule"]["kind"] == "legacy-unrecorded":
        print_findings([Finding("enumeration-legacy-unrecorded", f"{study.spec_rel}#/enumerations/{index}",
                                "the stopping rule legacy-unrecorded records that no log was kept (line 465); a "
                                "round is not recorded for it")])
        return refuse("nothing was written")
    facts = check_facts(found)
    if facts:
        print_findings(facts)
        return refuse("the round's facts are not usable; nothing was written")
    # The gate before anything is read or run (6.1, line 797; the note on require_gate).
    decision, gate_record, status = require_gate(study, GATE, verifier=verifier)
    if decision == REFUSES:
        print_findings([Finding("enumeration-gate", f"gate {GATE}", f"gate {GATE} is {gate_record['state']} "
                                f"({gate_record.get('enforce') or 'not declared'}); the enumeration stage refuses "
                                "without it (6.1, line 797)")])
        return refuse("nothing was written")
    guards = {study.spec_rel: sha256_bytes(study.spec_bytes),
              log_rp.repo_rel: sha256_bytes(log_data) if log_data is not None else None}
    queries, note = found.get("--queries", ""), found.get("--note", "")
    if "--run-plan" in found:
        ran = run_plan_round(study, index, status)
        if ran[0] is None:
            return ran[1]
        candidates, method, queries, read = ran
        guards.update(read)
    else:
        rel, data, candidates, cand_findings = read_candidates(study, found["--candidates"])
        if cand_findings:
            print_findings(cand_findings)
            return refuse("the candidates file is not usable; nothing was written")
        guards[rel] = sha256_bytes(data)
        method = found.get("--method", "")
        if "--closed-list" in found:
            seeds = enumeration.get("seeds")
            if not seeds or sorted(set(seeds)) != candidates:
                print_findings([Finding("enumeration-closed-list", rel, "a closed-list round's candidates are "
                                        "exactly the enumeration's seeds, the declared list (line 464)" +
                                        ("" if seeds else "; the enumeration declares no seeds"))])
                return refuse("nothing was written")
            method = CLOSED_LIST
    if not candidates:
        print_findings([Finding("enumeration-empty-round", "candidates", "a round with no candidates is refused and "
                                "not logged: it found nothing, so it cannot count towards a stopping rule (line 458)")])
        return refuse("nothing was written")
    new_ids = sorted(set(candidates) - known_ids(rows))
    row = {"enumeration": enum_id, "round": str(len(rows) + 1), "date": found["--date"], "method": method,
           "queries": queries, "candidates": str(len(candidates)), "new": str(len(new_ids)),
           "new_share": share(len(new_ids), len(candidates)), "new_ids": ";".join(new_ids), "note": note}
    new_log = log_bytes(rows + [row])
    grown, check = read_log(new_log, log_rp.repo_rel, enum_id)
    if check or len(grown) != len(rows) + 1:
        print_findings(check)
        return refuse("the round does not make a well-formed log; nothing was written")
    code = write_outputs(root, study, [], guards, TOOL,
                         unrecorded=(log_rp.repo_rel, new_log, f"/enumerations/{index}/log"))
    if code == 0:
        print(safe(f"round {row['round']}: {row['candidates']} candidate(s), {row['new']} new, new_share "
                   f"{row['new_share']}; gate {GATE} {gate_record['state']}"))
        report_rule(study, index, enumeration, grown)
    return code


def run_plan_round(study, index: int, status) -> tuple:
    """``(candidates, method, queries, guards)``, or ``(None, exit code)`` with the refusal printed."""
    s0 = study.covered(GATE)
    plan_rp = study.paths.get(f"/enumerations/{index}/query_plan")
    if plan_rp is not None and plan_rp.identity not in s0:
        print_findings([Finding("query-plan-uncovered", f"{study.spec_rel}#/enumerations/{index}/query_plan",
                                f"{q(plan_rp.declared)} is not covered by gate S0, which clears the files the "
                                "specification declares (6.1, line 797); the runner does not run it")])
        return None, refuse("nothing was written")
    rp, data, errs = read_plan(study, index)
    if errs:
        print_findings(errs)
        return None, refuse("the query plan cannot be read; nothing was written")
    errs = cleared_bytes(study, GATE, status, [(rp.repo_rel, data)])
    if errs:
        print_findings(errs)
        return None, refuse("nothing was written")
    plan, errs = load_plan(data, rp.repo_rel)
    if errs:
        print_findings(errs)
        return None, refuse("the query plan is malformed; nothing was run or written")
    ran = run_plan(study, plan)
    if ran.findings:
        print_findings(ran.findings)
        return None, refuse("the text store cannot be read (5.4); nothing was written")
    guards = {rp.repo_rel: sha256_bytes(data)}
    guards.update(ran.corpus.read)
    return ran.candidates, plan_method(data, ran.corpus.digest()), ";".join(i for i, _t in plan.queries), guards


def plan_method_now(study, index: int) -> tuple:
    """The ``method`` running the plan now would write, or ``(None, why)``: read-only, no gate (reporting)."""
    rp, data, errs = read_plan(study, index)
    if not errs:
        plan, errs = load_plan(data, rp.repo_rel)
    if not errs:
        ran = run_plan(study, plan)
        errs = ran.findings
    if errs:
        return None, f"[{errs[0].rule}] {errs[0].message}"
    return plan_method(data, ran.corpus.digest()), ""


def report_rule(study, index: int, enumeration: dict, rows: list) -> bool:
    method, why = (None, "")
    if enumeration["stopping_rule"]["kind"] == "exhaustive-corpus":
        method, why = plan_method_now(study, index)
    met, text = stopping_rule(enumeration, rows, method, why)
    print(safe(f"stopping rule {text}"))
    return met


def report(study, index: int, enumeration: dict, rows: list) -> int:
    print(safe(f"enumeration {q(enumeration['id'])}: {len(rows)} round(s), {len(known_ids(rows))} distinct new id(s)"))
    report_rule(study, index, enumeration, rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
