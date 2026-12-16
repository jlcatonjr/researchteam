"""survey-basis: own words against reported, by reporter (design note docs/design/survey-basis-tally.design-note.md,
sections 2, 3 and 8; operator rulings Q1a to Q5a). Every repository is built from the invented study in a temporary
folder; every row, person and reporter below is invented."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from survey_support import ROOT, STUDY_REL, SURVEY, make_repo, run, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_basis as sb  # noqa: E402
sys.dont_write_bytecode = _saved

HEADER = ("id,person_id,attribute_kind,value,tier,source_id,citation,locator,quote,url,access,via,audit,basis,"
          "reporter,unit_id,note,downgraded_from\n")


def row(rid, person, kind, value, tier, basis, reporter, unit, quote="a quoted line", note=""):
    if tier == "not-established":
        return f"{rid},{person},{kind},,{tier},,,,,,,,,,,{unit},{note or 'searched; nothing'},\n"
    return (f"{rid},{person},{kind},{value},{tier},src-{rid},Invented source,logbook-01#p1,{quote},,,,,{basis},"
            f"{reporter},{unit},{note},\n")


def harbour_outcome(spec):
    spec["outcomes"].append({"key": "home_harbour", "label": "Home harbour", "source": {
        "kind": "evidence-attribute", "attribute": "harbour"}, "scale": "nominal",
        "levels": [{"code": "north", "label": "North"}, {"code": "south", "label": "South"}], "rollup": "none"})


def write_evidence(root, rows):
    """The example's own rows (ev-001 to ev-005, which its codes files cite) and then *rows*."""
    path = root / STUDY_REL / "rows" / "evidence.csv"
    path.write_text(path.read_text(encoding="utf-8") + "".join(rows), encoding="utf-8")


#: With the example's own rows (ev-003: harbour, reported by "harbour clerk"; ev-004: bell_metal, not-established):
#: bell_metal: 4 counted rows (1 own; reported: clerk-a 2, clerk-b 1); b5 and ev-004 (not-established) left out.
#: harbour: 4 counted rows (2 own; reported: clerk-a 1, harbour clerk 1); duty rows (another attribute) left out.
BASE = [
    row("b1", "warden-01", "bell_metal", "bronze", "quoted", "own", "", "p-001"),
    row("b2", "warden-01", "bell_metal", "bronze", "paraphrased", "reported", "clerk-a", "p-001"),
    row("b3", "warden-02", "bell_metal", "iron", "quoted", "reported", "clerk-a", "p-002"),
    row("b4", "warden-02", "bell_metal", "iron", "quoted", "reported", "clerk-b", "warden-02"),
    row("b5", "warden-02", "bell_metal", "", "not-established", "", "", "warden-02"),
    row("h1", "warden-01", "harbour", "North Quay", "quoted", "own", "", "p-001"),
    row("h2", "warden-02", "harbour", "North Quay", "quoted", "own", "", "p-002"),
    row("h3", "warden-02", "harbour", "South Quay", "paraphrased", "reported", "clerk-a", "warden-02"),
    row("d1", "guild-01", "duty", "lamp", "quoted", "reported", "clerk-z", "p-003"),
]


def repo(tmp_path, rows=BASE, mutate=harbour_outcome):
    root = make_repo(tmp_path, mutate)
    write_evidence(root, rows)
    return root


def basis(root, *args):
    return run(sb, "--root", str(root), "tidebell", *args)


