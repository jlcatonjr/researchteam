"""Survey contract version 2 (docs/survey-toolkit.md, section 13), on the invented tidebell study.

13.1 declaring version 2; 13.3 a shared adjudications file; 13.4 a declared engine pin; 13.6 the passage registry.
A version 1 study is read exactly as before: the other survey test files run on it unchanged.
"""
import json
import shutil
import sys

import pytest

from survey_support import (
    STUDY_REL, edit_spec, make_repo, rules, run, survey_evidence, survey_schema as schema, survey_spec as sp,
    survey_validate, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_finalize  # noqa: E402
sys.dont_write_bytecode = _saved


def _v2(s):
    s["schema_version"] = "2"


def _validate(root):
    return survey_validate.validate(root, "tidebell")[1]


# --------------------------------------------------------------------------- 13.1 declaring version 2
def test_version_2_is_accepted(tmp_path):
    root = make_repo(tmp_path, _v2)
    assert _validate(root) == []
    code, out, _ = run(survey_validate, "--root", str(root), "tidebell")
    assert code == 0, out


@pytest.mark.parametrize("version", ["0", "1"])
def test_versions_0_and_1_are_read_as_before(tmp_path, version):
    root = make_repo(tmp_path, lambda s: s.__setitem__("schema_version", version))
    assert _validate(root) == []


@pytest.mark.parametrize("version", ["3", "", "1.0", 2])
def test_any_other_version_is_refused(tmp_path, version):
    root = make_repo(tmp_path, lambda s: s.__setitem__("schema_version", version))
    assert rules(_validate(root)) & {"enum", "type"}


@pytest.mark.parametrize("version", ["0", "1"])
def test_engine_pin_is_an_unknown_key_in_a_version_1_study(tmp_path, version):
    def mutate(s):
        s["schema_version"] = version
        s["engine_pin"] = "analysis/plan.md"
    root = make_repo(tmp_path, mutate)
    before = tree(root)
    findings = _validate(root)
    assert [(f.rule, f.where.split("#")[1]) for f in findings] == [("unknown-key", "/engine_pin")]
    code, out, _ = run(survey_validate, "--root", str(root), "tidebell")
    assert code == 1 and "[unknown-key]" in out and tree(root) == before


def test_the_schema_says_engine_pin_is_version_2_only():
    doc = schema.generate()
    assert doc["properties"]["schema_version"]["enum"] == ["1", "0", "2"]
    assert "engine_pin" in doc["properties"]
    assert doc["allOf"] == [{"if": {"properties": {"schema_version": {"pattern": "^2$"}}},
                             "else": {"properties": {"engine_pin": False, "fetch_hosts": False}}}]


def test_the_schema_verdict_on_engine_pin_by_version(tmp_path):
    jsonschema = pytest.importorskip("jsonschema")
    validator = jsonschema.Draft202012Validator(schema.generate())
    spec = json.loads((make_repo(tmp_path) / STUDY_REL / "study.json").read_text())
    spec["engine_pin"] = "analysis/plan.md"
    assert list(validator.iter_errors(spec))
    spec["schema_version"] = "2"
    assert not list(validator.iter_errors(spec))


def test_one_studys_version_changes_nothing_in_another(tmp_path):
    """13.1: studies of both versions side by side, each read by its own schema_version."""
    root = make_repo(tmp_path)

    shutil.copytree(root / STUDY_REL, root / "Projects" / "tidebell2")
    spec = json.loads((root / "Projects" / "tidebell2" / "study.json").read_text())
    spec["schema_version"] = "2"
    spec["id"] = "tidebell-two"
    (root / "Projects" / "tidebell2" / "study.json").write_text(json.dumps(spec), encoding="utf-8")
    assert sp.load_study("tidebell", root).spec["schema_version"] == "1"
    assert sp.load_study("tidebell2", root).spec["schema_version"] == "2"
    assert _validate(root) == []
    edit_spec(root, lambda s: s.__setitem__("engine_pin", "analysis/plan.md"))
    assert rules(_validate(root)) == {"unknown-key"}


# --------------------------------------------------------------------------- 13.3 a shared adjudications file
ROWS = f"{STUDY_REL}/rows"
ADJ = f"{ROWS}/adjudications-slack_bell.csv"
LAMP_CODES = (b"unit_id,person_id,outcome,code,pass,coder,basis,reporter,evidence_ids,level,note\n"
              b"p-001,warden-01,lamp_oil,yes,A,coder-a (invented),own,,ev-001,,\n"
              b"p-001,warden-01,lamp_oil,no,B,coder-b (invented),own,,ev-001,,\n")
LAMP_ADJ = b"p-001,lamp_oil,yes,adjudicator-c (invented),own,,ev-001,the logbook names whale oil\n"


def _lamp_oil(adjudications="rows/adjudications-slack_bell.csv"):
    """A second coded outcome; by default it names the slack_bell outcome's adjudications file."""
    def mutate(s):
        source = {"kind": "codes", "codes_file": "rows/codes-lamp_oil.csv"}
        if adjudications is not None:
            source["adjudications"] = adjudications
        s["outcomes"].append({"key": "lamp_oil", "label": "Lamp oil", "source": source, "scale": "nominal",
                              "levels": [{"code": "yes", "label": "Yes"}, {"code": "no", "label": "No"}],
                              "rollup": "single-code"})
    return mutate


def _shared_repo(tmp_path, version="2", adjudications="rows/adjudications-slack_bell.csv", extra=b""):
    def mutate(s):
        s["schema_version"] = version
        _lamp_oil(adjudications)(s)
    root = make_repo(tmp_path, mutate)
    (root / ROWS / "codes-lamp_oil.csv").write_bytes(LAMP_CODES)
    with open(root / ADJ, "ab") as fh:
        fh.write(LAMP_ADJ + extra)
    return root


def _code_all_lamp_oil(root):
    """Passes A and B, agreeing, for the two units LAMP_CODES leaves uncoded (every unit is coded before finalising)."""
    with open(root / ROWS / "codes-lamp_oil.csv", "ab") as fh:
        for uid, pid, eid in (("p-002", "warden-02", "ev-003"), ("p-003", "guild-01", "ev-005")):
            for p in ("A", "B"):
                fh.write(f"{uid},{pid},lamp_oil,no,{p},coder-{p.lower()} (invented),own,,{eid},,\n".encode())


def _codes_findings(root):
    return survey_evidence.check_row_files(sp.load_study("tidebell", root)).findings


def test_two_outcomes_share_one_adjudications_file_in_version_2(tmp_path):
    root = _shared_repo(tmp_path)
    assert _validate(root) == []
    codes = survey_evidence.check_row_files(sp.load_study("tidebell", root)).codes
    assert set(codes.adjudications["slack_bell"]) == {"p-002", "p-003"}
    assert set(codes.adjudications["lamp_oil"]) == {"p-001"}


def test_a_shared_file_named_by_another_spelling_is_the_same_file(tmp_path):
    root = _shared_repo(tmp_path, adjudications="repo:Projects/tidebell/rows/adjudications-slack_bell.csv")
    assert _validate(root) == []


def test_the_shared_file_finalises_both_outcomes(tmp_path):
    root = _shared_repo(tmp_path)
    _code_all_lamp_oil(root)
    (root / STUDY_REL / "out").mkdir()
    code, out, _ = run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")
    assert code == 0, out
    final = (root / STUDY_REL / "out" / "final.csv").read_text(encoding="utf-8")
    assert "p-001,warden-01,lamp_oil,yes,final,adjudicator-c (invented)" in final
    assert "p-002,warden-02,slack_bell,tolerates,final" in final


def test_the_same_shared_file_in_a_version_1_study_is_refused(tmp_path):
    """13.3, last paragraph: in a version 1 study the file is the one outcome's, as before."""
    root = _shared_repo(tmp_path, version="1")
    found = [f for f in _codes_findings(root) if f.rule == "adjudication-outcome"]
    assert len(found) == 3  # each outcome reads the whole file and reports every row of the other


@pytest.mark.parametrize("extra", [
    b"p-002,bell_metal,iron,adjudicator-c (invented),own,,ev-003,an outcome whose source is not codes\n",
    b"p-002,no_such,for,adjudicator-c (invented),own,,ev-003,an undeclared outcome\n",
])
def test_a_row_for_an_outcome_not_naming_the_file_is_an_error(tmp_path, extra):
    root = _shared_repo(tmp_path, extra=extra)
    assert [f.rule for f in _codes_findings(root)] == ["adjudication-outcome"]


def test_a_row_for_an_outcome_naming_another_file_is_an_error(tmp_path):
    root = _shared_repo(tmp_path, adjudications="rows/adjudications-lamp_oil.csv")
    (root / ROWS / "adjudications-lamp_oil.csv").write_bytes(
        b"unit_id,outcome,code,coder,basis,reporter,evidence_ids,note\n" + LAMP_ADJ)
    found = _codes_findings(root)
    assert [f.rule for f in found] == ["adjudication-outcome"] and "adjudications-slack_bell.csv" in found[0].where


def test_duplicates_in_a_shared_file_stay_errors(tmp_path):
    root = _shared_repo(tmp_path, extra=LAMP_ADJ)
    assert [f.rule for f in _codes_findings(root)] == ["adjudication-duplicate"]


def test_one_unit_adjudicated_for_two_outcomes_is_not_a_duplicate(tmp_path):
    root = _shared_repo(tmp_path)
    with open(root / ROWS / "codes-lamp_oil.csv", "ab") as fh:
        fh.write(b"p-002,warden-02,lamp_oil,yes,A,coder-a (invented),reported,harbour clerk,ev-003,,\n"
                 b"p-002,warden-02,lamp_oil,no,B,coder-b (invented),reported,harbour clerk,ev-003,,\n")
    with open(root / ADJ, "ab") as fh:
        fh.write(b"p-002,lamp_oil,no,adjudicator-c (invented),reported,harbour clerk,ev-003,the clerk says no\n")
    assert _codes_findings(root) == []


def test_a_failing_shared_file_refuses_every_outcome_and_writes_nothing(tmp_path):
    """13.3: checked once as a whole; a shared file is never partly accepted."""
    root = _shared_repo(tmp_path, extra=LAMP_ADJ)
    (root / STUDY_REL / "out").mkdir()
    before = tree(root)
    code, out, _ = run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")
    assert code == 1 and "adjudication-duplicate" in out and tree(root) == before


# --------------------------------------------------------------------------- 13.4 a declared engine pin
PIN = "analysis/engine.lock"


def _pin_repo(tmp_path, *, pin=PIN, covers=("S6",), status=None, write=True, content=b"\xff\x00 not parsed {\n"):
    def mutate(s):
        s["schema_version"] = "2"
        s["engine_pin"] = pin
        if status is not None:
            s["status"] = status
        for gate in covers:
            s["signoffs"]["gates"][gate]["covers"].append(PIN)
    root = make_repo(tmp_path, mutate)
    if write:
        (root / STUDY_REL / PIN).write_bytes(content)
    return root


def _pin_run(root):
    before = tree(root)
    code, out, _ = run(survey_validate, "--root", str(root), "tidebell")
    assert tree(root) == before  # the validator writes nothing
    return code, out


def test_an_engine_pin_covered_by_s6_is_clean_and_never_parsed(tmp_path):
    root = _pin_repo(tmp_path)
    study = sp.load_study("tidebell", root)
    assert study.findings == [] and study.notes == []
    code, out = _pin_run(root)
    assert code == 0 and "[engine-pin-other-gate]" not in out, out


def test_coverage_of_the_pin_is_judged_on_resolved_paths(tmp_path):
    root = _pin_repo(tmp_path, pin=f"repo:{STUDY_REL}/{PIN}")
    assert _validate(root) == []


def test_without_engine_pin_nothing_is_checked(tmp_path):
    root = make_repo(tmp_path, lambda s: (_v2(s), s["signoffs"]["gates"].pop("S6")))
    assert _validate(root) == []


@pytest.mark.parametrize("pin", ["/abs/engine.lock", "../engine.lock", "analysis//engine.lock", "repo:"])
def test_engine_pin_path(tmp_path, pin):
    root = _pin_repo(tmp_path, pin=pin)
    assert rules(_validate(root)) == {"engine-pin-path"}
    code, out = _pin_run(root)
    assert code == 1 and "[engine-pin-path]" in out


def test_engine_pin_missing(tmp_path):
    root = _pin_repo(tmp_path, covers=(), write=False)
    assert rules(_validate(root)) == {"engine-pin-missing", "engine-pin-uncovered"}
    code, out = _pin_run(root)
    assert code == 1 and "[engine-pin-missing]" in out


def test_engine_pin_missing_is_allowed_in_a_draft(tmp_path):
    root = _pin_repo(tmp_path, status="draft", write=False)
    assert _validate(root) == []


def test_engine_pin_no_s6(tmp_path):
    root = _pin_repo(tmp_path, covers=())
    edit_spec(root, lambda s: s["signoffs"]["gates"].pop("S6"))
    assert rules(_validate(root)) == {"engine-pin-no-s6"}
    code, out = _pin_run(root)
    assert code == 1 and "[engine-pin-no-s6]" in out


def test_engine_pin_uncovered(tmp_path):
    root = _pin_repo(tmp_path, covers=("S5",))
    assert rules(_validate(root)) == {"engine-pin-uncovered"}
    code, out = _pin_run(root)
    assert code == 1 and "[engine-pin-uncovered]" in out


def test_a_second_gate_covering_the_pin_is_a_note_not_an_error(tmp_path):
    root = _pin_repo(tmp_path, covers=("S6", "S0"))
    study = sp.load_study("tidebell", root)
    assert study.findings == [] and [n.rule for n in study.notes] == [sp.ENGINE_PIN_OTHER_GATE]
    code, out = _pin_run(root)
    assert code == 0 and "note: [engine-pin-other-gate]" in out and "S0" in out


def test_the_schema_names_the_version_2_checks():
    for rid, _sec, _desc in sp.V2_RULES:
        assert rid in schema.generate()["description"]
    assert {r for r, _s, _d in sp.V2_RULES} == {"engine-pin-path", "engine-pin-missing", "engine-pin-no-s6",
                                                  "engine-pin-uncovered", "author-unit-key"}


# --------------------------------------------------------------------------- 13.6 the passage registry
OUT = f"{STUDY_REL}/out"
LOG = f"{ROWS}/frame-changes.jsonl"
#: The invented study's registry, by hand (13.6). Every attribution unit, sorted by passage_id. p-003 is "doubtful",
#: so not counted; its final code is the missing-pass adjudication's NA. The attribution file's note column is empty
#: throughout, so attribution_note is absent; basis is "own" everywhere. Person-level rows (ev-002, ev-004) name no
#: passage.
REGISTRY = (
    b'{"attribution":"firm","attribution_basis":"own","author_kind":"person","codes":{"slack_bell":"for"},'
    b'"counted":true,"evidence_ids":["ev-001"],"locator":"logbook-01#p3","passage_attributes":{"genre":"logbook"},'
    b'"passage_id":"p-001","person_id":"warden-01","schema":"researchteam.passage-registry","schema_version":"1.0",'
    b'"unit_id":"warden-01|logbook","work":"logbook-01"}\n'
    b'{"attribution":"firm","attribution_basis":"own","author_kind":"person","codes":{"slack_bell":"tolerates"},'
    b'"counted":true,"evidence_ids":["ev-003"],"locator":"register-02#p4","passage_attributes":{"genre":"letter"},'
    b'"passage_id":"p-002","person_id":"warden-02","schema":"researchteam.passage-registry","schema_version":"1.0",'
    b'"unit_id":"warden-02|letter","work":"register-02"}\n'
    b'{"attribution":"doubtful","attribution_basis":"own","author_kind":"guild","codes":{"slack_bell":"NA"},'
    b'"counted":false,"evidence_ids":["ev-005"],"locator":"minutes-01#p2","not_counted_reason":"attribution-doubtful",'
    b'"passage_attributes":{"genre":"letter"},"passage_id":"p-003","person_id":"guild-01",'
    b'"schema":"researchteam.passage-registry","schema_version":"1.0","unit_id":"guild-01|letter",'
    b'"work":"minutes-01"}\n'
)


def _frame_repo(tmp_path, mutate=None, version="2", units=()):
    """The invented study at *version*, without not-on-question (as the frame tests have it), finalised, its log
    ending with the frame's entry. *units* are extra attribution rows (bytes), each coded NE (the missing value) in
    passes A and B, so that every unit is coded before finalising."""
    import survey_changelog as cl

    def both(s):
        s["schema_version"] = version
        s["frame_rules"]["exclude"] = []
        if mutate is not None:
            mutate(s)
    root = make_repo(tmp_path, both)
    for line in units:
        uid, pid = line.decode("utf-8").split(",")[:2]
        with open(root / ROWS / "attribution.csv", "ab") as fh:
            fh.write(line)
        with open(root / ROWS / "codes-slack_bell.csv", "ab") as fh:
            for p in ("A", "B"):
                fh.write(f"{uid},{pid},slack_bell,NE,{p},coder-{p.lower()} (invented),,,,,\n".encode("utf-8"))
    (root / OUT).mkdir()
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")[0] == 0
    code, out, _ = _frame(root)  # without a log: the entry needed is printed; write it, as an author would
    assert code == 1, out
    entry = out.split("the entry the log needs (id, date, reason and results_seen are yours to give): ")[1]
    entry = json.loads(entry.splitlines()[0])
    entry.update({"id": "fc-1", "date": "2026-12-11", "reason": "the first frame", "results_seen": False})
    (root / LOG).write_text(json.dumps(entry) + "\n", encoding="utf-8")
    assert cl  # imported for the log's shape only
    return root


def _frame(root, *more, out="out/frame.csv", passages="out/passages.csv"):
    import survey_frame
    return run(survey_frame, "--root", str(root), "tidebell", "out/final.csv", "--out", out, "--passages", passages,
               *more)


def _refused_frame(root, *more, needle="", **kw):
    before = tree(root)
    code, out, _ = _frame(root, *more, **kw)
    assert code == 1 and "REFUSED" in out and needle in out, out
    assert tree(root) == before
    return out


def test_the_invented_studys_registry(tmp_path):
    root = _frame_repo(tmp_path)
    code, out, _ = _frame(root, "--registry", "out/passages.jsonl")
    assert code == 0, out
    assert (root / OUT / "passages.jsonl").read_bytes() == REGISTRY
    assert "passage registry: 3 passage(s)" in out


def test_the_registry_changes_no_other_output(tmp_path):
    a, b = _frame_repo(tmp_path / "a"), _frame_repo(tmp_path / "b")
    assert _frame(a)[0] == 0 and _frame(b, "--registry", "out/passages.jsonl")[0] == 0
    for name in ("frame.csv", "passages.csv"):
        assert (a / OUT / name).read_bytes() == (b / OUT / name).read_bytes()
    assert not (a / OUT / "passages.jsonl").exists()


def test_the_registrys_record(tmp_path):
    from survey_support import survey_provenance as prov
    root = _frame_repo(tmp_path)
    assert _frame(root, "--registry", "out/passages.jsonl")[0] == 0
    doc = json.loads((root / OUT / "passages.jsonl.provenance.json").read_bytes())
    frame_doc = json.loads((root / OUT / "frame.csv.provenance.json").read_bytes())
    assert prov.check_record_shape(doc, "r") == []
    assert doc["tool"] == "survey-frame" and doc["schema_version"] == "2" and doc["output"] == f"{OUT}/passages.jsonl"
    assert doc["inputs"] == frame_doc["inputs"] and list(doc["gates"]) == ["S5", "S6"]
    assert "researchteam.passage-registry" not in json.dumps(doc)
    assert prov.check_current(root, f"{OUT}/passages.jsonl.provenance.json").built


def test_the_registry_is_byte_stable(tmp_path):
    a, b = _frame_repo(tmp_path / "a"), _frame_repo(tmp_path / "b")
    assert _frame(a, "--registry", "out/r.jsonl")[0] == 0 and _frame(b, "--registry", "out/r.jsonl")[0] == 0
    assert (a / OUT / "r.jsonl").read_bytes() == (b / OUT / "r.jsonl").read_bytes()
    before = tree(a)
    code, out, _ = _frame(a, "--registry", "out/r.jsonl")
    assert code == 0 and tree(a) == before and "unchanged:" in out


def test_one_object_per_unit_counted_or_not_and_with_or_without_evidence(tmp_path):
    """13.6: every unit of the attribution file, ordered by passage_id in code-point order, whether or not any
    evidence row names it."""
    root2 = _frame_repo(tmp_path, units=(b"P-000,warden-01,person,,,firm,draft,,a draft with no evidence\n",
                                         b"p-010,warden-02,person,,,doubtful,letter,,\n"))
    code, out, _ = _frame(root2, "--registry", "out/r.jsonl")
    assert code == 0, out
    objs = [json.loads(line) for line in (root2 / OUT / "r.jsonl").read_bytes().splitlines()]
    assert [o["passage_id"] for o in objs] == ["P-000", "p-001", "p-002", "p-003", "p-010"]
    by = {o["passage_id"]: o for o in objs}
    assert by["P-000"]["evidence_ids"] == [] and by["P-000"]["codes"] == {"slack_bell": "NE"}
    assert by["P-000"]["counted"] is False and by["P-000"]["not_counted_reason"] == "excluded-genre-draft"
    assert by["p-010"]["not_counted_reason"] == "attribution-doubtful"
    assert by["p-001"]["counted"] is True and "not_counted_reason" not in by["p-001"]


def test_absent_versus_empty_optional_fields(tmp_path):
    root2 = _frame_repo(tmp_path, units=(b"P-000,warden-01,person,,,firm,draft,,a note\n",))
    assert _frame(root2, "--registry", "out/r.jsonl")[0] == 0
    data = (root2 / OUT / "r.jsonl").read_bytes()
    assert b"null" not in data and b'""' not in data
    obj = json.loads(data.splitlines()[0])
    assert obj["passage_id"] == "P-000"
    for absent in ("work", "locator", "attribution_basis"):
        assert absent not in obj
    assert obj["attribution_note"] == "a note"


def test_non_ascii_is_written_as_itself(tmp_path):
    root2 = _frame_repo(tmp_path, units=("P-000,warden-01,person,Logbók,,firm,draft,,\n".encode("utf-8"),))
    assert _frame(root2, "--registry", "out/r.jsonl")[0] == 0
    assert '"work":"Logbók"'.encode("utf-8") in (root2 / OUT / "r.jsonl").read_bytes()


def test_a_dropped_cell_is_not_on_question(tmp_path):
    """With not-on-question declared and a cell with every outcome empty, its passages are not counted."""
    import survey_passage_registry as pr
    spec = sp.load_study("tidebell", make_repo(tmp_path, _v2)).spec
    att = {"p-1": {"unit_id": "p-1", "person_id": "w", "author_kind": "person", "work": "", "locator": "",
                   "status": "firm", "genre": "letter", "basis": "", "note": ""}}
    objs = pr.build_registry(spec, att, [], [], {"w|letter"}, {"p-1": "w"})
    assert objs[0]["counted"] is False and objs[0]["not_counted_reason"] == "not-on-question"


def test_a_passage_with_no_final_row_has_empty_codes(tmp_path):
    import survey_passage_registry as pr
    spec = sp.load_study("tidebell", make_repo(tmp_path, _v2)).spec
    att = {"p-1": {"unit_id": "p-1", "person_id": "w", "author_kind": "person", "work": "", "locator": "",
                   "status": "firm", "genre": "letter", "basis": "", "note": ""}}
    obj = pr.build_registry(spec, att, [], [], set(), {"p-1": "w"})[0]
    assert obj["codes"] == {} and obj["evidence_ids"] == [] and obj["passage_attributes"] == {"genre": "letter"}


def test_a_merged_id_is_read_through_the_overrides(tmp_path):
    import survey_passage_registry as pr
    spec = sp.load_study("tidebell", make_repo(tmp_path, _v2)).spec
    att = {"p-1": {"unit_id": "p-1", "person_id": "old", "author_kind": "person", "work": "", "locator": "",
                   "status": "firm", "genre": "letter", "basis": "", "note": ""}}
    obj = pr.build_registry(spec, att, [], [], set(), {"p-1": "new"})[0]
    assert obj["unit_id"] == "new|letter" and obj["person_id"] == "old"


# the rule ids of 13.6, each fired, with nothing written
def test_passage_registry_version(tmp_path):
    root = _frame_repo(tmp_path, version="1")
    out = _refused_frame(root, "--registry", "out/r.jsonl")
    assert "[passage-registry-version]" in out


def test_the_registry_is_refused_in_an_author_study(tmp_path):
    def author(s):
        s["schema_version"] = "2"
        s["unit"] = {"kind": "author"}
        s["frame_rules"]["exclude"] = []
    root = make_repo(tmp_path, author)
    (root / OUT).mkdir()
    _refused_frame(root, "--registry", "out/r.jsonl", needle="author study")


def test_registry_without_passages_is_a_usage_error(tmp_path):
    import survey_frame
    root = _frame_repo(tmp_path)
    before = tree(root)
    code, _out, err = run(survey_frame, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/frame.csv",
                          "--registry", "out/r.jsonl")
    assert code == 2 and "--registry" in err and tree(root) == before


@pytest.mark.parametrize("path", ["../r.jsonl", "/abs/r.jsonl", "out/frame.csv", "out/passages.csv",
                                  "out/frame.csv.provenance.json", "out/FRAME.csv", "rows/frame-changes.jsonl",
                                  "repo:elsewhere/r.jsonl"])
def test_passage_registry_path(tmp_path, path):
    root = _frame_repo(tmp_path)
    out = _refused_frame(root, "--registry", path)
    assert "[passage-registry-path]" in out


def test_passage_registry_path_the_dropped_list(tmp_path):
    root = _frame_repo(tmp_path, lambda s: s["frame_rules"]["exclude"].append(
        {"rule": "not-on-question", "reason": "a cell with no code says nothing on the question"}))
    out = _refused_frame(root, "--registry", "out/frame.dropped.csv")
    assert "[passage-registry-path]" in out


def _faulty(monkeypatch, fault):
    import survey_frame
    real = survey_frame.build_registry

    def build(*a, **k):
        objs = real(*a, **k)
        fault(objs)
        return objs
    monkeypatch.setattr(survey_frame, "build_registry", build)


@pytest.mark.parametrize("rule,fault", [
    ("passage-registry-duplicate", lambda o: o.append(dict(o[0]))),
    ("passage-registry-field", lambda o: o[0].pop("person_id")),
    ("passage-registry-field", lambda o: o[0].__setitem__("extra", "x")),
    ("passage-registry-field", lambda o: o[0].__setitem__("counted", "true")),
    ("passage-registry-field", lambda o: o[0].__setitem__("work", "")),
    ("passage-registry-field", lambda o: o[0].__setitem__("locator", None)),
    ("passage-registry-reason", lambda o: o[0].__setitem__("not_counted_reason", "attribution-firm")),
    ("passage-registry-reason", lambda o: o[2].pop("not_counted_reason")),
    ("passage-registry-code", lambda o: o[0]["codes"].__setitem__("slack_bell", "mixed")),
    ("passage-registry-code", lambda o: o[0]["codes"].__setitem__("bell_metal", "iron")),
    ("passage-registry-evidence", lambda o: o[0]["evidence_ids"].append("ev-999")),
])
def test_each_registry_check_refuses_and_writes_nothing(tmp_path, monkeypatch, rule, fault):
    root = _frame_repo(tmp_path)
    _faulty(monkeypatch, fault)
    out = _refused_frame(root, "--registry", "out/r.jsonl")
    assert f"[{rule}]" in out
    assert not (root / OUT / "frame.csv").exists() and not (root / OUT / "passages.csv").exists()


@pytest.mark.parametrize("fault", [
    lambda o: o[0].update(passage_id=["p-001"]),
    lambda o: o[0].update(codes={"slack_bell": ["for"]}),
])
def test_a_non_string_passage_id_or_code_is_a_field_finding(tmp_path, fault):
    """A list where a string belongs is passage-registry-field, not a TypeError at a membership test."""
    import survey_passage_registry as pr
    spec = sp.load_study("tidebell", make_repo(tmp_path, _v2)).spec
    att = {"p-001": {"unit_id": "p-001", "person_id": "w", "author_kind": "person", "work": "", "locator": "",
                     "status": "firm", "genre": "letter", "basis": "", "note": ""}}
    objs = pr.build_registry(spec, att, [], [], set(), {"p-001": "w"})
    fault(objs)
    findings = pr.check_registry(spec, objs, [], "r.jsonl")
    assert findings and {f.rule for f in findings} == {"passage-registry-field"}, findings
