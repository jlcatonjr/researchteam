"""``survey-sweep`` (design note ``docs/design/survey-reread-sweep.design-note.md``, sections 2, 3, 4 and 7; operator
rulings Q1a to Q6a): a blind second reading of chosen evidence rows, in three modes run in order. No mode writes
evidence, codes, adjudications or rulings, and a second reading is never a codes row.

``<project> --prepare <selection file> --input-dir <dir> --key-dir <dir> [--parts N]``
    The selection is a CSV file of one column, headed ``unit_id`` or ``evidence_id``; a person writes it (rule 1.3).
    Writes the blind input, ``sweep-<first 16 hex digits of its SHA-256>.jsonl``, one JSON object of
    :data:`INPUT_FIELDS` per evidence row in code-point order of ``evidence_id``, or N consecutive slices of it; and,
    in the other folder, the key: each row's final codes (Q4a), worked out as ``survey-finalize`` works them out.

    **Blinding.** The inputs, their names, their records and the output show no code, coder, adjudication, evidence
    ``note`` or ``downgraded_from``, and nothing in them depends on a code, a coder or an adjudication. An input's
    record does list the hash of the whole evidence file, which covers ``note`` and ``downgraded_from``: it can confirm
    a guess only for someone who has the rest of that file. The record does not list the codes and adjudications files
    or the selection file, whose name may say why its rows were chosen (a departure from 4.6); the key's record lists
    them all. A successful run does not say where the key is. A refusal prints no finding of a row check, because a
    finding may quote a code or a note, but it may name the selection file or ``--key-dir``: keep this command's
    output from the readers. The key's name is a hash of the inputs' hashes, never of codes, which could be guessed
    from it.

``<project> --record <result file> --sweep <sweep file> --input-file <file> --reader <name> --readings-dir <dir>``
    The sweep file (Q1a) is JSON, ``{"id", "classes", "confidence"}``. The result file is a JSON list with one object
    of :data:`RESULT_FIELDS` per input row, in input order (Q2a). Writes
    ``<SHA-256 of the input>.<reader>.readings.jsonl``, which must not exist. A reader's name is :data:`READER`,
    lower case only, so two names are never one file.

``<project> --compare --key-file <file> --readings-dir <dir> --report-file <file.csv>``
    Writes the final codes and every reader's reading of each key row side by side, and prints each reader's counts by
    class. It judges nothing.

``--record`` and ``--compare`` refuse a file of this command whose record no longer matches the files it was made from
(4.6); in a draft study they report it and go on. So keep every result file, each under its own name.

Every file is created, never replaced: one that is there with the same bytes is "unchanged" (a readings file is refused
even so), and one with other bytes is refused. Row numbers in messages count from 1.

Exit 0 when written or unchanged, 1 when refused, 2 on a usage error.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from survey_attribution import columns as attribution_columns  # noqa: E402
from survey_cells import quoted_csv  # noqa: E402
from survey_core import (  # noqa: E402
    MAX_JSON_BYTES, SurveyUsageError, canonical_json, file_identity, fold_path, inside, load_json_strict, parse_args,
    q, read_capped, read_contained, reason, resolve_path, safe, sha256_bytes, split_flags, unsafe_chars, usage_exit,
)
from survey_final import finalise, locate_given, study_units  # noqa: E402
from survey_finalize import InputRefused, open_rows, require_readable_evidence, require_spec  # noqa: E402
from survey_provenance import (  # noqa: E402
    MAX_INPUT_BYTES, SUFFIX, WriteRefused, check_current, check_output_target, check_record_shape, check_writable,
    make_record, record_bytes, record_rel, write_all,
)
from survey_spec import NONEMPTY, SLUG, Arr, Obj, R, Str, check_shape, load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_sweep.py"
TOOL = "survey-sweep"
USAGE = (f"usage: {PROG} [--root DIR] <project> --prepare <selection file> --input-dir <dir> --key-dir <dir> "
         "[--parts N]\n"
         f"       {PROG} [--root DIR] <project> --record <result file> --sweep <sweep file> --input-file <file> "
         "--reader <name> --readings-dir <dir>\n"
         f"       {PROG} [--root DIR] <project> --compare --key-file <file> --readings-dir <dir> "
         "--report-file <file.csv>")
#: Each mode's flag: the flags it needs, and those it may have.
MODES = {"--prepare": ({"--input-dir", "--key-dir"}, {"--parts"}),
         "--record": ({"--sweep", "--input-file", "--reader", "--readings-dir"}, set()),
         "--compare": ({"--key-file", "--readings-dir", "--report-file"}, set())}

#: A blind input row's fields (Q3a): no code, coder, note or rollup key.
INPUT_FIELDS = ("evidence_id", "unit_id", "person_id", "work", "locator", "attribute_kind", "value", "quote")
RESULT_FIELDS = ("evidence_id", "unit_id", "class", "reading", "used_context", "confidence")
KEY_FIELDS = ("input_sha256", "evidence_id", "unit_id", "outcomes")
FINAL_FIELDS = ("code", "evidence_ids", "codes_sha256")
READING_FIELDS = ("input_sha256", "reader", "sweep", *RESULT_FIELDS)

READER = r"[a-z0-9][a-z0-9_-]{0,63}"
READER_ERROR = ("--reader is 1 to 64 characters: lower-case letters a to z, digits, '-' and '_', beginning with a "
                "letter or a digit")
INPUT_NAME = re.compile(r"sweep-([0-9a-f]{16})\.jsonl")
READINGS_NAME = re.compile(rf"([0-9a-f]{{64}})\.({READER})\.readings\.jsonl")
#: The sweep file, in the rule table's terms (``survey_spec``).
SWEEP = Obj({"id": R(Str(pattern=SLUG)), "classes": R(Arr(NONEMPTY, 1)), "confidence": R(Arr(NONEMPTY, 1))})


def parse(argv: list) -> tuple:
    """``(root, project, mode, flags)``."""
    values = tuple(sorted({f for need, may in MODES.values() for f in need | may})) + ("--prepare", "--record")
    rest, found = split_flags(argv, values, ("--compare",), USAGE)
    modes = [m for m in MODES if m in found]
    if len(modes) != 1:
        raise SurveyUsageError(USAGE)
    need, may = MODES[modes[0]]
    given = set(found) - {modes[0]}
    if not need <= given <= need | may:
        raise SurveyUsageError(USAGE)
    if "--reader" in found and not re.fullmatch(READER, found["--reader"]):
        raise SurveyUsageError(READER_ERROR)
    if "--parts" in found and not re.fullmatch(r"[1-9][0-9]{0,5}", found["--parts"]):
        raise SurveyUsageError("--parts is a whole number from 1 to 999999")
    root, project, _extra = parse_args(rest, PROG)
    return root, project, modes[0], found


# --------------------------------------------------------------------------- the files
def locate(study, declared: str, what: str, shown: str | None = None) -> str:
    """The repository-relative path of a file or folder given on the command line, inside the study's folder."""
    rp, error = locate_given(study, declared, what, shown)
    if error:
        raise InputRefused(error)
    return rp.repo_rel


