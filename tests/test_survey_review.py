"""survey-review: a page of declared items (design note docs/design/survey-review-page.design-note.md, sections 2, 3
and 7; operator rulings Q1a to Q7a). Every repository is built from the invented study in a temporary folder; every
item, entry and row below is invented."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from survey_support import ROOT, STUDY_REL, SURVEY, edit_spec, make_repo, run, tree

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_core  # noqa: E402
import survey_finalize  # noqa: E402
import survey_plan_launch  # noqa: E402
import survey_review as sr  # noqa: E402
sys.dont_write_bytecode = _saved

BIB = """@book{marrow1801,
  author = {Marrow, Ida},
  title = {The {Lamp} and the Bell},
  year = 1801,
}
@article{quay1790, author = "Quay, Tom", title = "On Slack Water", journal = "Invented Papers", year = "1790"}
"""


def items_doc() -> dict:
    """Two items that use every field of the items file."""
    return {
        "title": "Open points on the tide-bell", "note": "Read the records first.", "bibliography": "refs.bib",
        "items": [
            {"id": "R-1", "item": "The slack-water row", "problem": "Two readings of one line.",
             "action": "Read the logbook again.", "options": ["Keep", "Drop"], "bib": ["marrow1801"],
             "evidence": ["ev-001", "ev-004"], "evidence_match": ["logbook-0[0-9]#p3", "^[Ii]nvented"],
             "status": "open"},
            {"id": "R-2", "item": "The guild", "problem": "Counted apart?", "options": ["Yes", "Other"],
             "status": "ruled", "ruling": "Apart, as the plan says."},
        ],
    }


def write_items(root, doc, name="review.json"):
    (root / STUDY_REL / name).write_text(json.dumps(doc), encoding="utf-8")


def repo(tmp_path, change=None, mutate=None):
    """The invented study with its items file (*change* edits it in place) and bibliography."""
    root = make_repo(tmp_path, mutate)
    doc = items_doc()
    if change is not None:
        change(doc)
    write_items(root, doc)
    (root / STUDY_REL / "refs.bib").write_text(BIB, encoding="utf-8")
    return root


def review(root, items="review.json", out="review.html"):
    return run(sr, "--root", str(root), "tidebell", items, "--out", out)


def page(root, name="review.html") -> str:
    return (root / STUDY_REL / name).read_text(encoding="utf-8")


def page_data(html: str) -> dict:
    """The inlined data, read as a browser does: up to the first ``</script`` after the block opens."""
    return json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script', html, re.S).group(1))


def built(tmp_path, change=None, rows="") -> tuple:
    root = repo(tmp_path, change)
    add_rows(root, rows)
    code, out, err = review(root)
    assert code == 0, out + err
    return root, page(root)


def add_rows(root, rows: str):
    path = root / STUDY_REL / "rows" / "evidence.csv"
    path.write_text(path.read_text(encoding="utf-8") + rows, encoding="utf-8")


def refused(root, message, items="review.json", out="review.html"):
    """The run exits 1 with exactly *message* in a REFUSED line, and writes nothing."""
    before = tree(root)
    code, printed, err = review(root, items, out)
    assert code == 1, printed + err
    assert f"REFUSED: {message}" in printed, printed
    assert tree(root) == before


def quoted_row(rid, quote="a quoted line", url="", note="") -> str:
    return (f'{rid},warden-01,harbour,North Quay,quoted,src-{rid},Invented source,logbook-01#p1,"{quote}",{url},,,,'
            f"own,,p-001,{note},\n")


# --------------------------------------------------------------------------- the page
def test_the_page_holds_every_item_and_record(tmp_path):
    _root, html = built(tmp_path)
    data = page_data(html)
    assert data["title"] == "Open points on the tide-bell" and data["note"] == "Read the records first."
    first, second = data["items"]
    assert (first["id"], first["problem"], first["action"], first["status"]) == (
        "R-1", "Two readings of one line.", "Read the logbook again.", "open")
    assert (second["id"], second["status"], second["ruling"]) == ("R-2", "ruled", "Apart, as the plan says.")
    assert first["bib"] == [{"key": "marrow1801", "type": "book", "fields": [
        ["author", "Marrow, Ida"], ["title", "The {Lamp} and the Bell"], ["year", "1801"]]}]

    def ids(places):
        return [data["evidence"][p]["cells"][0] for p in places]
    assert data["columns"] == list(sr.SHOWN)
    assert ids(first["evidence"]) == ["ev-001", "ev-004"]
    assert [(m["pattern"], ids(m["rows"])) for m in first["matches"]] == [
        ("logbook-0[0-9]#p3", ["ev-001"]), ("^[Ii]nvented", ["ev-001", "ev-002", "ev-003", "ev-005"])]
    assert len(data["evidence"]) == 5  # a row several pointers name is held once
    assert data["evidence"][0]["cells"] == ["ev-001", "warden-01", "Invented logbook", "logbook-01#p3",
                                            "the bell at slack", "", "own", "", "quoted", "", "p-001"]


def test_a_pattern_is_searched_in_the_note_and_has_no_cap(tmp_path):
    rows = "".join(quoted_row(f"n{i}", note=f"cross-check {i}") for i in range(40))
    _root, html = built(tmp_path, lambda d: d["items"][0].update(evidence_match=["cross-check"]), rows)
    assert len(page_data(html)["items"][0]["matches"][0]["rows"]) == 40


def test_other_is_offered_exactly_once(tmp_path):
    _root, html = built(tmp_path)
    assert [i["options"] for i in page_data(html)["items"]] == [["Keep", "Drop", "Other"], ["Yes", "Other"]]


def test_an_items_file_with_no_pointers_needs_no_bibliography(tmp_path):
    root = repo(tmp_path)
    write_items(root, {"title": "T", "note": "", "items": [
        {"id": "a", "item": "b", "problem": "c", "options": ["d"]}]})
    (root / STUDY_REL / "refs.bib").unlink()
    assert review(root)[0] == 0


def test_the_same_inputs_give_the_same_bytes_and_the_record_lists_them(tmp_path):
    root, html = built(tmp_path)
    record = (root / STUDY_REL / "review.html.provenance.json").read_bytes()
    code, out, _ = review(root)
    assert code == 0 and f"unchanged: {STUDY_REL}/review.html" in out
    assert page(root) == html and (root / STUDY_REL / "review.html.provenance.json").read_bytes() == record
    doc = json.loads(record)
    assert doc["tool"] == "survey-review" and doc["output"] == f"{STUDY_REL}/review.html"
    listed = {i["path"]: i["sha256"] for i in doc["inputs"]}
    for name in ("study.json", "review.json", "refs.bib", "rows/evidence.csv"):
        data = (root / STUDY_REL / name).read_bytes()
        assert listed[f"{STUDY_REL}/{name}"] == hashlib.sha256(data).hexdigest()


def test_the_storage_key_and_export_name_come_from_the_study_and_the_items_file(tmp_path):
    root, html = built(tmp_path)
    digest = hashlib.sha256((root / STUDY_REL / "review.json").read_bytes()).hexdigest()
    first = page_data(html)
    assert first["storage_key"] == f"survey-review:tidebell-survey-review-{digest[:16]}"
    assert first["export_name"] == f"tidebell-survey-review-{digest[:16]}.json"
    doc = items_doc()
    doc["title"] = "Another list"
    write_items(root, doc, "second.json")
    assert review(root, "second.json", "second.html")[0] == 0
    assert page_data(page(root, "second.html"))["storage_key"] != first["storage_key"]


# --------------------------------------------------------------------------- untrusted text
HOSTILE = "</script><script>alert(1)</script><!-- <img src=x onerror=alert(2)> & \u2028"


def test_hostile_text_stays_inert_wherever_it_comes_from(tmp_path):
    def change(doc):
        doc["title"] = doc["note"] = HOSTILE
        doc["items"][0].update(id=HOSTILE, item=HOSTILE, problem=HOSTILE, action=HOSTILE, ruling=HOSTILE,
                               options=[HOSTILE], evidence=["x1"], bib=["bad"])
    root = repo(tmp_path, change)
    (root / STUDY_REL / "refs.bib").write_text("@misc{bad, title = {%s}}\n" % HOSTILE, encoding="utf-8")
    add_rows(root, quoted_row("x1", quote=HOSTILE.replace("\u2028", ""), note=HOSTILE.replace("\u2028", "")))
    code, out, err = review(root)
    assert code == 0, out + err
    html = page(root)
    assert html.count("<script") == 2 and html.count("</script") == 2 and "<!--" not in html and "<img" not in html
    data = page_data(html)  # the text itself is unchanged
    assert data["title"] == HOSTILE and data["items"][0]["options"] == [HOSTILE, "Other"]
    assert HOSTILE.replace("\u2028", "") in data["evidence"][0]["cells"]


def test_a_lone_surrogate_in_the_items_file_does_not_break_the_page(tmp_path):
    _root, html = built(tmp_path, lambda d: d.update(title="half \ud800"))
    assert page_data(html)["title"] == "half \ud800"


@pytest.mark.parametrize("url, link", [
    ("https://example.org/a?b=1", True), ("HTTP://example.org/", True), ("javascript:alert(1)", False),
    ("data:text/html;base64;AAAA", False), ("file:///etc/hosts", False), ("//example.org/", False),
    (" https://example.org/", False), ("java\tscript:alert(1)//https://example.org", False),
    ("http\u017f://example.org/", False), ("https:example.org", False),
])
def test_only_an_http_or_https_url_is_a_link(tmp_path, url, link):
    _root, html = built(tmp_path, lambda d: d["items"][0].update(evidence=["u1"], evidence_match=[]),
                        quoted_row("u1", url=url))
    row = page_data(html)["evidence"][0]
    assert row["link"] is link and url in row["cells"]


def test_the_script_never_writes_html_and_makes_no_request():
    for name in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function(", "fetch(",
                 "XMLHttpRequest", "import("):
        assert name not in sr.SCRIPT
    assert sr.SCRIPT.count(".href = ") == 2  # the evidence link, behind its check, and the export's blob


def test_the_page_names_no_address_but_an_evidence_url_and_its_policy_allows_only_itself(tmp_path):
    url = "https://example.org/leaf"
    _root, html = built(tmp_path, lambda d: d["items"][0].update(evidence=["u1"]), quoted_row("u1", url=url))
    assert re.findall(r"https?://[^\"\\]*", html) == [url]
    assert not re.search(r"<(link|img|iframe|base|object)\b|\ssrc=|@import|url\(", html)
    policy = re.search(r'Content-Security-Policy" content="([^"]*)"', html).group(1)
    assert policy.startswith("default-src 'none'; ") and "unsafe" not in policy
    for tag, directive in (("script", "script-src"), ("style", "style-src")):
        text = re.search(rf"<{tag}>(.*?)</{tag}>", html, re.S).group(1)
        digest = base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
        assert f"{directive} 'sha256-{digest}'" in policy


# --------------------------------------------------------------------------- refusals: the items file
def _drop(key):
    return lambda d: d["items"][0].pop(key)


def _set(**values):
    return lambda d: d["items"][0].update(values)


@pytest.mark.parametrize("change, finding", [
    (lambda d: d.update(extra=1), "/extra: 'extra' is not a field here"),
    (_set(map_section="Views"), "/items/0/map_section: 'map_section' is not a field here"),
    (_set(frame_change=True), "/items/0/frame_change: 'frame_change' is not a field here"),
    (lambda d: d.pop("title"), "/title: required field is missing"),
    (_drop("problem"), "/items/0/problem: required field is missing"),
    (_set(options=[]), "/items/0/options: needs at least 1 item(s), has 0"),
    (_set(options=["A", "A"]), "/items/0/options: an option is given twice"),
    (_set(id="R-2"), "/items/1/id: 'R-2' is used twice"),
    (_set(status="shut"), "/items/0/status: 'shut' is not one of 'open', 'ruled'"),
    (lambda d: d.pop("bibliography"), "/items/0/bib: bib keys are given, and the file names no bibliography"),
    (lambda d: d.update(items=[]), "/items: needs at least 1 item(s), has 0"),
])
def test_an_invalid_items_file_is_refused(tmp_path, change, finding):
    refused(repo(tmp_path, change), f"{STUDY_REL}/review.json is not valid: {finding}")


@pytest.mark.parametrize("text, finding", [
    ("{not json", "not valid JSON: "), ('{"title": "a", "title": "b"}', "the key 'title' is given twice"),
    ("[]", "expected an object, found array"),
])
def test_an_items_file_that_is_not_one_json_object_is_refused(tmp_path, text, finding):
    root = repo(tmp_path)
    (root / STUDY_REL / "review.json").write_text(text, encoding="utf-8")
    refused(root, f"{STUDY_REL}/review.json is not valid: {finding}")


def test_several_findings_are_all_listed(tmp_path):
    root = repo(tmp_path, lambda d: d["items"][0].update(evidence=["no-1"], bib=["no-2"]))
    code, out, _ = review(root)
    assert code == 1 and "evidence id no-1 is not in" in out
    assert "REFUSED: item R-1: bibliography key no-2 is not in" in out and "(and 1 more, listed above)" in out


# --------------------------------------------------------------------------- refusals: the pointers
@pytest.mark.parametrize("change, message", [
    (_set(evidence=["ev-999"]), f"item R-1: evidence id ev-999 is not in {STUDY_REL}/rows/evidence.csv"),
    (_set(bib=["nobody1800"]), f"item R-1: bibliography key nobody1800 is not in {STUDY_REL}/refs.bib"),
    (_set(evidence_match=["(open"]), "item R-1: pattern '(open' is not a valid regular expression: missing )"),
    (_set(evidence_match=["zebra"]), "item R-1: pattern 'zebra' matches no evidence row"),
    (_set(evidence_match=["North Quay"]), "item R-1: pattern 'North Quay' matches no evidence row"),  # value: not read
])
def test_an_unresolved_pointer_is_refused(tmp_path, change, message):
    refused(repo(tmp_path, change), message)


def test_a_pattern_that_runs_too_long_is_stopped_and_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "PATTERN_LIMIT", 1)
    root = repo(tmp_path, _set(evidence_match=["(a+)+$"]))
    add_rows(root, quoted_row("slow", note="a" * 60 + "!"))
    refused(root, "item R-1: pattern '(a+)+$' ran for more than 1 s and was stopped; write a simpler pattern")


def test_the_patterns_share_one_total_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "TOTAL_LIMIT", 1)
    root = repo(tmp_path, _set(evidence_match=["(a+)+$", "^never run"]))
    add_rows(root, quoted_row("slow", note="a" * 60 + "!"))
    runs, real = [], survey_plan_launch.launch
    monkeypatch.setattr(sr.survey_plan_launch, "launch", lambda *a: runs.append(a[1]) or real(*a))
    refused(root, "item R-1: pattern '(a+)+$' was not finished: the patterns together ran for more than 1 s; "
                  "use fewer or simpler ones (and 1 more, listed above)")
    assert len(runs) == 1 and runs[0] <= 1


def test_a_failed_matching_process_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sr.survey_plan_launch, "launch",
                        lambda *_args: (survey_plan_launch.FAILED, None, "status 1"))
    refused(repo(tmp_path), "item R-1: pattern 'logbook-0[0-9]#p3' could not be run: the matching process failed")


# --------------------------------------------------------------------------- refusals: the paths
BAD_PATHS = [("/elsewhere/{}", "is outside the repository"), ("../{}", "is outside the repository"),
             ("repo:{}", "is outside the study's folder"), ("a//{}", "is not an allowed path")]


@pytest.mark.parametrize("shape, why", BAD_PATHS)
def test_a_path_out_of_place_is_refused(tmp_path, shape, why):
    root = repo(tmp_path)
    for name in ("review.json", "refs.bib"):
        shutil.copy(root / STUDY_REL / name, root / name)
    refused(root, f"{shape.format('review.json')} {why}", items=shape.format("review.json"))
    refused(root, f"{shape.format('p.html')} {why}", out=shape.format("p.html"))
    doc = items_doc()
    doc["bibliography"] = shape.format("refs.bib")
    write_items(root, doc)
    refused(root, f"{shape.format('refs.bib')} {why}")


def test_a_link_out_of_the_repository_or_the_study_is_refused(tmp_path):
    root = repo(tmp_path)
    study = root / STUDY_REL
    shutil.copy(study / "review.json", tmp_path / "away.json")
    shutil.copy(study / "review.json", root / "near.json")
    (study / "far-link.json").symlink_to(tmp_path / "away.json")
    (study / "near-link.json").symlink_to(root / "near.json")
    refused(root, "far-link.json is outside the repository", items="far-link.json")
    refused(root, "near-link.json is outside the study's folder, or is reached through a symbolic link",
            items="near-link.json")


def test_a_repo_rooted_path_inside_the_study_is_read(tmp_path):
    assert review(repo(tmp_path), items=f"repo:{STUDY_REL}/review.json")[0] == 0


def test_a_missing_items_file_or_bibliography_is_refused(tmp_path):
    root = repo(tmp_path)
    refused(root, f"'{STUDY_REL}/none.json' does not exist", items="none.json")
    (root / STUDY_REL / "refs.bib").unlink()
    refused(root, f"'{STUDY_REL}/refs.bib' does not exist")


def test_a_bibliography_that_cannot_be_read_is_refused(tmp_path, monkeypatch):
    root = repo(tmp_path)
    (root / STUDY_REL / "refs.bib").write_text("@book{open1, title = {never closed", encoding="utf-8")
    refused(root, f"{STUDY_REL}/refs.bib cannot be read: entry 'open1' (line 1): unclosed brace")
    monkeypatch.setitem(sys.modules, "bibtex_chicago", None)  # a repository without the reader
    refused(root, f"{STUDY_REL}/refs.bib cannot be read: scripts/bibtex_chicago.py, which reads it, is not in this")


# --------------------------------------------------------------------------- refusals: the output and the study
def test_a_bibliography_that_is_not_utf_8_is_refused(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "refs.bib").write_bytes(b"@book{a, title = {\xff}}")
    refused(root, f"{STUDY_REL}/refs.bib cannot be read: ")


def test_an_input_that_cannot_be_hashed_is_refused(tmp_path, monkeypatch):
    root = repo(tmp_path)
    monkeypatch.setattr(survey_finalize, "hash_inputs", lambda *_a: ([], {}, "an input cannot be read"))
    refused(root, "an input cannot be read")


def test_an_evidence_file_that_changes_during_the_run_is_refused(tmp_path, monkeypatch):
    root = repo(tmp_path)
    real = survey_finalize.rows_from_bytes
    monkeypatch.setattr(survey_finalize, "rows_from_bytes", lambda _d, *rest: real(b"id\n", *rest))
    refused(root, f"{STUDY_REL}/rows/evidence.csv changed while it was read; nothing was written")


@pytest.mark.parametrize("out", [b"not json", b"[]", b"{}", b'{"matches": 3}'])
def test_an_unusable_result_from_the_matching_process_is_refused(tmp_path, monkeypatch, out):
    root = repo(tmp_path)
    monkeypatch.setattr(sr.survey_plan_launch, "launch", lambda *_a: (survey_plan_launch.FINISHED, out, ""))
    refused(root, "item R-1: pattern 'logbook-0[0-9]#p3' could not be run: the matching process gave no usable result")


def test_an_output_that_is_not_html_is_refused(tmp_path):
    refused(repo(tmp_path), f"{STUDY_REL}/review.txt is not an .html file", out="review.txt")


def test_an_output_that_exists_with_other_bytes_is_refused(tmp_path):
    root = repo(tmp_path)
    (root / STUDY_REL / "review.html").write_text("mine\n", encoding="utf-8")
    refused(root, f"'{STUDY_REL}/review.html' exists with other contents")


def test_the_output_target_is_checked_before_an_existing_file_is_read(tmp_path, monkeypatch):
    root = repo(tmp_path)
    (root / STUDY_REL / "ledger" / "review.html").write_text("mine\n", encoding="utf-8")
    monkeypatch.setattr(survey_finalize, "read_capped", _no_html(survey_core.read_capped))
    refused(root, f"'{STUDY_REL}/ledger/review.html' is in the ledger folder", out="ledger/review.html")


def _no_html(read):
    def guarded(path, cap):
        assert not str(path).endswith(".html"), "the output was read before its place was checked"
        return read(path, cap)
    return guarded


def test_an_output_in_a_missing_folder_is_refused(tmp_path):
    refused(repo(tmp_path), f"the folder of '{STUDY_REL}/none/p.html' does not exist", out="none/p.html")


def test_an_evidence_file_that_fails_its_checks_is_refused(tmp_path):
    root = repo(tmp_path)
    add_rows(root, "bad,warden-01,harbour,North Quay,quoted,s,Invented,l-1#p1,a line,,,,,reported,,p-001,,\n")
    refused(root, "the evidence file fails its checks; run survey-validate")


def test_a_missing_evidence_file_is_refused(tmp_path):
    root = repo(tmp_path, mutate=lambda spec: spec.update(status="draft"))
    for name in ("evidence.csv", "codes-slack_bell.csv", "adjudications-slack_bell.csv", "attribution.csv"):
        (root / STUDY_REL / "rows" / name).unlink()
    refused(root, f"{STUDY_REL}/rows/evidence.csv does not exist")


def test_a_plugin_evidence_format_is_refused(tmp_path):
    def plugin(spec):
        spec["evidence"]["format"] = "plugin"
        spec["evidence"]["reader"] = {"file": "rules/forbidden.txt", "attr": "read", "version": "1"}
    refused(repo(tmp_path, mutate=plugin), 'evidence format "plugin"')


def test_a_malformed_specification_is_refused(tmp_path):
    root = repo(tmp_path)
    edit_spec(root, lambda spec: spec.update(review_items="review.json"))  # ruling Q1a: not a study.json field
    refused(root, f"{STUDY_REL}/study.json is malformed; run survey-validate")


@pytest.mark.parametrize("args", [["tidebell", "review.json"], ["tidebell", "--out", "p.html"],
                                  ["tidebell", "review.json", "--out"],
                                  ["tidebell", "review.json", "more", "--out", "p.html"]])
def test_usage_errors_exit_2(tmp_path, args):
    root = repo(tmp_path)
    before = tree(root)
    code, out, err = run(sr, "--root", str(root), *args)
    assert code == 2 and out == "" and err.startswith("error: usage: survey_review.py")
    assert tree(root) == before


# --------------------------------------------------------------------------- open errors (rulings E1, E2 and E4)
BAD = "bad{},warden-01,harbour,North Quay,quoted,s,Invented,l-1#p1,{},,,,,reported,,p-001,,\n"  # no reporter


def unfinished(root, out="review.html"):
    return run(sr, "--root", str(root), "tidebell", "review.json", "--out", out, "--with-errors")


def test_without_errors_the_option_changes_nothing(tmp_path):
    root = repo(tmp_path)
    assert review(root)[0] == 0
    code, out, _ = unfinished(root, "second.html")
    assert code == 0 and "UNFINISHED" not in out
    assert page(root) == page(root, "second.html") and "open_errors" not in page_data(page(root))


def test_an_unfinished_page_lists_the_errors_and_marks_the_record(tmp_path):
    root = repo(tmp_path, lambda d: d["items"][0].update(evidence=["ev-001", "bad0"]))
    clean = repo(tmp_path / "clean")
    add_rows(root, "".join(BAD.format(i, "a line") for i in range(21)))
    refused(root, "the evidence file fails its checks; run survey-validate")  # the default stays
    code, out, err = unfinished(root)
    assert code == 0 and "UNFINISHED: the page shows 21 open error(s)" in out, out + err
    data = page_data(page(root))
    assert data["open_errors"]["count"] == 21
    [group] = data["open_errors"]["groups"]
    assert group["count"] == 21 and len(group["first"]) == sr.ERRORS_SHOWN == 20
    good, bad = (data["evidence"][i] for i in data["items"][0]["evidence"][:2])
    assert "errors" not in good and len(bad["errors"]) == 1 and bad["errors"][0].startswith(group["rule"] + ": ")
    assert review(clean)[0] == 0
    key = page_data(page(clean))["storage_key"]
    assert data["storage_key"].endswith("-unfinished") and data["storage_key"] != key
    assert data["export_name"].endswith("-unfinished.json")


def test_errors_in_the_codes_file_do_not_refuse_an_unfinished_page(tmp_path):
    root = repo(tmp_path)
    codes = root / STUDY_REL / "rows" / "codes-slack_bell.csv"
    codes.write_text(codes.read_text(encoding="utf-8").replace(",for,A,", ",perhaps,A,"), encoding="utf-8")
    refused(root, "the evidence file fails its checks")
    assert unfinished(root)[0] == 0
    assert page_data(page(root))["open_errors"]["count"] >= 1


def test_marks_follow_the_line_a_row_starts_on_and_only_the_evidence_file(tmp_path):
    root = repo(tmp_path, lambda d: d["items"][0].update(evidence=["ev-001"], evidence_match=["l-1#p1"]))
    add_rows(root, quoted_row("long", quote="a line\nand another") + BAD.format(0, "a line"))
    codes = root / STUDY_REL / "rows" / "codes-slack_bell.csv"
    codes.write_text(codes.read_text(encoding="utf-8").replace(",for,A,", ",perhaps,A,"), encoding="utf-8")
    assert unfinished(root)[0] == 0
    data = page_data(page(root))
    assert any(w.endswith("codes-slack_bell.csv:2") for g in data["open_errors"]["groups"] for w, _m in g["first"])
    marked = [r["cells"][0] for r in data["evidence"] if "errors" in r]
    assert marked == ["bad0"]  # reached by a pattern; ev-001, on line 2 as the bad code is, is not marked


@pytest.mark.parametrize("name, rule", [("attribution.csv", "unit-unknown"), ("registry.csv", "person-unknown")])
def test_a_side_file_that_cannot_be_read_does_not_mark_every_record(tmp_path, name, rule):
    root = repo(tmp_path)
    path = root / STUDY_REL / "rows" / name
    path.write_text("extra," + path.read_text(encoding="utf-8"), encoding="utf-8")
    assert unfinished(root)[0] == 0
    data = page_data(page(root))
    assert data["open_errors"]["unread"] == {rule: f"{STUDY_REL}/rows/{name}"}
    assert rule in {g["rule"] for g in data["open_errors"]["groups"]}
    assert not any("errors" in r for r in data["evidence"])


def test_the_groups_are_ordered_by_count():
    found = [survey_core.Finding(r, "f:1", "m") for r in ("b", "a", "c", "c")]
    assert [(g["rule"], g["count"]) for g in sr.error_groups(found)] == [("c", 2), ("a", 1), ("b", 1)]


def test_the_script_says_unfinished_on_the_page_beside_the_choices_and_in_the_export():
    for text in ('(open ? "Unfinished: " : "") + data.title', '(open ? "Unfinished page. " : "")',
                 "open error(s) in its row files", "codes blind",
                 "Object.entries(open.unread)", " is missing or could not be read, so every row may show ",
                 "open ? { unfinished: true, open_errors: open.count } : {}"):
        assert text in sr.SCRIPT


@pytest.mark.parametrize("shape", ["plugin", "specification", "encoding", "pointer"])
def test_the_option_lets_no_other_refusal_through(tmp_path, shape):
    root = repo(tmp_path, (lambda d: d["items"][0].update(evidence=["absent"])) if shape == "pointer" else None)
    path = root / STUDY_REL / "rows" / "evidence.csv"
    if shape == "plugin":
        edit_spec(root, lambda spec: spec["evidence"].update(
            format="plugin", reader={"file": "rules/forbidden.txt", "attr": "read", "version": "1"}))
    elif shape == "specification":
        edit_spec(root, lambda spec: spec.update(review_items="review.json"))
    elif shape == "encoding":
        path.write_bytes(path.read_bytes() + b"\xff\n")
    before = tree(root)
    code, out, _ = unfinished(root)
    assert code == 1 and "REFUSED: " in out and tree(root) == before


@pytest.mark.parametrize("damage", [
    lambda t: t + t.splitlines()[1] + "\n",  # an id twice
    lambda t: t.replace("ev-001,", ",", 1),  # an empty id
    lambda t: t.replace("id,", "key,", 1),  # other columns
    lambda t: t + "short,row\n", lambda t: t + BAD.format("n", "nul \x00 here"), lambda t: t + 'x,"open quote\n',
])
def test_rows_that_cannot_be_told_apart_still_refuse(tmp_path, damage):
    root = repo(tmp_path)
    path = root / STUDY_REL / "rows" / "evidence.csv"
    path.write_text(damage(path.read_text(encoding="utf-8")), encoding="utf-8")
    before = tree(root)
    code, out, _ = unfinished(root)
    assert code == 1 and "REFUSED: the evidence file fails its checks" in out and tree(root) == before


def test_an_error_message_that_quotes_markup_stays_inert(tmp_path):
    root = repo(tmp_path)
    hostile = "</script><script>alert(1)</script>"
    add_rows(root, quoted_row("h1").replace("harbour", hostile))  # an undeclared attribute kind, quoted in the error
    assert unfinished(root)[0] == 0
    html = page(root)
    assert html.count("<script") == 2 and html.count("</script") == 2
    assert any(hostile in message for g in page_data(html)["open_errors"]["groups"] for _w, message in g["first"])


@pytest.mark.parametrize("module, args", [
    ("survey_basis", []), ("survey_finalize", ["--out", "final.csv"]),
    ("survey_sweep", ["--prepare", "review.json", "--input-dir", "rows", "--key-dir", "rows"])])
def test_the_other_commands_have_no_such_option(tmp_path, module, args):
    root = repo(tmp_path)
    add_rows(root, BAD.format(0, "a line"))
    command = __import__(module)
    if module != "survey_sweep":  # its refusal of failing rows: tests/test_survey_sweep.py
        assert run(command, "--root", str(root), "tidebell", *args)[0] == 1
    assert run(command, "--root", str(root), "tidebell", *args, "--with-errors")[0] == 2


# --------------------------------------------------------------------------- the bridge
def test_the_bridge_routes_survey_review_and_refuses_root(tmp_path):
    root = repo(tmp_path)
    (root / "scripts").mkdir()
    for name in ("claude_researchteam_bridge.sh", "bibtex_chicago.py"):
        shutil.copy(ROOT / "scripts" / name, root / "scripts")
    shutil.copytree(SURVEY, root / "scripts" / "survey", ignore=shutil.ignore_patterns("__pycache__"))
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PATH"] = os.path.dirname(sys.executable) + os.pathsep + env.get("PATH", "")
    bridge = ["bash", str(root / "scripts" / "claude_researchteam_bridge.sh")]

    def call(*args):
        return subprocess.run([*bridge, *args], capture_output=True, text=True, env=env, cwd=root)
    res = call("survey-review", "tidebell", "review.json", "--out", "review.html")
    assert res.returncode == 0 and f"wrote: {STUDY_REL}/review.html" in res.stdout, res.stdout + res.stderr
    assert not list((root / "scripts").rglob("__pycache__"))
    res = call("survey-review", "--root", str(tmp_path), "tidebell", "review.json", "--out", "p.html")
    assert res.returncode == 2 and "--root is not accepted" in res.stderr
    assert "survey-review <project> <items file> --out <file.html>" in call("help").stdout
