"""survey-sweep: a blind second reading (design note docs/design/survey-reread-sweep.design-note.md, sections 2, 3 and
7; operator rulings Q1a to Q6a). Every repository is built from the invented study in a temporary folder; every row,
reader and reading below is invented."""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest

from survey_support import ROOT, STUDY_REL, SURVEY, edit_spec, make_repo, run, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_finalize  # noqa: E402
import survey_provenance as sp  # noqa: E402
import survey_sweep as ss  # noqa: E402
sys.dont_write_bytecode = _saved

SWEEP = {"id": "duty-sweep", "classes": ["on-slack", "other-duty"], "confidence": ["high", "low"]}
PREPARE = ("--prepare", "selection.csv", "--input-dir", "blind", "--key-dir", "hidden")
#: A row whose note and downgraded_from no reader may see.
MARKED = ("ev-000,warden-01,duty,bell,quoted,src-9,Invented,logbook-01#p9,rang it twice,,,,,own,,p-001,"
          "SECRETNOTE coder-a says for,SECRETDOWN quoted\n")


def repo(tmp_path, selection="unit_id\np-003\np-001\np-002\n", mutate=None):
    root = make_repo(tmp_path, mutate)
    study = root / STUDY_REL
    with open(study / "rows" / "evidence.csv", "a", encoding="utf-8") as fh:
        fh.write(MARKED)
    for name in ("blind", "hidden", "readings"):
        (study / name).mkdir()
    (study / "selection.csv").write_text(selection, encoding="utf-8")
    (study / "sweep.json").write_text(json.dumps(SWEEP), encoding="utf-8")
    return root


def sweep(root, *args):
    return run(ss, "--root", str(root), "tidebell", *args)


def names(root, folder):
    return sorted(p.name for p in (root / STUDY_REL / folder).iterdir() if not p.name.endswith(sp.SUFFIX))


def lines(path):
    return [json.loads(x) for x in path.read_bytes().decode("utf-8").split("\n")[:-1]]


def prepared(root, *more):
    code, out, err = sweep(root, *PREPARE, *more)
    assert code == 0, out + err
    return [root / STUDY_REL / "blind" / n for n in names(root, "blind")]


def readings_of(path, cls="on-slack"):
    return [{"evidence_id": r["evidence_id"], "unit_id": r["unit_id"], "class": cls, "reading": "it speaks of the bell",
             "used_context": False, "confidence": "high"} for r in lines(path)]


def write_result(root, result, name="result.json"):
    (root / STUDY_REL / name).write_text(json.dumps(result), encoding="utf-8")


def record(root, path, reader="anna", result="result.json"):
    return sweep(root, "--record", result, "--sweep", "sweep.json", "--input-file", f"blind/{path.name}",
                 "--reader", reader, "--readings-dir", "readings")


def compare(root, report="report.csv"):
    return sweep(root, "--compare", "--key-file", f"hidden/{names(root, 'hidden')[0]}", "--readings-dir", "readings",
                 "--report-file", report)


def refused(root, message, *args, call=None):
    """The run refuses with exactly *message* and leaves every file as it was."""
    before = tree(root)
    code, out, err = call() if call else sweep(root, *args)
    assert code == 1, out + err
    assert out.splitlines()[-1] == f"REFUSED: {message}"
    assert tree(root) == before
    return out


