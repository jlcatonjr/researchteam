"""The bibliography explorer: citation code, exporter and the template's fixed properties
(templates/bibliography-explorer/CONTRACT.md).

Export tests copy the invented example inputs to tmp_path, change one thing and run the exporter.
"""
import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "bibliography-explorer"
EXAMPLE = TEMPLATE / "example"
SCRIPT = ROOT / "scripts" / "build_bibliography_explorer.py"

sys.path.insert(0, str(ROOT / "scripts"))
import bibtex_chicago as bc  # noqa: E402
import build_bibliography_explorer as exporter  # noqa: E402


def cite(bib: str) -> str:
    (entry,) = bc.parse_bib(bib)
    fields, _ = bc.decode_entry(entry)
    return "".join(run["text"] for run in bc.render_chicago(entry["type"], fields))


# --------------------------------------------------------------------------- LaTeX and names
@pytest.mark.parametrize("latex, text", [
    (r"Ionu{\c{t}}", "Ionuţ"),
    (r"Mar{\'i}a", "María"),
    (r"\v{S}\'{\i}", "Ší"),
    (r"na\"{\i}ve {\"o} \ss{} \L\'od\'z", "naïve ö ß Łódź"),
    (r"1800--1900 --- A~B", "1800–1900 — A B"),
    (r"R \& D, 50\%, {\emph{Nested {Braces}}}", "R & D, 50%, Nested Braces"),
    (r"``quoted''", "“quoted”"),
])
def test_latex_is_decoded(latex, text):
    assert bc.latex_to_unicode(latex) == text


@pytest.mark.parametrize("latex", [r"\unknowncommand{x}", r"$x^2$", r"{unclosed", r"stray}"])
def test_latex_that_cannot_be_read_is_an_error(latex):
    with pytest.raises(bc.BibError):
        bc.latex_to_unicode(latex)


def test_names_are_read_in_every_form():
    names, et_al = bc.split_names(
        r"Ionu{\c{t}} Example and {{Guild of Makers and Menders}} and de la Fictive, Ana and "
        r"Ludwig van Sample and Brask, Jr., Tolliver and Mononym and others")
    assert names == [
        {"family": "Example", "given": "Ionuţ"},
        {"literal": "Guild of Makers and Menders"},
        {"family": "de la Fictive", "given": "Ana"},
        {"family": "van Sample", "given": "Ludwig"},
        {"family": "Brask", "given": "Tolliver", "suffix": "Jr."},
        {"family": "Mononym"},
    ]
    assert et_al is True


@pytest.mark.parametrize("raw", ["A, B, C, D", "others", "Doe, Jane and {}", "A and others and B"])
def test_a_name_list_that_cannot_be_read_is_an_error(raw):
    with pytest.raises(bc.BibError):
        bc.split_names(raw)


def test_et_al_and_quotes_inside_a_quoted_title():
    assert cite("@article{k, author={Smith, John and others}, title={On ``Being'' Invented}}") == \
        "Smith, John, et al. “On ‘Being’ Invented.”"


# --------------------------------------------------------------------------- parser
def test_parser_reads_macros_cases_quotes_and_comments():
    entries = bc.parse_bib('''
% a comment line with an @ sign
@comment{ignored {nested}}
@string{press = "Invented Press"}
@Book{k1, TITLE = "A {B} C", publisher = press # " Ltd", year = 1901, month = mar,}
''')
    assert entries[0]["key"] == "k1" and entries[0]["type"] == "book"
    assert entries[0]["fields"] == {"title": "A {B} C", "publisher": "Invented Press Ltd",
                                    "year": "1901", "month": "March"}


@pytest.mark.parametrize("bib, message", [
    ("@book{k, title = {unclosed {brace}", "unclosed brace"),
    ("@book{k, title = {a}}\n@book{k, title = {b}}", "used twice"),
    ("@book{k, title = {a}, Title = {b}}", "appears twice"),
    ("@book{k, title = undefinedmacro}", "undefined abbreviation"),
    ("@book{k, title = {a {b}\n@book{j, title = {c}}\n}}", "runs into the next entry"),
    ("@book{, title = {a}}", "no key"),
    ("@book{k, title = {a} year = {2000}}", "comma is missing"),
    ("@book{Key, title = {a}}\n@book{key, title = {b}}", "used twice"),
])
def test_malformed_bib_is_an_error(bib, message):
    with pytest.raises(bc.BibError, match=message):
        bc.parse_bib(bib)


def test_abbreviations_that_grow_without_end_are_refused():
    doubling = '@string{a = "xxxxxxxxxx"}\n' + "@string{a = a # a}\n" * 60
    with pytest.raises(bc.BibError, match="the abbreviations add more than"):
        bc.parse_bib(doubling)


def test_the_abbreviation_cap_is_over_the_whole_file(monkeypatch):
    monkeypatch.setattr(bc, "MAX_MACRO_TEXT", 20)
    bib = '@string{p = "0123456789"}\n@book{a, title = p}\n@book{b, title = p}\n'
    assert [e["fields"]["title"] for e in bc.parse_bib(bib)] == ["0123456789"] * 2  # exactly the cap
    with pytest.raises(bc.BibError, match="entry 'c'.*more than 20 characters"):
        bc.parse_bib(bib + "@book{c, title = p}\n")


