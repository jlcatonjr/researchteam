"""Step E: survey-explorer, the projection of a passage or work study's rows to the bibliography explorer's input
tables at explorer contract 1.3 (survey contract section 9 and 9.1, rules 7 to 11, operator rulings of 2026-12-12;
section 9.2, rulings D1 and D3 of 2026-12-15; explorer contract sections 3, 8 and 9). Expected outputs are worked
out by hand from the invented study; the end-to-end test hands them to the explorer's own exporter."""
import hashlib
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
#: citation by the test (_explorable), since the explorer requires both. Then counted and not_counted_reason from the
#: passage list (9.1, rule 11): ev-001 (p-001) and ev-003 (p-002) counted; ev-005 (p-003, "doubtful") not counted;
#: ev-002 and ev-004 are person-level rows, which the passage list does not list, so both cells are empty. Without an
#: attribution_map there is no attribution column (rule 10).
EVIDENCE = (b'"id","person_id","attribute_kind","value","tier","source_id","citation","locator","quote","url",'
            b'"access","via","audit","basis","reporter","note","counted","not_counted_reason"\n'
            b'"ev-001","warden-01","work_date","1742","quoted","src-1","Invented logbook","logbook-01#p3",'
            b'"the bell at slack","","","","","own","","","true",""\n'
            b'"ev-002","warden-01","life_dates","1701-1768","quoted","src-2","Invented parish roll","roll-01#p1",'
            b'"born in the year 1701","","","","","own","","","",""\n'
            b'"ev-003","warden-02","harbour","North Quay","paraphrased","src-3","Invented harbour register",'
            b'"register-02#p4","kept the light on the north quay","","","","","reported","harbour clerk","","true",""\n'
            b'"ev-004","warden-02","bell_metal","not found","not-established","","Invented harbour register","","",'
            b'"","","","","","","searched the invented register; nothing on the metal","",""\n'
            b'"ev-005","guild-01","duty","lamp and bell","quoted","src-4","Invented guild minutes","minutes-01#p2",'
            b'"to keep the lamp and the bell","","","","","own","","","false","attribution-doubtful"\n')
#: The rollup without rollup_by: warden-01 "for" (p-001, ev-001), warden-02 "tolerates" (p-002, ev-003); guild-01 is
#: left out (no counted unit). slack_bell__types has no explorer column. No split (empty); rollup_rule the outcome's
#: rule on every row (9.1, rules 7 and 8).
CODES = (b'"person_id","key","label","value_label","established","basis","evidence_ids","split","rollup_rule"\n'
         b'"warden-01","slack_bell","Ringing the bell at slack water","For","true","","ev-001","","max-order"\n'
         b'"warden-02","slack_bell","Ringing the bell at slack water","Tolerates","true","","ev-003","","max-order"\n')
#: The project's map from the invented study's statuses to the explorer's three values (9.1, rule 10).
MAP = {"firm": "secure", "doubtful": "disputed"}
CONFIG_MAP = dict(CONFIG, attribution_map=MAP)


def _no_split(s):
    del s["unit"]["rollup_by"]


def _explorable(root):
    path = root / ROWS / "evidence.csv"
    path.write_bytes(path.read_bytes().replace(b"ev-004,warden-02,bell_metal,,not-established,,,",
                                               b"ev-004,warden-02,bell_metal,not found,not-established,,"
                                               b"Invented harbour register,"))


def _repo(tmp_path, mutate=None, *, config=CONFIG, explorable=True, rollup=True, rows=None, split=False):
    def both(s):
        if not split:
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
    assert "3 person(s), 5 evidence row(s), 2 code(s)" in out and "passage(s)" not in out
    assert not (root / EXP / "passages.csv").exists()