# --------------------------------------------------------------------------- --prepare: what is written
def test_prepare_writes_the_input_and_the_key_by_hand(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    rows = lines(path)
    assert [r["evidence_id"] for r in rows] == ["ev-000", "ev-001", "ev-003", "ev-005"]  # ev-002, ev-004: person-level
    assert rows[1] == {"evidence_id": "ev-001", "unit_id": "p-001", "person_id": "warden-01", "work": "logbook-01",
                       "locator": "logbook-01#p3", "attribute_kind": "work_date", "value": "1742",
                       "quote": "the bell at slack"}
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert path.name == f"sweep-{digest[:16]}.jsonl"
    codes = root / STUDY_REL / "rows" / "codes-slack_bell.csv"
    sha = hashlib.sha256(codes.read_bytes()).hexdigest()
    (name,) = names(root, "hidden")
    key = lines(root / STUDY_REL / "hidden" / name)
    final = {"p-001": ("for", "ev-001"), "p-002": ("tolerates", "ev-003"), "p-003": ("NA", "ev-005")}
    assert key == [{"input_sha256": digest, "evidence_id": r["evidence_id"], "unit_id": r["unit_id"], "outcomes": {
        "slack_bell": {"code": final[r["unit_id"]][0], "evidence_ids": final[r["unit_id"]][1], "codes_sha256": sha}}}
        for r in rows]


def test_the_key_holds_what_survey_finalize_writes(tmp_path):
    root = repo(tmp_path)
    prepared(root)
    assert run(survey_finalize, "--root", str(root), "tidebell", "--out", "final.csv")[0] == 0
    with open(root / STUDY_REL / "final.csv", encoding="utf-8", newline="") as fh:
        final = {r["unit_id"]: (r["code"], r["evidence_ids"]) for r in csv.DictReader(fh)}
    for r in lines(root / STUDY_REL / "hidden" / names(root, "hidden")[0]):
        got = r["outcomes"]["slack_bell"]
        assert (got["code"], got["evidence_ids"]) == final[r["unit_id"]]


def test_selection_by_evidence_id_takes_a_person_level_row(tmp_path):
    root = repo(tmp_path, "evidence_id\nev-003\nev-002\n")
    (path,) = prepared(root)
    assert [(r["evidence_id"], r["unit_id"], r["work"]) for r in lines(path)] == [
        ("ev-002", "warden-01", ""), ("ev-003", "p-002", "register-02")]
    assert lines(root / STUDY_REL / "hidden" / names(root, "hidden")[0])[0]["outcomes"] == {}


def test_parts_cover_every_row_once_in_order(tmp_path):
    root = repo(tmp_path, "evidence_id\nev-005\nev-001\nev-003\n")
    code, out, _ = sweep(root, *PREPARE, "--parts", "2")
    assert code == 0
    by_size = sorted((lines(root / STUDY_REL / "blind" / n) for n in names(root, "blind")), key=len, reverse=True)
    assert [[r["evidence_id"] for r in part] for part in by_size] == [["ev-001", "ev-003"], ["ev-005"]]
    assert all(ss.INPUT_NAME.fullmatch(n) for n in names(root, "blind"))
    assert len(names(root, "hidden")) == 1
    refused(root, "--parts 4 is more than the 3 evidence row(s) selected", *PREPARE, "--parts", "4")


def test_a_second_run_is_unchanged_and_two_repositories_give_the_same_bytes(tmp_path):
    roots = [repo(tmp_path / n) for n in ("one", "two")]
    for root in roots:
        prepared(root, "--parts", "2")
    assert tree(roots[0]) == tree(roots[1])
    before = tree(roots[0])
    code, out, _ = sweep(roots[0], *PREPARE, "--parts", "2")
    assert code == 0 and out.count("unchanged: ") == 4 and "wrote" not in out
    assert tree(roots[0]) == before


# --------------------------------------------------------------------------- blinding
LEAKS = ("coder-a", "coder-b", "adjudicator", "tolerates", "against", '"for"', '"NA"', "hedged", "missing pass",
         "SECRETNOTE", "SECRETDOWN", "codes-slack_bell", "adjudications", "slack_bell", "hidden", "selection", "key")


def test_nothing_a_reader_gets_holds_a_code_a_coder_a_note_or_the_keys_place(tmp_path):
    root = repo(tmp_path)
    _code, out, err = sweep(root, *PREPARE)
    printed = out.replace("the key is in the folder given as --key-dir; keep it, and this command's line, from the "
                          "readers\n", "")
    assert printed != out
    blind = root / STUDY_REL / "blind"
    files = list(blind.iterdir())
    texts = [printed, err, *(p.name for p in files), *(p.read_text(encoding="utf-8") for p in files)]
    assert len(texts) == 6
    for text in texts:
        for leak in LEAKS:
            assert leak not in text, leak
    (path,) = [blind / n for n in names(root, "blind")]
    assert all(set(r) == set(ss.INPUT_FIELDS) for r in lines(path))
    listed = [i["path"] for i in json.loads((blind / f"{path.name}{sp.SUFFIX}").read_text())["inputs"]]
    assert listed[0] == f"{STUDY_REL}/study.json" and f"{STUDY_REL}/rows/evidence.csv" in listed
    key = names(root, "hidden")[0]
    listed = [i["path"] for i in json.loads((root / STUDY_REL / "hidden" / f"{key}{sp.SUFFIX}").read_text())["inputs"]]
    assert {f"{STUDY_REL}/{n}" for n in ("selection.csv", "rows/codes-slack_bell.csv",
                                         "rows/adjudications-slack_bell.csv")} <= set(listed)


def test_other_codes_change_only_the_key_and_not_its_name(tmp_path):
    """The whole of what a reader can see (the inputs, their names and records, the output, even the key's name) is the
    same whatever the codes, coders, adjudications, evidence selected by cell or selection order."""
    one, two = repo(tmp_path / "one"), repo(tmp_path / "two", "unit_id\np-001\np-002\np-003\n")
    rows = two / STUDY_REL / "rows"
    for name, changes in (("codes-slack_bell.csv", (("slack_bell,for,", "slack_bell,against,"),
                                                    ("coder-a", "coder-z"), ("ev-001;ev-002", "ev-002"))),
                          ("adjudications-slack_bell.csv", (("slack_bell,tolerates", "slack_bell,for"),
                                                            ("adjudicator-c", "adjudicator-q")))):
        text = (rows / name).read_text(encoding="utf-8")
        for a, b in changes:
            assert a in text
            text = text.replace(a, b)
        (rows / name).write_text(text, encoding="utf-8")
    runs = [sweep(root, *PREPARE, "--parts", "2") for root in (one, two)]
    assert runs[0] == runs[1] and runs[0][0] == 0
    seen = [{k: v for k, v in tree(root).items() if "/blind/" in k} for root in (one, two)]
    assert seen[0] == seen[1] and len(seen[0]) == 4
    assert names(one, "hidden") == names(two, "hidden")
    key = names(one, "hidden")[0]
    assert (one / STUDY_REL / "hidden" / key).read_bytes() != (two / STUDY_REL / "hidden" / key).read_bytes()


def test_the_note_and_downgraded_from_change_no_input_byte(tmp_path):
    one, two = repo(tmp_path / "one"), repo(tmp_path / "two")
    path = two / STUDY_REL / "rows" / "evidence.csv"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("SECRETNOTE coder-a says for,SECRETDOWN quoted", "other,"), encoding="utf-8")
    assert prepared(one)[0].read_bytes() == prepared(two)[0].read_bytes()
    assert names(one, "blind") == names(two, "blind")
    # The records differ only in the hash of the evidence file, which the module's text and the contract note say.
    (a,), (b,) = ([json.loads(p.read_text()) for p in (r / STUDY_REL / "blind").glob("*" + sp.SUFFIX)]
                  for r in (one, two))
    changed = [x["path"] for x, y in zip(a["inputs"], b["inputs"]) if x != y]
    assert changed == [f"{STUDY_REL}/rows/evidence.csv"]
    assert {**a, "inputs": 0} == {**b, "inputs": 0}


