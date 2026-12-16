"""``survey-review <project> <items file> --out <file.html>`` (design note
``docs/design/survey-review-page.design-note.md``, sections 2, 3, 4 and 7; operator rulings Q1a to Q7a): write one
self-contained HTML page that lists the items of a declared items file with their options and the records they point
to, so that a person can choose and export the choices.

- **Items file** (Q1a): JSON, named on the command line, inside the study's folder; its shape is :data:`ITEMS`. An
  unknown key is an error. Nothing is parsed from prose (Q2a). "Other" is added to the options of each item that does
  not already offer it.
- **Evidence checks first** (rule 1.2), as ``survey-basis`` runs them; this module keeps no copy of the rules.
- **Pointers** are resolved or refused (Q5a): ``bib`` keys in the bibliography the items file names (Q3a), shown as
  the file records them; ``evidence`` ids; ``evidence_match`` patterns over ``citation``, ``locator`` and ``note`` of
  every row, whatever its attribute kind, with no cap and the count shown (Q4a).
- **Patterns** are Python regular expressions, case-sensitive unless they say otherwise (``(?i)``). Each runs in a
  child process under a wall-clock limit, held by ``survey_plan_launch``; one that passes it is refused,
  and so is a page whose patterns together pass ``TOTAL_LIMIT``.
- **The page** treats every text as untrusted. This module puts project text in one place only, a JSON data block with
  ``<``, ``>`` and ``&`` escaped; the script shows it with ``textContent``. An evidence ``url`` is a link only when it
  is http or https. A content security policy allows the page's own script and style, by hash, and no request. Fonts
  are the system's (Q6a).
- **Choices** are kept in the browser's ``localStorage`` until exported. Some browsers share it among the pages opened
  from disk, so another local page may be able to read them.
- The page writes no study file, signs nothing and records no ruling: an exported choice is a proposal.

Exit 0 when written (or unchanged), 1 when refused, 2 on a usage error.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import survey_plan_launch  # noqa: E402
from survey_core import (  # noqa: E402
    MAX_JSON_BYTES, Finding, SurveyUsageError, load_json_strict, parse_args, print_findings, q, read_contained,
    reason, refuse, sha256_bytes, split_flags, usage_exit,
)
from survey_evidence import COLUMNS as EVIDENCE_COLUMNS, check_row_files  # noqa: E402
from survey_final import locate_in_study  # noqa: E402
from survey_finalize import hash_inputs, write_outputs  # noqa: E402
from survey_provenance import MAX_INPUT_BYTES, make_record, record_bytes  # noqa: E402
from survey_spec import NONEMPTY, STR, Arr, O, Obj, PathStr, R, Str, check_shape, load_study  # noqa: E402
from survey_tables import rows_from_bytes  # noqa: E402

PROG = "survey_review.py"
TOOL = "survey-review"
USAGE = f"usage: {PROG} [--root DIR] <project> <items file> --out <file.html>"
OTHER = "Other"
#: The evidence columns a record shows (design note, section 2) and those a pattern is searched in.
SHOWN = ("id", "person_id", "citation", "locator", "quote", "url", "basis", "reporter", "tier", "note", "unit_id")
SEARCHED = ("citation", "locator", "note")
#: The seconds one pattern may run (not ruled; the tool's choice).
PATTERN_LIMIT = 30
#: The seconds all the patterns of one page may run together (not ruled; the tool's choice).
TOTAL_LIMIT = 300
MATCH_CHILD = HERE / "survey_review_match.py"

#: The items file, in the rule table's terms (``survey_spec``).
ITEMS = Obj({
    "title": R(NONEMPTY), "note": R(STR), "bibliography": O(PathStr()),
    "items": R(Arr(Obj({
        "id": R(NONEMPTY), "item": R(NONEMPTY), "problem": R(NONEMPTY), "action": O(STR),
        "options": R(Arr(NONEMPTY, 1)),
        "bib": O(Arr(NONEMPTY)), "evidence": O(Arr(NONEMPTY)), "evidence_match": O(Arr(NONEMPTY)),
        "status": O(Str(enum=("open", "ruled"))), "ruling": O(STR),
    }), 1)),
})

# ASCII only: with Unicode case folding, "httpſ" would count as "https".
_WEB_URL = re.compile(r"https?://[^\s\\]+", re.IGNORECASE | re.ASCII)


# --------------------------------------------------------------------------- the inputs
def check_items(doc) -> list:
    """What is wrong with the parsed items file, as findings: its shape, then what the shape cannot say."""
    findings: list = []
    check_shape(ITEMS, doc, "", findings, [])
    if findings:
        return findings
    seen = set()
    for i, item in enumerate(doc["items"]):
        if item["id"] in seen:
            findings.append(Finding("id-duplicate", f"/items/{i}/id", f"{q(item['id'])} is used twice"))
        seen.add(item["id"])
        if len(set(item["options"])) != len(item["options"]):
            findings.append(Finding("option-duplicate", f"/items/{i}/options", "an option is given twice"))
        if item.get("bib") and "bibliography" not in doc:
            findings.append(Finding("bibliography-missing", f"/items/{i}/bib", "bib keys are given, and the file "
                                    "names no bibliography"))
    return findings


def locate_given(study, declared: str, what: str) -> tuple:
    """``(ResolvedPath, "")`` or ``(None, refusal)`` for a file given to this command directly, which lies inside the
    study's folder."""
    rp, errors = locate_in_study(study, declared, what)
    if not errors:
        return rp, ""
    print_findings(errors)
    if {f.rule for f in errors} & {"path-absolute", "path-dotdot", "path-outside"}:
        return None, f"{declared} is outside the repository"
    if errors[0].rule == f"{what}-place":
        return None, f"{declared} is outside the study's folder, or is reached through a symbolic link"
    return None, f"{declared} is not an allowed path"