def test_end_to_end_the_explorer_exporter_accepts_the_tables(tmp_path):
    root = _repo(tmp_path)
    assert _project(root)[0] == 0
    doc, x, _made = exporter.build(root / EXP)
    assert x.errors == [] and doc is not None
    assert doc["schema_version"] == "1.3"
    persons = {p["id"]: p for p in doc["persons"]}
    assert persons["warden-01"]["period"] == {"id": "p-early"}
    assert [c["value_label"] for c in persons["warden-02"]["codes"]] == ["Tolerates"]
    ev3 = next(e for e in doc["evidence"] if e["id"] == "ev-003")
    assert ev3["basis"] == "reported" and ev3["reporter"] == "harbour clerk"
    # guild-01's only passage (p-003) is "doubtful", so ev-005 is not counted and its value is not established.
    duty = next(v for v in persons["guild-01"]["attributes"] if v["kind"] == "duty")
    assert duty["value"] == "lamp and bell" and duty["established"] is False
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
        + b'"warden-02","slack_bell","Ringing the bell at slack water","NE","false","","","","max-order"\n')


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
                    "value_label": "mixed", "established": "true", "basis": "", "evidence_ids": "ev-001;ev-002;ev-009",
                    "split": "", "rollup_rule": "mixed-if-conflict"}]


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


# --------------------------------------------------------------------------- explorer 1.2 (9.1, rules 7 to 11)
#: The invented study as it is, with rollup_by: genre, and the map. Split rows: warden-01 genre=logbook (p-001),
#: warden-02 genre=letter (p-002); guild-01's only passage is doubtful, so it has no rollup row.
SPLIT_CODES = (b'"person_id","key","label","value_label","established","basis","evidence_ids","split","rollup_rule"\n'
               b'"warden-01","slack_bell","Ringing the bell at slack water","For","true","","ev-001","genre=logbook",'
               b'"max-order"\n'
               b'"warden-02","slack_bell","Ringing the bell at slack water","Tolerates","true","","ev-003",'
               b'"genre=letter","max-order"\n')
#: The passage list of 4.7 in evidence-file order; the cell ids carry the genre; "doubtful" mapped to disputed.
SPLIT_PASSAGES = (b'"unit_id","passage_id","evidence_id","person_id","attribution","counted","not_counted_reason"\n'
                  b'"warden-01|logbook","p-001","ev-001","warden-01","secure","true",""\n'
                  b'"warden-02|letter","p-002","ev-003","warden-02","secure","true",""\n'
                  b'"guild-01|letter","p-003","ev-005","guild-01","disputed","false","attribution-doubtful"\n')


def test_the_invented_study_with_its_rollup_by_projects_end_to_end(tmp_path):
    """R1 to R5 together: the study as written (rollup_by: genre) projects, and the explorer's exporter takes the
    output through build() and main()."""
    root = _repo(tmp_path, config=CONFIG_MAP, split=True)
    code, out, _ = _project(root)
    assert code == 0, out
    assert "3 person(s), 5 evidence row(s), 2 code(s), 3 passage(s)" in out
    assert (root / EXP / "codes.csv").read_bytes() == SPLIT_CODES
    assert (root / EXP / "passages.csv").read_bytes() == SPLIT_PASSAGES
    evidence = (root / EXP / "evidence.csv").read_bytes()
    assert evidence.splitlines()[0].endswith(b'"note","attribution","counted","not_counted_reason"')
    assert b'"own","","","secure","true",""\n' in evidence  # ev-001
    assert b'"own","","","disputed","false","attribution-doubtful"\n' in evidence  # ev-005
    assert b'"born in the year 1701","","","","","own","","","","",""\n' in evidence  # ev-002, person-level
    doc, x, _made = exporter.build(root / EXP)
    assert x.errors == [] and doc is not None
    persons = {p["id"]: p for p in doc["persons"]}
    assert persons["warden-01"]["codes"][0]["split"] == "genre=logbook"
    assert persons["warden-01"]["codes"][0]["rollup_rule"] == "max-order"
    ev5 = next(e for e in doc["evidence"] if e["id"] == "ev-005")
    assert ev5["attribution"] == "disputed" and ev5["counted"] is False
    assert len(doc["passages"]) == 3
    target = root / "explorer-data.json"
    assert exporter.main([str(root / EXP), "--out", str(target), "--report", str(root / "report.txt")]) == 0
    assert json.loads(target.read_text(encoding="utf-8"))["meta"]["counts"]["passages"] == 3


