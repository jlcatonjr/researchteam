"""13.13: an author study's frame (operator ruling, 2026-12-15). In a version 2 author study the unit is the person:
survey-rollup rolls up each registry person's own final codes, survey-frame writes one cell per registry person (and
refuses --passages and --registry), and survey-explorer projects without passages.csv. A version 1 author study
still refuses in all three. Expected outputs are worked out by hand from an invented author study built on the
example fixture."""
import json
import sys
from types import SimpleNamespace

import pytest

from survey_support import STUDY_REL, make_repo, run, rules, survey_provenance as prov, survey_spec as sp, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_cells  # noqa: E402
import survey_explorer  # noqa: E402
import survey_final  # noqa: E402
import survey_finalize  # noqa: E402
import survey_frame  # noqa: E402
import survey_rollup  # noqa: E402
sys.dont_write_bytecode = _saved

ROWS = f"{STUDY_REL}/rows"
OUT = f"{STUDY_REL}/out"
EXP = f"{STUDY_REL}/explorer"
LOG = f"{ROWS}/frame-changes.jsonl"

REGISTRY = ("person_id,display_name,identity_id,merged_from\n"
            "warden-01,Orla Vennick (invented),,\n"
            "warden-02,Tamsin Rook (invented),,\n"
            "warden-03,Ewan Salt (invented),,\n"
            "warden-04,Ida Fell (invented),,\n")
#: An author study's rows carry no unit_id (4.1). warden-01: work_date 1742 ("early"); its life_dates are not
#: reached. warden-02: its only work_date row is not established (not counted), so life_dates 1760-1812 gives 1812
#: ("late"); harbour "North Quay" -> north. warden-03: work_dates 1745 and 1790 fall in two periods and it has no
#: life_dates, so no period; duty "lamp and bell" -> lamp and bell. warden-04: no rows.
EVIDENCE = (
    "id,person_id,attribute_kind,value,tier,source_id,citation,locator,quote,url,access,via,audit,basis,reporter,"
    "unit_id,note,downgraded_from\n"
    "ev-001,warden-01,work_date,1742,quoted,src-1,Invented logbook,logbook-01#p3,the bell at slack,,,,,own,,,,\n"
    "ev-002,warden-01,life_dates,1701-1768,quoted,src-2,Invented parish roll,roll-01#p1,born in the year 1701,,,,,own,"
    ",,,\n"
    "ev-003,warden-02,harbour,North Quay,paraphrased,src-3,Invented harbour register,register-02#p4,kept the light on "
    "the north quay,,,,,reported,harbour clerk,,,\n"
    "ev-004,warden-02,life_dates,1760-1812,quoted,src-2,Invented parish roll,roll-01#p2,died in 1812,,,,,own,,,,\n"
    "ev-005,warden-02,work_date,1720,not-established,,Invented harbour register,,,,,,,,,,a date guessed from the "
    "hand; not established,\n"
    "ev-006,warden-03,duty,lamp and bell,quoted,src-4,Invented guild minutes,minutes-01#p2,to keep the lamp and the "
    "bell,,,,,own,,,,\n"
    "ev-007,warden-03,work_date,1745,quoted,src-1,Invented logbook,logbook-01#p7,in the year 1745,,,,,own,,,,\n"
    "ev-008,warden-03,work_date,1790,quoted,src-1,Invented logbook,logbook-01#p9,in the year 1790,,,,,own,,,,\n"
)
#: warden-01 agreed "for"; warden-02 disagree, adjudicated "tolerates"; warden-03 agreed NA (not on the question);
#: warden-04 agreed on the missing value NE (arose, not established).
CODES = ("unit_id,person_id,outcome,code,pass,coder,basis,reporter,evidence_ids,level,note\n"
         "warden-01,warden-01,slack_bell,for,A,coder-a (invented),own,,ev-001,,\n"
         "warden-01,warden-01,slack_bell,for,B,coder-b (invented),own,,ev-001,,\n"
         "warden-02,warden-02,slack_bell,against,A,coder-a (invented),reported,harbour clerk,ev-003,,\n"
         "warden-02,warden-02,slack_bell,tolerates,B,coder-b (invented),reported,harbour clerk,ev-003,,\n"
         "warden-03,warden-03,slack_bell,NA,A,coder-a (invented),own,,ev-006,,\n"
         "warden-03,warden-03,slack_bell,NA,B,coder-b (invented),own,,ev-006,,\n"
         "warden-04,warden-04,slack_bell,NE,A,coder-a (invented),,,,,\n"
         "warden-04,warden-04,slack_bell,NE,B,coder-b (invented),,,,,\n")