def read_bibliography(data: bytes) -> tuple:
    """``({key: entry}, "")`` or ``({}, why)``, read by the bibliography explorer's BibTeX reader
    (``scripts/bibtex_chicago.py``), which refuses a file it cannot read in full."""
    scripts = str(HERE.parent)
    if scripts not in sys.path:
        sys.path.append(scripts)
    try:
        from bibtex_chicago import BibError, parse_bib
    except ImportError:
        return {}, "scripts/bibtex_chicago.py, which reads it, is not in this repository; run researchteam update"
    try:
        return {e["key"]: e for e in parse_bib(data.decode("utf-8-sig"))}, ""
    except (BibError, UnicodeDecodeError) as exc:
        return {}, reason(exc)


def find_matches(pattern: str, texts: list, allowance: survey_plan_launch.Allowance) -> tuple:
    """``(positions, "")`` or ``(None, why)``: the rows *pattern* matches, found in the child process, within its own
    limit and what is left of the page's *allowance*."""
    left = allowance.left()
    spent = f"was not finished: the patterns together ran for more than {TOTAL_LIMIT:g} s; use fewer or simpler ones"
    if not left:
        return None, spent
    # ASCII JSON, not canonical_json: a lone surrogate, which a JSON string may hold, has no UTF-8 form.
    payload = json.dumps({"pattern": pattern, "texts": texts}).encode("ascii")
    status, out, _why = survey_plan_launch.launch(payload, min(PATTERN_LIMIT, left), MATCH_CHILD)
    if status == survey_plan_launch.KILLED:
        if left < PATTERN_LIMIT:
            return None, spent
        return None, f"ran for more than {PATTERN_LIMIT:g} s and was stopped; write a simpler pattern"
    if status != survey_plan_launch.FINISHED:
        return None, "could not be run: the matching process failed"
    result, errors = load_json_strict(out, "the matches")
    if errors or not isinstance(result, dict) or not (
            isinstance(result.get("error"), str) or isinstance(result.get("matches"), list)):
        return None, "could not be run: the matching process gave no usable result"
    if "error" in result:
        return None, f"is not a valid regular expression: {result['error']}"
    return (result["matches"], "") if result["matches"] else (None, "matches no evidence row")