# --------------------------------------------------------------------------- Chicago
@pytest.mark.parametrize("bib, expected", [
    ("@book{k, author={Brask, Tolliver and Ana de la Fictive}, title={An Invented History, 1750--1900}, "
     "publisher={Invented Press}, address={Nowhere}, year={1950}, volume={2}, series={Imaginary Studies}, number={7}}",
     "Brask, Tolliver, and Ana de la Fictive. An Invented History, 1750–1900. Vol. 2. Imaginary Studies 7. "
     "Nowhere: Invented Press, 1950."),
    ("@book{k, editor={Ed One and Ed Two}, title={Edited Volume}, publisher={Invented Press}, year={2000}}",
     "One, Ed, and Ed Two, eds. Edited Volume. Invented Press, 2000."),
    ("@book{k, author={A. Author}, editor={Ed One}, title={Collected}, year={2000}}",
     "Author, A. Collected. Edited by Ed One. 2000."),
    ("@article{k, author={Sample, Q. R.}, title={Is This Real?}, journal={Journal of Invented Results}, "
     "volume={12}, number={3}, month=mar, year={2001}, pages={45-67}, DOI={https://doi.org/10.5555/x.1}}",
     "Sample, Q. R. “Is This Real?” Journal of Invented Results 12, no. 3 (March 2001): 45–67. "
     "https://doi.org/10.5555/x.1."),
    ("@incollection{k, author={Placeholder, Pat}, title={A Chapter}, booktitle={The Made-Up Handbook}, "
     "editor={Ed One}, pages={1--9}, publisher={Invented Press}, address={Nowhere}, year={1999}}",
     "Placeholder, Pat. “A Chapter.” In The Made-Up Handbook, edited by Ed One, 1–9. Nowhere: Invented Press, 1999."),
    ("@phdthesis{k, author={Nobody, Nell}, title={On Nothing}, school={University of Nowhere}, year={1980}, "
     "url={https://example.org/a\\_b}}",
     "Nobody, Nell. “On Nothing.” PhD diss., University of Nowhere, 1980. https://example.org/a_b."),
    ("@misc{k, author={{Guild of Makers}}, title={Charter}, howpublished={Invented Archive}, year={1903}, "
     "note={never part of the citation}}",
     "Guild of Makers. “Charter.” Invented Archive. 1903."),
    ("@misc{k, title={Only a Title}}", "“Only a Title.”"),
])
def test_chicago_entries(bib, expected):
    assert cite(bib) == expected


def test_italic_runs_join_to_the_plain_citation():
    (entry,) = bc.parse_bib("@book{k, author={A. Author}, title={The Title}, year={2000}}")
    runs = bc.render_chicago("book", bc.decode_entry(entry)[0])
    assert {"text": "The Title", "italic": True} in runs
    assert "".join(r["text"] for r in runs) == "Author, A. The Title. 2000."


def test_more_than_ten_authors_are_cut_to_seven():
    authors = " and ".join(f"Person{n}, P." for n in range(11))
    text = cite(f"@book{{k, author={{{authors}}}, title={{T}}}}")
    assert "Person6" in text and "Person7" not in text and "et al." in text


def test_unsupported_type_and_bad_doi_are_errors():
    with pytest.raises(bc.BibError, match="unsupported entry type"):
        cite("@techreport{k, title={T}}")
    with pytest.raises(bc.BibError, match="doi"):
        cite("@book{k, title={T}, doi={not-a-doi}}")


# --------------------------------------------------------------------------- exporter
@pytest.fixture
def inputs(tmp_path):
    shutil.copytree(EXAMPLE / "inputs", tmp_path / "in")
    return tmp_path / "in"


def export(inputs, **kw):
    return exporter.build(inputs, kw.get("bib", inputs / "example.bib"), kw.get("literature"))


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path.name}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_example_export_is_current_and_deterministic(inputs, tmp_path):
    """The committed example file is what the exporter writes from the committed inputs."""
    out = tmp_path / "out.json"
    cmd = [sys.executable, str(SCRIPT), str(inputs), "--bib", str(inputs / "example.bib"),
           "--out", str(out), "--report", str(tmp_path / "report.txt")]
    assert subprocess.run(cmd).returncode == 0
    first = out.read_bytes()
    assert subprocess.run(cmd).returncode == 0
    assert out.read_bytes() == first
    assert first == (EXAMPLE / "explorer-data.json").read_bytes()
    assert "does not mean" in (tmp_path / "report.txt").read_text(encoding="utf-8")


def test_established_about_links_and_free_text_sources_are_computed(inputs):
    doc, run, made = export(inputs)
    assert run.errors == []
    ada = next(p for p in doc["persons"] if p["id"] == "ada-wickmere")
    by_value = {a["value"]: a for a in ada["attributes"]}
    assert by_value["1811–1879"] == {"kind": "life-dates", "value": "1811–1879", "established": True,
                                     "evidence_ids": ["ev-001", "ev-002"]}
    assert by_value["Keeper of the pattern book"]["established"] is False
    about = [l for l in doc["links"] if l["relation"] == "about" and l["person_id"] == "ada-wickmere"
             and l["source_id"] == "brask-fictive-1950"]
    assert about == [{"person_id": "ada-wickmere", "source_id": "brask-fictive-1950", "relation": "about",
                      "attribute_kinds": ["life-dates", "origin"], "evidence_ids": ["ev-001", "ev-003"]}]
    free = [s for s in doc["sources"] if s["origin"] == "evidence-citation"]
    assert len(free) == len(made) == 5 and all(s["id"].startswith("ec-") for s in free)
    assert all("chicago" not in s["citation"] for s in free)
    cited = next(e for e in doc["evidence"] if e["id"] == "ev-004")
    assert cited["source_id"] == "guild-charter-1903" and cited["cited_as"].startswith("Charter")
    assert doc["periods"][-1]["established"] is False
    assert "grouped by url" in exporter.report(doc, run, made)


def test_quote_is_kept_exactly_and_other_cells_are_trimmed(inputs):
    edit(inputs / "evidence.csv", '"Wickmere, born', '"  Wickmere, born')
    edit(inputs / "evidence.csv", "ev-003,ada-wickmere,origin,Mirrowmere,", "ev-003,ada-wickmere,origin,  Mirrowmere ,")
    doc, run, _ = export(inputs)
    assert run.errors == []
    ev = {e["id"]: e for e in doc["evidence"]}
    assert ev["ev-001"]["quote"].startswith("  Wickmere")
    assert ev["ev-003"]["value"] == "Mirrowmere"