def locate_folder(study, declared: str, what: str, shown: str | None = None) -> str:
    rel = locate(study, declared, what, shown)
    if not os.path.isdir(study.repo_root.joinpath(*rel.split("/"))):
        raise InputRefused(f"{shown or declared} is not a folder that exists")
    return rel


def read_given(study, rel: str, what: str, cap: int = MAX_INPUT_BYTES) -> bytes:
    data, findings = read_contained(study, rel, cap, what)
    if findings:
        raise InputRefused(findings[0].message)
    return data


def has_fields(doc, fields: tuple, texts: tuple) -> bool:
    return isinstance(doc, dict) and set(doc) == set(fields) and all(isinstance(doc[k], str) for k in texts)


def read_own(study, rel: str, what: str, name: str, fields: tuple, texts: tuple) -> tuple:
    """``(rows, bytes)`` of a JSON Lines file this command wrote, its record beside it (4.6); refused when the file
    has another shape, the record is missing or another output's, or, unless the study is a draft, an input the record
    lists is no longer what it was."""
    data = read_given(study, rel, what)
    record, errors = read_contained(study, record_rel(rel), MAX_JSON_BYTES, what)
    doc, errors = (None, errors) if errors else load_json_strict(record, rel)
    if errors or check_record_shape(doc, rel) or (doc["output"], doc["tool"], doc["study"]) != (
            rel, TOOL, study.spec["id"]):
        raise InputRefused(f"{rel} has no provenance record {TOOL} wrote for it in this study")
    rows = []
    for line in data.split(b"\n")[:-1]:
        row, errors = load_json_strict(line, rel)
        if errors or not has_fields(row, fields, texts):
            rows = []
            break
        rows.append(row)
    if not rows or not data.endswith(b"\n") or len({r["evidence_id"] for r in rows}) != len(rows):
        raise InputRefused(f"{rel} is not {name} {TOOL} wrote")
    current = check_current(study.repo_root, record_rel(rel), TOOL, study.spec["schema_version"])
    if not current.built:
        for why in current.reasons:
            print(safe(f"note: {why}"))
        if study.spec["status"] != "draft":
            raise InputRefused(f"{rel} is out of date: its record does not match the files it was made from (4.6); "
                               "make it again in an empty folder")
        print(safe(f"reported: the record of {rel} does not match its inputs; a draft study goes on all the same "
                   "(4.6)"))
    return rows, data