def test_the_split_and_passage_outputs_have_records_and_are_byte_stable(tmp_path):
    a = _repo(tmp_path / "a", config=CONFIG_MAP, split=True)
    b = _repo(tmp_path / "b", config=CONFIG_MAP, split=True)
    assert _project(a)[0] == 0 and _project(b)[0] == 0
    for name in ("persons.csv", "evidence.csv", "codes.csv", "passages.csv"):
        rec = f"{EXP}/{name}.provenance.json"
        assert (a / EXP / name).read_bytes() == (b / EXP / name).read_bytes()
        assert (a / rec).read_bytes() == (b / rec).read_bytes()
        doc = json.loads((a / rec).read_bytes())
        assert prov.check_record_shape(doc, "r") == [] and doc["tool"] == "survey-explorer"
        assert list(doc["gates"]) == ["S5"]
        assert prov.check_current(a, rec).built
    before = tree(a)
    code, out, _ = _project(a)
    assert code == 0 and out.startswith("unchanged:") and tree(a) == before


SPLIT_ATTRIBUTION = {
    "p-001": {"person_id": "warden-01", "author_kind": "person", "status": "firm", "genre": "logbook", "harbour": "n"},
    "p-004": {"person_id": "warden-01", "author_kind": "person", "status": "firm", "genre": "letter", "harbour": "s"},
    "p-005": {"person_id": "warden-01", "author_kind": "person", "status": "firm", "genre": "letter", "harbour": "n"}}


def _split_spec(*keys, rollup="max-order"):
    spec = _spec(rollup)
    spec["unit"]["rollup_by"] = list(keys)
    return spec


def test_project_codes_one_key_split_and_its_evidence():
    """R1 and R3: one row per split value, each with only its own passages' evidence."""
    rows = [_final("p-001", "for", "ev-001"), _final("p-004", "against", "ev-009"), _final("p-005", "for", "ev-011")]
    author_of = {u: "warden-01" for u in SPLIT_ATTRIBUTION}
    out, findings = survey_explorer.project_codes(
        _split_spec("genre"), [{"person_id": "warden-01", "genre": "letter", "slack_bell": "for"},
                               {"person_id": "warden-01", "genre": "logbook", "slack_bell": "for"}],
        rows, SPLIT_ATTRIBUTION, author_of, {"warden-01"})
    assert findings == []
    assert [(r["split"], r["evidence_ids"], r["rollup_rule"]) for r in out] == [
        ("genre=letter", "ev-011", "max-order"), ("genre=logbook", "ev-001", "max-order")]


def test_project_codes_two_key_split_in_declared_order():
    """R1: several keys joined with ';' in the order rollup_by declares them, not code-point order."""
    rows = [_final("p-001", "for", "ev-001"), _final("p-004", "against", "ev-009"), _final("p-005", "for", "ev-011")]
    author_of = {u: "warden-01" for u in SPLIT_ATTRIBUTION}
    rollup = [{"person_id": "warden-01", "harbour": "n", "genre": "letter", "slack_bell": "for"},
              {"person_id": "warden-01", "harbour": "s", "genre": "letter", "slack_bell": "against"}]
    out, findings = survey_explorer.project_codes(_split_spec("harbour", "genre"), rollup, rows, SPLIT_ATTRIBUTION,
                                                  author_of, {"warden-01"})
    assert findings == []
    assert [(r["split"], r["evidence_ids"]) for r in out] == [("harbour=n;genre=letter", "ev-011"),
                                                               ("harbour=s;genre=letter", "ev-009")]


def test_project_codes_a_split_with_no_evidence_of_its_own_is_refused():
    """R3: another split's evidence is not borrowed."""
    rows = [_final("p-001", "for", "ev-001")]
    out, findings = survey_explorer.project_codes(
        _split_spec("genre"), [{"person_id": "warden-01", "genre": "letter", "slack_bell": "for"}], rows,
        SPLIT_ATTRIBUTION, {u: "warden-01" for u in SPLIT_ATTRIBUTION}, {"warden-01"})
    assert out == [] and [f.rule for f in findings] == ["explorer-code-evidence"]
    assert "genre=letter" in findings[0].message or "genre=letter" in findings[0].where