def test_a_failed_check_is_refused_without_its_findings(tmp_path):
    root = repo(tmp_path)
    codes = root / STUDY_REL / "rows" / "codes-slack_bell.csv"
    codes.write_text(codes.read_text().replace(",for,B", ",badcode,B"), encoding="utf-8")
    out = refused(root, "the row files fail their checks; run survey-validate", *PREPARE)
    assert out.count("\n") == 1


def test_codes_that_cannot_be_final_are_refused_without_naming_a_unit(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "rows" / "adjudications-slack_bell.csv").unlink()
    out = refused(root, "the study's final codes cannot be worked out; run survey-finalize", *PREPARE)
    assert out.count("\n") == 1


def test_an_unreadable_input_is_not_named(tmp_path, monkeypatch):
    root = repo(tmp_path)
    monkeypatch.setattr(survey_finalize, "hash_inputs", lambda *_a: ([], {}, "'codes-by-coder-a.csv' cannot be read"))
    assert "coder-a" not in refused(root, "an input file cannot be read; run survey-validate", *PREPARE)


def test_a_malformed_study_is_refused_without_its_findings(tmp_path):
    root = repo(tmp_path)
    edit_spec(root, lambda spec: spec.update(sweeps=[]))  # ruling Q1a: not a study.json field
    assert refused(root, f"{STUDY_REL}/study.json is malformed; run survey-validate", *PREPARE).count("\n") == 1


# --------------------------------------------------------------------------- --prepare: refusals
@pytest.mark.parametrize("selection, message", [
    ("unit_id\np-009\n", "selection p-009 is not a unit or evidence id of the study"),
    ("evidence_id\np-001\n", "selection p-001 is not a unit or evidence id of the study"),
    ("unit_id\nwarden-01\n", "selection warden-01 is not a unit or evidence id of the study"),
    ("unit_id\n", "selection is empty"),
    ("unit_id\np-001\np-001\n", "selection names p-001 twice"),
])
def test_a_bad_selection_is_refused(tmp_path, selection, message):
    refused(repo(tmp_path, selection), message, *PREPARE)


@pytest.mark.parametrize("selection", ["", "p-001\n", "unit_id,code\np-001,for\n", "unit_id\n\np-001\n",
                                       "unit_id\n\"p"])
def test_a_file_that_is_not_a_selection_is_refused_without_quoting_it(tmp_path, selection):
    out = refused(repo(tmp_path, selection), f"{STUDY_REL}/selection.csv is not a selection: CSV, one column headed "
                  "unit_id or evidence_id, one id a line", *PREPARE)
    assert out.count("\n") == 1