def with_records(study, outputs: list, exceptions: int = 0) -> list:
    """*outputs*, ``(path, bytes, record inputs)``, as ``(path, bytes)``: every output, then every record."""
    return [(rel, body) for rel, body, _i in outputs] + [
        (record_rel(rel), record_bytes(make_record(study, rel, TOOL, inputs, {}, plugins=[],
                                                   legacy_exceptions=exceptions))) for rel, _b, inputs in outputs]


def create(study, items: list, guards: dict, *, hidden: dict | None = None, fresh: bool = False) -> dict:
    """Create each ``(path, bytes)`` of *items*, all or none, and replace nothing: ``{path: "wrote" or "unchanged"}``.
    *hidden* maps a path no message may name to what is said instead. With *fresh*, a file that is there is refused
    whatever it holds."""
    hidden = hidden or {}
    guards, states, todo = dict(guards), {}, []
    for rel, body in items:
        name = hidden.get(rel, rel)
        if len(body) > MAX_INPUT_BYTES:
            raise InputRefused(f"{name} would be larger than {MAX_INPUT_BYTES} bytes")
        path = study.repo_root.joinpath(*rel.split("/"))
        try:
            check_output_target(study, rel)
            check_writable(study.repo_root, rel)
            existing = read_capped(path, MAX_INPUT_BYTES) if os.path.lexists(path) else None
        except WriteRefused as exc:
            why = (f"{name} cannot be written there: the place is a declared, gate-covered, ledger or reserved one, or "
                   "is not a plain folder and file") if rel in hidden else str(exc)
            raise InputRefused(why) from exc
        except OSError as exc:
            raise InputRefused(f"{name} cannot be read: {reason(exc)}") from exc
        if not os.path.lexists(path):
            guards[rel], states[rel] = None, "wrote"
            todo.append((rel, body))
        elif fresh:
            raise InputRefused(f"{name} exists; a reading is never overwritten")
        elif existing != body:
            raise InputRefused(f"{name} exists with other bytes")
        else:
            guards[rel], states[rel] = sha256_bytes(body), "unchanged"

    def outcome() -> str:
        there = [hidden.get(rel, rel) for rel, _body in todo
                 if os.path.lexists(study.repo_root.joinpath(*rel.split("/")))]
        return (f"now there, from this run or another (check before you remove any): {', '.join(there)}" if there
                else "nothing was written")
    try:
        write_all(study.repo_root, todo, guards, exclusive=True)
    except WriteRefused as exc:
        raise InputRefused(f"a file changed or appeared while this run was being prepared; {outcome()}"
                           if hidden else str(exc)) from exc
    except OSError as exc:
        raise InputRefused(f"the files could not be created: {reason(exc)}; {outcome()}") from exc
    return states


