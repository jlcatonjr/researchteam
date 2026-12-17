"""The survey step of the bridge's validate (docs/design/survey-agents-and-template.design-note.md, section 5)."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from researchteam._personalize import read_marker
from survey_support import PROJECT, STUDY_REL, make_repo, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_ci  # noqa: E402
sys.dont_write_bytecode = _saved

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = Path("scripts") / "claude_researchteam_bridge.sh"


def _set(root, *lines):
    (root / ".researchteam").write_text("[researchteam]\nref = main\n" + "".join(f"{x}\n" for x in lines))


def _run(root):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = survey_ci.main(["--root", str(root)])
    return code, o.getvalue(), e.getvalue()


def _break(root):
    ev = root / STUDY_REL / "rows" / "evidence.csv"
    ev.write_text(ev.read_text().replace("ev-003,", "ev-001,", 1))


@pytest.mark.parametrize("marker", [None, (), ("# survey_validate = tidebell",)])
def test_without_the_setting_nothing_is_checked_and_the_output_names_the_study(tmp_path, marker):
    root = make_repo(tmp_path)
    _break(root)
    if marker is not None:
        _set(root, *marker)
    code, out, _ = _run(root)
    assert code == 0 and "0 study(ies) checked" in out and f"not checked: {PROJECT}" in out


def test_a_listed_study_is_validated_its_gates_printed_and_nothing_written(tmp_path):
    root = make_repo(tmp_path)
    _set(root, f'survey_validate = "{PROJECT}"  # the invented study')
    before = tree(root)
    code, out, _ = _run(root)
    assert code == 0, out
    assert "UNCLEARED" in out and "1 study(ies) checked, 0 failed" in out and "not listed" not in out
    assert tree(root) == before


def test_an_error_fails_and_every_listed_study_is_still_checked(tmp_path):
    root = make_repo(tmp_path)
    _break(root)
    _set(root, f"survey_validate = {PROJECT}, absent")
    code, out, _ = _run(root)
    assert code == 1 and "[id-duplicate]" in out and f"2 study(ies) checked, 2 failed ({PROJECT}, absent)" in out


@pytest.mark.parametrize("lines", [("survey_validate =",), ("survey_validate = tidebell,",),
                                   ("survey_validate = tidebell, tidebell",), ("survey_validate = ../tidebell",),
                                   ("survey_validate = tidebell", "survey_validate = other"),
                                   ("survey-validate = tidebell",), ("Survey_validate = tidebell",),
                                   ("survey_validat = tidebell",)])
def test_a_wrong_value_is_an_error_not_a_check_switched_off(tmp_path, lines):
    root = make_repo(tmp_path)
    _set(root, *lines)
    code, _out, err = _run(root)
    assert code == 2 and "survey_validate" in err


def test_a_missing_comma_names_a_project_that_is_not_there_and_fails(tmp_path):
    root = make_repo(tmp_path)
    _set(root, f"survey_validate = {PROJECT} other")  # a project's name may hold a space
    code, out, _ = _run(root)
    assert code == 1 and f"1 failed ({PROJECT} other)" in out


def test_a_byte_order_mark_does_not_hide_the_setting(tmp_path):
    root = make_repo(tmp_path)
    (root / ".researchteam").write_bytes(b"\xef\xbb\xbfsurvey_validate = tidebell\n")
    code, out, _ = _run(root)
    assert code == 0 and "1 study(ies) checked" in out


def test_a_marker_that_cannot_be_read_is_an_error(tmp_path):
    root = make_repo(tmp_path)
    (root / ".researchteam").write_bytes(b"survey_validate = \xff\n")
    assert _run(root)[0] == 2
    (root / ".researchteam").unlink()
    (root / ".researchteam").symlink_to("absent")
    assert _run(root)[0] == 2


def test_a_malformed_ledger_fails_and_a_failing_study_prints_no_gates(tmp_path):
    root = make_repo(tmp_path)
    log = next((root / STUDY_REL / "ledger").rglob("*.log.csv"))
    log.write_text("not,a,log\n")
    _set(root, f"survey_validate = {PROJECT}")
    code, out, _ = _run(root)
    assert code == 1 and "1 failed" in out and ": survey-status" not in out


@pytest.mark.parametrize("value", ["tidebell", "'tidebell'", '"tidebell"  # note', "tidebell #note", "a, b"])
def test_the_line_is_read_as_the_package_reads_the_marker(tmp_path, value):
    """The grammar is a copy, because the scripts cannot import the package. A key given twice differs on purpose."""
    _set(tmp_path, f"survey_validate = {value}")
    assert ", ".join(survey_ci.listed(tmp_path)) == read_marker(tmp_path)["survey_validate"]


def _bridge(root):
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    return subprocess.run(["bash", str(root / BRIDGE), "validate"], capture_output=True, text=True, env=env, cwd=root)


def test_the_bridge_runs_it_and_fails_when_it_fails_or_is_missing(tmp_path):
    root = make_repo(tmp_path)
    (root / "scripts").mkdir()
    shutil.copy(ROOT / BRIDGE, root / "scripts")
    stub = root / "scripts" / "validate_agentteams_update.sh"
    stub.write_text("#!/usr/bin/env bash\n")
    stub.chmod(0o755)
    _set(root)
    assert _bridge(root).returncode == 0  # neither the scripts nor the setting
    for key in ("survey-validate", "survey_validate"):
        _set(root, f"{key} = {PROJECT}")
        res = _bridge(root)
        assert res.returncode == 1 and "Survey check cannot run" in res.stderr
    shutil.copytree(ROOT / "scripts" / "survey", root / "scripts" / "survey",
                    ignore=shutil.ignore_patterns("__pycache__"))
    res = _bridge(root)
    assert res.returncode == 0 and "1 study(ies) checked, 0 failed" in res.stdout, res.stdout + res.stderr
    _break(root)
    res = _bridge(root)
    assert res.returncode == 1 and "Survey check failed" in res.stderr and "Validation completed." not in res.stdout