def test_evidence_basis_reporter_and_note_are_carried(inputs):
    """Contract 1.1: the three optional evidence columns reach the explorer file; empty cells are omitted."""
    doc, run, _ = export(inputs)
    assert run.errors == [] and doc["schema_version"] == "1.3"
    ev = {e["id"]: e for e in doc["evidence"]}
    assert (ev["ev-005"]["basis"], ev["ev-005"]["reporter"], ev["ev-005"]["note"]) == \
        ("reported", "the encyclopedia's anonymous editor", "The entry names no source for this.")
    assert ev["ev-006"]["basis"] == "own" and "reporter" not in ev["ev-006"] and "note" not in ev["ev-006"]
    assert not {"basis", "reporter", "note"} & set(ev["ev-001"])


@pytest.mark.parametrize("kept", [[], ["note"], ["basis", "reporter"]])
def test_an_evidence_file_without_the_optional_columns_is_valid(inputs, kept):
    """An input written for contract 1.0 (thirteen columns) still exports, as does any subset of the three."""
    path = inputs / "evidence.csv"
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"), newline="")))
    columns = [c for c in rows[0] if c not in {"basis", "reporter", "note"} or c in kept]
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, columns, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(out.getvalue(), encoding="utf-8")
    doc, run, _ = export(inputs)
    assert run.errors == []
    carried = {k for e in doc["evidence"] for k in e} & {"basis", "reporter", "note"}
    assert carried == set(kept)


def test_a_reporter_column_without_a_basis_column_is_an_error(inputs):
    edit(inputs / "evidence.csv", "via,audit,basis,reporter,note", "via,audit,reporter,note")
    for row_id in ("ev-005", "ev-006", "ev-009"):
        edit(inputs / "evidence.csv", {"ev-005": "reported,the", "ev-006": "own,,", "ev-009": "reported,Ionuţ"}[row_id],
             {"ev-005": "the", "ev-006": ",", "ev-009": "Ionuţ"}[row_id])
    _, run, _ = export(inputs)
    assert len([e for e in run.errors if "reporter is given without a basis" in e]) == 2


# --------------------------------------------------------------------------- contract 1.2
def add_columns(path: Path, values: dict) -> None:
    """Append columns to a CSV; *values* maps column -> {first cell: value} (other rows empty)."""
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8"), newline="")))
    first = next(iter(rows[0]))
    columns = list(rows[0]) + list(values)
    for row in rows:
        for column, cells in values.items():
            row[column] = cells.get(row[first], "")
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(out.getvalue(), encoding="utf-8")