def test_a_selected_unit_with_no_evidence_row_is_refused(tmp_path):
    root = repo(tmp_path, "unit_id\np-004\n")
    with open(root / STUDY_REL / "rows" / "attribution.csv", "a", encoding="utf-8") as fh:
        fh.write("p-004,warden-01,person,logbook-01,logbook-01#p4,firm,logbook,own,\n")
    refused(root, "selection p-004 has no evidence row to read", *PREPARE)


def _folders(input_dir, key_dir):
    return ("--prepare", "selection.csv", "--input-dir", input_dir, "--key-dir", key_dir)


@pytest.mark.parametrize("input_dir, key_dir", [
    ("blind", "blind"), ("blind", "blind/in"), ("blind/in", "blind"), ("blind", "BLIND"), ("blind/in", "Blind"),
    ("blind", "link"), ("link", "blind/in"), ("blind", f"repo:{STUDY_REL}/blind")])
def test_folders_that_are_one_or_nested_are_refused(tmp_path, input_dir, key_dir):
    root = repo(tmp_path)
    (root / STUDY_REL / "blind" / "in").mkdir()
    (root / STUDY_REL / "link").symlink_to(root / STUDY_REL / "blind")
    refused(root, f"--key-dir {key_dir} and --input-dir {input_dir} are the same folder or one contains the other",
            *_folders(input_dir, key_dir))


def test_folders_are_compared_by_identity_and_a_shared_prefix_is_no_nesting(tmp_path):
    for name in ("a", "a/b", "ab"):
        (tmp_path / name).mkdir()
    a, b, ab = (str((tmp_path / n).resolve()) for n in ("a", "a/b", "ab"))
    assert ss.same_or_nested(a, b) and ss.same_or_nested(b, a) and ss.same_or_nested(a, a)
    assert not ss.same_or_nested(a, ab) and not ss.same_or_nested(b, ab)


@pytest.mark.parametrize("folder, why", [
    ("../x", "is outside the repository"), ("/x", "is outside the repository"),
    ("repo:out", "is outside the study's folder, or is reached through a symbolic link"),
    ("far", "is outside the repository"), ("none", "is not a folder that exists"), ("a//b", "is not an allowed path")])
def test_a_folder_out_of_place_is_refused_and_the_keys_is_not_named(tmp_path, folder, why):
    root = repo(tmp_path)
    (root / "out").mkdir()
    (tmp_path / "away").mkdir()
    (root / STUDY_REL / "far").symlink_to(tmp_path / "away")
    refused(root, f"{folder} {why}", *_folders(folder, "hidden"))
    out = refused(root, f"the folder given as --key-dir {why}", *_folders("blind", folder))
    assert out.count("\n") == 1


def test_a_selection_outside_the_study_is_refused(tmp_path):
    root = repo(tmp_path)
    shutil.copy(root / STUDY_REL / "selection.csv", root / "selection.csv")
    refused(root, "repo:selection.csv is outside the study's folder, or is reached through a symbolic link",
            "--prepare", "repo:selection.csv", *PREPARE[2:])


def test_an_evidence_file_named_from_the_repository_is_read(tmp_path):
    root = repo(tmp_path, mutate=lambda s: s["evidence"].update(file="repo:shared/evidence.csv"))
    (root / "shared").mkdir()
    (root / STUDY_REL / "rows" / "evidence.csv").rename(root / "shared" / "evidence.csv")
    assert len(lines(prepared(root)[0])) == 4


