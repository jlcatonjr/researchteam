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
                             "else": {"properties": {"engine_pin": False}}}]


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