def resolve(items: list, rows: list, entries: dict, ev_rel: str, bib_rel: str) -> tuple:
    """``(page items, evidence shown, problems)``. An item's evidence is given by position in *evidence shown*, so a
    row several items point to is held once."""
    by_id = {r["id"]: i for i, r in enumerate(rows)}
    texts = [[r[c] for c in SEARCHED] for r in rows]
    found: dict = {}
    problems, resolved = [], []
    allowance = survey_plan_launch.Allowance(TOTAL_LIMIT)
    for item in items:
        name = f"item {item['id']}"
        for key in item.get("bib", []):
            if key not in entries:
                problems.append(f"{name}: bibliography key {key} is not in {bib_rel}")
        for rid in item.get("evidence", []):
            if rid not in by_id:
                problems.append(f"{name}: evidence id {rid} is not in {ev_rel}")
        for pattern in item.get("evidence_match", []):
            if pattern not in found:
                found[pattern] = find_matches(pattern, texts, allowance)
            if found[pattern][0] is None:
                problems.append(f"{name}: pattern {q(pattern)} {found[pattern][1]}")
    if problems:
        return [], [], problems
    place: dict = {}  # a row's position in the evidence file -> its position in what the page holds
    for item in items:
        options = list(item["options"])
        if OTHER.casefold() not in {o.strip().casefold() for o in options}:
            options.append(OTHER)
        resolved.append({
            **{k: item.get(k, "") for k in ("id", "item", "problem", "action", "status", "ruling")},
            "options": options,
            "bib": [{"key": k, "type": entries[k]["type"], "fields": list(entries[k]["fields"].items())}
                    for k in item.get("bib", [])],
            "evidence": [place.setdefault(by_id[rid], len(place)) for rid in item.get("evidence", [])],
            "matches": [{"pattern": p, "rows": [place.setdefault(i, len(place)) for i in found[p][0]]}
                        for p in item.get("evidence_match", [])],
        })
    shown = [{"cells": [rows[i][c] for c in SHOWN], "link": _WEB_URL.fullmatch(rows[i]["url"]) is not None}
             for i in place]
    return resolved, shown, []


# --------------------------------------------------------------------------- the page
STYLE = """
:root { color-scheme: light dark; --line: #8886; --soft: #8881; }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 60rem; padding: 1.5rem 1rem 4rem; font: 1rem/1.5 system-ui, sans-serif; }
h1 { font-size: 1.6rem; line-height: 1.25; margin: 0 0 .5rem; }
h2 { font-size: 1.15rem; margin: 0 0 .5rem; }
h1, h2, p, dd, li, summary, label { overflow-wrap: anywhere; }
.bar { position: sticky; top: 0; display: flex; flex-wrap: wrap; gap: .5rem 1rem; align-items: center;
  padding: .6rem 0; background: Canvas; border-bottom: 1px solid var(--line); }
.card { border: 1px solid var(--line); border-radius: .5rem; padding: 1rem; margin: 1.25rem 0; }
.name { font-weight: 600; }
.record { border-left: 3px solid var(--line); background: var(--soft); padding: .5rem .75rem; margin: .5rem 0; }
.record dl { display: grid; grid-template-columns: minmax(5rem, max-content) 1fr; gap: .1rem .75rem; margin: 0; }
.record dt { opacity: .75; }
.record dd { margin: 0; min-width: 0; }
summary { cursor: pointer; }
fieldset { border: 0; padding: 0; margin: 1rem 0 .5rem; }
legend { font-weight: 600; padding: 0; }
label { display: block; margin: .25rem 0; }
textarea { display: block; width: 100%; font: inherit; }
button { font: inherit; padding: .3rem .8rem; }
"""