def strip_1_3(inputs: Path) -> None:
    """The example inputs as a 1.2 project would have them: no passage attributes and no codebook."""
    (inputs / "passage_attributes.csv").unlink()
    (inputs / "codebook.json").unlink()
    cfg = json.loads((inputs / "explorer.json").read_text(encoding="utf-8"))
    del cfg["vocab"]["passage_attributes"]
    (inputs / "explorer.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_a_1_1_input_exports_unchanged_apart_from_the_version(inputs):
    """C8: the example inputs without their 1.2 and 1.3 files give no 1.2 or 1.3 field, only the version."""
    strip_1_3(inputs)
    (inputs / "passages.csv").unlink()
    doc, run, _ = export(inputs)
    assert run.errors == [] and doc["schema_version"] == "1.3" and "passages" not in doc and "codebook" not in doc
    assert "passages" not in doc["meta"]["counts"] and "passage_attributes" not in doc["vocab"]
    text = exporter.dumps(doc)
    assert not re.search(r'"(attribution|counted|not_counted_reason|split|rollup_rule|codebook|levels)"', text)


def test_a_1_2_input_exports_unchanged_apart_from_the_version(inputs):
    """Contract 1.3, section 9: without passage_attributes.csv, codebook.json and vocab.passage_attributes, nothing
    new is written; the passages are as 1.2 wrote them."""
    strip_1_3(inputs)
    doc, run, _ = export(inputs)
    assert run.errors == [] and doc["schema_version"] == "1.3" and "codebook" not in doc
    assert "passage_attributes" not in doc["vocab"] and all("attributes" not in p for p in doc["passages"])


def test_attribution_and_counted_are_carried_and_uncounted_rows_do_not_establish(inputs):
    """C1, C4: closed attribution set; counted true when absent; a row not counted does not establish."""
    add_columns(inputs / "evidence.csv", {
        "attribution": {"ev-001": "secure", "ev-003": "disputed"},
        "counted": {"ev-003": "false", "ev-001": "true"},
        "not_counted_reason": {"ev-003": "attribution-doubtful"}})
    doc, run, _ = export(inputs)
    assert run.errors == []
    ev = {e["id"]: e for e in doc["evidence"]}
    assert ev["ev-001"]["attribution"] == "secure" and "counted" not in ev["ev-001"]
    assert (ev["ev-003"]["attribution"], ev["ev-003"]["counted"], ev["ev-003"]["not_counted_reason"]) == \
        ("disputed", False, "attribution-doubtful")
    ada = next(p for p in doc["persons"] if p["id"] == "ada-wickmere")
    origin = next(a for a in ada["attributes"] if a["kind"] == "origin")
    assert origin["established"] is False       # its only row, ev-003, is not counted
    # "Counted implies secure" is not adopted: a counted spurious row and an uncounted secure row are valid.
    edit(inputs / "evidence.csv", ",secure,true,", ",spurious,true,")
    assert export(inputs)[1].errors == []


def test_an_uncounted_secure_row_is_valid(inputs):
    """C4: "counted implies secure" is not adopted, so a secure row may be not counted."""
    add_columns(inputs / "evidence.csv", {
        "attribution": {"ev-001": "secure"}, "counted": {"ev-001": "false"},
        "not_counted_reason": {"ev-001": "tier-3"}})
    doc, run, _ = export(inputs)
    assert run.errors == []
    ev = {e["id"]: e for e in doc["evidence"]}
    assert (ev["ev-001"]["attribution"], ev["ev-001"]["counted"], ev["ev-001"]["not_counted_reason"]) == \
        ("secure", False, "tier-3")


@pytest.mark.parametrize("cells, message", [
    ({"attribution": {"ev-001": "probable"}}, "is not one of secure, disputed, spurious"),
    ({"counted": {"ev-001": "no"}}, "counted must be empty, 'true' or 'false'"),
    ({"counted": {"ev-001": "false"}}, "needs a not_counted_reason"),
    ({"counted": {"ev-001": "true"}, "not_counted_reason": {"ev-001": "tier-3"}},
     "a counted row has no not_counted_reason"),
    ({"not_counted_reason": {"ev-001": "tier-3"}}, "a counted row has no not_counted_reason"),
])
def test_bad_attribution_or_counted_fails_closed(inputs, cells, message):
    add_columns(inputs / "evidence.csv", cells)
    doc, run, _ = export(inputs)
    assert doc is None and any(message in e for e in run.errors), run.errors


def test_split_codes_and_rollup_rule(inputs):
    """C2: a code is unique per (person, key, split); C3: mixed is a real code with its rollup_rule."""
    path = inputs / "codes.csv"
    path.write_text(path.read_text(encoding="utf-8")
                    + "ada-wickmere,is-master,Held guild office,mixed,true,,ev-004\n", encoding="utf-8")
    doc, run, _ = export(inputs)
    assert doc is None and any("given twice for this person" in e for e in run.errors)
    path.write_text(path.read_text(encoding="utf-8").rstrip("\n").rsplit("\n", 1)[0] + "\n", encoding="utf-8")
    add_columns(path, {"split": {}, "rollup_rule": {}})
    text = path.read_text(encoding="utf-8")
    text = text.replace("ada-wickmere,is-master,Held guild office,Yes,true,reported — guild charter,ev-004,,",
                        "ada-wickmere,is-master,Held guild office,Yes,true,reported — guild charter,ev-004,practice=loan,")
    text += "ada-wickmere,is-master,Held guild office,mixed,true,,ev-004,practice=gift,mixed-if-conflict\n"
    path.write_text(text, encoding="utf-8")
    doc, run, _ = export(inputs)
    assert run.errors == []
    ada = next(p for p in doc["persons"] if p["id"] == "ada-wickmere")
    master = [c for c in ada["codes"] if c["key"] == "is-master"]
    assert [(c["split"], c["value_label"], c.get("rollup_rule")) for c in master] == \
        [("practice=loan", "Yes", None), ("practice=gift", "mixed", "mixed-if-conflict")]
    assert all("split" not in c for c in ada["codes"] if c["key"] != "is-master")
    path.write_text(text + "ada-wickmere,is-master,Held guild office,Yes,true,,ev-004,practice=gift,\n",
                    encoding="utf-8")
    doc, run, _ = export(inputs)
    assert doc is None and any("with split 'practice=gift'" in e for e in run.errors)


def test_a_code_without_split_beside_split_codes_of_the_same_key_is_valid(inputs):
    """C2: an absent split is a split value of its own, so the unsplit code and a split code are two rows."""
    path = inputs / "codes.csv"
    add_columns(path, {"split": {}})
    path.write_text(path.read_text(encoding="utf-8")
                    + "ada-wickmere,is-master,Held guild office,mixed,true,,ev-004,practice=gift\n",
                    encoding="utf-8")
    doc, run, _ = export(inputs)
    assert run.errors == []
    ada = next(p for p in doc["persons"] if p["id"] == "ada-wickmere")
    assert [(c.get("split"), c["value_label"]) for c in ada["codes"] if c["key"] == "is-master"] == \
        [(None, "Yes"), ("practice=gift", "mixed")]


PASSAGE_HEADER = "unit_id,passage_id,evidence_id,person_id,attribution,counted,not_counted_reason\n"


def test_passages_are_read_and_written(inputs):
    """C5: passages.csv with the survey passage list's seven columns."""
    (inputs / "passage_attributes.csv").unlink()     # the example's describe its own passages
    (inputs / "passages.csv").write_text(
        PASSAGE_HEADER + "ada-wickmere,p-01,ev-001,ada-wickmere,secure,true,\n"
        "ada-wickmere,p-02,ev-003,ada-wickmere,disputed,false,attribution-disputed\n", encoding="utf-8")
    doc, run, _ = export(inputs)
    assert run.errors == []
    assert doc["meta"]["counts"]["passages"] == 2
    assert doc["passages"] == [
        {"unit_id": "ada-wickmere", "passage_id": "p-01", "evidence_id": "ev-001", "person_id": "ada-wickmere",
         "attribution": "secure", "counted": True},
        {"unit_id": "ada-wickmere", "passage_id": "p-02", "evidence_id": "ev-003", "person_id": "ada-wickmere",
         "attribution": "disputed", "counted": False, "not_counted_reason": "attribution-disputed"}]
    assert any(i["name"] == "passages.csv" for i in doc["meta"]["inputs"])


@pytest.mark.parametrize("row, message", [
    ("ada-wickmere,p-01,ev-999,ada-wickmere,secure,true,", "unknown evidence id"),
    ("ada-wickmere,p-01,ev-001,tolliver-brask,secure,true,", "is not the evidence row's"),
    ("ada-wickmere,p-01,ev-001,ada-wickmere,probable,true,", "is not one of secure"),
    ("ada-wickmere,p-01,ev-001,ada-wickmere,secure,,", "counted must be 'true' or 'false'"),
    ("ada-wickmere,p-01,ev-001,ada-wickmere,secure,false,", "needs a not_counted_reason"),
    ("ada-wickmere,p-01,ev-001,ada-wickmere,secure,true,tier-x", "a counted passage has no not_counted_reason"),
    (",p-01,ev-001,ada-wickmere,secure,true,", "unit_id: must be a non-empty string"),
    ("ada-wickmere,p-01,ev-001,ada-wickmere,secure,true,\nada-wickmere,p-01,ev-001,ada-wickmere,secure,true,",
     "is given twice"),
])
def test_a_bad_passage_row_fails_closed(inputs, row, message):
    (inputs / "passages.csv").write_text(PASSAGE_HEADER + row + "\n", encoding="utf-8")
    doc, run, _ = export(inputs)
    assert doc is None and any(message in e for e in run.errors), run.errors


def test_passages_with_an_extra_column_fail_closed(inputs):
    (inputs / "passages.csv").write_text(PASSAGE_HEADER.replace("\n", ",locator\n"), encoding="utf-8")
    doc, run, _ = export(inputs)
    assert doc is None and any("columns must be exactly" in e for e in run.errors)


# --------------------------------------------------------------------------- contract 1.3
def test_passage_attributes_and_the_codebook_are_carried(inputs):
    """D1, D3: the example's passage attributes reach each passage; the codebook is carried as given."""
    doc, run, _ = export(inputs)
    assert run.errors == []
    assert [a["id"] for a in doc["vocab"]["passage_attributes"]] == ["genre", "hand"]
    ps = {p["passage_id"]: p for p in doc["passages"]}
    assert ps["pa-01"]["attributes"] == {"genre": "entry", "hand": "scribe"}
    assert ps["pa-04"]["attributes"] == {"genre": "minute"}      # a passage need not have every attribute
    outcomes = {o["key"]: o for o in doc["codebook"]["outcomes"]}
    assert list(outcomes) == ["is-master", "is-keeper"]
    assert outcomes["is-master"]["codebook_file"]["path"].endswith("is-master.md")
    assert "na_codes" not in outcomes["is-master"] and outcomes["is-keeper"]["merges"] == {"sometimes": "once"}
    assert {i["name"] for i in doc["meta"]["inputs"]} >= {"passage_attributes.csv", "codebook.json"}


def test_a_passage_named_on_several_rows_carries_its_attributes_on_each(inputs):
    path = inputs / "passages.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("ionut_glasswright,pa-04,ev-009",
                                                             "ada-wickmere,pa-01,ev-006").replace(
        "ada-wickmere,pa-01,ev-006,ionut_glasswright", "ada-wickmere,pa-01,ev-006,ada-wickmere"), encoding="utf-8")
    edit(inputs / "passage_attributes.csv", "pa-04,genre,minute\n", "")
    doc, run, _ = export(inputs)
    assert run.errors == []
    assert [p["attributes"] for p in doc["passages"] if p["passage_id"] == "pa-01"] == \
        [{"genre": "entry", "hand": "scribe"}] * 2