def out_doc(root, name="basis.json"):
    return json.loads((root / STUDY_REL / name).read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- counts
def test_counts_by_basis_and_reporter_equal_hand_counts(tmp_path):
    root = repo(tmp_path)
    code, out, err = basis(root, "--out", "basis.json")
    assert code == 0, out + err
    doc = out_doc(root)
    by = {t["outcome"]: t for t in doc["outcomes"]}
    assert set(by) == {"bell_metal", "home_harbour"}
    bm = by["bell_metal"]
    assert bm["rows"] == 4 and bm["basis"] == {"own": 1, "reported": 3}
    assert [(r["reporter"], r["rows"], r["share"]) for r in bm["reporters"]] == [("clerk-a", 2, 0.5),
                                                                              ("clerk-b", 1, 0.25)]
    hb = by["home_harbour"]
    assert hb["rows"] == 4 and hb["basis"] == {"own": 2, "reported": 2}
    assert [(r["reporter"], r["rows"]) for r in hb["reporters"]] == [("clerk-a", 1), ("harbour clerk", 1)]
    assert doc["share_of"] == "all counted rows of the outcome" and doc["max_share"] is None
    assert "share: of all counted rows of the outcome" in out
    assert "reporter clerk-a: 2 of 4" in out


def test_non_counted_tier_and_other_attributes_are_left_out(tmp_path):
    root = repo(tmp_path)
    code, out, _ = basis(root, "--out", "basis.json")
    assert code == 0
    doc = out_doc(root)
    assert sum(t["rows"] for t in doc["outcomes"]) == 8  # b5, ev-004 (not-established) and d1, ev-005 (duty) are not counted
    assert "clerk-z" not in out and all(r["reporter"] != "clerk-z" for t in doc["outcomes"] for r in t["reporters"])


# --------------------------------------------------------------------------- evidence checks first
def test_a_reported_row_without_reporter_is_refused_before_any_tally(tmp_path):
    rows = BASE + [row("b6", "warden-01", "bell_metal", "bronze", "quoted", "reported", "", "p-001")]
    root = repo(tmp_path, rows)
    before = tree(root)
    code, out, _ = basis(root, "--out", "basis.json")
    assert code == 1
    assert "[reported-reporter]" in out
    assert "REFUSED: the evidence file fails its checks (1 findings); run survey-validate" in out
    assert "counted row(s)" not in out
    assert tree(root) == before


def test_legacy_listed_counted_basis_exception_is_tallied_and_counted_apart(tmp_path):
    def legacy(spec):
        harbour_outcome(spec)
        spec["status"] = "legacy"
        spec["evidence"]["legacy_exceptions"] = "rows/exceptions.csv"
        spec["signoffs"]["gates"]["S0"]["covers"].append("rows/exceptions.csv")
    rows = BASE + [row("b6", "warden-01", "bell_metal", "bronze", "quoted", "", "", "p-001")]
    root = repo(tmp_path, rows, legacy)
    (root / STUDY_REL / "rows" / "exceptions.csv").write_text("id,rule\nb6,counted-basis\n", encoding="utf-8")
    code, out, err = basis(root, "--out", "basis.json")
    assert code == 0, out + err
    bm = {t["outcome"]: t for t in out_doc(root)["outcomes"]}["bell_metal"]
    assert bm["rows"] == 5 and bm["basis"] == {"": 1, "own": 1, "reported": 3} and bm["legacy_exceptions"] == 1
    assert out_doc(root)["provenance"]["legacy_exceptions"] == 1
    assert "legacy exceptions: 1" in out


# --------------------------------------------------------------------------- the threshold
def test_a_share_above_max_share_warns_and_exits_zero(tmp_path):
    root = repo(tmp_path)  # clerk-b holds 1 of 4 bell_metal rows: 0.25
    code, out, _ = basis(root, "--max-share", "0.2")
    assert code == 0
    assert "WARN: dominant reporter clerk-b in bell_metal" in out


def test_a_share_of_exactly_max_share_does_not_warn(tmp_path):
    rows = [r for r in BASE if not r.startswith(("b2", "b3"))] + [
        row(f"o{i}", "warden-01", "bell_metal", "bronze", "quoted", "own", "", "p-001") for i in range(3)]
    root = repo(tmp_path, rows)  # bell_metal: b1, b4 (clerk-b), o0-o2 -> clerk-b holds 1 of 5 = 0.2
    code, out, _ = basis(root, "--max-share", "0.2")
    assert code == 0 and "reporter clerk-b: 1 of 5" in out
    assert "WARN: dominant reporter clerk-b in bell_metal" not in out


def test_without_max_share_no_warning_line(tmp_path):
    root = repo(tmp_path)
    code, out, _ = basis(root)
    assert code == 0 and "WARN" not in out and "no share is judged" in out


@pytest.mark.parametrize("value", ["1.5", "abc", "-0.1", "nan"])
def test_a_bad_max_share_is_a_usage_error_and_writes_nothing(tmp_path, value):
    root = repo(tmp_path)
    before = tree(root)
    code, out, err = basis(root, "--max-share", value, "--out", "basis.json")
    assert code == 2 and "error: --max-share is a number from 0 to 1" in err and out == ""
    assert tree(root) == before


# --------------------------------------------------------------------------- --out
def test_out_is_byte_identical_on_a_second_run_and_records_its_inputs(tmp_path):
    root = repo(tmp_path)
    assert basis(root, "--out", "basis.json")[0] == 0
    first = (root / STUDY_REL / "basis.json").read_bytes()
    code, out, _ = basis(root, "--out", "basis.json")
    assert code == 0 and "unchanged:" in out
    assert (root / STUDY_REL / "basis.json").read_bytes() == first
    prov = out_doc(root)["provenance"]
    paths = [i["path"] for i in prov["inputs"]]
    assert paths[0] == f"{STUDY_REL}/study.json" and f"{STUDY_REL}/rows/evidence.csv" in paths
    assert prov["tool"] == "survey-basis" and prov["output"] == f"{STUDY_REL}/basis.json"
    assert not (root / STUDY_REL / "basis.json.provenance.json").exists()


def test_out_with_other_bytes_is_refused(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "basis.json").write_text("{}\n", encoding="utf-8")
    before = tree(root)
    code, out, _ = basis(root, "--out", "basis.json")
    assert code == 1 and "exists with other bytes" in out
    assert tree(root) == before


def test_out_outside_the_study_folder_is_refused(tmp_path):
    root = repo(tmp_path)
    before = tree(root)
    code, out, _ = basis(root, "--out", "repo:elsewhere.json")
    assert code == 1 and "outside the study's folder" in out
    assert tree(root) == before


@pytest.mark.parametrize("out, message", [
    ("a//basis.json", "a//basis.json is not an allowed path"),
    ("../basis.json", "../basis.json is outside the repository"),
    ("repo:basis.json", "repo:basis.json is outside the study's folder, or is reached through a symbolic link"),
    ("link/basis.json", "link/basis.json is outside the study's folder, or is reached through a symbolic link"),
])
def test_an_out_path_is_refused_for_what_is_wrong_with_it(tmp_path, out, message):
    root = repo(tmp_path)
    (root / STUDY_REL / "link").symlink_to(root / STUDY_REL / "tables")  # a link that stays inside the study
    before = tree(root)
    code, printed, _ = basis(root, "--out", out)
    assert code == 1 and f"REFUSED: {message}\n" in printed
    assert tree(root) == before


# --------------------------------------------------------------------------- other refusals
def test_a_study_with_no_evidence_attribute_outcome_is_refused(tmp_path):
    def codes_only(spec):
        spec["outcomes"] = [o for o in spec["outcomes"] if o["source"]["kind"] != "evidence-attribute"]
    root = repo(tmp_path, mutate=codes_only)
    code, out, _ = basis(root)
    assert code == 1 and "REFUSED: no outcome has an evidence-attribute source; nothing to tally" in out


def test_a_plugin_evidence_format_is_refused(tmp_path):
    def plugin(spec):
        harbour_outcome(spec)
        spec["evidence"]["format"] = "plugin"
        spec["evidence"]["reader"] = {"file": "rules/forbidden.txt", "attr": "read", "version": "1"}
    root = make_repo(tmp_path, plugin)
    before = tree(root)
    code, out, _ = basis(root)
    assert code == 1 and 'REFUSED: evidence format "plugin"' in out
    assert tree(root) == before


def test_out_not_json_is_refused(tmp_path):
    root = repo(tmp_path)
    before = tree(root)
    code, out, _ = basis(root, "--out", "basis.txt")
    assert code == 1 and "is not a .json file" in out
    assert tree(root) == before


def test_a_missing_evidence_file_is_refused(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "rows" / "evidence.csv").unlink()
    code, out, _ = basis(root)
    assert code == 1 and "REFUSED:" in out and "counted row(s)" not in out


def test_a_malformed_spec_is_refused(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "study.json").write_text("{not json", encoding="utf-8")
    code, out, _ = basis(root)
    assert code == 1 and "malformed; run survey-validate" in out


# --------------------------------------------------------------------------- the bridge
def test_the_bridge_routes_survey_basis_and_refuses_root(tmp_path):
    root = repo(tmp_path)
    (root / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "claude_researchteam_bridge.sh", root / "scripts")
    shutil.copytree(SURVEY, root / "scripts" / "survey", ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    bridge = ["bash", str(root / "scripts" / "claude_researchteam_bridge.sh")]
    res = subprocess.run([*bridge, "survey-basis", "tidebell"], capture_output=True, text=True, env=env, cwd=root)
    assert res.returncode == 0 and "bell_metal (bell_metal): 4 counted row(s)" in res.stdout, res.stdout + res.stderr
    res = subprocess.run([*bridge, "survey-basis", "--root", str(tmp_path), "tidebell"], capture_output=True,
                         text=True, env=env, cwd=root)
    assert res.returncode == 2 and "--root is not accepted" in res.stderr
    help_ = subprocess.run([*bridge, "help"], capture_output=True, text=True, env=env, cwd=root)
    assert "survey-basis <project>" in help_.stdout