SCRIPT = """
"use strict";
const data = JSON.parse(document.getElementById("data").textContent);
const statusLine = document.getElementById("status");

// Every text goes in through textContent, so nothing a project file holds is read as HTML.
function add(parent, tag, text, cls) {
  const node = document.createElement(tag);
  if (text !== undefined) { node.textContent = text; node.dir = "auto"; }
  if (cls) node.className = cls;
  parent.append(node);
  return node;
}
function field(parent, name, text) {
  if (!text) return;
  const p = add(parent, "p");
  add(p, "span", name + ": ", "name");
  add(p, "span", text);
}
function record(parent, pairs, link) {
  const list = add(add(parent, "div", undefined, "record"), "dl");
  for (const [name, text] of pairs) {
    if (!text) continue;
    add(list, "dt", name);
    const cell = add(list, "dd");
    if (link && name === "url") {
      const a = add(cell, "a", text);
      a.href = text;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
    } else {
      add(cell, "span", text);
    }
  }
}
function evidence(parent, place) {
  const row = data.evidence[place];
  record(parent, data.columns.map((name, i) => [name, row.cells[i]]), row.link);
}

// One {choice, note} per item, in the items' order; the storage key holds the items file's hash.
const choices = data.items.map(() => ({ choice: null, note: "" }));
try {
  const kept = JSON.parse(localStorage.getItem(data.storage_key));
  data.items.forEach((item, i) => {
    if (item.options.includes(kept[i].choice)) choices[i].choice = kept[i].choice;
    if (typeof kept[i].note === "string") choices[i].note = kept[i].note;
  });
} catch { /* nothing kept, or nothing usable */ }
function report(problem) {
  const n = choices.filter((c) => c.choice !== null).length;
  statusLine.textContent = n + " of " + choices.length + " items have a choice." + (problem || "");
}
function keep() {
  try {
    localStorage.setItem(data.storage_key, JSON.stringify(choices));
    report();
  } catch {
    report(" This browser does not keep them: export before you close the page.");
  }
}

document.title = data.title;
add(document.getElementById("head"), "h1", data.title);
if (data.note) add(document.getElementById("head"), "p", data.note);
field(document.getElementById("head"), "Study", data.study);
field(document.getElementById("head"), "Items file", data.items_file);

data.items.forEach((item, i) => {
  const card = add(document.getElementById("items"), "section", undefined, "card");
  add(card, "h2", item.id + ": " + item.item);
  field(card, "Status", item.status);
  field(card, "Ruling", item.ruling);
  field(card, "Problem", item.problem);
  field(card, "Suggested action", item.action);
  for (const entry of item.bib) record(card, [["key", entry.key], ["type", entry.type], ...entry.fields], false);
  for (const place of item.evidence) evidence(card, place);
  for (const match of item.matches) {
    const box = add(card, "details");
    add(box, "summary", match.rows.length + " evidence row(s) match " + match.pattern);
    // A pattern may match any number of rows, so they are drawn when the box is first opened.
    box.addEventListener("toggle", () => match.rows.forEach((place) => evidence(box, place)), { once: true });
  }
  const set = add(card, "fieldset");
  add(set, "legend", "Your choice");
  for (const option of item.options) {
    const label = add(set, "label");
    const radio = add(label, "input");
    radio.type = "radio";
    radio.name = "choice-" + i;
    radio.checked = choices[i].choice === option;
    radio.addEventListener("change", () => { choices[i].choice = option; keep(); });
    add(label, "span", " " + option + (option === data.other ? " (say what in the note)" : ""));
  }
  const label = add(card, "label");
  add(label, "span", "Note", "name");
  const note = add(label, "textarea");
  note.rows = 2;
  note.dir = "auto";
  note.value = choices[i].note;
  note.addEventListener("input", () => { choices[i].note = note.value; keep(); });
});
report();

document.getElementById("export").addEventListener("click", () => {
  const doc = {
    kind: "survey-review-choices", study: data.study, items_file: data.items_file, items_sha256: data.items_sha256,
    statement: "Proposals only: not a ruling, and no study file is changed.",
    choices: data.items.map((item, i) => ({ id: item.id, ...choices[i] })).filter((c) => c.choice !== null || c.note),
  };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(doc, null, 2) + "\\n"], { type: "application/json" }));
  a.download = data.export_name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
});
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="{policy}">
<meta name="referrer" content="no-referrer">
<meta http-equiv="x-dns-prefetch-control" content="off">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review page</title>
<style>{style}</style>
</head>
<body>
<header id="head"></header>
<p>A reading aid, not a ruling. Choices stay in this browser until you export them; an exported choice is a proposal and
changes no study file.</p>
<div class="bar"><button type="button" id="export">Export choices</button> <span id="status" role="status"></span></div>
<noscript><p>This page needs JavaScript to show its items.</p></noscript>
<main id="items"></main>
<script type="application/json" id="data">{data}</script>
<script>{script}</script>
</body>
</html>
"""


