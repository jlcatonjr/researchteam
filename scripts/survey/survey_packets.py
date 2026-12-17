"""``survey-packets <project> (--pass A|B | --adjudicate [--with-missing]) --out <dir> [--parts N]``
(contract section 7, line 940; 6.1, line 798; section 8, line 966; 4.1, lines 323-326): build a blind coding packet
for one coding pass, or the adjudicator's packet, with a provenance record beside it.

- **Gate S5** must let the stage run: building coding packets refuses without it (6.1, line 798; ``require_gate``).
  Where S5 is ``CLEARED``, each codebook is read and must be exactly the bytes the cleared manifest lists
  (``cleared_bytes``).
- **Every row and code file must pass its checks first** (rule 1.2), as for ``survey-finalize``.
- **What a coding packet holds**, one JSON object per line (JSON Lines; canonical JSON, one LF after
  each), in code-point order of ``unit_id``, one for each
  unit of the attribution file that has an outcome this pass has not coded yet:
  ``unit_id``, ``person_id``, ``author_kind``, ``work``, ``locator`` (from the attribution file), ``outcomes`` (the
  keys of the coded outcomes, in declared order, that this pass has no row for on that unit) and ``evidence`` (the
  evidence rows whose ``unit_id`` is the unit, in file order, each with the columns of 4.1 but ``unit_id``).
- **What a coding packet never holds** (section 8, line 966): any row of the codes file, so neither the other pass, nor
  any coder's code, note or rationale, nor which units the other pass has coded; any adjudication; the rollup; any
  agreement figure; and the person-level evidence rows, whose ``unit_id`` is a person's own id (4.1, lines 323-326).
  The codes file is read only to leave out what this pass has already coded.
- ``--out`` names an existing folder inside the study's folder, as ``survey-explorer``'s does.
- **Its name does not say which pass it is for**: ``<dir>/packet-<the first 16 hex digits of the SHA-256 of its
  bytes>.jsonl``. Two passes with the same units left get the same packet. The command prints which file is the
  pass's; the record (4.6) has no field that names a pass.
- The record lists gate S5, every file read and the legacy exceptions. An existing output with other bytes is
  refused. Where the pass has nothing left to code, nothing is written.
- ``--parts N`` writes N packets instead of one: consecutive slices of the same units, whose sizes differ by at most
  one. More parts than units is refused. Any split gives the same objects, byte for byte.
- ``--adjudicate`` builds the adjudicator's packet instead, ``adjudication-<hash>.jsonl``, under the same gate and
  checks. It holds the units on which passes A and B give an outcome different codes and which have no adjudication
  for it yet. Each object also has ``passes``: for each such outcome, each pass's ``code``, ``basis``, ``reporter``,
  ``evidence_ids``, ``level`` and ``note``, and never who coded it. A unit that one pass has not coded is counted in
  the output and left out, because that pass may still be to come; ``--with-missing`` puts it in, with ``null`` for
  the missing pass. So is one that neither pass has coded, and it is never put in. An outcome both passes agree on is
  never there: an agreed code is not changed (4.2). Units here are counted per outcome.
- The adjudicator's packet also has ``cited_evidence``: the rows a shown pass cites that are not the unit's own (a code
  may cite any row of the same author, 4.2), person-level rows included, so nothing cited is missing from it.
- The adjudicator's packet shows codes, so no coder may read it. It is refused in a folder that holds a coding packet,
  and a coding packet in a folder that holds one of these; the command also says so when it writes one.
- It refuses in an author study: a packet's units are the attribution file's (4.3), which an author study has not.

Exit 0 when written (or unchanged, or nothing to code), 1 when refused, 2 on a usage error.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_attribution import columns as attribution_columns  # noqa: E402
from survey_codes import CODES_COLUMNS, coded_outcomes  # noqa: E402
from survey_core import (  # noqa: E402
    Finding, SurveyUsageError, canonical_json, parse_args, parts_value, print_findings, read_capped, reason, refuse,
    safe, sha256_bytes, slices, split_flags, symlink_components, usage_exit,
)
from survey_evidence import COLUMNS as EVIDENCE_COLUMNS, check_row_files  # noqa: E402
from survey_final import locate_in_study  # noqa: E402
from survey_finalize import hash_inputs, write_outputs  # noqa: E402
from survey_gates import REFUSES, cleared_bytes, require_gate  # noqa: E402
from survey_provenance import MAX_INPUT_BYTES, make_record, record_bytes  # noqa: E402
from survey_spec import load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_packets.py"
TOOL = "survey-packets"
GATE = "S5"
PASSES = ("A", "B")
UNIT_FIELDS = ("unit_id", "person_id", "author_kind", "work", "locator")
EVIDENCE_FIELDS = tuple(c for c in EVIDENCE_COLUMNS if c != "unit_id")
#: What the adjudicator is shown of a pass's row: not who coded it.
READING_FIELDS = ("code", "basis", "reporter", "evidence_ids", "level", "note")


def parse(argv: list) -> tuple:
    usage = (f"usage: {PROG} [--root DIR] <project> (--pass A|B | --adjudicate [--with-missing]) --out <dir> "
             "[--parts N]")
    rest, found = split_flags(argv, ("--pass", "--out", "--parts"), ("--adjudicate", "--with-missing"), usage)
    if "--out" not in found or ("--pass" in found) == ("--adjudicate" in found) or \
            ("--with-missing" in found and "--adjudicate" not in found):
        raise SurveyUsageError(usage)
    if found.get("--pass", "A") not in PASSES:
        raise SurveyUsageError(f"{usage}\n--pass is A or B")
    parts_value(found)
    root, project, _extra = parse_args(rest, PROG)
    return root, project, found


def evidence_by_unit(evidence: list) -> dict:
    by_unit: dict = {}
    for r in evidence:
        by_unit.setdefault(r["unit_id"], []).append({c: r[c] for c in EVIDENCE_FIELDS})
    return by_unit


def adjudication_objects(spec: dict, attribution: list, evidence: list, codes: list, adjudicated: set,
                         with_missing: bool) -> tuple:
    """``(objects, waiting, uncoded)`` (pure): the adjudicator's objects, and how many (unit, outcome) pairs with no
    adjudication only one pass, and neither pass, has coded. *adjudicated* holds the pairs that
    have one."""
    keys, by_unit = list(coded_outcomes(spec)), evidence_by_unit(evidence)
    readings = {(r["unit_id"], r["outcome"], r["pass"]): {c: r[c] for c in READING_FIELDS} for r in codes
                if r["pass"] in PASSES}
    row = {r["id"]: r for r in evidence}
    out, waiting, uncoded = [], 0, 0
    for a in sorted(attribution, key=lambda r: r["unit_id"]):
        uid, shown = a["unit_id"], {}
        for k in keys:
            pair = {p: readings.get((uid, k, p)) for p in PASSES}
            made = [r for r in pair.values() if r is not None]
            if (uid, k) in adjudicated:
                continue
            if not made:
                uncoded += 1
            elif len(made) == 1:
                waiting += 1
                if with_missing:
                    shown[k] = pair
            elif made[0]["code"] != made[1]["code"]:
                shown[k] = pair
        if shown:
            cited = {i for pair in shown.values() for r in pair.values() if r
                     for i in r["evidence_ids"].split(";") if i}
            out.append({**{c: a[c] for c in UNIT_FIELDS}, "outcomes": list(shown), "passes": shown,
                        "evidence": by_unit.get(uid, []),
                        "cited_evidence": [{c: row[i][c] for c in EVIDENCE_FIELDS} for i in sorted(cited)
                                           if row[i]["unit_id"] != uid]})
    return out, waiting, uncoded


def packet_objects(spec: dict, attribution: list, evidence: list, codes: list, pass_: str) -> list:
    """The packet's objects (pure). *codes* is every row of the coded outcomes' codes files; only rows of *pass_* are
    looked at, and only to leave out what that pass has coded."""
    keys = list(coded_outcomes(spec))  # declared order
    done = {(r["unit_id"], r["outcome"]) for r in codes if r["pass"] == pass_}
    by_unit, out = evidence_by_unit(evidence), []
    for a in sorted(attribution, key=lambda r: r["unit_id"]):
        left = [k for k in keys if (a["unit_id"], k) not in done]
        if not left:
            continue
        obj = {c: a[c] for c in UNIT_FIELDS}
        obj["outcomes"] = left
        # Only rows on this attribution unit: a person-level row carries a person's id, never a unit's (4.3), so it
        # is never here (4.1, lines 323-326).
        obj["evidence"] = by_unit.get(a["unit_id"], [])
        out.append(obj)
    return out


def packet_bytes(objects: list) -> bytes:
    return b"".join(canonical_json(o) for o in objects)


def packet_name(data: bytes, kind: str = "packet") -> str:
    """A name that does not say which pass a coding packet is for."""
    return f"{kind}-{sha256_bytes(data)[:16]}.jsonl"


def read_codebooks(study) -> tuple:
    """``([(repo_rel, bytes)], findings)``: each coded outcome's declared codebook, read once."""
    items, findings, seen = [], [], set()
    for i, o in enumerate(study.spec["outcomes"]):
        rp = study.paths.get(f"/outcomes/{i}/codebook")
        if o["source"]["kind"] != "codes" or rp is None or rp.repo_rel in seen:
            continue
        seen.add(rp.repo_rel)
        if symlink_components(study.repo_root, rp.repo_rel):
            findings.append(Finding("packets-codebook", rp.repo_rel, "a component of the path is a symbolic link"))
            continue
        try:
            data = read_capped(study.repo_root.joinpath(*rp.repo_rel.split("/")), MAX_INPUT_BYTES)
        except OSError as exc:
            findings.append(Finding("packets-codebook", rp.repo_rel, f"cannot be read: {reason(exc)}"))
            continue
        if data is None:
            findings.append(Finding("packets-codebook", rp.repo_rel, f"larger than {MAX_INPUT_BYTES} bytes"))
            continue
        items.append((rp.repo_rel, data))
    return items, findings


