"""Step G: survey-quotecheck, quote re-finding at the locus or against the fetch receipt (contract 5.4, lines 779-789,
and its paragraph of 2026-12-12; rule 1.10, lines 59-62). Offline only: no fetch. Every repository is built from the
invented study in a temporary folder."""
import csv
import io
import json
import sys
import time

import pytest

from survey_support import (
    CLOCK_EXEMPT, CLOCK_MODULES, NETWORK_EXEMPT, NETWORK_MODULES, STUDY_REL, SURVEY, edit_spec, imported_modules, make_repo, run, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_core as core  # noqa: E402
import survey_evidence as ev  # noqa: E402
import survey_quotecheck as qc  # noqa: E402
sys.dont_write_bytecode = _saved

ROWS = f"{STUDY_REL}/rows"
#: The invented study's quoted rows and their loci: ev-001 "the bell at slack" (logbook-01#p3), ev-002 "born in the
#: year 1701" (roll-01#p1), ev-003 "kept the light on the north quay" (register-02#p4), ev-005 "to keep the lamp and the
#: bell" (minutes-01#p2).
TEXTS = {
    "logbook-01": {"logbook-01#p3": "At dusk we rang The Bell at Slack water."},
    "roll-01": {"roll-01#p1": "Item, a warden born in the year 1701."},
    "register-02": {"register-02#p4": "He kept the light on the north quay."},
    "minutes-01": {"minutes-01#p2": "Resolved: to keep the lamp and the bell."},
}


def _corpus(root, texts=TEXTS):
    folder = root / STUDY_REL / "corpus"
    folder.mkdir(exist_ok=True)
    for slug, loci in texts.items():
        (folder / f"{slug}.jsonl").write_text("".join(json.dumps({"locus_id": k, "text": v}) + "\n"
                                                      for k, v in loci.items()), encoding="utf-8")
    edit_spec(root, lambda s: s.update(corpus={"text": "corpus"}))


def _check(root):
    return run(qc, "--root", str(root), "tidebell")


def _set_row(root, rid, **cells):
    path = root / ROWS / "evidence.csv"
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"))))
    for r in rows:
        if r["id"] == rid:
            r.update(cells)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(ev.COLUMNS), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def test_every_quotation_is_re_found_at_its_locus_and_nothing_is_written(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    before = tree(root)
    code, out, _ = _check(root)
    assert code == 0, out
    assert "ev-001: found at logbook-01#p3 (rule 1.10 fold)" in out
    assert "4 quotation(s): 4 found (0 needed the wider fold), 0 not re-found" in out
    assert tree(root) == before


def test_a_counted_quotation_not_at_its_locus_fails(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root, dict(TEXTS, **{"register-02": {"register-02#p4": "He kept the lamp on the south quay."}}))
    code, out, _ = _check(root)
    assert code == 1 and "ev-003: NOT FOUND at register-02#p4" in out and "ERROR [quote-not-found]" in out


def test_in_a_legacy_study_it_is_reported_and_counted_not_failed(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root, dict(TEXTS, **{"register-02": {"register-02#p4": "Nothing here."}}))
    edit_spec(root, lambda s: s.update(status="legacy"))
    code, out, _ = _check(root)
    assert code == 0 and "REPORTED [quote-not-found]" in out and "1 not re-found" in out


def test_a_missing_locus_is_not_re_found(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root, {k: v for k, v in TEXTS.items() if k != "minutes-01"})
    code, out, _ = _check(root)
    assert code == 1 and "ev-005: not re-found: no locus minutes-01#p2" in out


def test_the_corpus_must_be_declared_when_a_row_cites_a_locus(tmp_path):
    root = make_repo(tmp_path)
    code, out, _ = _check(root)
    assert code == 1 and "[corpus-undeclared]" in out


def test_a_malformed_text_store_fails_the_run(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    (root / STUDY_REL / "corpus" / "roll-01.jsonl").write_text("{not json\n", encoding="utf-8")
    code, out, _ = _check(root)
    assert code == 1 and "[corpus-line]" in out


# --------------------------------------------------------------------------- the wider comparison (5.4, 2026-12-12)
def test_rule_1_10s_fold_is_unchanged():
    assert core.fold("ſome ﬁsh æon") == "ſome ﬁsh æon"
    assert ev.receipt_id("https://a.invalid/x", "ſ") != ev.receipt_id("https://a.invalid/x", "s")


@pytest.mark.parametrize("stored, quote", [
    ("the bell at ſlack", "the bell at slack"),
    ("the ﬁrst bell", "the first bell"),
    ("the ﬀ ﬂ ﬃ ﬄ bell", "the ff fl ffi ffl bell"),
    ("the ﬅill and ﬆill bell", "the still and still bell"),
    ("Æthel's bœll", "aethel's boell"),
])
def test_the_wider_fold_finds_long_s_and_ligatures_and_says_so(stored, quote):
    assert qc.refind(quote, stored)[:2] == (True, True)
    assert qc.refind(quote, quote)[:2] == (True, False)


def test_the_wider_fold_is_reported_per_quotation(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root, dict(TEXTS, **{"logbook-01": {"logbook-01#p3": "we rang the bell at ſlack water"}}))
    code, out, _ = _check(root)
    assert code == 0, out
    assert "ev-001: found at logbook-01#p3 (needed the wider fold)" in out and "(1 needed the wider fold)" in out


def test_a_quotation_that_folds_to_nothing_is_never_found():
    assert qc.refind(" ­ ", "anything at all")[0] is False


# --------------------------------------------------------------------------- splices (5.4, lines 785-789)
def test_a_suspected_splice_is_reported_and_changes_no_verdict(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root, dict(TEXTS, **{"register-02": {"register-02#p4": "He kept the light on\nthe north quay."}}))
    code, out, _ = _check(root)
    assert code == 0 and "ev-003: found at register-02#p4 (rule 1.10 fold); splice suspected" in out
    assert "1 suspected splice(s)" in out


def test_a_splice_never_makes_a_non_substring_found():
    stored = "He kept the light on the [column two] north quay."
    found, _wider, spliced = qc.refind("kept the light on the north quay", stored)
    assert found is False and spliced is False


def test_the_map_agrees_with_the_fold_or_is_not_used():
    text = "Soft­ly, a hy-\n  phen and  Été ſpace"
    folded, index = qc.folded_with_map(text, False)
    assert folded == core.fold(text) and len(index) == len(folded)
    assert qc.folded_with_map(text, True)[0] == qc.wide(text)
    assert qc.folded_with_map("ΟΣ", False) is None  # a final sigma: the splice note is not made


# --------------------------------------------------------------------------- receipts, offline only
def _url_row(root, quote="kept the light on the north quay"):
    _set_row(root, "ev-003", locator="https://register.invalid/p4", url="https://register.invalid/p4", quote=quote)


def _receipt(root, url, quote, **over):
    rid = ev.receipt_id(url, quote)
    doc = {"url": url, "quote": quote, "fetched_at": "2026-12-01T00:00:00Z", "quote_fold_sha256": "",
           "status": 200, "final_url": url, "content_type": "text/html", "sha256": "0" * 64, "found": True,
           "context": "... He kept the light on the north quay, they say ...", "reason": "", "receipt_id": rid}
    doc.update(over)
    folder = root / ROWS / "receipts"
    folder.mkdir(exist_ok=True)
    (folder / f"{rid}.json").write_text(json.dumps(doc), encoding="utf-8")


def test_a_row_without_a_receipt_is_reported_as_needing_one_and_nothing_is_fetched(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    _url_row(root)
    before = tree(root)
    code, out, _ = _check(root)
    assert code == 1 and "ev-003: needs a receipt (receipt-missing); nothing was fetched" in out
    assert "(1 need a receipt)" in out and tree(root) == before


def test_a_receipt_re_finds_the_quotation_in_its_context(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    _url_row(root)
    _receipt(root, "https://register.invalid/p4", "kept the light on the north quay")
    code, out, _ = _check(root)
    assert code == 0, out
    assert "ev-003: found in the receipt's context (rule 1.10 fold)" in out


@pytest.mark.parametrize("over, words", [({"found": False}, "the receipt says the quotation was not found"),
                                         ({"context": "something else entirely"}, "NOT FOUND in the receipt"),
                                         ({"receipt_id": "0" * 24}, "receipt-malformed")])
def test_a_receipt_that_does_not_re_find_fails_a_counted_row(tmp_path, over, words):
    root = make_repo(tmp_path)
    _corpus(root)
    _url_row(root)
    _receipt(root, "https://register.invalid/p4", "kept the light on the north quay", **over)
    code, out, _ = _check(root)
    assert code == 1 and words in out


def test_a_receipt_without_context_is_not_re_found(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    _url_row(root)
    url, quote = "https://register.invalid/p4", "kept the light on the north quay"
    _receipt(root, url, quote)
    path = root / ROWS / "receipts" / f"{ev.receipt_id(url, quote)}.json"
    doc = json.loads(path.read_text())
    del doc["context"]
    path.write_text(json.dumps(doc))
    code, out, _ = _check(root)
    assert code == 1 and "no context" in out


# --------------------------------------------------------------------------- determinism, usage, imports
def test_the_output_is_the_same_on_a_second_run(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    assert _check(root) == _check(root)


def test_usage_errors_exit_2(tmp_path):
    root = make_repo(tmp_path)
    assert run(qc, "--root", str(root), "tidebell", "extra")[0] == 2


@pytest.mark.parametrize("module", sorted(p.stem for p in SURVEY.glob("survey_*.py")))
def test_only_the_named_exemptions_import_a_network_or_clock_module(module):
    """SN-1 and rule 1.5 (operator rulings, 2026-12-12): only survey_fetch imports urllib, http.client, socket or
    ssl; only survey_fetch and the query-plan runner's launcher, survey_plan_launch, read the clock. Every other
    survey module is clean of both."""
    names = imported_modules(SURVEY / f"{module}.py")
    if module not in NETWORK_EXEMPT:
        assert not names & NETWORK_MODULES, names
    if module not in CLOCK_EXEMPT:
        assert not names & CLOCK_MODULES, names  # rule 1.5: no clock


def test_the_exemptions_are_exactly_the_named_modules():
    assert NETWORK_EXEMPT == {"survey_fetch"}
    assert CLOCK_EXEMPT == {"survey_fetch", "survey_plan_launch"}
    assert all((SURVEY / f"{m}.py").is_file() for m in NETWORK_EXEMPT | CLOCK_EXEMPT)
    assert not imported_modules(SURVEY / "survey_plan_launch.py") & NETWORK_MODULES


@pytest.mark.parametrize("module", ["survey_validate", "survey_rows"])
def test_the_validator_and_row_checks_do_not_import_the_re_finder_or_the_text_store(module):
    assert not imported_modules(SURVEY / f"{module}.py") & {"survey_quotecheck", "survey_corpus"}


def test_a_highly_repetitive_text_is_checked_quickly():
    text = "a" * 20000
    start = time.perf_counter()
    assert qc.refind("a" * 2000, text) == (True, False, False)
    assert qc.splice("a" * 2000, text, False) is False
    spaced = "a\n" * 5000  # every match of "a a" crosses a line break
    assert qc.refind("a a a", spaced) == (True, False, True)
    assert time.perf_counter() - start < 5


def test_splice_is_bounded_by_max_checks():
    """S2l: splice() stops after ``max_checks`` matches so pathological repetitive text is bounded in time."""
    text = ("a\nb " * 25) + "a b"
    assert qc.splice("a b", text, False) is False  # reaches the trailing unspliced match
    assert qc.splice("a b", text, False, max_checks=5) is True  # stops before reaching the trailing match

