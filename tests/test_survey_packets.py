"""Step G: survey-packets, blind coding packets for passes A and B (contract section 7, line 940; 6.1, line 798;
section 8, line 966; 4.1, lines 323-326). Every repository is built from the invented study in a temporary folder."""
import contextlib
import io
import json
import re
import sys

import pytest

from survey_support import STUDY_REL, clear, fake_verifier, make_repo, tree, uncode

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_packets as pk  # noqa: E402
sys.dont_write_bytecode = _saved

OUT = "packets"
NAME = re.compile(r"packet-[0-9a-f]{16}\.jsonl")


def _packets(root, pass_, verifier=None, out=OUT):
    (root / STUDY_REL / OUT).mkdir(exist_ok=True)  # the output folder exists, as for survey-explorer
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = pk.main(["--root", str(root), "tidebell", "--pass", pass_, "--out", out], verifier=verifier)
    return code, o.getvalue(), e.getvalue()


def _written(root):
    folder = root / STUDY_REL / OUT
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


def _packet(root):
    names = [n for n in _written(root) if n.endswith(".jsonl")]
    assert len(names) == 1, names
    data = (root / STUDY_REL / OUT / names[0]).read_bytes()
    return names[0], data, [json.loads(line) for line in data.decode("utf-8").splitlines()]


# --------------------------------------------------------------------------- the gate (6.1, line 798)
def test_packets_refuse_without_a_cleared_s5_and_write_nothing(tmp_path):
    root = make_repo(tmp_path)
    before = tree(root)
    code, out, _ = _packets(root, "A", fake_verifier())
    assert code == 1 and "[packets-gate]" in out and "UNCLEARED" in out
    assert tree(root) == before