def test_a_file_that_exists_with_other_bytes_is_refused(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    key = root / STUDY_REL / "hidden" / names(root, "hidden")[0]
    for target, shown in ((path, f"{STUDY_REL}/blind/{path.name}"), (key, "the key"),
                          (path.with_name(path.name + sp.SUFFIX), f"{STUDY_REL}/blind/{path.name}{sp.SUFFIX}"),
                          (key.with_name(key.name + sp.SUFFIX), "the key's record")):
        kept = target.read_bytes()
        target.write_bytes(b"mine\n")
        others = [p for p in (path, key) if p != target]
        for p in others:
            p.unlink()  # so that a partial write would show
        out = refused(root, f"{shown} exists with other bytes", *PREPARE)
        assert "hidden" not in out
        target.write_bytes(kept)
        assert sweep(root, *PREPARE)[0] == 0


def test_a_key_folder_where_no_output_goes_is_refused_without_naming_it(tmp_path):
    root = repo(tmp_path)
    out = refused(root, "the key cannot be written there: the place is a declared, gate-covered, ledger or reserved "
                  "one, or is not a plain folder and file", *_folders("blind", "ledger"))
    assert "ledger/" not in out


def test_an_author_study_and_a_plugin_are_refused(tmp_path):
    root = repo(tmp_path / "b")
    edit_spec(root, lambda s: s["evidence"].update(
        format="plugin", reader={"file": "rules/forbidden.txt", "attr": "read", "version": "1"}))
    refused(root, 'evidence format "plugin": its reader plug-in is not loaded by this version, so no row can be given '
            "to a reader", *PREPARE)
    root = repo(tmp_path / "c", mutate=lambda s: s.update(unit={"kind": "author"}))
    refused(root, "an author study has no attribution units to read again", *PREPARE)


# --------------------------------------------------------------------------- all or nothing; never overwriting
@pytest.mark.parametrize("dir_fd", [True, False])
@pytest.mark.parametrize("fail_at", [1, 2, 4])
def test_a_failure_partway_leaves_no_file(tmp_path, monkeypatch, dir_fd, fail_at):
    root = repo(tmp_path)
    if not dir_fd:
        monkeypatch.setattr(sp, "DIR_FD_WRITES", False)
    real, calls = os.link, []

    def link(*args, **kwargs):
        calls.append(args)
        if len(calls) == fail_at:
            raise OSError(5, "invented failure")
        return real(*args, **kwargs)
    monkeypatch.setattr(os, "link", link)
    monkeypatch.setattr(os, "supports_dir_fd", os.supports_dir_fd | {link})
    refused(root, "the files could not be created: invented failure; nothing was written", *PREPARE)
    assert len(calls) == fail_at


@pytest.mark.parametrize("dir_fd", [True, False])
def test_a_file_that_appears_at_the_last_moment_is_not_replaced(tmp_path, monkeypatch, dir_fd):
    """Two runs at once: the other run's file lands after every check, just before this run's."""
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    if not dir_fd:
        monkeypatch.setattr(sp, "DIR_FD_WRITES", False)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    target = root / STUDY_REL / "readings" / f"{digest}.anna.readings.jsonl"
    real = sp.check_guards

    def guards(*args):
        real(*args)
        target.write_text("the other run's\n", encoding="utf-8")
    monkeypatch.setattr(sp, "check_guards", guards)
    code, out, _ = record(root, path)
    assert code == 1 and f"REFUSED: '{target.name}' was created by another run; it is not overwritten" in out
    assert target.read_text() == "the other run's\n" and [p.name for p in target.parent.iterdir()] == [target.name]


# --------------------------------------------------------------------------- --record
def test_record_writes_one_file_per_reader_and_never_again(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    rows = {k: v for k, v in tree(root).items() if "/rows/" in k}
    code, out, _ = record(root, path)
    assert code == 0, out
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    rel = f"{STUDY_REL}/readings/{digest}.anna.readings.jsonl"
    assert lines(root / rel) == [{"input_sha256": digest, "reader": "anna", "sweep": "duty-sweep", **r}
                                 for r in readings_of(path)]
    doc = json.loads((root / (rel + sp.SUFFIX)).read_text())
    assert {"path": f"{STUDY_REL}/blind/{path.name}", "sha256": digest} in doc["inputs"]
    assert "hidden" not in out + json.dumps(doc)
    refused(root, f"{rel} exists; a reading is never overwritten", call=lambda: record(root, path))
    assert record(root, path, "ben")[0] == 0
    assert len(names(root, "readings")) == 2
    assert {k: v for k, v in tree(root).items() if "/rows/" in k} == rows


def _drop(r):
    r.pop()


def _extra(r):
    r.append(dict(r[0]))


def _swap(r):
    r[0], r[1] = r[1], r[0]


def _set(**change):
    return lambda r: r[1].update(change)


@pytest.mark.parametrize("change, message", [
    (_drop, "result covers 3 of 4 input rows"),
    (_extra, "result covers 5 of 4 input rows"),
    (_swap, "row 1: evidence_id ev-001, expected ev-000"),
    (_set(evidence_id="ev-009"), "row 2: evidence_id ev-009, expected ev-001"),
    (_set(evidence_id=7), "row 2: evidence_id 7, expected ev-001"),
    (_set(unit_id="p-002"), "row 2: unit_id p-002, expected p-001"),
    (_set(**{"class": "for"}), "row 2: class for is not declared"),
    (_set(**{"class": ["on-slack"]}), "row 2: class ['on-slack'] is not declared"),
    (_set(confidence="certain"), "row 2: confidence certain is not declared"),
    (_set(reading=" \n"), "row 2: reading is empty, or is not text"),
    (_set(reading=None), "row 2: reading is empty, or is not text"),
    (_set(reading="a\x00b"), "row 2: reading holds a control, format or line-separator character, or is not text"),
    (_set(reading="a\ud800b"), "row 2: reading holds a control, format or line-separator character, or is not text"),
    (_set(used_context="false"), "row 2: used_context is not true or false"),
    (_set(used_context=0), "row 2: used_context is not true or false"),
    (_set(code="for"), "row 2: its fields are not exactly evidence_id, unit_id, class, reading, used_context, "
                       "confidence"),
])
def test_a_bad_result_is_refused(tmp_path, change, message):
    root = repo(tmp_path)
    (path,) = prepared(root)
    result = readings_of(path)
    change(result)
    write_result(root, result)
    refused(root, message, call=lambda: record(root, path))


def test_a_result_that_is_not_a_json_list_is_refused(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, {})
    refused(root, "the result file is not a JSON list", call=lambda: record(root, path))
    (root / STUDY_REL / "result.json").write_text("[", encoding="utf-8")
    code, out, _ = record(root, path)
    assert code == 1 and f"REFUSED: {STUDY_REL}/result.json cannot be read: not valid JSON" in out


@pytest.mark.parametrize("change, why", [
    ({"question": "why"}, "/question: "), ({"classes": []}, "/classes: "), ({"id": "Not A Slug"}, "/id: "),
    ({"confidence": ["high", "high"]}, "/confidence: a value is given twice"),
    ({"classes": ["a\u202eb"]}, "/classes: a value holds a control"),
    ({"classes": ["a\ud800"]}, "/classes: a value holds a control")])
def test_a_bad_sweep_file_is_refused(tmp_path, change, why):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    (root / STUDY_REL / "sweep.json").write_text(json.dumps({**SWEEP, **change}), encoding="utf-8")
    before = tree(root)
    code, out, _ = record(root, path)
    assert code == 1 and f"REFUSED: {STUDY_REL}/sweep.json is not a valid sweep file: {why}" in out
    assert tree(root) == before


def test_an_input_that_was_changed_or_is_the_key_is_refused(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    path.write_bytes(path.read_bytes().replace(b"rang it twice", b"rang it once!"))
    rel = f"{STUDY_REL}/blind/{path.name}"
    refused(root, f"{rel} is not a blind input as survey-sweep wrote it: its name is not its hash",
            call=lambda: record(root, path))
    key = names(root, "hidden")[0]
    out = refused(root, f"{STUDY_REL}/hidden/{key} is not a blind input survey-sweep wrote", "--record", "result.json",
                  "--sweep", "sweep.json", "--input-file", f"hidden/{key}", "--reader", "anna",
                  "--readings-dir", "readings")
    assert "tolerates" not in out
    path.with_name(path.name + sp.SUFFIX).unlink()
    refused(root, f"{rel} has no provenance record survey-sweep wrote for it in this study",
            call=lambda: record(root, path))


@pytest.mark.parametrize("reader", ["Anna", "ANNA", "a.b", "a/b", "../a", "a b", "", "-a", "é", "a\n", "ａ", "a" * 65,
                                    "con:", "a\\b", "K"])
def test_an_unsafe_reader_name_is_a_usage_error(tmp_path, reader):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    before = tree(root)
    code, out, err = record(root, path, reader)
    assert code == 2 and out == "" and err == f"error: {ss.READER_ERROR}\n"
    assert tree(root) == before


# --------------------------------------------------------------------------- --compare
def test_compare_sets_two_parts_and_three_readers_side_by_side(tmp_path):
    root = repo(tmp_path)
    paths = sorted(prepared(root, "--parts", "2"), key=lambda p: lines(p)[0]["evidence_id"])
    for reader, part, cls in (("anna", 0, "on-slack"), ("anna", 1, "other-duty"), ("ben", 0, "other-duty"),
                              ("cleo", 1, "on-slack")):
        result = readings_of(paths[part], cls)
        result[0].update(reading='=1+1, "said"\nover two lines', used_context=True)
        name = f"result-{reader}-{part}.json"  # kept: the readings' record names it (4.6)
        write_result(root, result, name)
        assert record(root, paths[part], reader, name)[0] == 0
    before = tree(root)
    code, out, _ = compare(root)
    assert code == 0, out
    with open(root / STUDY_REL / "report.csv", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert [(r["evidence_id"], r["final:slack_bell"], r["final_evidence_ids:slack_bell"], r["class:anna"],
             r["class:ben"], r["class:cleo"]) for r in rows] == [
        ("ev-000", "for", "ev-001", "on-slack", "other-duty", ""),
        ("ev-001", "for", "ev-001", "on-slack", "other-duty", ""),
        ("ev-003", "tolerates", "ev-003", "other-duty", "", "on-slack"),
        ("ev-005", "NA", "ev-005", "other-duty", "", "on-slack")]
    assert rows[0]["reading:anna"] == '=1+1, "said"\nover two lines'  # as given: the toolkit has no formula rule
    assert (rows[0]["used_context:anna"], rows[1]["used_context:anna"], rows[2]["used_context:ben"]) == (
        "true", "false", "")
    assert "reader anna: 4 of 4 row(s); by class: on-slack 2, other-duty 2" in out
    assert "reader cleo: 2 of 4 row(s); by class: on-slack 2" in out
    after = tree(root)
    assert set(after) - set(before) == {f"{STUDY_REL}/report.csv", f"{STUDY_REL}/report.csv{sp.SUFFIX}"}
    assert all(after[k] == before[k] for k in before)
    assert compare(root)[1].count("unchanged: ") == 2 and tree(root) == after


def test_compare_refuses_a_key_with_an_unread_part(tmp_path):
    root = repo(tmp_path)
    one, two = prepared(root, "--parts", "2")
    write_result(root, readings_of(one))
    assert record(root, one)[0] == 0
    digest = hashlib.sha256(two.read_bytes()).hexdigest()
    refused(root, f"key's input hash {digest} matches no readings file", call=lambda: compare(root))


def _edit(path):
    path.write_bytes(path.read_bytes() + b"\n")


@pytest.mark.parametrize("draft", [False, True])
@pytest.mark.parametrize("changed, stale, call", [
    ("rows/attribution.csv", "blind", record), ("rows/codes-slack_bell.csv", "hidden", lambda r, _p: compare(r)),
    ("result.json", "readings", lambda r, _p: compare(r))])
def test_a_file_made_from_other_bytes_is_out_of_date(tmp_path, draft, changed, stale, call):
    """Rule 4.6: refused, and in a draft study reported."""
    def status(spec):
        spec["status"] = "draft" if draft else "active"
    root = repo(tmp_path, mutate=status)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    if call is not record:
        assert record(root, path)[0] == 0
    _edit(root / STUDY_REL / changed)
    rel = f"{STUDY_REL}/{stale}/{names(root, stale)[0]}"
    if draft:
        code, out, _ = call(root, path)
        assert code == 0 and f"reported: the record of {rel} does not match its inputs" in out
    else:
        out = refused(root, f"{rel} is out of date: its record does not match the files it was made from (4.6); make "
                      "it again in an empty folder", call=lambda: call(root, path))
    assert f"{STUDY_REL}/{changed}" in out and "SECRET" not in out


@pytest.mark.parametrize("mode, flag", [
    ("record", "--record"), ("record", "--sweep"), ("record", "--input-file"), ("record", "--readings-dir"),
    ("compare", "--key-file"), ("compare", "--readings-dir"), ("compare", "--report-file")])
@pytest.mark.parametrize("given, why", [
    ("../../../../../x.csv", "is outside the repository"),
    ("repo:x.csv", "is outside the study's folder, or is reached through a symbolic link")])
def test_every_path_given_stays_in_the_study(tmp_path, mode, flag, given, why):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    args = {"record": {"--record": "result.json", "--sweep": "sweep.json", "--input-file": f"blind/{path.name}",
                       "--reader": "anna", "--readings-dir": "readings"},
            "compare": {"--compare": None, "--key-file": f"hidden/{names(root, 'hidden')[0]}",
                        "--readings-dir": "readings", "--report-file": "report.csv"}}[mode]
    line = [x for k, v in {**args, flag: given}.items() for x in (k, v) if x is not None]
    refused(root, f"{given} {why}", *line)


def test_a_file_the_clean_up_cannot_remove_is_named(tmp_path, monkeypatch):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    real, calls, unlink = os.link, [], os.unlink

    def link(*args, **kwargs):
        calls.append(args)
        if len(calls) == 2:
            raise OSError(5, "invented failure")
        return real(*args, **kwargs)

    def stuck(name, *args, **kwargs):
        if str(name).endswith(".readings.jsonl"):
            raise OSError(1, "invented")
        return unlink(name, *args, **kwargs)
    monkeypatch.setattr(sp, "DIR_FD_WRITES", False)
    monkeypatch.setattr(os, "link", link)
    monkeypatch.setattr(os, "unlink", stuck)
    code, out, _ = record(root, path)
    left = names(root, "readings")
    assert code == 1 and len(left) == 1
    assert out.splitlines()[-1].endswith("now there, from this run or another (check before you remove any): "
                                         f"{STUDY_REL}/readings/{left[0]}")


def test_the_clean_up_leaves_a_file_another_process_put_there(tmp_path, monkeypatch):
    (tmp_path / "t1").write_text("mine", encoding="utf-8")
    real = os.link

    def link(src, dst, **kwargs):
        if str(dst).endswith("two"):
            (tmp_path / "one").unlink()
            (tmp_path / "one").write_text("theirs", encoding="utf-8")
            raise OSError(5, "invented failure")
        return real(src, dst, **kwargs)
    monkeypatch.setattr(os, "link", link)
    with pytest.raises(OSError):
        sp._land([(str(tmp_path / "t1"), str(tmp_path / n), None) for n in ("one", "two")], True)
    assert (tmp_path / "one").read_text(encoding="utf-8") == "theirs"


def test_compare_refuses_changed_or_foreign_files(tmp_path):
    root = repo(tmp_path)
    (path,) = prepared(root)
    write_result(root, readings_of(path))
    assert record(root, path)[0] == 0
    readings = root / STUDY_REL / "readings" / names(root, "readings")[0]
    rel, kept = f"{STUDY_REL}/readings/{readings.name}", readings.read_bytes()
    readings.write_bytes(kept.replace(b'"reader":"anna"', b'"reader":"ben"'))
    refused(root, f"{rel} does not hold this reader's readings of the key's rows", call=lambda: compare(root))
    readings.write_bytes(kept[:-1])
    refused(root, f"{rel} is not a readings file survey-sweep wrote", call=lambda: compare(root))
    readings.write_bytes(kept)
    stray = readings.with_name(readings.name.replace("anna", "Anna.old"))
    stray.write_bytes(kept)
    refused(root, f"{STUDY_REL}/readings/{stray.name} is not named as a readings file", call=lambda: compare(root))
    stray.unlink()
    (readings.parent / "notes.txt").write_text("left alone\n", encoding="utf-8")
    refused(root, f"{STUDY_REL}/report.txt is not a .csv file", call=lambda: compare(root, "report.txt"))
    (root / STUDY_REL / "report.csv").write_text("mine\n", encoding="utf-8")
    refused(root, f"{STUDY_REL}/report.csv exists with other bytes", call=lambda: compare(root))
    codes = "rows/codes-slack_bell.csv"
    code, out, _ = compare(root, codes)
    assert code == 1 and f"'{STUDY_REL}/{codes}' is the same file as" in out
    refused(root, "repo:report.csv is outside the study's folder, or is reached through a symbolic link",
            call=lambda: compare(root, "repo:report.csv"))


# --------------------------------------------------------------------------- usage, the shared helper, the bridge
@pytest.mark.parametrize("args", [
    [], ["--prepare", "selection.csv"], [*PREPARE, "--reader", "anna"], [*PREPARE, "--compare"], [*PREPARE, *PREPARE],
    [*PREPARE, "--parts"], [*PREPARE, "more"], ["--compare", "--key-file", "k"], ["--record", "r", "--reader", "a"]])
def test_usage_errors_exit_2(tmp_path, args):
    root = repo(tmp_path)
    before = tree(root)
    code, out, err = sweep(root, *args)
    assert code == 2 and out == "" and err.startswith("error: usage: survey_sweep.py") and tree(root) == before


@pytest.mark.parametrize("parts", ["0", "-1", "two", "1.5", "٢"])
def test_a_bad_parts_value_is_a_usage_error(tmp_path, parts):
    code, _out, err = sweep(repo(tmp_path), *PREPARE, "--parts", parts)
    assert code == 2 and "--parts is a whole number from 1 to 999999" in err


def test_the_bridge_routes_survey_sweep_and_refuses_root(tmp_path):
    root = repo(tmp_path)
    (root / "scripts").mkdir()
    shutil.copy(ROOT / "scripts" / "claude_researchteam_bridge.sh", root / "scripts")
    shutil.copytree(SURVEY, root / "scripts" / "survey", ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    bridge = ["bash", str(root / "scripts" / "claude_researchteam_bridge.sh")]

    def call(*args):
        return subprocess.run([*bridge, *args], capture_output=True, text=True, env=env, cwd=root)
    res = call("survey-sweep", "tidebell", *PREPARE)
    assert res.returncode == 0 and f"wrote: {STUDY_REL}/blind/sweep-" in res.stdout, res.stdout + res.stderr
    res = call("survey-sweep", "--root", str(tmp_path), "tidebell", *PREPARE)
    assert res.returncode == 2 and "--root is not accepted" in res.stderr
    assert "survey-sweep <project> --prepare <selection file>" in call("help").stdout