def inert_json(value) -> str:
    """*value* as ASCII JSON that no HTML parser reads as markup: no ``<``, ``>`` or ``&`` is left in it."""
    text = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def _source_hash(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii") + "'"


def page_bytes(data: dict) -> bytes:
    policy = (f"default-src 'none'; script-src {_source_hash(SCRIPT)}; style-src {_source_hash(STYLE)}; "
              "base-uri 'none'; form-action 'none'")
    return PAGE.format(policy=policy, style=STYLE, script=SCRIPT, data=inert_json(data)).encode("utf-8")


# --------------------------------------------------------------------------- the command
def refuse_list(messages: list) -> int:
    """Refuse with the first message, listing every one above it when there are several."""
    if len(messages) == 1:
        return refuse(messages[0])
    print_findings([Finding("review", "the items file", m) for m in messages])
    return refuse(f"{messages[0]} (and {len(messages) - 1} more, listed above)")


def parse(argv: list) -> tuple:
    rest, found = split_flags(argv, ("--out",), (), USAGE)
    if "--out" not in found:
        raise SurveyUsageError(USAGE)
    root, project, extra = parse_args(rest, PROG, ("items file",))
    return root, project, extra[0], found["--out"]


def main(argv=None) -> int:
    try:
        root, project, items_arg, out_arg = parse(sys.argv[1:] if argv is None else argv)
        study = load_study(project, root)
    except SurveyUsageError as exc:
        return usage_exit(exc)
    if study.spec is None or not study.ok:
        print_findings(study.findings)
        return refuse(f"{study.spec_rel} is malformed; run survey-validate")
    spec = study.spec
    if spec["evidence"]["format"] == "plugin":
        return refuse('evidence format "plugin": its reader plug-in is not loaded by this version, so no row can be '
                      "shown")
    out_rp, error = locate_given(study, out_arg, "output")
    if error:
        return refuse(error)
    if not out_rp.repo_rel.endswith(".html"):
        return refuse(f"{out_rp.repo_rel} is not an .html file")
    items_rp, error = locate_given(study, items_arg, "items-file")
    if error:
        return refuse(error)
    items_rel = items_rp.repo_rel
    items_data, findings = read_contained(study, items_rel, MAX_JSON_BYTES, "items-file")
    if findings:
        return refuse(findings[0].message)
    doc, findings = load_json_strict(items_data, items_rel)
    findings = findings or check_items(doc)
    if findings:
        return refuse_list([f"{items_rel} is not valid: " + (f"{f.where}: " if f.where not in ("", items_rel) else "")
                            + f.message for f in findings])
    given = [(items_rel, sha256_bytes(items_data))]
    entries, bib_rel = {}, ""
    if "bibliography" in doc:
        bib_rp, error = locate_given(study, doc["bibliography"], "bibliography")
        if error:
            return refuse(error)
        bib_rel = bib_rp.repo_rel
        bib_data, findings = read_contained(study, bib_rel, MAX_INPUT_BYTES, "bibliography")
        if findings:
            return refuse(findings[0].message)
        entries, error = read_bibliography(bib_data)
        if error:
            return refuse(f"{bib_rel} cannot be read: {error}")
        given.append((bib_rel, sha256_bytes(bib_data)))

    files: dict = {}
    inputs, guards, error = hash_inputs(root, study, files)
    if error:
        return refuse(error)
    report = check_row_files(study, citations=False)
    if report.findings:
        print_findings(report.findings)
        return refuse("the evidence file fails its checks; run survey-validate")
    ev_rel = study.paths["/evidence/file"].repo_rel
    if ev_rel not in files:
        return refuse(f"{ev_rel} does not exist")
    evidence, _sha = rows_from_bytes(files[ev_rel], ev_rel, EVIDENCE_COLUMNS, "columns")
    if evidence.findings:
        print_findings(evidence.findings)
        return refuse(f"{ev_rel} changed while it was read; nothing was written")
    items, shown, problems = resolve(doc["items"], [r for _n, r in evidence.rows], entries, ev_rel, bib_rel)
    if problems:
        return refuse_list(problems)

    name = f"{spec['id']}-review-{given[0][1][:16]}"
    body = page_bytes({
        "title": doc["title"], "note": doc["note"], "study": spec["id"], "items_file": items_rel,
        "items_sha256": given[0][1], "storage_key": f"{TOOL}:{name}", "export_name": f"{name}.json", "other": OTHER,
        "columns": SHOWN, "evidence": shown, "items": items,
    })
    rel = out_rp.repo_rel
    record = record_bytes(make_record(study, rel, TOOL, inputs[:1] + given + inputs[1:], {}, plugins=[],
                                      legacy_exceptions=report.exceptions))
    return write_outputs(root, study, [(rel, body, record)], {**guards, **dict(given)}, TOOL)


if __name__ == "__main__":
    sys.exit(main())
