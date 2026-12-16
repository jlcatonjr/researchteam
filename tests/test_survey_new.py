"""survey-new: a draft specification that validates as written (docs/design/survey-agents-and-template.design-note.md,
section 6). Every repository is built in a temporary directory with an invented ledger."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from survey_support import (
    FAKE_PEM, ROOT, SURVEY, build_ledger, git_init, rules, run, survey_spec, survey_validate, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_new as sn  # noqa: E402
sys.dont_write_bytecode = _saved

PROJECT = "lantern"
HOME = f"Projects/{PROJECT}"
SPEC = f"{HOME}/study.json"


@pytest.fixture
def root(tmp_path):
    repo = tmp_path / "repo"
    git_init(repo)
    build_ledger(repo / "gates")
    return repo


def new(root, *args, project=PROJECT, unit="passage", ledger="gates"):
    return run(sn, "--root", str(root), project, "--unit", unit, "--ledger", ledger, *args)


def spec(root):
    return json.loads((root / SPEC).read_text(encoding="utf-8"))


def save(root, doc):
    (root / SPEC).write_text(json.dumps(doc), encoding="utf-8")


def found(root):
    return survey_validate.validate(root, PROJECT)[1]


# --------------------------------------------------------------------------- what it writes
@pytest.mark.parametrize("unit", sn.UNITS)
def test_the_draft_validates_as_written(root, unit):
    code, out, err = new(root, unit=unit)
    assert (code, err) == (0, ""), out
    assert found(root) == []
    doc = spec(root)
    assert (doc["schema_version"], doc["status"], doc["unit"]["kind"]) == ("2", "draft", unit)
    code, out, _ = run(survey_validate, "--root", str(root), PROJECT)
    assert code == 0, out


@pytest.mark.parametrize("unit", sn.UNITS)
def test_every_folder_it_names_exists_and_git_keeps_it(root, unit):
    assert new(root, unit=unit)[0] == 0
    need = set()
    for ptr, rp in survey_spec.load_study(PROJECT, root).paths.items():
        need.add(rp.repo_rel if ptr in ("/corpus/text", "/evidence/receipts") else rp.repo_rel.rsplit("/", 1)[0])
    for rel in need:
        assert (root / rel).is_dir(), rel
        assert any(files for _d, _s, files in os.walk(root / rel)), rel
    assert {f"{HOME}/{f}" for f in sn.folders(unit)} - need <= {f"{HOME}/corpus"}  # it makes no folder for nothing


@pytest.mark.parametrize("unit", sn.UNITS)
def test_only_the_files_it_tells_of_are_missing_once_active(root, unit):
    _code, out, _ = new(root, unit=unit)
    doc = spec(root)
    save(root, {**doc, "status": "active"})
    findings = found(root)
    assert rules(findings) == {"file-missing", "covers-missing"}
    missing = {survey_spec.load_study(PROJECT, root).paths[f.where.split("#")[1]].declared for f in findings}
    covered = {c for g in doc["signoffs"]["gates"].values() for c in g["covers"]}
    rows = {"rows/evidence.csv", "rows/codes-position.csv"} | (set() if unit == "author" else {"rows/attribution.csv"})
    assert missing == covered | rows
    assert all(r in out for r in rows) and ("rows/attribution.csv" in out) == (unit != "author")


def test_the_author_templates_stopping_rule_can_be_met(root):
    assert new(root, unit="author")[0] == 0
    e = spec(root)["enumerations"][0]
    assert e["stopping_rule"]["kind"] == "closed-list" and e["seeds"]


def test_evidence_for_the_position_has_a_kind(root):
    assert new(root)[0] == 0
    assert spec(root)["outcomes"][0]["key"] in spec(root)["evidence"]["attribute_kinds"]


def test_a_folder_that_holds_only_empty_folders_gets_a_placeholder(root):
    (root / HOME / "tables" / "old").mkdir(parents=True)
    assert new(root)[0] == 0
    assert (root / HOME / "tables" / ".gitkeep").is_file()


def test_a_parent_team_that_makes_the_gates_unavailable_is_noted(root):
    build_ledger(root / "far", privilege={"parent_team": "/x"})
    code, out, _ = new(root, ledger="far")
    assert code == 0 and "note: the gates read UNAVAILABLE: parent_team '/x'" in out, out


def test_it_writes_nothing_in_the_ledger_and_only_under_the_project(root):
    before = tree(root)
    assert new(root)[0] == 0
    after = tree(root)
    assert {k: v for k, v in after.items() if not k.startswith(HOME + "/")} == before


def test_a_ledger_in_the_project_is_accepted(root):
    build_ledger(root / HOME / "ledger")
    assert new(root, ledger=f"{HOME}/ledger/")[0] == 0
    assert spec(root)["signoffs"]["ledger"] == f"agentteams-clearance:repo:{HOME}/ledger"


def test_files_already_there_are_kept(root):
    plan = root / HOME / "analysis" / "plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text("mine\n", encoding="utf-8")
    assert new(root)[0] == 0
    assert plan.read_text(encoding="utf-8") == "mine\n" and os.listdir(plan.parent) == ["plan.md"]


# --------------------------------------------------------------------------- the requester's three rules
def _period_table(doc):
    doc["attributes"][2]["bucketer"] = {"kind": "table", "table": "tables/place.csv"}


def _no_match(doc):
    del doc["attributes"][1]["bucketer"]["match"]


def _uncovered(doc):
    doc["signoffs"]["gates"]["S0"]["covers"].remove("tables/role.csv")


@pytest.mark.parametrize("unit", sn.UNITS)
@pytest.mark.parametrize("mutate, rule", [(_period_table, "period-bucketer"), (_no_match, "match-missing-flags"),
                                          (_uncovered, "not-covered-s0")])
def test_the_template_avoids_each_error_the_requester_met(root, unit, mutate, rule):
    assert new(root, unit=unit)[0] == 0
    doc = spec(root)
    mutate(doc)
    save(root, doc)
    assert rules(found(root)) == {rule}


def test_s0_covers_no_row_file(root):
    assert new(root)[0] == 0
    assert not [c for g in spec(root)["signoffs"]["gates"].values() for c in g["covers"] if c.startswith("rows/")]


# --------------------------------------------------------------------------- refusals write nothing
def refused(root, says, **kw):
    before, dirs = tree(root), sorted(p for p in root.rglob("*") if p.is_dir())
    code, out, _ = new(root, **kw)
    assert code == 1 and "REFUSED" in out and says in out, out
    assert tree(root) == before and sorted(p for p in root.rglob("*") if p.is_dir()) == dirs


def test_a_bad_row_file_already_there_is_refused(root):
    rows = root / HOME / "rows"
    rows.mkdir(parents=True)
    (rows / "evidence.csv").write_text("nonsense\n", encoding="utf-8")
    refused(root, "files already in the repository")


@pytest.mark.parametrize("exc", [OSError(28, "No space left on device"), sn.WriteRefused("no hard links here")])
def test_a_failed_write_leaves_nothing(root, monkeypatch, exc):
    def fail(*_a, **_k):
        raise exc
    monkeypatch.setattr(sn, "write_all", fail)
    refused(root, "nothing was left behind")


@pytest.mark.parametrize("exc", [OSError(5, "Input/output error"), sn.SurveyUsageError("cannot be read")])
def test_a_failure_after_the_write_leaves_nothing(root, monkeypatch, exc):
    def fail(*_a, **_k):
        raise exc
    monkeypatch.setattr(sn, "validate", fail)
    refused(root, "nothing was left behind")


def test_an_interrupt_after_the_write_leaves_nothing(root, monkeypatch):
    def stop(*_a, **_k):
        raise KeyboardInterrupt
    monkeypatch.setattr(sn, "validate", stop)
    before = tree(root)
    with pytest.raises(KeyboardInterrupt):
        new(root)
    assert tree(root) == before and not (root / "Projects").exists()


def test_undo_keeps_an_edit_made_meanwhile_and_says_so(root, monkeypatch):
    def edit_then_fail(*_a, **_k):
        (root / SPEC).write_text("my edit", encoding="utf-8")
        raise OSError(5, "Input/output error")
    monkeypatch.setattr(sn, "validate", edit_then_fail)
    code, out, _ = new(root)
    assert code == 1 and f"left behind: {SPEC} (changed since)" in out
    assert (root / SPEC).read_text(encoding="utf-8") == "my edit" and not (root / HOME / "rows").exists()


def test_undo_names_a_file_it_cannot_remove(root, monkeypatch):
    def fail(*_a, **_k):
        raise OSError(5, "Input/output error")
    monkeypatch.setattr(sn, "validate", fail)
    monkeypatch.setattr(sn.Path, "unlink", fail)
    code, out, _ = new(root)
    assert code == 1 and f"left behind: {SPEC} (" in out


def test_a_study_created_meanwhile_is_kept(root, monkeypatch):
    real = sn.write_all

    def race(*args, **kw):
        (root / SPEC).write_text("theirs", encoding="utf-8")
        return real(*args, **kw)
    monkeypatch.setattr(sn, "write_all", race)
    assert new(root)[0] == 1
    assert (root / SPEC).read_text(encoding="utf-8") == "theirs"


def test_a_leftover_manifest_in_the_ledger_is_named_and_kept(root):
    stale = root / "gates" / "references" / f"{PROJECT}.S0.manifest.json"
    stale.write_text("{}", encoding="utf-8")
    refused(root, "files already in the repository")
    assert stale.read_text(encoding="utf-8") == "{}"


def test_an_existing_study_is_refused(root):
    assert new(root)[0] == 0
    refused(root, "already exists")


def test_a_dangling_link_at_the_specification_is_refused(root):
    (root / HOME).mkdir(parents=True)
    (root / SPEC).symlink_to("elsewhere.json")
    refused(root, "already exists")


@pytest.mark.parametrize("link", ["Projects", HOME, f"{HOME}/rows"])
def test_a_symbolic_link_on_the_way_is_refused(root, link):
    (root / "real").mkdir()
    (root / link).parent.mkdir(parents=True, exist_ok=True)
    (root / link).symlink_to(root / "real")
    refused(root, "symbolic link")


def test_a_file_where_a_folder_goes_is_refused(root):
    (root / HOME).mkdir(parents=True)
    (root / HOME / "tables").write_text("x", encoding="utf-8")
    refused(root, "not a folder")


@pytest.mark.parametrize("ledger", ["missing", "../outside", ".git", "/etc", "a/../gates"])
def test_an_unusable_ledger_is_refused(root, ledger):
    refused(root, "ledger folder has errors", ledger=ledger)


@pytest.mark.parametrize("kw", [{"keys": {}}, {"approvers": "# none\n"}, {"log": "timestamp\n"}])
def test_an_incomplete_ledger_is_refused(root, kw):
    build_ledger(root / "bad", **kw)
    refused(root, "ledger folder has errors", ledger="bad")


def test_keys_that_differ_from_the_teams_are_refused(root):
    build_ledger(root / ".claude" / "agents", keys={"other": FAKE_PEM})
    refused(root, "ledger folder has errors")


@pytest.mark.parametrize("place", [HOME, f"{HOME}/rows", "Projects"])
def test_a_ledger_it_would_write_into_is_refused(root, place):
    build_ledger(root / place)
    refused(root, "lies in the ledger folder", ledger=place)


def test_a_second_study_with_the_same_id_is_refused(root):
    assert new(root)[0] == 0
    refused(root, "already has the id", project=f"{PROJECT}.")


def test_a_linked_study_with_the_same_id_is_refused(root):
    (root / "Projects" / "a").mkdir(parents=True)
    (root / "spec.json").write_text(json.dumps({"id": PROJECT}), encoding="utf-8")
    (root / "Projects" / "a" / "study.json").symlink_to(root / "spec.json")
    refused(root, "already has the id")


def test_a_study_whose_id_cannot_be_read_is_noted(root):
    (root / "Projects" / "a").mkdir(parents=True)
    (root / "Projects" / "a" / "study.json").write_text("{", encoding="utf-8")
    code, out, _ = new(root)
    assert code == 0 and "note: the id of the study in Projects/a could not be read" in out


# --------------------------------------------------------------------------- the bridge, and usage
def test_the_bridge_routes_survey_new_and_refuses_root(root, tmp_path):
    (root / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "claude_researchteam_bridge.sh", root / "scripts")
    shutil.copytree(SURVEY, root / "scripts" / "survey", ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    args = [PROJECT, "--unit", "work", "--ledger", "gates"]

    def call(*argv):
        return subprocess.run(["bash", str(root / "scripts" / "claude_researchteam_bridge.sh"), *argv],
                              capture_output=True, text=True, env=env, cwd=root)
    res = call("survey-new", "--root", str(tmp_path), *args)
    assert res.returncode == 2 and "--root is not accepted" in res.stderr
    res = call("survey-new", *args)
    assert res.returncode == 0 and f"wrote: {SPEC}" in res.stdout, res.stdout + res.stderr
    assert "survey-new <project> --unit passage|work|author" in call("help").stdout


@pytest.mark.parametrize("args", [
    [PROJECT], [PROJECT, "--unit", "passage"], [PROJECT, "--ledger", "gates"], ["--unit", "work", "--ledger", "gates"],
    [PROJECT, "--unit", "book", "--ledger", "gates"], ["../x", "--unit", "work", "--ledger", "gates"],
    [PROJECT, "--unit", "work", "--ledger", "/"], [PROJECT, "--unit", "work", "--ledger", "repo:gates"],
    [PROJECT, "extra", "--unit", "work", "--ledger", "gates"],
])
def test_usage_errors(root, args):
    before = tree(root)
    code, _, err = run(sn, "--root", str(root), *args)
    assert code == 2 and err and tree(root) == before