def test_rollup_rule_is_written_on_every_row_not_only_mixed():
    """R2: the missing value, a level value and mixed all carry the rule's name."""
    rows = [_final("p-001", "for", "ev-001"), _final("p-004", "against", "ev-009")]
    author_of = {"p-001": "warden-01", "p-004": "warden-02"}
    att = {"p-001": SPLIT_ATTRIBUTION["p-001"], "p-004": dict(SPLIT_ATTRIBUTION["p-004"], person_id="warden-02")}
    rollup = [{"person_id": "warden-01", "slack_bell": "for"}, {"person_id": "warden-02", "slack_bell": "mixed"},
              {"person_id": "warden-03", "slack_bell": "NE"}]
    out, findings = survey_explorer.project_codes(_spec("mixed-if-conflict"), rollup, rows, att, author_of,
                                                  {"warden-01", "warden-02", "warden-03"})
    assert findings == []
    assert [r["rollup_rule"] for r in out] == ["mixed-if-conflict"] * 3


def _merged(root):
    """warden-03 (p-004, a counted letter, coded "for", evidence ev-006) merged into warden-02 by a recorded
    override; the rows still name warden-03 (as tests/test_survey_frame.py, ruling D)."""
    rows = root / ROWS
    (rows / "overrides.csv").write_text("alias_id,target_id,decision,decided_by,reason\n"
                                        'warden-03,warden-02,merge,operator (invented),"one keeper, two spellings"\n',
                                        encoding="utf-8")
    reg = rows / "registry.csv"
    reg.write_bytes(reg.read_bytes().replace(b"Tamsin Rook (invented),,\n", b"Tamsin Rook (invented),,warden-03\n"))
    att = rows / "attribution.csv"
    att.write_bytes(att.read_bytes() + b"p-004,warden-03,person,register-05,register-05#p1,firm,letter,own,\n")
    ev = rows / "evidence.csv"
    ev.write_bytes(ev.read_bytes() + b"ev-006,warden-03,harbour,South Pier,quoted,src-5,Invented pier book,"
                   b"register-05#p1,kept the south pier light,,,,,own,,p-004,,\n")
    codes = rows / "codes-slack_bell.csv"
    codes.write_bytes(codes.read_bytes() + b"p-004,warden-03,slack_bell,for,A,coder-a,own,,ev-006,,\n"
                      b"p-004,warden-03,slack_bell,for,B,coder-b,own,,ev-006,,\n")


def test_a_merge_in_a_study_with_passages(tmp_path):
    """R5: the passage of a merged id is written under its person, as its evidence is, so the explorer's person
    check passes. The split row's value is "for" (max-order over tolerates and for), so its evidence is ev-006 only
    (rule 5)."""
    root = _repo(tmp_path, config=CONFIG_MAP, split=True, rows=_merged)
    (root / EXP / "works.csv").write_text(WORKS + "src-5,Invented pier book,,\n", encoding="utf-8")
    code, out, _ = _project(root)
    assert code == 0, out
    passages = (root / EXP / "passages.csv").read_bytes()
    assert b'"warden-02|letter","p-004","ev-006","warden-02","secure","true",""\n' in passages
    assert b"warden-03" not in passages
    assert b'"ev-006","warden-02",' in (root / EXP / "evidence.csv").read_bytes()
    assert b'"For","true","","ev-006","genre=letter","max-order"' in (root / EXP / "codes.csv").read_bytes()
    doc, x, _made = exporter.build(root / EXP)
    assert x.errors == [] and doc is not None


def test_project_passages_refuses_a_person_that_is_not_its_evidence_rows():
    p = {"unit_id": "warden-01", "passage_id": "p-001", "evidence_id": "ev-001", "person_id": "warden-01",
         "attribution": "firm", "counted": "true", "not_counted_reason": ""}
    rows, findings = survey_explorer.project_passages([p], {}, MAP, {"ev-001": "warden-02"})
    assert rows == [] and [f.rule for f in findings] == ["explorer-passage-person"]


def test_an_unmapped_status_is_refused(tmp_path):
    """R4: a status the map does not hold refuses the projection, and nothing is written."""
    root = _repo(tmp_path, config=dict(CONFIG, attribution_map={"firm": "secure"}), split=True)
    out = _refused(root, needle="without a guess")
    assert "[explorer-attribution-unmapped]" in out and "doubtful" in out


@pytest.mark.parametrize("amap", [{"firm": "secure", "doubtful": "uncertain"}, ["firm"], {"firm": ""}])
def test_a_map_the_explorer_does_not_allow_is_refused_by_both(tmp_path, amap):
    """R4: a value outside the three refuses the projection, and the exporter refuses the same explorer.json."""
    root = _repo(tmp_path, config=dict(CONFIG, attribution_map=amap), split=True)
    out = _refused(root, needle="without a guess")
    assert "[explorer-attribution-map]" in out