@pytest.mark.parametrize("row, message", [
    ("pa-99,genre,entry", "unknown passage 'pa-99'"),
    ("pa-04,colour,red", "is not declared in vocab.passage_attributes"),
    ("pa-04,hand,quill", "is not a level code of 'hand'"),
    ("pa-01,genre,letter", "is given twice for passage 'pa-01'"),
])
def test_a_bad_passage_attribute_row_fails_closed(inputs, row, message):
    path = inputs / "passage_attributes.csv"
    path.write_text(path.read_text(encoding="utf-8") + row + "\n", encoding="utf-8")
    doc, run, _ = export(inputs)
    assert doc is None and any(message in e for e in run.errors), run.errors


def test_passage_attributes_without_passages_fail_closed(inputs):
    (inputs / "passages.csv").unlink()
    doc, run, _ = export(inputs)
    assert doc is None and any("given without passages.csv" in e for e in run.errors), run.errors


@pytest.mark.parametrize("old, new, message", [
    ('"levels": [\n        {"code": "own", "label": "Own hand"},\n'
     '        {"code": "scribe", "label": "A scribe\'s hand"}\n      ]', '"levels": []', "levels: must be a non-empty list"),
    ('{"code": "scribe", "label": "A scribe\'s hand"}', '{"code": "own", "label": "A scribe\'s hand"}',
     "the code 'own' is used twice"),
    ('{"code": "own", "label": "Own hand"}', '{"code": "own", "label": "Own hand", "order": "1"}',
     "order must be an integer"),
    ('{"id": "hand", "label": "Whose hand",', '{"id": "hand", "label": "Whose hand", "multi": true,',
     "unknown key multi"),
    ('{"code": "own", "label": "Own hand"}', '{"code": ["own"], "label": "Own hand"}',
     "code: must be a non-empty string"),
    ('{"code": "own", "label": "Own hand"}', '{"code": "own", "label": {"en": "Own"}}',
     "label: must be a non-empty string"),
    ('{"code": "scribe", "label": "A scribe\'s hand"}', '{"code": "scribe", "label": "Own hand"}',
     "the label 'Own hand' is used twice"),
])
def test_a_bad_passage_attribute_vocabulary_fails_closed(inputs, old, new, message):
    edit(inputs / "explorer.json", old, new)
    doc, run, _ = export(inputs)
    assert doc is None and any(message in e for e in run.errors), run.errors