# --------------------------------------------------------------------------- --prepare
def same_or_nested(a: str, b: str) -> bool:
    """Whether two real paths are one folder or one holds the other: by name, without regard to case or Unicode
    normalisation, and by device and inode of every folder on the way."""
    if inside(fold_path(a), fold_path(b)) or inside(fold_path(b), fold_path(a)):
        return True

    def on_the_way(path: str) -> set:
        return {file_identity(str(p)) for p in (Path(path), *Path(path).parents)}
    return file_identity(a) in on_the_way(b) or file_identity(b) in on_the_way(a)


def read_selection(data: bytes, rel: str) -> tuple:
    """``(column, ids)``. A file of another shape is refused without quoting it."""
    for column in ("unit_id", "evidence_id"):
        rows, _sha = rows_from_bytes(data, rel, (column,), "selection")
        if rows.header == [column] and not rows.findings:
            break
    else:
        raise InputRefused(f"{rel} is not a selection: CSV, one column headed unit_id or evidence_id, one id a line")
    ids = [r[column] for _n, r in rows.rows]
    if not ids:
        raise InputRefused("selection is empty")
    seen = set()
    for i in ids:
        if i in seen:
            raise InputRefused(f"selection names {i} twice")
        seen.add(i)
    return column, ids


def choose(column: str, ids: list, evidence: list, units: dict) -> list:
    """The evidence rows the selection names, in code-point order of their id."""
    of_unit = {r["unit_id"] for r in evidence}
    known = set(units) if column == "unit_id" else {r["id"] for r in evidence}
    for i in ids:
        if i not in known:
            raise InputRefused(f"selection {i} is not a unit or evidence id of the study")
        if column == "unit_id" and i not in of_unit:
            raise InputRefused(f"selection {i} has no evidence row to read")
    wanted = set(ids)
    return sorted((r for r in evidence if r["unit_id" if column == "unit_id" else "id"] in wanted),
                  key=lambda r: r["id"])


def slices(rows: list, parts: int) -> list:
    """*parts* consecutive slices whose sizes differ by at most one, the longer ones first."""
    if parts > len(rows):
        raise InputRefused(f"--parts {parts} is more than the {len(rows)} evidence row(s) selected")
    size, longer = divmod(len(rows), parts)
    ends = [size * i + min(i, longer) for i in range(parts + 1)]
    return [rows[a:b] for a, b in zip(ends, ends[1:])]


def blind_bytes(rows: list, units: dict) -> bytes:
    """The blind input of *rows* (pure). ``work`` is the attribution file's; a person-level row has none."""
    return b"".join(canonical_json({
        "evidence_id": r["id"], "work": units.get(r["unit_id"], {}).get("work", ""),
        **{k: r[k] for k in INPUT_FIELDS if k not in ("evidence_id", "work")}}) for r in rows)