def test_the_exporter_refuses_an_invalid_map_and_takes_a_valid_one(tmp_path):
    good = _repo(tmp_path / "a", config=CONFIG_MAP, split=True)
    assert _project(good)[0] == 0
    path = good / EXP / "explorer.json"
    path.write_text(json.dumps(dict(CONFIG, attribution_map={"firm": "secure", "doubtful": "maybe"})),
                    encoding="utf-8")
    doc, x, _made = exporter.build(good / EXP)
    assert doc is None and any("attribution_map" in e and "'maybe'" in e for e in x.errors), x.errors
    path.write_text(json.dumps(dict(CONFIG, attribution_map=["secure"])), encoding="utf-8")
    doc, x, _made = exporter.build(good / EXP)
    assert doc is None and any("attribution_map: must be an object" in e for e in x.errors), x.errors
    assert exporter.main([str(good / EXP), "--out", str(good / "x.json"), "--report", str(good / "r.txt")]) != 0


def test_a_split_study_without_a_map_projects_without_attribution_or_passages(tmp_path):
    """Rule 10's narrowest reading: with no map, nothing carries attribution, so no passages.csv and no attribution
    column are written; the split codes and counted are."""
    root = _repo(tmp_path, split=True)
    code, out, _ = _project(root)
    assert code == 0, out
    assert (root / EXP / "codes.csv").read_bytes() == SPLIT_CODES
    assert (root / EXP / "evidence.csv").read_bytes() == EVIDENCE
    assert not (root / EXP / "passages.csv").exists()


def test_a_declared_status_the_map_does_not_hold_is_refused(tmp_path):
    """The map covers the study's declared statuses, not only those the passages carry."""
    def lost(s):
        s["unit"]["attribution"]["statuses"] = list(s["unit"]["attribution"]["statuses"]) + ["lost"]
    root = _repo(tmp_path, lost, config=CONFIG_MAP, split=True)
    out = _refused(root, needle="without a guess")
    assert "[explorer-attribution-unmapped]" in out and "lost" in out


def test_a_map_key_that_is_not_a_declared_status_is_refused(tmp_path):
    root = _repo(tmp_path, config=dict(CONFIG, attribution_map=dict(MAP, frim="secure")), split=True)
    out = _refused(root, needle="without a guess")
    assert "[explorer-attribution-map-key]" in out and "frim" in out


@pytest.mark.parametrize("name", ["passages.csv", "passages.csv.provenance.json"])
def test_a_stale_passages_file_without_a_map_is_refused_and_kept(tmp_path, name):
    """Not ruled; the tool's choice: without a map, a passages.csv (or its record) from an earlier run refuses the
    run before any write; the tool never deletes it."""
    root = _repo(tmp_path, split=True)
    rel = name if name == "passages.csv" else survey_explorer.record_rel(f"{EXP}/passages.csv").rsplit("/", 1)[1]
    (root / EXP / rel).write_bytes(b"stale\n")
    out = _refused(root, needle="remove it first")
    assert "[explorer-passages-stale]" in out and (root / EXP / rel).read_bytes() == b"stale\n"


@pytest.mark.parametrize("value", ["a;b", "a=b"])
def test_project_codes_refuses_an_ambiguous_split_value(value):
    rows = [_final("p-001", "for", "ev-001")]
    out, findings = survey_explorer.project_codes(
        _split_spec("genre"), [{"person_id": "warden-01", "genre": value, "slack_bell": "for"}],
        rows, SPLIT_ATTRIBUTION, {u: "warden-01" for u in SPLIT_ATTRIBUTION}, {"warden-01"})
    assert out == [] and [f.rule for f in findings] == ["explorer-split-value"]


def test_a_passage_person_mismatch_writes_nothing(tmp_path, monkeypatch):
    """explorer-passage-person through the command: refused, and the tree is unchanged."""
    root = _repo(tmp_path, config=CONFIG_MAP, split=True)
    real = survey_explorer.project_passages
    monkeypatch.setattr(survey_explorer, "project_passages",
                        lambda passages, persons, amap, _ev: real(passages, persons, amap, {}))
    out = _refused(root, needle="without a guess")
    assert "[explorer-passage-person]" in out