ADJUDICATIONS = ("unit_id,outcome,code,coder,basis,reporter,evidence_ids,note\n"
                 "warden-02,slack_bell,tolerates,adjudicator-c (invented),reported,harbour clerk,ev-003,the clerk's "
                 "account is hedged\n")

#: 13.13's rollup, by hand: 4.2's columns (no rollup_by, no __types), author_kind person; NA and NE give NE.
ROLLUP = (b"person_id,author_kind,slack_bell\n"
          b"warden-01,person,for\n"
          b"warden-02,person,tolerates\n"
          b"warden-03,person,NE\n"
          b"warden-04,person,NE\n")
#: 13.13's frame, by hand: one cell per registry person, unit_id and author the person_id, no rollup_by column,
#: unit_kind person. warden-03's only code is NA, so its outcome cell is empty and not-on-question drops it.
FRAME = (b'"unit_id","author","unit_kind","era","era_num","harbour","duties_lamp","duties_bell","duties_NE",'
         b'"slack_bell"\n'
         b'"warden-01","warden-01","person","early","1","NE","0","0","1","for"\n'
         b'"warden-02","warden-02","person","late","3","north","0","0","1","tolerates"\n'
         b'"warden-04","warden-04","person","NE","NE","NE","0","0","1","NE"\n')
DROPPED = (b'"unit_id","rule","reason"\n'
           b'"warden-03","not-on-question","a cell with no code says nothing on the question"\n')
#: Without not-on-question, warden-03 stays in the frame with an empty outcome cell.
WARDEN_03 = b'"warden-03","warden-03","person","NE","NE","NE","1","1","0",""\n'

CONFIG = {
    "title": "Tide-bell survey, by warden (invented)",
    "vocab": {
        "attribute_kinds": [{"id": k, "label": k, "order": n, "multi": True}
                            for n, k in enumerate(["work_date", "life_dates", "harbour", "duty", "bell_metal"])],
        "tiers": [{"id": "quoted", "label": "Quoted", "establishes": True},
                  {"id": "paraphrased", "label": "Paraphrased", "establishes": True},
                  {"id": "not-established", "label": "Not established", "establishes": False}],
        "access": [], "roles": [], "person_kinds": [{"id": "person", "label": "Person"}],
    },
    "periods": [
        {"id": "p-early", "label": "early", "order": 1, "start_year": None, "end_year": 1749, "established": True},
        {"id": "p-middle", "label": "middle", "order": 2, "start_year": 1750, "end_year": 1799, "established": True},
        {"id": "p-late", "label": "late", "order": 3, "start_year": 1800, "end_year": None, "established": True},
        {"id": "p-ne", "label": "Not established", "order": 4, "start_year": None, "end_year": None,
         "established": False},
    ],
}
#: persons.csv: registry order, kind person for everyone; warden-03 and warden-04 no year places.
PERSONS = (b'"id","kind","display_name","sort_name","aliases","period_id","period_year","year_basis"\n'
           b'"warden-01","person","Orla Vennick (invented)","","","p-early","",""\n'
           b'"warden-02","person","Tamsin Rook (invented)","","","p-late","",""\n'
           b'"warden-03","person","Ewan Salt (invented)","","","p-ne","",""\n'
           b'"warden-04","person","Ida Fell (invented)","","","p-ne","",""\n')
#: codes.csv from the rollup: an established value's evidence is the person's own final row's; NE is not
#: established and has none; no split.
EXPLORER_CODES = (
    b'"person_id","key","label","value_label","established","basis","evidence_ids","split","rollup_rule"\n'
    b'"warden-01","slack_bell","Ringing the bell at slack water","For","true","","ev-001","","max-order"\n'
    b'"warden-02","slack_bell","Ringing the bell at slack water","Tolerates","true","","ev-003","","max-order"\n'
    b'"warden-03","slack_bell","Ringing the bell at slack water","NE","false","","","","max-order"\n'
    b'"warden-04","slack_bell","Ringing the bell at slack water","NE","false","","","","max-order"\n')


def _author(s, version="2"):
    s["schema_version"] = version
    s["unit"] = {"kind": "author"}


