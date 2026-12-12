"""Step E: survey-explorer, the projection of a passage or work study's rows to the bibliography explorer's input
tables at explorer contract 1.1 (survey contract section 9; explorer contract section 3). Expected outputs are worked
out by hand from the invented study; the end-to-end test hands them to the explorer's own exporter."""
import json
import sys

import pytest

from survey_support import EXAMPLE, ROOT, STUDY_REL, edit_spec, make_repo, run, survey_provenance as prov, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_explorer  # noqa: E402
import survey_finalize  # noqa: E402
import survey_rollup  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
import build_bibliography_explorer as exporter  # noqa: E402
sys.dont_write_bytecode = _saved

ROWS = f"{STUDY_REL}/rows"
OUT = f"{STUDY_REL}/out"
EXP = f"{STUDY_REL}/explorer"

#: The project's own explorer.json for the invented study: its tiers agree with counted_tiers, its periods carry the
#: survey's labels and years (cuts 1750, 1800), with one unestablished bin.
CONFIG = {
    "title": "Tide-bell survey (invented)",
    "vocab": {
        "attribute_kinds": [{"id": k, "label": k, "order": n, "multi": True}
                            for n, k in enumerate(["work_date", "life_dates", "harbour", "duty", "bell_metal"])],
        "tiers": [{"id": "quoted", "label": "Quoted", "establishes": True},
                  {"id": "paraphrased", "label": "Paraphrased", "establishes": True},
                  {"id": "not-established", "label": "Not established", "establishes": False}],
        "access": [], "roles": [],
        "person_kinds": [{"id": "person", "label": "Person"}, {"id": "guild", "label": "Guild"}],
    },
    "periods": [
        {"id": "p-early", "label": "early", "order": 1, "start_year": None, "end_year": 1749, "established": True},
        {"id": "p-middle", "label": "middle", "order": 2, "start_year": 1750, "end_year": 1799, "established": True},
        {"id": "p-late", "label": "late", "order": 3, "start_year": 1800, "end_year": None, "established": True},
        {"id": "p-ne", "label": "Not established", "order": 4, "start_year": None, "end_year": None,
         "established": False},
    ],
}
WORKS = ("source_id,title,date,locator\n"
         "src-1,Invented logbook,,\nsrc-2,Invented parish roll,,\nsrc-3,Invented harbour register,,\n"
         "src-4,Invented guild minutes,,\n")

#: By hand. warden-01: p-001 counted, ev-001's work_date 1742 is in "early". warden-02: no work_date, no life_dates:
#: the unestablished bin. guild-01: p-003 "doubtful", no counted passage, no life_dates: the unestablished bin; its
#: kind "guild" from the attribution file. Registry order.
PERSONS = (b'"id","kind","display_name","sort_name","aliases","period_id","period_year","year_basis"\n'
           b'"guild-01","guild","Guild of Lamp-Wardens (invented)","","","p-ne","",""\n'
           b'"warden-01","person","Orla Vennick (invented)","","","p-early","",""\n'
           b'"warden-02","person","Tamsin Rook (invented)","","","p-ne","",""\n')
#: The thirteen columns, then basis, reporter, note; unit_id and downgraded_from dropped; ev-004 given a value and a
#: citation by the test (_explorable), since the explorer requires both.
EVIDENCE = (b'"id","person_id","attribute_kind","value","tier","source_id","citation","locator","quote","url",'
            b'"access","via","audit","basis","reporter","note"\n'
            b'"ev-001","warden-01","work_date","1742","quoted","src-1","Invented logbook","logbook-01#p3",'
            b'"the bell at slack","","","","","own","",""\n'
            b'"ev-002","warden-01","life_dates","1701-1768","quoted","src-2","Invented parish roll","roll-01#p1",'
            b'"born in the year 1701","","","","","own","",""\n'
            b'"ev-003","warden-02","harbour","North Quay","paraphrased","src-3","Invented harbour register",'
            b'"register-02#p4","kept the light on the north quay","","","","","reported","harbour clerk",""\n'
            b'"ev-004","warden-02","bell_metal","not found","not-established","","Invented harbour register","","",'
            b'"","","","","","","searched the invented register; nothing on the metal"\n'
            b'"ev-005","guild-01","duty","lamp and bell","quoted","src-4","Invented guild minutes","minutes-01#p2",'
            b'"to keep the lamp and the bell","","","","","own","",""\n')
