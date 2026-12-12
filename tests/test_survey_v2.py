"""Survey contract version 2 (docs/survey-toolkit.md, section 13), on the invented tidebell study.

13.1 declaring version 2; 13.3 a shared adjudications file; 13.4 a declared engine pin; 13.6 the passage registry.
A version 1 study is read exactly as before: the other survey test files run on it unchanged.
"""
import json

import pytest

from survey_support import (
    STUDY_REL, edit_spec, make_repo, rules, run, survey_schema as schema, survey_spec as sp, survey_validate, tree,
)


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
    import shutil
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