def prepare(root: Path, project: str, args: dict) -> int:
    study = load_study(project, root)
    try:
        require_spec(study)
        require_readable_evidence(study, "no row can be given to a reader")
    except InputRefused as exc:
        raise InputRefused(str(exc)) from exc  # without its findings: see the module's text on blinding
    spec = study.spec
    if spec["unit"]["kind"] not in ("passage", "work"):
        raise InputRefused("an author study has no attribution units to read again")
    key_name = "the folder given as --key-dir"
    reals = [resolve_path(args[f], study.study_rel, root, f)[0] for f in ("--key-dir", "--input-dir")]
    if all(reals) and same_or_nested(reals[0].real, reals[1].real):
        raise InputRefused(f"--key-dir {args['--key-dir']} and --input-dir {args['--input-dir']} are the same "
                           "folder or one contains the other")
    input_dir = locate_folder(study, args["--input-dir"], "input-dir")
    key_dir = locate_folder(study, args["--key-dir"], "key-dir", key_name)
    sel_rel = locate(study, args["--prepare"], "selection")
    sel_data = read_given(study, sel_rel, "selection")
    column, ids = read_selection(sel_data, sel_rel)

    try:
        opened = open_rows(root, study, "the row files fail their checks; run survey-validate")
    except InputRefused as exc:
        raise InputRefused("an input file cannot be read; run survey-validate" if exc.unread else str(exc)) from exc
    att_rel = study.paths["/unit/attribution/file"].repo_rel
    attribution, _sha = rows_from_bytes(opened.files.get(att_rel, b""), att_rel, attribution_columns(spec), "columns")
    all_units, unit_findings = study_units(study)
    if opened.evidence.findings or attribution.findings or unit_findings:
        raise InputRefused("a row file is missing, or changed while it was read; nothing was written")
    units = {r["unit_id"]: r for _n, r in attribution.rows}
    chosen = choose(column, ids, [r for _n, r in opened.evidence.rows], units)
    final = finalise(study, opened.report.codes, all_units)
    if final.findings:
        raise InputRefused("the study's final codes cannot be worked out; run survey-finalize")
    codes, first_reading = {}, set()  # outcome -> its codes file; every codes and adjudications file
    for i, o in enumerate(spec["outcomes"]):
        for field in ("codes_file", "adjudications"):
            rp = study.paths.get(f"/outcomes/{i}/source/{field}")
            if o["source"]["kind"] == "codes" and rp is not None:
                first_reading.add(rp.repo_rel)
                if field == "codes_file":
                    codes[o["key"]] = rp.repo_rel
    hashes = dict(opened.inputs)
    finals: dict = {}
    for r in final.rows:
        finals.setdefault(r["unit_id"], {})[r["outcome"]] = {
            "code": r["code"], "evidence_ids": r["evidence_ids"], "codes_sha256": hashes[codes[r["outcome"]]]}

    blind_inputs = [(path, digest) for path, digest in opened.inputs if path not in first_reading]
    outputs, key, counts = [], [], {}
    for part in slices(chosen, int(args.get("--parts", "1"))):
        body = blind_bytes(part, units)
        if len(body) > MAX_INPUT_BYTES:
            raise InputRefused(f"a blind input would be larger than {MAX_INPUT_BYTES} bytes; use more --parts")
        digest = sha256_bytes(body)
        rel = f"{input_dir}/sweep-{digest[:16]}.jsonl"
        outputs.append((rel, body, blind_inputs))
        counts[rel] = len(part)
        key += [(digest, r) for r in part]
    # Of the inputs' hashes only: a hash of the codes could be matched by trying every code.
    key_id = sha256_bytes("\n".join(sha256_bytes(body) for _r, body, _i in outputs).encode("ascii"))[:16]
    key_rel = f"{key_dir}/sweep-key-{key_id}.jsonl"
    key_body = b"".join(canonical_json({"input_sha256": digest, "evidence_id": r["id"], "unit_id": r["unit_id"],
                                        "outcomes": finals.get(r["unit_id"], {})}) for digest, r in key)
    selection = (sel_rel, sha256_bytes(sel_data))
    outputs.append((key_rel, key_body, [opened.inputs[0], selection, *opened.inputs[1:]]))
    states = create(study, with_records(study, outputs, opened.report.exceptions),
                    {**opened.guards, **dict([selection])},
                    hidden={key_rel: "the key", record_rel(key_rel): "the key's record"})
    for rel, n in counts.items():
        print(safe(f"{states[rel]}: {rel}: {n} row(s)"))
        print(safe(f"{states[record_rel(rel)]}: {record_rel(rel)}"))
    print("the key is in the folder given as --key-dir; keep it, and this command's line, from the readers")
    return 0


# --------------------------------------------------------------------------- --record
def read_sweep(data: bytes, rel: str) -> dict:
    doc, findings = load_json_strict(data, rel)
    if not findings:
        check_shape(SWEEP, doc, "", findings, [])
    if findings:
        f = findings[0]
        raise InputRefused(f"{rel} is not a valid sweep file: " + (f"{f.where}: " if f.where not in ("", rel) else "")
                           + f.message)
    for field in ("classes", "confidence"):
        if len(set(doc[field])) != len(doc[field]):
            raise InputRefused(f"{rel} is not a valid sweep file: /{field}: a value is given twice")
        if any(bad_text(v) for v in doc[field]):
            raise InputRefused(f"{rel} is not a valid sweep file: /{field}: a value holds a control, format or "
                               "line-separator character, or is not text")
    return doc


def bad_text(text: str, free: bool = False) -> bool:
    """Whether *text* holds a character the toolkit refuses in a cell (``unsafe_chars``), or a lone surrogate, which
    has no UTF-8 form."""
    return bool(unsafe_chars(text, text_whitespace=free)) or any("\ud800" <= c <= "\udfff" for c in text)