#: The rollup without rollup_by: warden-01 "for" (p-001, ev-001), warden-02 "tolerates" (p-002, ev-003); guild-01 is
#: left out (no counted unit). slack_bell__types has no explorer column.
CODES = (b'"person_id","key","label","value_label","established","basis","evidence_ids"\n'
         b'"warden-01","slack_bell","Ringing the bell at slack water","For","true","","ev-001"\n'
         b'"warden-02","slack_bell","Ringing the bell at slack water","Tolerates","true","","ev-003"\n')


def _no_split(s):
    del s["unit"]["rollup_by"]


def _explorable(root):
    path = root / ROWS / "evidence.csv"
    path.write_bytes(path.read_bytes().replace(b"ev-004,warden-02,bell_metal,,not-established,,,",
                                               b"ev-004,warden-02,bell_metal,not found,not-established,,"
                                               b"Invented harbour register,"))


def _repo(tmp_path, mutate=None, *, config=CONFIG, explorable=True, rollup=True, rows=None):
    def both(s):
        _no_split(s)
        if mutate is not None:
            mutate(s)
    root = make_repo(tmp_path, both)
    (root / OUT).mkdir()
    (root / EXP).mkdir()
    if explorable:
        _explorable(root)
    if rows is not None:
        rows(root)
    if config is not None:
        (root / EXP / "explorer.json").write_text(json.dumps(config, indent=1) + "\n", encoding="utf-8")
    (root / EXP / "works.csv").write_text(WORKS, encoding="utf-8")
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")[0] == 0
    if rollup:
        code, out, _ = run(survey_rollup, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/rollup.csv")
        assert code == 0, out
    return root


def _project(root, final="out/final.csv", rollup="out/rollup.csv", out="explorer"):
    return run(survey_explorer, "--root", str(root), "tidebell", final, "--rollup", rollup, "--out", out)


def _refused(root, *args, needle=""):
    before = tree(root)
    code, out, _ = _project(root, *args)
    assert code == 1 and "REFUSED" in out and needle in out, out
    assert tree(root) == before
    return out


# --------------------------------------------------------------------------- the invented study
def test_the_invented_studys_tables(tmp_path):
    root = _repo(tmp_path)
    code, out, _ = _project(root)
    assert code == 0, out
    assert (root / EXP / "persons.csv").read_bytes() == PERSONS
    assert (root / EXP / "evidence.csv").read_bytes() == EVIDENCE
    assert (root / EXP / "codes.csv").read_bytes() == CODES
    assert "3 person(s), 5 evidence row(s), 2 code(s)" in out


def test_end_to_end_the_explorer_exporter_accepts_the_tables(tmp_path):
    root = _repo(tmp_path)
    assert _project(root)[0] == 0
    doc, x, _made = exporter.build(root / EXP)
    assert x.errors == [] and doc is not None
    assert doc["schema_version"] == "1.2"
    persons = {p["id"]: p for p in doc["persons"]}
    assert persons["warden-01"]["period"] == {"id": "p-early"}
    assert [c["value_label"] for c in persons["warden-02"]["codes"]] == ["Tolerates"]
    ev3 = next(e for e in doc["evidence"] if e["id"] == "ev-003")
    assert ev3["basis"] == "reported" and ev3["reporter"] == "harbour clerk"
    out = root / "explorer-data.json"
    assert exporter.main([str(root / EXP), "--out", str(out), "--report", str(root / "report.txt")]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["meta"]["counts"]["evidence"] == 5


def test_the_records(tmp_path):
    root = _repo(tmp_path)
    _project(root)
    for name in ("persons.csv", "evidence.csv", "codes.csv"):
        rec = f"{EXP}/{name}.provenance.json"
        doc = json.loads((root / rec).read_bytes())
        assert prov.check_record_shape(doc, "r") == [] and doc["tool"] == "survey-explorer"
        assert list(doc["gates"]) == ["S5"] and doc["plugins"] == [] and doc["legacy_exceptions"] == 0
        paths = [e["path"] for e in doc["inputs"]]
        assert paths[:3] == [f"{STUDY_REL}/study.json", f"{OUT}/final.csv", f"{OUT}/final.csv.provenance.json"]
        assert paths[-3:] == [f"{OUT}/rollup.csv", f"{OUT}/rollup.csv.provenance.json", f"{EXP}/explorer.json"]
        assert prov.check_current(root, rec).built


def test_byte_stable_and_unchanged_twice(tmp_path):
    a, b = _repo(tmp_path / "a"), _repo(tmp_path / "b")
    assert _project(a)[0] == 0 and _project(b)[0] == 0
    for name in ("persons.csv", "evidence.csv", "codes.csv"):
        assert (a / EXP / name).read_bytes() == (b / EXP / name).read_bytes()
        assert (a / EXP / f"{name}.provenance.json").read_bytes() == (b / EXP / f"{name}.provenance.json").read_bytes()
    before = tree(a)
    code, out, _ = _project(a)
    assert code == 0 and out.startswith("unchanged:") and tree(a) == before


def test_downgraded_from_is_appended_to_audit(tmp_path):
    """Section 9, lines 969-970: labelled as such, after the row's own audit text."""
    def setup(root):
        path = root / ROWS / "evidence.csv"
        data = path.read_bytes()
        data = data.replace(b"ev-002,warden-01,life_dates,1701-1768,quoted,src-2,Invented parish roll,roll-01#p1,"
                            b"born in the year 1701,,,,,own,,warden-01,,",
                            b"ev-002,warden-01,life_dates,1701-1768,quoted,src-2,Invented parish roll,roll-01#p1,"
                            b"born in the year 1701,,,,checked twice,own,,warden-01,,1701-1770 quoted")
        path.write_bytes(data)
    root = make_repo(tmp_path, _no_split)
    (root / OUT).mkdir()
    (root / EXP).mkdir()
    _explorable(root)
    setup(root)
    (root / EXP / "explorer.json").write_text(json.dumps(CONFIG), encoding="utf-8")
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")[0] == 0
    assert run(survey_rollup, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/rollup.csv")[0] == 0
    assert _project(root)[0] == 0
    assert b'"checked twice; downgraded from: 1701-1770 quoted"' in (root / EXP / "evidence.csv").read_bytes()


def test_project_evidence_reads_a_merged_id_as_its_person():
    rows = [(2, {c: "" for c in survey_explorer.EVIDENCE_COLUMNS} | {"id": "e1", "person_id": "alias-1",
                                                                     "value": "v", "citation": "c",
                                                                     "downgraded_from": "x"})]
    out, findings = survey_explorer.project_evidence(rows, {"alias-1": "warden-01"})
    assert findings == [] and out[0]["person_id"] == "warden-01" and out[0]["audit"] == "downgraded from: x"
    assert "unit_id" not in out[0] and "downgraded_from" not in out[0]


def _not_established(root):
    """warden-02's passage coded NA by both coders, without an adjudication: its rollup is the missing value."""
    rows = root / ROWS
    codes = (rows / "codes-slack_bell.csv").read_bytes()
    for before in (b"p-002,warden-02,slack_bell,against,A", b"p-002,warden-02,slack_bell,tolerates,B"):
        codes = codes.replace(before, before.replace(b"against", b"NA").replace(b"tolerates", b"NA"))
    (rows / "codes-slack_bell.csv").write_bytes(codes)
    adj = rows / "adjudications-slack_bell.csv"
    adj.write_bytes(b"".join(line for line in adj.read_bytes().splitlines(keepends=True)
                             if not line.startswith(b"p-002,")))


def test_an_unestablished_code_is_written_with_established_false(tmp_path):
    """The rollup's missing value (NE) is a code row with established false and no evidence ids."""
    root = _repo(tmp_path, rows=_not_established)
    code, out, _ = _project(root)
    assert code == 0, out
    assert (root / EXP / "codes.csv").read_bytes() == (
        CODES.splitlines(keepends=True)[0] + CODES.splitlines(keepends=True)[1]
        + b'"warden-02","slack_bell","Ringing the bell at slack water","NE","false","",""\n')


def test_a_draft_study_projects_over_a_stale_rollup_record(tmp_path):
    """4.6, line 568: a draft study reports the stale record and writes the tables all the same."""
    root = _repo(tmp_path, lambda s: s.__setitem__("status", "draft"))
    (root / OUT / "rollup.csv.provenance.json").unlink()
    code, out, _ = _project(root)
    assert code == 0, out
    assert "reported:" in out
    assert (root / EXP / "codes.csv").read_bytes() == CODES


def _spec(rollup="max-order"):
    spec = json.loads((EXAMPLE / "study.json").read_text(encoding="utf-8"))
    del spec["unit"]["rollup_by"]
    spec["outcomes"][0]["rollup"] = rollup
    return spec


ATTRIBUTION = {"p-001": {"person_id": "warden-01", "author_kind": "person", "status": "firm", "genre": "logbook"},
               "p-004": {"person_id": "warden-01", "author_kind": "person", "status": "firm", "genre": "letter"}}


def _final(unit, code, ids):
    return {"unit_id": unit, "outcome": "slack_bell", "code": code, "pass": "final", "evidence_ids": ids}


def test_project_codes_mixed_carries_the_evidence_behind_every_counted_code():
    """A mixed value: the evidence of each code the rollup weighed, not of the NA it set aside."""
    rows = [_final("p-001", "for", "ev-001;ev-002"), _final("p-004", "against", "ev-009"),
            _final("p-004", "NA", "ev-010")]
    out, findings = survey_explorer.project_codes(_spec("mixed-if-conflict"), [{"person_id": "warden-01",
                                                                               "slack_bell": "mixed"}],
                                                  rows, ATTRIBUTION, {"p-001": "warden-01", "p-004": "warden-01"},
                                                  {"warden-01"})
    assert findings == []
    assert out == [{"person_id": "warden-01", "key": "slack_bell", "label": "Ringing the bell at slack water",
                    "value_label": "mixed", "established": "true", "basis": "", "evidence_ids": "ev-001;ev-002;ev-009"}]


def test_project_codes_refuses_a_value_with_no_evidence_and_an_unknown_person():
    author_of = {"p-001": "warden-01", "p-004": "warden-01"}
    out, findings = survey_explorer.project_codes(_spec(), [{"person_id": "warden-01", "slack_bell": "for"}],
                                                  [_final("p-001", "for", "")], ATTRIBUTION, author_of, {"warden-01"})
    assert out == [] and [f.rule for f in findings] == ["explorer-code-evidence"]
    out, findings = survey_explorer.project_codes(_spec(), [{"person_id": "warden-77", "slack_bell": "for"}],
                                                  [], ATTRIBUTION, author_of, {"warden-01"})
    assert out == [] and [f.rule for f in findings] == ["explorer-code-person"]


# --------------------------------------------------------------------------- refusals
def test_an_existing_different_output_is_refused(tmp_path):
    root = _repo(tmp_path)
    (root / EXP / "codes.csv").write_bytes(b"other\n")
    _refused(root, needle="exists with other contents")


def test_an_author_study_is_refused(tmp_path):
    def author(s):
        s["unit"] = {"kind": "author"}
        s["frame_rules"]["exclude"] = []
    root = make_repo(tmp_path, author)
    (root / EXP).mkdir()
    _refused(root, needle="author study")


def test_rollup_by_is_refused(tmp_path):
    """Explorer 1.1 allows one code per person and key; a split rollup needs 1.2's split (ruling C2)."""
    root = make_repo(tmp_path)
    (root / OUT).mkdir()
    (root / EXP).mkdir()
    _refused(root, needle="unit.rollup_by")


def test_a_missing_rollup_is_refused(tmp_path):
    root = _repo(tmp_path, rollup=False)
    _refused(root, needle="run survey-rollup first")


def test_a_rollup_edited_by_hand_is_refused(tmp_path):
    root = _repo(tmp_path)
    path = root / OUT / "rollup.csv"
    path.write_bytes(path.read_bytes().replace(b"tolerates", b"against"))
    _refused(root, needle="is not what survey-rollup gives")


def test_a_rollup_with_a_stale_record_is_refused(tmp_path):
    root = _repo(tmp_path)
    (root / OUT / "rollup.csv.provenance.json").unlink()
    _refused(root, needle="not a current output of survey-rollup")


@pytest.mark.parametrize("how", ["unreadable", "too large"])
def test_a_rollup_record_that_cannot_be_read_is_refused(tmp_path, monkeypatch, how):
    """A record that exists but cannot be read is not taken as absent."""
    root = _repo(tmp_path)
    rec = root / OUT / "rollup.csv.provenance.json"
    if how == "unreadable":
        rec.unlink()
        rec.mkdir()
        needle = "cannot be read"
    else:
        monkeypatch.setattr(survey_explorer, "MAX_INPUT_BYTES", len((root / OUT / "rollup.csv").read_bytes()))
        assert rec.stat().st_size > survey_explorer.MAX_INPUT_BYTES
        needle = "is larger than"
    out = _refused(root, needle=needle)
    assert "rollup.csv.provenance.json" in out


def test_a_final_file_that_is_not_current_is_refused(tmp_path):
    root = _repo(tmp_path)
    (root / OUT / "final.csv.provenance.json").unlink()
    _refused(root, needle="not a current output of survey-finalize")


def test_a_missing_explorer_json_is_refused(tmp_path):
    root = _repo(tmp_path, config=None)
    _refused(root, needle="explorer.json")


def test_an_explorer_json_that_is_not_an_object_is_refused(tmp_path):
    root = _repo(tmp_path, config=[CONFIG])
    _refused(root, needle="is not a JSON object")


def _config(**changes):
    c = json.loads(json.dumps(CONFIG))
    for path, value in changes.items():
        target = c
        *head, last = path.split(".")
        for k in head:
            target = target[int(k)] if isinstance(target, list) else target[k]
        if isinstance(target, list):
            target[int(last)] = value
        else:
            target[last] = value
    return c


@pytest.mark.parametrize("config,rule", [
    (_config(**{"vocab.tiers.1.establishes": False}), "explorer-tier-establishes"),
    (_config(**{"vocab.tiers.2.establishes": True}), "explorer-tier-establishes"),
    (_config(**{"vocab.tiers": CONFIG["vocab"]["tiers"][:2]}), "explorer-tier"),
    (_config(**{"periods.1.label": "Middle"}), "explorer-period"),
    (_config(**{"periods.1.end_year": 1800}), "explorer-period-years"),
    (_config(**{"periods": CONFIG["periods"][:3]}), "explorer-period-unplaced"),
])
def test_an_explorer_json_that_would_misstate_the_study_is_refused(tmp_path, config, rule):
    root = _repo(tmp_path, config=config)
    out = _refused(root, needle="without a guess")
    assert f"[{rule}]" in out


def test_an_evidence_row_the_explorer_must_refuse_is_refused(tmp_path):
    """ev-004 as the invented study has it: no value and no citation, valid survey row, invalid explorer row."""
    root = _repo(tmp_path, explorable=False)
    out = _refused(root, needle="without a guess")
    assert "[explorer-evidence-value]" in out and "[explorer-evidence-source]" in out


def test_a_person_with_no_author_kind_is_refused(tmp_path):
    root = _repo(tmp_path)
    path = root / STUDY_REL / "rows" / "registry.csv"
    path.write_bytes(path.read_bytes() + b"warden-09,Nobody Known (invented),,\n")
    # the registry changed: finalise and roll up again, so only the projection's own check is left to refuse
    for name in ("final.csv", "rollup.csv"):
        (root / OUT / name).unlink()
        (root / OUT / f"{name}.provenance.json").unlink()
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "out/final.csv")[0] == 0
    assert run(survey_rollup, "--root", str(root), "tidebell", "out/final.csv", "--out", "out/rollup.csv")[0] == 0
    out = _refused(root, needle="without a guess")
    assert "[explorer-person-kind]" in out


@pytest.mark.parametrize("args,needle", [
    (("out/final.csv", "out/rollup.csv", "../elsewhere"), ""),
    (("out/final.csv", "repo:rollup.csv", "explorer"), ""),
    (("out/final.csv", "explorer/codes.csv", "explorer"), "would be an output"),
    (("out/final.csv", "explorer/CODES.csv", "explorer"), "would be an output"),
])
def test_where_the_paths_may_not_go(tmp_path, args, needle):
    root = _repo(tmp_path)
    _refused(root, *args, needle=needle)


def test_usage_error(tmp_path):
    root = _repo(tmp_path)
    code, _out, err = run(survey_explorer, "--root", str(root), "tidebell", "out/final.csv", "--out", "explorer")
    assert code == 2 and "usage" in err