def _repo(tmp_path, mutate=None, *, version="2", finalize=True, config=CONFIG):
    def both(s):
        _author(s, version)
        if mutate is not None:
            mutate(s)
    root = make_repo(tmp_path, both)
    rows = root / ROWS
    (rows / "attribution.csv").unlink()
    (rows / "registry.csv").write_text(REGISTRY, encoding="utf-8")
    (rows / "evidence.csv").write_text(EVIDENCE, encoding="utf-8")
    (rows / "codes-slack_bell.csv").write_text(CODES, encoding="utf-8")
    (rows / "adjudications-slack_bell.csv").write_text(ADJUDICATIONS, encoding="utf-8")
    (root / OUT).mkdir()
    (root / EXP).mkdir()
    if config is not None:
        (root / EXP / "explorer.json").write_text(json.dumps(config, indent=1) + "\n", encoding="utf-8")
    if finalize:
        code, out, _ = run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")
        assert code == 0, out
    return root


def _rollup(root):
    return run(survey_rollup, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/rollup.csv")


CHANGE = ("--change-id", "fc-1", "--date", "2026-12-15", "--reason", "the first frame", "--results-seen", "no")


def _frame(root, *more):
    return run(survey_frame, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/frame.csv", *more)


def _project(root):
    return run(survey_explorer, "--root", str(root), "tidebell", "out/final.csv", "--rollup", "out/rollup.csv",
               "--out", "explorer")


def _refused(module_run, root, needle=""):
    before = tree(root)
    code, out, _ = module_run()
    assert code == 1 and "REFUSED" in out and needle in out, out
    assert tree(root) == before
    return out


# --------------------------------------------------------------------------- the validator (13.13)
@pytest.mark.parametrize("key,value", [
    ("attribution", {"file": "rows/attribution.csv", "statuses": ["firm"], "counted_statuses": ["firm"]}),
    ("passage_attributes", [{"key": "genre", "label": "Genre", "levels": [{"code": "letter", "label": "Letter"}]}]),
    ("rollup_by", ["genre"]),
    ("rollup_types", "genre"),
    ("exclude_from_rollup", {"genre": ["draft"]}),
])
def test_the_validator_refuses_attribution_keys_in_an_author_study(tmp_path, key, value):
    root = _repo(tmp_path, lambda s: s["unit"].__setitem__(key, value), finalize=False)
    study = sp.load_study("tidebell", root)
    found = [f for f in study.findings if f.rule == "author-unit-key"]
    assert len(found) == 1 and found[0].where.endswith(f"#/unit/{key}") and "13.13" in found[0].message


def test_a_version_1_author_study_is_not_checked_for_those_keys(tmp_path):
    root = _repo(tmp_path, lambda s: s["unit"].__setitem__("rollup_types", "genre"), version="1", finalize=False)
    assert "author-unit-key" not in rules(sp.load_study("tidebell", root).findings)


def test_a_clean_version_2_author_study_validates(tmp_path):
    root = _repo(tmp_path, finalize=False)
    assert sp.load_study("tidebell", root).findings == []


# --------------------------------------------------------------------------- the rollup (13.13, 4.2)
def test_the_author_rollup(tmp_path):
    root = _repo(tmp_path)
    code, out, _ = _rollup(root)
    assert code == 0, out
    assert (root / OUT / "rollup.csv").read_bytes() == ROLLUP
    assert "4 row(s); 0 registry person(s) left out" in out
    doc = json.loads((root / OUT / "rollup.csv.provenance.json").read_bytes())
    assert doc["tool"] == "survey-rollup" and list(doc["gates"]) == ["S5"]
    assert prov.check_current(root, f"{OUT}/rollup.csv.provenance.json").built


def test_a_person_with_no_final_row_is_left_out_and_counted():
    spec = {"unit": {"kind": "author"}, "outcomes": [{
        "key": "slack_bell", "source": {"kind": "codes"}, "rollup": "max-order", "na_codes": ["NA"],
        "levels": [{"code": "against", "order": 1}, {"code": "for", "order": 2}]}]}
    final = [{"unit_id": "a", "outcome": "slack_bell", "code": "for", "pass": "final"},
             {"unit_id": "b", "outcome": "slack_bell", "code": "NA", "pass": "final"}]
    rolled = survey_final.roll_up_persons(SimpleNamespace(spec=spec), final, ["c", "b", "a"])
    assert rolled.findings == [] and rolled.left_out == 1
    assert rolled.rows == [{"person_id": "a", "author_kind": "person", "slack_bell": "for"},
                           {"person_id": "b", "author_kind": "person", "slack_bell": "NE"}]


def test_a_final_code_outside_the_outcome_is_refused_by_the_rollup():
    spec = {"unit": {"kind": "author"}, "outcomes": [{
        "key": "slack_bell", "source": {"kind": "codes"}, "rollup": "max-order", "na_codes": ["NA"],
        "levels": [{"code": "against", "order": 1}, {"code": "for", "order": 2}]}]}
    final = [{"unit_id": "a", "outcome": "slack_bell", "code": "perhaps", "pass": "final"}]
    rolled = survey_final.roll_up_persons(SimpleNamespace(spec=spec), final, ["a"])
    assert [f.rule for f in rolled.findings] == ["rollup-code"] and "perhaps" in rolled.findings[0].message


# --------------------------------------------------------------------------- the frame (13.13, 4.7)
def test_a_final_code_outside_the_outcome_is_refused_by_the_author_frame(tmp_path):
    root = _repo(tmp_path, finalize=False)
    spec = sp.load_study("tidebell", root).spec
    final = [{"unit_id": "warden-01", "outcome": "slack_bell", "code": "perhaps", "pass": "final"}]
    built = survey_cells.build_persons(spec, final, ["warden-01"], [], {"harbour": [], "duties": []})
    assert [f.rule for f in built.findings] == ["frame-code"] and "warden-01" in built.findings[0].where


def test_a_merged_ids_rows_count_for_its_person_in_the_author_frame(tmp_path):
    """Ruling D in an author study: warden-05 is merged into warden-03 by a recorded override; the registry lists it
    in warden-03's merged_from. warden-03's own work_dates fall in two periods, so life_dates decides, and warden-05's
    row (1700-1745) places warden-03 in "early". Without not-on-question warden-03 stays in the frame."""
    root = _repo(tmp_path, lambda s: s["frame_rules"].__setitem__("exclude", []), finalize=False)
    rows = root / ROWS
    (rows / "overrides.csv").write_text("alias_id,target_id,decision,decided_by,reason\n"
                                        "warden-05,warden-03,merge,operator (invented),one keeper\n", encoding="utf-8")
    reg = rows / "registry.csv"
    reg.write_bytes(reg.read_bytes().replace(b"Ewan Salt (invented),,\n", b"Ewan Salt (invented),,warden-05\n"))
    ev = rows / "evidence.csv"
    ev.write_bytes(ev.read_bytes() + b"ev-009,warden-05,life_dates,1700-1745,quoted,src-2,Invented parish roll,"
                   b"roll-01#p5,buried in 1745,,,,,own,,,,\n")
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")[0] == 0
    code, out, _ = _frame(root, *CHANGE)
    assert code == 0, out
    assert b'"warden-03","warden-03","person","early","1","NE","1","1","0",""\n' in \
        (root / OUT / "frame.csv").read_bytes()
    assert b"warden-05" not in (root / OUT / "frame.csv").read_bytes()
    doc = json.loads((root / OUT / "frame.csv.provenance.json").read_bytes())
    assert f"{ROWS}/overrides.csv" in [e["path"] for e in doc["inputs"] if e["sha256"]]



def test_the_author_frame_and_its_dropped_list(tmp_path):
    root = _repo(tmp_path)
    code, out, _ = _frame(root, *CHANGE)
    assert code == 0, out
    assert (root / OUT / "frame.csv").read_bytes() == FRAME
    assert (root / OUT / "frame.dropped.csv").read_bytes() == DROPPED
    assert not (root / OUT / "passages.csv").exists()
    assert "passage list" not in out and "frame: 3 cell(s); dropped: 1 cell(s)" in out
    entry = json.loads((root / LOG).read_text(encoding="utf-8").splitlines()[-1])
    assert entry["units"] == ["warden-01", "warden-02", "warden-04"]
    for name in ("frame.csv", "frame.dropped.csv"):
        doc = json.loads((root / OUT / f"{name}.provenance.json").read_bytes())
        assert doc["tool"] == "survey-frame" and list(doc["gates"]) == ["S5", "S6"]
        assert prov.check_current(root, f"{OUT}/{name}.provenance.json").built
    # A second run, the log ending with this frame's entry, changes nothing.
    before = tree(root)
    code, out, _ = _frame(root)
    assert code == 0 and tree(root) == before, out


def test_without_not_on_question_the_cell_stays_with_an_empty_outcome(tmp_path):
    root = _repo(tmp_path, lambda s: s["frame_rules"].__setitem__("exclude", []))
    code, out, _ = _frame(root, *CHANGE)
    assert code == 0, out
    lines = FRAME.splitlines(keepends=True)
    assert (root / OUT / "frame.csv").read_bytes() == b"".join(lines[:3] + [WARDEN_03] + lines[3:])
    assert not (root / OUT / "frame.dropped.csv").exists()


@pytest.mark.parametrize("flags", [("--passages", "out/passages.csv"), ("--registry", "out/r.jsonl"),
                                   ("--passages", "out/passages.csv", "--registry", "out/r.jsonl")])
def test_passages_and_registry_are_refused_in_an_author_study(tmp_path, flags):
    root = _repo(tmp_path)
    out = _refused(lambda: _frame(root, *flags, *CHANGE), root, needle="[frame-author-outputs]")
    assert "author study" in out


def test_an_exclusion_rule_other_than_not_on_question_is_refused(tmp_path):
    def rule(s):
        s["frame_rules"]["exclude"].append({"rule": "unit-ids", "values": ["warden-04"], "reason": "invented"})
    root = _repo(tmp_path, rule)
    _refused(lambda: _frame(root, *CHANGE), root, needle="[frame-exclude-rule]")


# --------------------------------------------------------------------------- the explorer (13.13, section 9)
def test_the_author_projection_writes_no_passages(tmp_path):
    root = _repo(tmp_path, config=dict(CONFIG, attribution_map={"firm": "secure"}))
    assert _rollup(root)[0] == 0
    code, out, _ = _project(root)
    assert code == 0, out
    assert (root / EXP / "persons.csv").read_bytes() == PERSONS
    assert (root / EXP / "codes.csv").read_bytes() == EXPLORER_CODES
    assert not (root / EXP / "passages.csv").exists()
    evidence = (root / EXP / "evidence.csv").read_bytes().splitlines()
    assert evidence[0].endswith(b'"note","counted","not_counted_reason"') and b'"attribution"' not in evidence[0]
    assert len(evidence) == 9 and all(line.endswith(b',"",""') for line in evidence[1:])


def test_a_stale_passages_file_is_refused_in_an_author_study(tmp_path):
    root = _repo(tmp_path)
    assert _rollup(root)[0] == 0
    (root / EXP / "passages.csv").write_text("stale\n", encoding="utf-8")
    _refused(lambda: _project(root), root, needle="[explorer-passages-stale]")


# --------------------------------------------------------------------------- a version 1 author study still refuses
def _v1(tmp_path, version="1"):
    def author(s):
        s["schema_version"] = version
        s["unit"] = {"kind": "author"}
        s["frame_rules"]["exclude"] = []
    root = make_repo(tmp_path, author)
    (root / OUT).mkdir()
    (root / EXP).mkdir()
    return root


def test_a_version_1_author_study_refuses_the_rollup(tmp_path):
    root = _v1(tmp_path)
    _refused(lambda: _rollup(root), root, needle="this is an author study")


def test_a_version_1_author_study_refuses_the_frame(tmp_path):
    root = _v1(tmp_path)
    _refused(lambda: _frame(root, "--passages", "out/passages.csv"), root,
             needle="author study's frame is not part of version 1")


def test_a_version_1_author_study_refuses_the_projection(tmp_path):
    root = _v1(tmp_path)
    _refused(lambda: _project(root), root, needle="this is an author study")


def test_a_version_1_author_study_without_passages_is_a_usage_error(tmp_path):
    root = _v1(tmp_path)
    before = tree(root)
    code, _out, err = _frame(root)
    assert code == 2 and "usage" in err and tree(root) == before


@pytest.mark.parametrize("stage", ["rollup", "frame", "explorer"])
def test_a_version_0_author_study_still_refuses(tmp_path, stage):
    root = _v1(tmp_path, version="0")
    assert sp.load_study("tidebell", root).findings == []
    calls = {"rollup": (lambda: _rollup(root), "this is an author study"),
             "frame": (lambda: _frame(root, "--passages", "out/passages.csv"),
                       "author study's frame is not part of version 1"),
             "explorer": (lambda: _project(root), "this is an author study")}
    call, needle = calls[stage]
    _refused(call, root, needle=needle)