# --------------------------------------------------------------------------- explorer 1.3 (9.2, rulings D1 and D3)
#: The study's LevelSet as explorer.json's vocab.passage_attributes (key named id).
PA_VOCAB = [{"id": "genre", "label": "Genre", "levels": [{"code": "logbook", "label": "Logbook"},
                                                        {"code": "letter", "label": "Letter"},
                                                        {"code": "draft", "label": "Draft"}]}]
CONFIG_PA = dict(CONFIG_MAP, vocab=dict(CONFIG["vocab"], passage_attributes=PA_VOCAB))
#: By hand from the attribution file: one row per passage of passages.csv, in its order.
PASSAGE_ATTRIBUTES = (b'"passage_id","key","value"\n'
                      b'"p-001","genre","logbook"\n"p-002","genre","letter"\n"p-003","genre","letter"\n')


def _codebook_sha() -> str:
    return hashlib.sha256((EXAMPLE / "codebooks" / "slack_bell.md").read_bytes()).hexdigest()


def test_the_codebook_is_written_from_the_study(tmp_path):
    """D3: every outcome of study.json, in declared order; the codebook file by path and SHA-256, not its text."""
    root = _repo(tmp_path)
    code, out, _ = _project(root)
    assert code == 0, out
    assert "codebook of 2 outcome(s)" in out
    doc = json.loads((root / EXP / "codebook.json").read_bytes())
    assert doc == {"outcomes": [
        {"key": "slack_bell", "label": "Ringing the bell at slack water", "scale": "ordinal",
         "levels": [{"code": "against", "label": "Against", "order": 1},
                    {"code": "tolerates", "label": "Tolerates", "order": 2},
                    {"code": "for", "label": "For", "order": 3}],
         "na_codes": ["NA"], "missing": "NE", "rollup": "max-order",
         "codebook_file": {"path": f"{STUDY_REL}/codebooks/slack_bell.md", "sha256": _codebook_sha()}},
        {"key": "bell_metal", "label": "Preferred bell metal", "scale": "nominal",
         "levels": [{"code": "bronze", "label": "Bronze"}, {"code": "iron", "label": "Iron"}],
         "missing": "NE", "rollup": "none"}]}
    raw = (root / EXP / "codebook.json").read_bytes()
    assert raw.endswith(b"]\n}\n") and b"\r" not in raw
    assert (EXAMPLE / "codebooks" / "slack_bell.md").read_bytes() not in raw
    rec = json.loads((root / EXP / "codebook.json.provenance.json").read_bytes())
    assert prov.check_record_shape(rec, "r") == [] and rec["tool"] == "survey-explorer"
    assert f"{STUDY_REL}/codebooks/slack_bell.md" in [e["path"] for e in rec["inputs"]]
    assert not (root / EXP / "passage_attributes.csv").exists()
    built, x, _made = exporter.build(root / EXP)
    assert x.errors == [] and [o["key"] for o in built["codebook"]["outcomes"]] == ["slack_bell", "bell_metal"]


def test_passage_attributes_are_written_with_the_vocabulary_and_the_map(tmp_path):
    """D1: beside passages.csv, when explorer.json declares vocab.passage_attributes as the study's LevelSets."""
    root = _repo(tmp_path, config=CONFIG_PA, split=True)
    code, out, _ = _project(root)
    assert code == 0, out
    assert "3 passage(s), 3 passage attribute(s)" in out
    assert (root / EXP / "passage_attributes.csv").read_bytes() == PASSAGE_ATTRIBUTES
    assert prov.check_current(root, f"{EXP}/passage_attributes.csv.provenance.json").built
    doc, x, _made = exporter.build(root / EXP)
    assert x.errors == []
    assert {p["passage_id"]: p["attributes"] for p in doc["passages"]} == \
        {"p-001": {"genre": "logbook"}, "p-002": {"genre": "letter"}, "p-003": {"genre": "letter"}}
    assert doc["vocab"]["passage_attributes"] == PA_VOCAB
    target = root / "explorer-data.json"
    assert exporter.main([str(root / EXP), "--out", str(target), "--report", str(root / "report.txt")]) == 0