def show(value) -> str:
    """A value of the result file, for a message: text as it is, cut when long; anything else as ``q`` has it."""
    return value if isinstance(value, str) and len(value) <= 200 else q(value)


def check_result(result, rows: list, sweep: dict) -> None:
    if not isinstance(result, list):
        raise InputRefused("the result file is not a JSON list")
    if len(result) != len(rows):
        raise InputRefused(f"result covers {len(result)} of {len(rows)} input rows")
    for i, (got, row) in enumerate(zip(result, rows), start=1):
        def bad(why: str):
            return InputRefused(f"row {i}: {why}")
        if not isinstance(got, dict) or set(got) != set(RESULT_FIELDS):
            raise bad(f"its fields are not exactly {', '.join(RESULT_FIELDS)}")
        for field in ("evidence_id", "unit_id"):
            if got[field] != row[field]:
                raise bad(f"{field} {show(got[field])}, expected {row[field]}")
        if got["class"] not in sweep["classes"]:
            raise bad(f"class {show(got['class'])} is not declared")
        if not isinstance(got["reading"], str) or not got["reading"].strip():
            raise bad("reading is empty, or is not text")
        if bad_text(got["reading"], free=True):
            raise bad("reading holds a control, format or line-separator character, or is not text")
        if not isinstance(got["used_context"], bool):
            raise bad("used_context is not true or false")
        if got["confidence"] not in sweep["confidence"]:
            raise bad(f"confidence {show(got['confidence'])} is not declared")


def record(root: Path, project: str, args: dict) -> int:
    study = load_study(project, root)
    require_spec(study)
    reader = args["--reader"]
    folder = locate_folder(study, args["--readings-dir"], "readings-dir")
    rels = [locate(study, args[f], f[2:]) for f in ("--sweep", "--input-file", "--record")]
    sweep_rel, input_rel, result_rel = rels
    rows, input_data = read_own(study, input_rel, "input-file", "a blind input", INPUT_FIELDS, INPUT_FIELDS)
    digest = sha256_bytes(input_data)
    name = INPUT_NAME.fullmatch(input_rel.rsplit("/", 1)[-1])
    if name is None or name[1] != digest[:16]:
        raise InputRefused(f"{input_rel} is not a blind input as {TOOL} wrote it: its name is not its hash")
    sweep_data = read_given(study, sweep_rel, "sweep", MAX_JSON_BYTES)
    sweep = read_sweep(sweep_data, sweep_rel)
    result_data = read_given(study, result_rel, "result")
    result, findings = load_json_strict(result_data, result_rel)
    if findings:
        raise InputRefused(f"{result_rel} cannot be read: {findings[0].message}")
    check_result(result, rows, sweep)
    body = b"".join(canonical_json({"input_sha256": digest, "reader": reader, "sweep": sweep["id"], **got})
                    for got in result)
    given = [(study.spec_rel, sha256_bytes(study.spec_bytes)), (sweep_rel, sha256_bytes(sweep_data)),
             (input_rel, digest), (result_rel, sha256_bytes(result_data))]
    rel = f"{folder}/{digest}.{reader}.readings.jsonl"
    create(study, with_records(study, [(rel, body, given)]), dict(given), fresh=True)
    print(safe(f"wrote: {rel}: {len(rows)} reading(s)"))
    print(safe(f"wrote: {record_rel(rel)}"))
    return 0


# --------------------------------------------------------------------------- --compare
def read_key(study, rel: str) -> tuple:
    rows, data = read_own(study, rel, "key-file", "a key", KEY_FIELDS, KEY_FIELDS[:3])
    if not all(isinstance(r["outcomes"], dict) and all(has_fields(f, FINAL_FIELDS, FINAL_FIELDS)
                                                       for f in r["outcomes"].values()) for r in rows):
        raise InputRefused(f"{rel} is not a key {TOOL} wrote")
    return rows, data


