"""The query-plan runner (contract 5.4, lines 770-772; 4.4, line 463; section 7, lines 947-949): load an
enumeration's query plan with a strict loader and run it over the project's LOCAL text store only.

A query plan is declarative data. Nothing in it is executed, imported, compiled as a regular expression or passed to
a shell: its terms are plain strings, folded (rule 1.10) and looked for as substrings. Nothing here opens a network
connection, reads the clock or writes a file.

**The plan's format** (the contract leaves it open; these are this step's choices, listed for the operator):

- a JSON file (its path ends in ``.json``), UTF-8, read with the strict loader (no repeated key, no NaN);
- exactly ``{"kind": "survey-query-plan", "version": "1", "unit": "locus" | "work" | "author",
  "queries": [ {"id": slug, "terms": [string, ...]} , ...]}``, with at least one query and one term each; an unknown
  key is an error at every level, as in the specification (section 3);
- a query *matches* a locus when every one of its terms, folded (rule 1.10, spaces kept), occurs in the locus's folded
  ``text``; the plan's candidates are the union over its queries;
- a candidate is, by ``unit``: the ``locus_id``; the work slug; or the work's ``author`` from the works folder;
- the enumeration's ``window`` is not applied (a work without a year would need a rule the contract does not give).

Rule ids: ``query-plan-undeclared``, ``query-plan-format``, ``query-plan-read``, ``query-plan-shape``,
``query-plan-id-duplicate``, ``query-plan-term``; the corpus's own are in ``survey_corpus``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from survey_core import Finding, fold, load_json_strict, q, read_capped, reason, sha256_bytes, symlink_components, \
    unsafe_chars
from survey_corpus import TEXT_POINTER, WORKS_POINTER, Corpus, folder, read_author, read_work, work_slugs
from survey_provenance import MAX_INPUT_BYTES

PLAN_KIND = "survey-query-plan"
PLAN_VERSION = "1"
PLAN_KEYS = ("kind", "version", "unit", "queries")
QUERY_KEYS = ("id", "terms")
UNITS = ("locus", "work", "author")
SLUG = re.compile(r"[a-z0-9][a-z0-9_-]*")


@dataclass
class Plan:
    unit: str
    queries: list  # [(id, [folded term, ...])]


@dataclass
class PlanRun:
    candidates: list = field(default_factory=list)  # sorted, distinct
    corpus: Corpus = field(default_factory=Corpus)
    findings: list = field(default_factory=list)


def read_plan(study, index: int) -> tuple:
    """The bytes of enumeration *index*'s query plan: ``(rp, data, [])`` or ``(None, None, findings)``."""
    ptr = f"/enumerations/{index}/query_plan"
    where = f"{study.spec_rel}#{ptr}"
    rp = study.paths.get(ptr)
    if rp is None:
        return None, None, [Finding("query-plan-undeclared", where, "the enumeration declares no query_plan, so "
                                    "there is no plan to run (section 3)")]
    if not rp.repo_rel.endswith(".json"):
        return None, None, [Finding("query-plan-format", where, f"{q(rp.declared)} is not a .json file; the runner "
                                    "reads a query plan only as declarative JSON data")]
    links = symlink_components(study.repo_root, rp.repo_rel)
    if links:
        return None, None, [Finding("query-plan-read", where, f"a component of {q(rp.repo_rel)} is a symbolic link")]
    try:
        data = read_capped(study.repo_root.joinpath(*rp.repo_rel.split("/")), MAX_INPUT_BYTES)
    except OSError as exc:
        return None, None, [Finding("query-plan-read", where, f"{q(rp.repo_rel)} cannot be read: {reason(exc)}")]
    if data is None:
        return None, None, [Finding("query-plan-read", where, f"{q(rp.repo_rel)} is larger than {MAX_INPUT_BYTES} "
                                    "bytes")]
    return rp, data, []