def main(argv=None, verifier=None) -> int:
    try:
        root, project, found = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed; nothing was written")
    spec = study.spec
    if spec["unit"]["kind"] not in ("passage", "work"):
        print_findings([Finding("packets-author-study", f"{study.spec_rel}#/unit/kind", "a coding packet's units are "
                                "the attribution file's (4.3, 4.1 lines 323-326); an author study has none")])
        return refuse("nothing was written")
    if not coded_outcomes(spec):
        return refuse(f"{study.spec_rel} declares no outcome whose source is codes; nothing was written")
    out_dir, errors = locate_in_study(study, found["--out"], "output")
    if errors:
        print_findings(errors)
        return refuse("the output folder is not allowed; nothing was written")
    decision, gate_record, status = require_gate(study, GATE, verifier=verifier)
    if decision == REFUSES:
        print_findings([Finding("packets-gate", f"gate {GATE}", f"gate {GATE} is {gate_record['state']} "
                                f"({gate_record.get('enforce') or 'not declared'}); building coding packets refuses "
                                "without it (6.1, line 798)")])
        return refuse("nothing was written")
    codebooks, findings = read_codebooks(study)
    findings += cleared_bytes(study, GATE, status, codebooks)
    if findings:
        print_findings(findings)
        return refuse("a codebook is not the one gate S5 cleared, or cannot be read; nothing was written")
    data: dict = {}
    inputs, guards, error = hash_inputs(root, study, data)
    if error:
        return refuse(f"{error}; nothing was written")
    report = check_row_files(study, citations=False)
    if report.findings:
        print_findings(report.findings)
        return refuse("a row or code file has an error (rule 1.2); nothing was written")
    att_rel = study.paths["/unit/attribution/file"].repo_rel
    ev_rel = study.paths["/evidence/file"].repo_rel
    attribution, _s = rows_from_bytes(data.get(att_rel, b""), att_rel, attribution_columns(spec), "columns")
    evidence, _s = rows_from_bytes(data.get(ev_rel, b""), ev_rel, EVIDENCE_COLUMNS, "columns")
    codes = []
    problems = attribution.findings + evidence.findings
    for i, o in enumerate(spec["outcomes"]):
        rp = study.paths.get(f"/outcomes/{i}/source/codes_file")
        if rp is None or rp.repo_rel not in data:
            continue
        read, _s = rows_from_bytes(data[rp.repo_rel], rp.repo_rel, CODES_COLUMNS, "columns")
        problems += read.findings
        codes += [r for _n, r in read.rows]
    if problems:
        print_findings(problems)
        return refuse("a row file changed while it was read; nothing was written")
    units, rows = [r for _n, r in attribution.rows], [r for _n, r in evidence.rows]
    pass_, kind = found.get("--pass"), "packet"
    if pass_:
        who, objects = f"pass {pass_}", packet_objects(spec, units, rows, codes, pass_)
    else:
        who, kind = "adjudicator", "adjudication"
        adjudicated = {(uid, k) for k, adj in report.codes.adjudications.items() for uid in adj}
        objects, waiting, uncoded = adjudication_objects(spec, units, rows, codes, adjudicated,
                                                           "--with-missing" in found)
        if waiting:
            print(f"{waiting} unit and outcome pair(s) coded in one pass only: "
                  + ("in the packet" if "--with-missing" in found else "left out; --with-missing puts them in"))
        if uncoded:
            print(f"{uncoded} unit and outcome pair(s) not coded in either pass: left out")
    if not objects:
        print(safe(f"{who}: nothing left to {'code' if pass_ else 'adjudicate'}; nothing was written"))
        return 0
    parts = parts_value(found)
    if parts > len(objects):
        return refuse(f"--parts {parts} is more than the {len(objects)} unit(s) left; nothing was written")
    for path, digest in ((p, sha256_bytes(b)) for p, b in codebooks):
        if path not in guards:
            inputs.append((path, digest))
            guards[path] = digest
    if not os.path.isdir(out_dir.real):
        return refuse(f"{out_dir.repo_rel} is not an existing folder; nothing was written")
    other = "adjudication-" if pass_ else "packet-"
    if any(n.startswith(other) and n.endswith(".jsonl") for n in os.listdir(out_dir.real)):
        return refuse(f"{out_dir.repo_rel} holds a {other}*.jsonl file; coding packets and adjudicator's packets go in "
                      "separate folders, because a coder must not see the codes; nothing was written")
    items = []
    for part in slices(objects, parts):
        body = packet_bytes(part)
        rel = f"{out_dir.repo_rel}/{packet_name(body, kind)}"
        items.append((rel, body, record_bytes(make_record(study, rel, TOOL, inputs, {GATE: gate_record}, plugins=[],
                                                          legacy_exceptions=report.exceptions))))
    code = write_outputs(root, study, items, guards, TOOL)
    if code == 0:
        for (rel, _body, _record), part in zip(items, slices(objects, parts)):
            print(safe(f"{who}: {os.path.basename(rel)}: {len(part)} unit(s) to {'code' if pass_ else 'adjudicate'}; "
                       f"gate {GATE} {gate_record['state']}"))
        if not pass_:
            print("warning: an adjudicator's packet shows both passes' codes; keep it where no coder can read it")
    return code


if __name__ == "__main__":
    sys.exit(main())