def test_the_vocabulary_without_a_map_writes_no_passage_attributes(tmp_path):
    root = _repo(tmp_path, config=dict(CONFIG, vocab=dict(CONFIG["vocab"], passage_attributes=PA_VOCAB)), split=True)
    code, out, _ = _project(root)
    assert code == 0, out
    assert not (root / EXP / "passage_attributes.csv").exists() and "passage attribute(s)" not in out


@pytest.mark.parametrize("vocab", [
    [dict(PA_VOCAB[0], label="Kind")],
    [dict(PA_VOCAB[0], levels=PA_VOCAB[0]["levels"][:2])],
    PA_VOCAB + [{"id": "hand", "label": "Hand", "levels": [{"code": "own", "label": "Own"}]}],
    [],
])
def test_a_vocabulary_that_is_not_the_studys_is_refused(tmp_path, vocab):
    root = _repo(tmp_path, config=dict(CONFIG_MAP, vocab=dict(CONFIG["vocab"], passage_attributes=vocab)), split=True)
    out = _refused(root, needle="without a guess")
    assert "explorer-passage-attribute-vocab" in out


@pytest.mark.parametrize("name", ["passage_attributes.csv", "passage_attributes.csv.provenance.json"])
def test_a_stale_passage_attributes_file_is_refused_and_kept(tmp_path, name):
    root = _repo(tmp_path, config=CONFIG_MAP, split=True)
    (root / EXP / name).write_text("stale\n", encoding="utf-8")
    out = _refused(root, needle="remove it first")
    assert "explorer-passages-stale" in out and (root / EXP / name).read_text(encoding="utf-8") == "stale\n"


def test_a_codebook_file_behind_a_symbolic_link_is_refused(tmp_path):
    """Not ruled; the tool's choice: the SHA-256 the explorer shows must be of the file the study names."""
    root = _repo(tmp_path)
    book = root / STUDY_REL / "codebooks" / "slack_bell.md"
    real = root / STUDY_REL / "codebooks" / "real.md"
    book.rename(real)
    book.symlink_to(real.name)
    out = _refused(root, needle="without a guess")
    assert "explorer-codebook-file" in out and "symbolic link" in out


@pytest.mark.parametrize("failure, message", [("unreadable", "cannot be read"), ("oversized", "is larger than")])
def test_a_codebook_file_that_cannot_be_read_or_is_too_large_is_refused(tmp_path, monkeypatch, failure, message):
    """Not ruled; the tool's choice: no SHA-256 is shown for a file the projection could not read whole."""
    root = _repo(tmp_path)
    real = survey_explorer.read_capped

    def capped(path, limit):
        if path.name == "slack_bell.md":
            if failure == "unreadable":
                raise PermissionError(13, "Permission denied")
            return None                    # what read_capped gives for a file over the cap
        return real(path, limit)
    monkeypatch.setattr(survey_explorer, "read_capped", capped)
    out = _refused(root, needle="without a guess")
    assert "explorer-codebook-file" in out and message in out


def test_project_codebook_and_passage_attributes_are_pure():
    spec = {"outcomes": [{"key": "k", "label": "K", "scale": "nominal", "levels": [{"code": "a", "label": "A"}],
                          "rollup": "any-present", "present_code": "a", "merges": {"b": "a"}, "na_codes": []}]}
    assert survey_explorer.project_codebook(spec, {}) == {"outcomes": [
        {"key": "k", "label": "K", "scale": "nominal", "levels": [{"code": "a", "label": "A"}], "missing": "NE",
         "rollup": "any-present", "present_code": "a", "merges": {"b": "a"}}]}
    rows = survey_explorer.project_passage_attributes(
        [{"passage_id": "p-1"}, {"passage_id": "p-1"}, {"passage_id": "p-2"}],
        {"p-1": {"x": "1", "y": "2"}, "p-2": {"x": "3", "y": "4"}}, ["y", "x"])
    assert rows == [{"passage_id": "p-1", "key": "y", "value": "2"}, {"passage_id": "p-1", "key": "x", "value": "1"},
                    {"passage_id": "p-2", "key": "y", "value": "4"}, {"passage_id": "p-2", "key": "x", "value": "3"}]