@pytest.mark.parametrize("change, message", [
    (lambda o: o.update(scale="interval"), "scale must be one of nominal, ordinal"),
    (lambda o: o.update(levels=[]), "levels: must be a non-empty list"),
    (lambda o: o.update(key="bad key"), "is not a valid id"),
    (lambda o: o.update(missing=""), "missing: must be a non-empty string"),
    (lambda o: o.update(na_codes=["NA", ""]), "na_codes must be a list of non-empty strings"),
    (lambda o: o.update(merges={"a": ""}), "merges must be an object of non-empty strings"),
    (lambda o: o["codebook_file"].update(sha256="ABC"), "sha256 must be 64 lower-case hex digits"),
    (lambda o: o["codebook_file"].update(text="the codebook"), "unknown key text"),
    (lambda o: o.update(definition="x"), "unknown key definition"),
    (lambda o: o.pop("rollup"), "missing rollup"),
    (lambda o: o.update(levels=[{"code": {"y": 1}, "label": "Yes"}]), "code: must be a non-empty string"),
    (lambda o: o.update(levels=[{"code": ["y"], "label": "Yes"}, {"code": ["y"], "label": "No"}]),
     "code: must be a non-empty string"),
    (lambda o: o.update(levels=[{"code": "yes", "label": "Yes"}, {"code": "no", "label": "Yes"}]),
     "the label 'Yes' is used twice"),
    (lambda o: o.update(present_code=""), "present_code: must be a non-empty string"),
    (lambda o: o["codebook_file"].pop("path"), "codebook_file: missing path"),
    (lambda o: o["codebook_file"].pop("sha256"), "codebook_file: missing sha256"),
    (lambda o: o["codebook_file"].update(path="/home/someone/is-master.md"), "must be repository-relative"),
    (lambda o: o["codebook_file"].update(path="C:/books/is-master.md"), "must be repository-relative"),
    (lambda o: o["codebook_file"].update(path="~/is-master.md"), "must be repository-relative"),
    (lambda o: o["codebook_file"].update(path="codebooks\\is-master.md"), "no backslash"),
    (lambda o: o["codebook_file"].update(path="codebooks/../../is-master.md"), "must not have a '..' segment"),
])
def test_a_bad_codebook_fails_closed(inputs, change, message):
    path = inputs / "codebook.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc["outcomes"][0])
    path.write_text(json.dumps(doc), encoding="utf-8")
    out, run, _ = export(inputs)
    assert out is None and any(message in e for e in run.errors), run.errors


@pytest.mark.parametrize("outcomes", [{"is-master": {}}, "is-master", None])
def test_codebook_outcomes_that_are_not_a_list_fail_closed(inputs, outcomes):
    (inputs / "codebook.json").write_text(json.dumps({"outcomes": outcomes}), encoding="utf-8")
    out, run, _ = export(inputs)
    assert out is None and any("codebook.json outcomes: must be a list" in e for e in run.errors), run.errors


def test_a_codebook_key_given_twice_fails_closed(inputs):
    path = inputs / "codebook.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["outcomes"].append(doc["outcomes"][0])
    path.write_text(json.dumps(doc), encoding="utf-8")
    out, run, _ = export(inputs)
    assert out is None and any("the key 'is-master' is used twice" in e for e in run.errors), run.errors


@pytest.mark.parametrize("value_label, ok", [
    ("Yes", True), ("No", True), ("Not established", True), ("mixed", True),
    ("yes", False),        # a level's code is not its label
    ("Perhaps", False),
])
def test_codes_are_checked_against_the_codebook(inputs, value_label, ok):
    """2.8: a code whose key is an outcome takes a level label, an NA code, the missing code or mixed."""
    edit(inputs / "codes.csv", "Held guild office,Yes,true", f"Held guild office,{value_label},true")
    doc, run, _ = export(inputs)
    assert (run.errors == []) is ok, run.errors
    if not ok:
        assert any(e.startswith("codes.csv row 3: ") and "is not a level label, an NA code, the missing code or "
                   "'mixed' of the outcome 'is-master'" in e for e in run.errors), run.errors


def test_a_code_whose_key_is_not_a_codebook_outcome_is_not_checked(inputs):
    """2.8: flags and other keys pass; the example's 'period' code is not an outcome."""
    edit(inputs / "codes.csv", "ada-wickmere,period,Period,Charter years", "ada-wickmere,period,Period,Whatever")
    assert export(inputs)[1].errors == []


def test_an_na_code_is_accepted(inputs):
    edit(inputs / "codes.csv", "ada-wickmere,is-keeper,Kept the pattern book,Not established,false,,",
         "ada-wickmere,is-keeper,Kept the pattern book,NA,false,,")
    assert export(inputs)[1].errors == []


def test_component_shows_the_evidence_basis_reporter_and_note():
    """Rule 5. A static check, because CI has no JavaScript runtime."""
    source = (TEMPLATE / "explorer.js").read_text(encoding="utf-8")
    for shown in ("row(L.evidenceBasis, ev.basis)", "row(L.reporter, ev.reporter)", "row(L.evidenceNote, ev.note)",
                  '  evidenceBasis: "', '  reporter: "', '  evidenceNote: "'):
        assert shown in source, shown