def read_readings(study, folder: str, key: list) -> tuple:
    """``({reader: {evidence_id: reading}}, [(path, sha256)])``: every readings file of the key's inputs in *folder*;
    files of other inputs are left alone."""
    ids: dict = {}
    for r in key:
        ids.setdefault(r["input_sha256"], []).append((r["evidence_id"], r["unit_id"]))
    readers, given, read = {}, [], set()
    for name in sorted(os.listdir(study.repo_root.joinpath(*folder.split("/")))):
        if name.casefold()[:64] not in ids:
            continue
        match = READINGS_NAME.fullmatch(name.removesuffix(SUFFIX))
        if match is None:
            raise InputRefused(f"{folder}/{name} is not named as a readings file")
        if name.endswith(SUFFIX):
            continue
        rel, digest, reader = f"{folder}/{name}", match[1], match[2]
        rows, data = read_own(study, rel, "readings", "a readings file", READING_FIELDS,
                              tuple(f for f in READING_FIELDS if f != "used_context"))
        if [(r["evidence_id"], r["unit_id"]) for r in rows] != ids[digest] or not all(
                isinstance(r["used_context"], bool) and (r["input_sha256"], r["reader"]) == (digest, reader)
                for r in rows):
            raise InputRefused(f"{rel} does not hold this reader's readings of the key's rows")
        readers.setdefault(reader, {}).update({r["evidence_id"]: r for r in rows})
        given.append((rel, sha256_bytes(data)))
        read.add(digest)
    for digest in ids:
        if digest not in read:
            raise InputRefused(f"key's input hash {digest} matches no readings file")
    return readers, given


def comparison(key: list, readers: dict) -> tuple:
    """``(columns, rows)``: one row per key row, in the key's order. A cell is empty where the unit has no code, or the
    reader was not given the row's part."""
    outcomes = sorted({o for r in key for o in r["outcomes"]})
    columns = ["evidence_id", "unit_id", "input_sha256"]
    columns += [f"{c}:{o}" for o in outcomes for c in ("final", "final_evidence_ids")]
    columns += [f"{c}:{n}" for n in sorted(readers) for c in ("sweep", *RESULT_FIELDS[2:])]
    out = []
    for r in key:
        row = dict.fromkeys(columns, "")
        row.update({c: r[c] for c in columns[:3]})
        for o, f in r["outcomes"].items():
            row.update({f"final:{o}": f["code"], f"final_evidence_ids:{o}": f["evidence_ids"]})
        for n, readings in readers.items():
            got = readings.get(r["evidence_id"])
            if got is not None:
                row.update({f"{c}:{n}": got[c] for c in ("sweep", *RESULT_FIELDS[2:])})
                row[f"used_context:{n}"] = "true" if got["used_context"] else "false"
        out.append(row)
    return tuple(columns), out


def compare(root: Path, project: str, args: dict) -> int:
    study = load_study(project, root)
    require_spec(study)
    key_rel = locate(study, args["--key-file"], "key-file")
    folder = locate_folder(study, args["--readings-dir"], "readings-dir")
    rel = locate(study, args["--report-file"], "report-file")
    if not rel.endswith(".csv"):
        raise InputRefused(f"{rel} is not a .csv file")
    key, key_data = read_key(study, key_rel)
    readers, given = read_readings(study, folder, key)
    columns, rows = comparison(key, readers)
    inputs = [(study.spec_rel, sha256_bytes(study.spec_bytes)), (key_rel, sha256_bytes(key_data)), *given]
    states = create(study, with_records(study, [(rel, quoted_csv(columns, rows), inputs)]), dict(inputs))
    for path, state in states.items():
        print(safe(f"{state}: {path}"))
    for n in sorted(readers):
        counts: dict = {}
        for r in readers[n].values():
            counts[r["class"]] = counts.get(r["class"], 0) + 1
        print(safe(f"reader {n}: {len(readers[n])} of {len(key)} row(s); by class: "
                   + ", ".join(f"{c} {counts[c]}" for c in sorted(counts))))
    return 0


def main(argv=None) -> int:
    try:
        root, project, mode, args = parse(sys.argv[1:] if argv is None else argv)
        return {"--prepare": prepare, "--record": record, "--compare": compare}[mode](root, project, args)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    except InputRefused as exc:
        return exc.refuse()


if __name__ == "__main__":
    sys.exit(main())