def load_plan(data: bytes, where: str) -> tuple:
    """The strict loader: ``(Plan, [])`` or ``(None, findings)``. Nothing in the plan is executed."""
    doc, errs = load_json_strict(data, where)
    if errs:
        return None, [Finding("query-plan-shape", f.where, f.message) for f in errs]
    bad = lambda msg: (None, [Finding("query-plan-shape", where, msg)])  # noqa: E731
    if not isinstance(doc, dict) or set(doc) != set(PLAN_KEYS):
        return bad(f"a query plan is an object with exactly the keys {', '.join(PLAN_KEYS)}")
    if doc["kind"] != PLAN_KIND or doc["version"] != PLAN_VERSION:
        return bad(f"kind is {PLAN_KIND!r} and version is {PLAN_VERSION!r}")
    if doc["unit"] not in UNITS:
        return bad(f"unit is one of {', '.join(UNITS)}")
    if not isinstance(doc["queries"], list) or not doc["queries"]:
        return bad("queries is a list of at least one query")
    findings, queries, seen = [], [], set()
    for i, query in enumerate(doc["queries"]):
        at = f"{where}#/queries/{i}"
        if not isinstance(query, dict) or set(query) != set(QUERY_KEYS):
            findings.append(Finding("query-plan-shape", at, f"a query has exactly the keys {', '.join(QUERY_KEYS)}"))
            continue
        qid, terms = query["id"], query["terms"]
        if not isinstance(qid, str) or not SLUG.fullmatch(qid):
            findings.append(Finding("query-plan-shape", f"{at}/id", "a query's id is a slug ^[a-z0-9][a-z0-9_-]*$"))
            continue
        if qid in seen:
            findings.append(Finding("query-plan-id-duplicate", f"{at}/id", f"the query id {q(qid)} is used twice"))
            continue
        seen.add(qid)
        if not isinstance(terms, list) or not terms or not all(isinstance(t, str) for t in terms):
            findings.append(Finding("query-plan-shape", f"{at}/terms", "terms is a list of at least one string"))
            continue
        folded = []
        for j, term in enumerate(terms):
            if unsafe_chars(term) or fold(term) == "":
                findings.append(Finding("query-plan-term", f"{at}/terms/{j}", f"{q(term)} is empty when folded "
                                        "(rule 1.10) or holds a control, format or line-separator character"))
            folded.append(fold(term))
        queries.append((qid, folded))
    if findings:
        return None, findings
    return Plan(doc["unit"], queries), []


def run_plan(study, plan: Plan) -> PlanRun:
    """Run *plan* over the whole text store (every ``<work slug>.jsonl`` of ``corpus.text``, in code-point order).
    Every file read is in ``run.corpus.read``; any finding means no candidate list is given."""
    out = PlanRun()
    text_rp, errs = folder(study, TEXT_POINTER)
    works_rp = None
    if not errs and plan.unit == "author":
        works_rp, errs = folder(study, WORKS_POINTER)
    if errs:
        out.findings = errs
        return out
    slugs, errs = work_slugs(study, text_rp)
    out.findings += errs
    found: set = set()
    matched_works: set = set()
    for slug in slugs:
        read_work(out.corpus, study, text_rp, slug)
        for locus, text in out.corpus.loci.get(slug, {}).items():
            folded = fold(text)
            if any(all(term in folded for term in terms) for _qid, terms in plan.queries):
                matched_works.add(slug)
                if plan.unit == "locus":
                    found.add(locus)
                elif plan.unit == "work":
                    found.add(slug)
    if plan.unit == "author":
        for slug in sorted(matched_works):
            read_author(out.corpus, study, works_rp, slug)
            if slug in out.corpus.authors:
                found.add(out.corpus.authors[slug])
    out.findings += out.corpus.findings
    if not out.findings:
        out.candidates = sorted(found)
    return out


def plan_method(plan_data: bytes, corpus_digest: str) -> str:
    """The ``method`` cell of a round the runner records: the plan's and the corpus's SHA-256. ``exhaustive-corpus``
    is met by a round whose method is what running the plan now would write (4.4, line 463)."""
    return f"query-plan plan-sha256:{sha256_bytes(plan_data)} corpus-sha256:{corpus_digest}"