CASES = [
    ("persons.csv", "ionut_glasswright,person", "ada-wickmere,person", "used twice"),
    ("persons.csv", "middle,1842", "middle,1742", "outside the period"),
    ("persons.csv", "middle,1871", "nowhere,1871", "unknown period"),
    ("persons.csv", "unknown,,", "unknown,1900,", "unestablished period"),
    ("persons.csv", "id,kind,display_name", "id,kind,surprise,display_name", "columns must be exactly"),
    ("evidence.csv", "ev-003,ada-wickmere", "ev 003,ada-wickmere", "not a valid id"),
    ("evidence.csv", "ev-003,ada-wickmere,origin,Mirrowmere,confirmed", "ev-003,ada-wickmere,origin,Mirrowmere,certain", "unknown tier"),
    ("evidence.csv", "ev-003,ada-wickmere,origin,Mirrowmere,confirmed,brask-fictive-1950", "ev-003,ada-wickmere,origin,Mirrowmere,confirmed,no-such-key", "names no .bib entry"),
    ("evidence.csv", "ev-016,unnamed-apprentice,role,not established,not-established,,\"Searched: guild register (fictional)\"", "ev-016,unnamed-apprentice,role,not established,not-established,,", "neither source_id nor citation"),
    ("evidence.csv", "https://example.org/encyclopedia/quillon", "javascript:alert(1)", "not an http"),
    ("evidence.csv", "reported,the encyclopedia's anonymous editor", ",the encyclopedia's anonymous editor", "reporter is given without a basis"),
    ("evidence.csv", "via,audit,basis,reporter,note", "via,audit,basis,reporter,note,extra", "columns must be exactly"),
    ("evidence.csv", "via,audit,basis,reporter,note", "via,audit,basis,reporter,basis", "repeated: basis"),
    ("codes.csv", "Not established,false,,\nionut", "Yes,true,,\nionut", "needs evidence"),
    ("codes.csv", "true,,ev-001", "true,,ev-009", "belongs to another person"),
    ("bios.json", "She was master of the guild.\",\n", "She led the guild.\",\n", "differs from the clauses"),
    ("bios.json", "\"basis\": \"written\",\n    \"verification_state\": \"UNVERIFIED — invented example\"", "\"basis\": \"written\"", "missing verification_state"),
    ("groups.json", "\"caveat\": \"Advisory only. This assessment is the example's own reading of invented rolls and settles nothing.\",", "", "caveat"),
    ("groups.json", "https://example.org/rolls/honour", "ftp://example.org/rolls", "not an http"),
    ("links.csv", "wickmere-letters,attributed", "wickmere-letters,", "needs a role"),
    ("links.csv", "tolliver-brask,brask-fictive-1950", "tolliver-brask,missing-source", "unknown source"),
    ("summaries.jsonl", "\"deemed_by\": \"example generator\", \"basis\": \"abstract\"", "\"deemed_by\": \"\", \"basis\": \"abstract\"", "deemed_by"),
    ("source_attributes.csv", "wickmere-trimming,Kind", "nobody-here,Kind", "unknown source"),
    ("example.bib", "@phdthesis{nobody-thesis-1980", "@techreport{nobody-thesis-1980", "unsupported entry type"),
    ("example.bib", "Mar{\\'i}a", "Mar{\\zz{i}}a", "unknown LaTeX command"),
    ("groups.json", "\"value\": \"Two\"", "\"value\": 2", "value must be a string"),
    ("groups.json", "\"id\": \"standing\"", "\"id\": [\"standing\"]", "not a valid id"),
    ("explorer.json", "\"id\": \"early\"", "\"id\": {\"a\": 1}", "not a valid id"),
    ("summaries.jsonl", "{\"source_id\": \"brask-fictive-1950\"", "{\"source_id\": [\"brask-fictive-1950\"]", "unknown source"),
    ("example.bib", "author  = {Ionu{\\c{t}} Sample and Q. R. Placeholder}", "author  = {others}", "'others' with no name"),
    ("explorer.json", "\"end_year\": 1799", "\"end_year\": 1850", "overlap"),
    ("explorer.json", "\"start_year\": null, \"end_year\": null, \"established\": false", "\"start_year\": null, \"end_year\": null, \"established\": false, \"colour\": 1", "unknown key"),
]


@pytest.mark.parametrize("name, old, new, message", CASES, ids=[f"{c[0]}:{c[3]}" for c in CASES])
def test_a_broken_input_fails_closed(inputs, tmp_path, name, old, new, message):
    edit(inputs / name, old, new)
    out = tmp_path / "out.json"
    proc = subprocess.run([sys.executable, str(SCRIPT), str(inputs), "--bib", str(inputs / "example.bib"),
                           "--out", str(out)], capture_output=True, text=True)
    assert proc.returncode == 1
    assert not out.exists()
    assert message in proc.stdout
    assert "Traceback" not in proc.stderr


def test_a_failed_export_removes_an_earlier_output_and_reports_no_traceback(inputs, tmp_path):
    out = tmp_path / "out.json"
    cmd = [sys.executable, str(SCRIPT), str(inputs), "--bib", str(inputs / "example.bib"), "--out", str(out)]
    assert subprocess.run(cmd, capture_output=True).returncode == 0 and out.exists()
    edit(inputs / "persons.csv", "middle,1842", "middle,1742")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode == 1 and not out.exists()
    assert "was removed" in proc.stderr and "Traceback" not in proc.stderr
    assert list(tmp_path.glob("out.json.*")) == []


def test_a_failed_export_removes_the_earlier_output_even_when_the_report_cannot_be_written(inputs, tmp_path):
    out = tmp_path / "out.json"
    out.write_text("{}", encoding="utf-8")
    edit(inputs / "persons.csv", "middle,1842", "middle,1742")
    proc = subprocess.run([sys.executable, str(SCRIPT), str(inputs), "--bib", str(inputs / "example.bib"),
                           "--out", str(out), "--report", str(tmp_path / "missing" / "r.txt")],
                          capture_output=True, text=True)
    assert proc.returncode == 2 and not out.exists()


def test_an_unwritable_output_path_is_a_usage_error(inputs, tmp_path):
    proc = subprocess.run([sys.executable, str(SCRIPT), str(inputs), "--bib", str(inputs / "example.bib"),
                           "--out", str(tmp_path / "missing" / "out.json"), "--report", str(tmp_path / "r.txt")],
                          capture_output=True, text=True)
    assert proc.returncode == 2 and "Traceback" not in proc.stderr


def test_group_output_omits_empty_optional_fields(inputs):
    edit(inputs / "groups.json", '"value": "Two", "links"', '"value": "Two", "note": "", "evidence_ids": [], "links"')
    doc, run, _ = export(inputs)
    assert run.errors == []
    row = next(p for p in doc["persons"] if p["id"] == "ada-wickmere")["groups"][0]["rows"][0]
    assert set(row) == {"label", "value", "links"}


def test_literature_library_maps_only_agent_authored_records(inputs, tmp_path):
    (inputs / "summaries.jsonl").unlink()
    lib = tmp_path / "literature.jsonl"
    state = "UNVERIFIED — no human resolution performed"
    records = [
        {"key": "brask-fictive-1950", "verification_state": state,
         "relevance": {"summary": "An invented history.", "source": "agent-authored", "deemed_by": "agent-x",
                       "basis": "abstract", "read_url": "https://example.org/r", "caveats": ["snippet only"]}},
        {"key": "sample-question-2001", "verification_state": state,
         "relevance": {"summary": "Another.", "source": "agent-authored", "deemed_by": "agent-x"}},
        {"key": "nobody-thesis-1980", "verification_state": state,
         "relevance": {"summary": "A bib note.", "source": "seeded-from-bib-note"}},
        {"key": "guild-charter-1903", "verification_state": state,
         "relevance": {"summary": "No author recorded.", "source": "agent-authored", "deemed_by": None}},
    ]
    lib.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    doc, run, _ = export(inputs, literature=lib)
    assert run.errors == []
    src = {s["id"]: s for s in doc["sources"]}
    assert src["brask-fictive-1950"]["summary"] == {
        "text": "An invented history.", "deemed_by": "agent-x", "basis": "abstract",
        "read_url": "https://example.org/r", "caveats": ["snippet only"], "verification_state": state}
    assert src["sample-question-2001"]["summary"]["basis"] == "record only"
    assert "summary" not in src["nobody-thesis-1980"]
    assert "summary" not in src["guild-charter-1903"]
    skipped = [w for w in run.warnings if "skipped" in w]
    assert len(skipped) == 2 and "'nobody-thesis-1980'" in skipped[0] and "no relevance.deemed_by" in skipped[1]