def test_a_codebook_changed_after_signing_unclears_s5_and_refuses(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S5")
    (root / STUDY_REL / "codebooks" / "slack_bell.md").write_text("an edit\n", encoding="utf-8")
    code, out, _ = _packets(root, "B", v)
    assert code == 1 and "[packets-gate]" in out and _written(root) == []


# --------------------------------------------------------------------------- what a packet holds
def test_an_uncoded_study_gives_both_passes_the_same_packet_by_hand(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    v = clear(root, "S5")
    code, out, _ = _packets(root, "A", v)
    assert code == 0, out
    name, data, objects = _packet(root)
    assert NAME.fullmatch(name)
    assert [o["unit_id"] for o in objects] == ["p-001", "p-002", "p-003"]
    assert objects[0] == {
        "unit_id": "p-001", "person_id": "warden-01", "author_kind": "person", "work": "logbook-01",
        "locator": "logbook-01#p3", "outcomes": ["slack_bell"],
        "evidence": [{"id": "ev-001", "person_id": "warden-01", "attribute_kind": "work_date", "value": "1742",
                      "tier": "quoted", "source_id": "src-1", "citation": "Invented logbook",
                      "locator": "logbook-01#p3", "quote": "the bell at slack", "url": "", "access": "", "via": "",
                      "audit": "", "basis": "own", "reporter": "", "note": "", "downgraded_from": ""}]}
    # Pass B: the same units are left, so the same bytes and the same name; nothing tells the passes apart.
    code, out, _ = _packets(root, "B", v)
    assert code == 0 and "unchanged" in out and _packet(root)[1] == data


def test_person_level_rows_are_never_in_a_packet(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    _packets(root, "A", clear(root, "S5"))
    _name, data, objects = _packet(root)
    ids = [e["id"] for o in objects for e in o["evidence"]]
    assert ids == ["ev-001", "ev-003", "ev-005"]  # ev-002 and ev-004 are person-level (unit_id is the person)
    assert b"ev-002" not in data and b"ev-004" not in data and b"1701-1768" not in data


def test_a_packet_carries_no_other_pass_no_notes_no_adjudications_no_rollup_no_agreement(tmp_path):
    root = make_repo(tmp_path)  # pass A coded p-001, p-002 and p-003; pass B coded p-001 and p-002
    v = clear(root, "S5")
    code, out, _ = _packets(root, "B", v)
    assert code == 0, out
    name, data, objects = _packet(root)
    assert [o["unit_id"] for o in objects] == ["p-003"] and objects[0]["outcomes"] == ["slack_bell"]
    text = data.decode("utf-8")
    for leak in ("coder-a", "coder-b", "the minutes speak of duty", "NA",  # the other pass, its code and its note
                 "adjudicator", "missing pass", "the clerk's account",  # the adjudications
                 "agreed", "kappa", "AC1", "mixed", "rollup", "__types",  # agreement and the rollup
                 '"pass"', '"code"', '"coder"', '"level"'):  # no codes-row field at all
        assert leak not in text, leak
    assert set(objects[0]) == set(pk.UNIT_FIELDS) | {"outcomes", "evidence"}
    record = json.loads((root / STUDY_REL / OUT / f"{name}.provenance.json").read_text())
    assert record["tool"] == "survey-packets" and set(record["gates"]) == {"S5"}
    assert record["gates"]["S5"]["state"] == "CLEARED"
    assert not re.search(r"\b(pass|[AB])\b", record["output"].rsplit("/", 1)[1])
    assert f"{STUDY_REL}/codebooks/slack_bell.md" in [e["path"] for e in record["inputs"]]


def test_a_pass_with_nothing_left_writes_nothing(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S5")
    (root / STUDY_REL / OUT).mkdir()
    before = tree(root)
    code, out, _ = _packets(root, "A", v)
    assert code == 0 and "nothing left to code" in out and tree(root) == before


def test_file_names_do_not_reveal_the_pass(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S5")
    _packets(root, "B", v)
    for name in _written(root):
        stem = name.replace(".provenance.json", "").replace(".jsonl", "")
        assert NAME.fullmatch(stem + ".jsonl") and "B" not in stem and "pass" not in stem.lower()


def test_the_same_inputs_give_the_same_bytes(tmp_path):
    outs = []
    for sub in ("one", "two"):
        root = make_repo(tmp_path / sub)
        uncode(root)
        _packets(root, "A", clear(root, "S5"))
        outs.append({n: (root / STUDY_REL / OUT / n).read_bytes() for n in _written(root)})
    assert outs[0] == outs[1]


# --------------------------------------------------------------------------- refusals
def test_a_row_file_error_refuses(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    ev = root / STUDY_REL / "rows" / "evidence.csv"
    ev.write_text(ev.read_text().replace("ev-003,", "ev-001,", 1), encoding="utf-8")  # a duplicate id
    v = clear(root, "S5")
    before = tree(root)
    code, out, _ = _packets(root, "A", v)
    assert code == 1 and "[id-duplicate]" in out and tree(root) == before


def test_an_author_study_is_refused(tmp_path):
    def mutate(s):
        s["unit"] = {"kind": "author"}
    root = make_repo(tmp_path, mutate)
    code, out, _ = _packets(root, "A", fake_verifier())
    assert code == 1


def test_an_output_outside_the_study_is_refused(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    v = clear(root, "S5")
    before = tree(root)
    code, out, _ = _packets(root, "A", v, out="repo:elsewhere")
    assert code == 1 and tree(root) == before


@pytest.mark.parametrize("args", [["--pass", "C", "--out", "x"], ["--pass", "A"], ["--out", "x"],
                                  ["--pass", "A", "--pass", "B", "--out", "x"],
                                  ["--pass", "A", "--out", "x", "--parts", "0"],
                                  ["--pass", "A", "--adjudicate", "--out", "x"], ["--adjudicate"],
                                  ["--pass", "A", "--with-missing", "--out", "x"]])
def test_usage_errors_exit_2(tmp_path, args):
    root = make_repo(tmp_path)
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        assert pk.main(["--root", str(root), "tidebell", *args]) == 2


# --------------------------------------------------------------------------- parts, and the adjudicator's packet
def _call(root, *args, verifier=None):
    (root / STUDY_REL / OUT).mkdir(exist_ok=True)
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = pk.main(["--root", str(root), "tidebell", "--out", OUT, *args], verifier=verifier)
    return code, o.getvalue(), e.getvalue()


def _objects(root, prefix):
    return {n: [json.loads(line) for line in (root / STUDY_REL / OUT / n).read_text("utf-8").splitlines()]
            for n in _written(root) if n.startswith(prefix) and n.endswith(".jsonl")}


def _unadjudicate(root):
    adj = root / STUDY_REL / "rows" / "adjudications-slack_bell.csv"
    adj.write_text(adj.read_text("utf-8").splitlines()[0] + "\n", encoding="utf-8")


def test_parts_split_the_same_units_and_more_parts_than_units_is_refused(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    v = clear(root, "S5")
    code, out, _ = _call(root, "--pass", "A", "--parts", "4", verifier=v)
    assert code == 1 and "more than the 3 unit(s)" in out and _written(root) == []
    code, out, _ = _call(root, "--pass", "A", "--parts", "2", verifier=v)
    assert code == 0, out
    split = _objects(root, "packet-")
    assert sorted([o["unit_id"] for o in part] for part in split.values()) == [["p-001", "p-002"], ["p-003"]]
    assert all(NAME.fullmatch(n) and f"{n}.provenance.json" in _written(root) for n in split)
    assert _call(root, "--pass", "A", verifier=v)[0] == 0
    whole = [p for n, p in _objects(root, "packet-").items() if n not in split]
    assert whole == [sorted((o for p in split.values() for o in p), key=lambda o: o["unit_id"])]


def test_the_adjudicator_gets_both_readings_of_a_disagreement_and_no_coder(tmp_path):
    root = make_repo(tmp_path)
    _unadjudicate(root)  # p-001 agreed, p-002 differs, p-003 has pass A only
    v = clear(root, "S5")
    code, out, _ = _call(root, "--adjudicate", verifier=v)
    assert code == 0 and "1 unit and outcome pair(s) coded in one pass only: left out" in out, out
    [(name, objects)] = _objects(root, "adjudication-").items()
    assert [o["unit_id"] for o in objects] == ["p-002"] and objects[0]["outcomes"] == ["slack_bell"]
    read = {"basis": "reported", "reporter": "harbour clerk", "evidence_ids": "ev-003", "level": "", "note": ""}
    assert objects[0]["passes"] == {
        "slack_bell": {"A": {"code": "against", **read}, "B": {"code": "tolerates", **read}}}
    assert [e["id"] for e in objects[0]["evidence"]] == ["ev-003"]
    assert "coder" not in (root / STUDY_REL / OUT / name).read_text("utf-8")
    record = json.loads((root / STUDY_REL / OUT / f"{name}.provenance.json").read_text())
    assert set(record["gates"]) == {"S5"}


def test_with_missing_adds_the_units_one_pass_has_not_coded(tmp_path):
    root = make_repo(tmp_path)
    _unadjudicate(root)
    code, out, _ = _call(root, "--adjudicate", "--with-missing", "--parts", "2", verifier=clear(root, "S5"))
    assert code == 0 and "in the packet" in out, out
    by_unit = {o["unit_id"]: o for p in _objects(root, "adjudication-").values() for o in p}
    assert set(by_unit) == {"p-002", "p-003"}
    pair = by_unit["p-003"]["passes"]["slack_bell"]
    assert pair["B"] is None and pair["A"]["code"] == "NA"


def test_what_is_adjudicated_is_not_asked_again_and_the_gate_holds(tmp_path):
    root = make_repo(tmp_path)
    code, out, _ = _call(root, "--adjudicate", verifier=fake_verifier())
    assert code == 1 and "[packets-gate]" in out
    code, out, _ = _call(root, "--adjudicate", "--with-missing", verifier=clear(root, "S5"))
    assert code == 0 and "nothing left to adjudicate" in out and _written(root) == []


@pytest.mark.parametrize("args", [["--pass", "B"], ["--adjudicate", "--with-missing"]])
def test_a_missing_output_folder_is_refused_cleanly(tmp_path, args):
    root = make_repo(tmp_path)
    _unadjudicate(root)
    v = clear(root, "S5")
    before = tree(root)
    o = io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
        code = pk.main(["--root", str(root), "tidebell", "--out", "absent", *args], verifier=v)
    assert code == 1 and "not an existing folder" in o.getvalue() and tree(root) == before


def test_rows_a_pass_cites_beyond_the_unit_are_in_the_adjudicators_packet(tmp_path):
    root = make_repo(tmp_path)
    codes = root / STUDY_REL / "rows" / "codes-slack_bell.csv"
    old = "p-001,warden-01,slack_bell,for,B,"
    text = codes.read_text("utf-8")
    assert old in text  # pass B cites ev-001 and the person-level ev-002
    codes.write_text(text.replace(old, "p-001,warden-01,slack_bell,against,B,"), encoding="utf-8")
    code, out, _ = _call(root, "--adjudicate", verifier=clear(root, "S5"))
    assert code == 0 and "keep it where no coder can read it" in out, out
    [[unit]] = _objects(root, "adjudication-").values()
    assert unit["unit_id"] == "p-001"
    assert [e["id"] for e in unit["evidence"]] == ["ev-001"] and [e["id"] for e in unit["cited_evidence"]] == ["ev-002"]


def test_only_the_outcome_in_dispute_is_shown():
    spec = {"outcomes": [{"key": k, "source": {"kind": "codes"}} for k in ("agreed", "disputed", "open")]}
    unit = dict.fromkeys(pk.UNIT_FIELDS, "u")

    def row(k, p, c):
        return {"unit_id": "u", "outcome": k, "pass": p, "code": c, "basis": "", "reporter": "", "evidence_ids": "",
                "level": "", "note": ""}
    codes = [row("agreed", "A", "x"), row("agreed", "B", "x"), row("disputed", "A", "x"), row("disputed", "B", "y")]
    objects, waiting, uncoded = pk.adjudication_objects(spec, [unit], [], codes, set(), False)
    assert [o["outcomes"] for o in objects] == [["disputed"]] and list(objects[0]["passes"]) == ["disputed"]
    assert (waiting, uncoded) == (0, 1)


def test_an_uncoded_study_is_not_reported_as_finished(tmp_path):
    root = make_repo(tmp_path)
    uncode(root)
    code, out, _ = _call(root, "--adjudicate", verifier=clear(root, "S5"))
    assert code == 0 and "3 unit and outcome pair(s) not coded in either pass" in out and _written(root) == []


def test_codes_never_share_a_folder_with_coding_packets_and_too_many_parts_are_refused(tmp_path):
    root = make_repo(tmp_path)
    _unadjudicate(root)
    v = clear(root, "S5")
    code, out, _ = _call(root, "--adjudicate", "--parts", "2", verifier=v)
    assert code == 1 and "more than the 1 unit(s)" in out and _written(root) == []
    assert _call(root, "--adjudicate", verifier=v)[0] == 0
    before = _written(root)
    code, out, _ = _call(root, "--pass", "B", verifier=v)
    assert code == 1 and "separate folders" in out and _written(root) == before
    for n in before:
        (root / STUDY_REL / OUT / n).unlink()
    assert _call(root, "--pass", "B", verifier=v)[0] == 0
    before = _written(root)
    code, out, _ = _call(root, "--adjudicate", verifier=v)
    assert code == 1 and "separate folders" in out and _written(root) == before