def test_a_source_summarised_twice_is_an_error(inputs, tmp_path):
    lib = tmp_path / "literature.jsonl"
    lib.write_text(json.dumps({"key": "brask-fictive-1950", "verification_state": "UNVERIFIED",
                               "relevance": {"summary": "s", "source": "agent-authored", "deemed_by": "a"}}) + "\n")
    _, run, _ = export(inputs, literature=lib)
    assert any("already has a summary" in e for e in run.errors)


def test_usage_error_for_a_missing_directory(tmp_path):
    proc = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "nope"), "--out", str(tmp_path / "o")],
                          capture_output=True, text=True)
    assert proc.returncode == 2


# --------------------------------------------------------------------------- template properties
def test_component_never_parses_markup_or_touches_the_url():
    """CONTRACT.md rule 4: text is text. A static check, because CI has no JavaScript runtime."""
    source = (TEMPLATE / "explorer.js").read_text(encoding="utf-8")
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "DOMParser", "eval(",
                   "new Function", "location.", "history.", "localStorage", "import("):
        assert banned not in source, banned
    assert re.findall(r"^import .*$", source, flags=re.M) == []


def _node_has_structured_clone() -> bool:
    if shutil.which("node") is None:
        return False
    r = subprocess.run(["node", "-e", "process.exit(typeof structuredClone === 'function' ? 0 : 1)"],
                       capture_output=True, timeout=30)
    return r.returncode == 0


@pytest.mark.skipif(not _node_has_structured_clone(), reason="Node is not installed or has no structuredClone")
def test_the_component_test_passes_in_node():
    """Contract 1.2 (C1-C5, C8) in the component: the version check and the new fields, with a DOM shim."""
    r = subprocess.run(["node", str(TEMPLATE / "tests" / "component.test.mjs")], capture_output=True, text=True,
                       timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr


def _node_major() -> int:
    if shutil.which("node") is None:
        return 0
    r = subprocess.run(["node", "-p", "process.versions.node.split('.')[0]"], capture_output=True, text=True,
                       timeout=30)
    return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else 0


def _chrome() -> str | None:
    """The browser test's own search order: $CHROME, then PATH, then the macOS application."""
    if os.environ.get("CHROME"):
        return os.environ["CHROME"] if os.path.exists(os.environ["CHROME"]) else None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(name):
            return shutil.which(name)
    mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    return mac if os.path.exists(mac) else None


@pytest.mark.skipif(_node_major() < 22, reason="Node 22 or later is not installed (the browser test needs WebSocket)")
@pytest.mark.skipif(_chrome() is None, reason="no Chrome or Chromium found ($CHROME, PATH or the macOS application)")
def test_the_browser_test_passes_in_headless_chrome(tmp_path):
    """Contract 1.3, ruling D4 B: the page in a real browser (views, filters, pages, focus, keyboard, 390 px), with
    screenshots of the Passages and Codebook views at 390 and 1280 px written to tmp_path."""
    r = subprocess.run(["node", str(TEMPLATE / "tests" / "browser.test.mjs"), "--out", str(tmp_path)],
                       capture_output=True, text=True, timeout=240)
    assert r.returncode == 0, r.stdout + r.stderr
    assert sorted(p.name for p in tmp_path.glob("*.png")) == \
        ["codebook-1280.png", "codebook-390.png", "passages-1280.png", "passages-390.png"]


def test_component_refuses_a_newer_minor_version_and_shows_the_1_2_and_1_3_fields():
    """A static check that runs without Node: the minor version is checked, and the 1.2 and 1.3 fields are read."""
    source = (TEMPLATE / "explorer.js").read_text(encoding="utf-8")
    assert "const SCHEMA_MINOR = 3;" in source and "Number(m[2]) > SCHEMA_MINOR" in source
    assert 'role: "alert"' in source and "const PAGE_SIZE = 200;" in source
    for shown in ("ev.attribution", "ev.counted === false", "ev.not_counted_reason", "c.split", "c.rollup_rule",
                  "data.passages", "data.vocab.passage_attributes", "ps.attributes", "data.codebook",
                  "o.codebook_file"):
        assert shown in source, shown


def test_example_data_is_marked_invented_and_uses_reserved_addresses():
    data = json.loads((EXAMPLE / "explorer-data.json").read_text(encoding="utf-8"))
    assert "invented" in data["meta"]["notice"].lower()
    text = json.dumps(data)
    assert set(re.findall(r"https?://([^/\"\\]+)", text)) <= {"example.org", "doi.org"}
    assert all(d.startswith("10.5555/") for d in re.findall(r"doi\.org/([^\"\\]+)", text))


def test_vendoring_file_list_is_current():
    listed = {}
    for line in (TEMPLATE / "FILES.sha256").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        listed[path] = digest
    assert set(listed) == {"templates/bibliography-explorer/explorer.js",
                           "templates/bibliography-explorer/explorer.css",
                           "templates/bibliography-explorer/CONTRACT.md",
                           "scripts/build_bibliography_explorer.py", "scripts/bibtex_chicago.py"}
    for path, digest in listed.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, f"{path}: rerun the hash list"
