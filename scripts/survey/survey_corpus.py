"""The project's text store, read from disk only (contract 5.4, lines 768-778): the folders ``corpus.text`` and
``corpus.works`` name, which the query-plan runner and the quote re-finder read.

- **Text:** one JSON Lines file per work, ``<text>/<work slug>.jsonl``; each line an object with ``locus_id``
  (``<work slug>#p<N>``) and ``text``; other fields are ignored (line 775).
- **Works:** one JSON file per work, ``<works>/<work slug>.json``, with ``author`` (line 776). Only ``author`` is
  read here; nothing in this step reads a work's language or year.

The tools read only what the specification lists, and refuse when the corpus is not declared (lines 771-772). Every
file is read through ``read_capped`` (a regular file, no final symbolic link), from a folder with no symbolic link
on its way; what this module reads is returned with its SHA-256, for the guards of the write and for a digest of
the corpus. Nothing here opens a network connection, reads the clock or writes a file.

Choices this module makes where 5.4 is silent (listed for the operator): a ``.jsonl`` file whose name is not a work
slug is an error, any other file in the text folder is ignored; a blank line in a text file is an error; a
``locus_id`` given twice in one file is an error; a line ending in CR LF is read as LF.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from survey_core import (
    Finding, canonical_json, load_json_strict, q, read_capped, reason, sha256_bytes, symlink_components,
)
from survey_provenance import MAX_INPUT_BYTES

#: A work slug, as in a text-store locus (5.4, line 775; ``survey_evidence.LOCUS``).
WORK_SLUG = re.compile(r"[a-z0-9][a-z0-9_-]*")
LOCUS = re.compile(r"([a-z0-9][a-z0-9_-]*)#p[0-9]+")
TEXT_POINTER = "/corpus/text"
WORKS_POINTER = "/corpus/works"


@dataclass
class Corpus:
    """What was read: per work, its loci in file order (``{locus_id: text}``), and every file read with its hash."""

    loci: dict = field(default_factory=dict)  # work slug -> {locus_id: text}
    authors: dict = field(default_factory=dict)  # work slug -> author
    read: list = field(default_factory=list)  # [(repo_rel, sha256)] in the order read
    data: dict = field(default_factory=dict)  # repo_rel -> bytes, so a caller can guard what it parsed
    findings: list = field(default_factory=list)

    def digest(self) -> str:
        """The SHA-256 of the canonical JSON list of ``[path, sha256]`` of every file read, in the order read."""
        return sha256_bytes(canonical_json([[p, s] for p, s in self.read]))


def folder(study, pointer: str) -> tuple:
    """The corpus folder at *pointer*: ``(ResolvedPath, [])`` or ``(None, findings)``. Refused when not declared
    (``corpus-undeclared``, 5.4 lines 771-772), when a component of its path is a symbolic link, or when it is not a
    folder (``corpus-file``)."""
    rp = study.paths.get(pointer)
    where = f"{study.spec_rel}#{pointer}"
    if rp is None:
        return None, [Finding("corpus-undeclared", where, f"{pointer[1:].replace('/', '.')} is not declared; a tool "
                              "that needs the corpus refuses to run, and there is no default location (5.4)")]
    links = symlink_components(study.repo_root, rp.repo_rel)
    if links:
        return None, [Finding("corpus-file", where, f"a component of {q(rp.repo_rel)} is a symbolic link "
                              f"({', '.join(map(q, links))})")]
    if not os.path.isdir(rp.real):
        return None, [Finding("corpus-file", where, f"{q(rp.repo_rel)} is not a folder")]
    return rp, []


def _read(corpus: Corpus, root: Path, rel: str) -> bytes | None:
    path = root.joinpath(*rel.split("/"))
    try:
        data = read_capped(path, MAX_INPUT_BYTES)
    except OSError as exc:
        corpus.findings.append(Finding("corpus-file", rel, f"cannot be read: {reason(exc)}"))
        return None
    if data is None:
        corpus.findings.append(Finding("corpus-file", rel, f"larger than {MAX_INPUT_BYTES} bytes; not read"))
        return None
    corpus.read.append((rel, sha256_bytes(data)))
    corpus.data[rel] = data
    return data


def work_slugs(study, text_rp) -> tuple:
    """The work slugs of the text folder, in code-point order: ``(slugs, findings)``."""
    slugs, findings = [], []
    try:
        names = sorted(e.name for e in os.scandir(text_rp.real))
    except OSError as exc:
        return [], [Finding("corpus-file", text_rp.repo_rel, f"cannot be listed: {reason(exc)}")]
    for name in names:
        if not name.endswith(".jsonl"):
            continue
        stem = name[: -len(".jsonl")]
        if not WORK_SLUG.fullmatch(stem):
            findings.append(Finding("corpus-file", f"{text_rp.repo_rel}/{name}", "the name of a text file is "
                                    "<work slug>.jsonl (5.4, line 774); this one is not a work slug"))
            continue
        slugs.append(stem)
    return slugs, findings


def read_work(corpus: Corpus, study, text_rp, slug: str) -> None:
    """Read ``<text>/<slug>.jsonl`` into *corpus*: each line a JSON object with a ``locus_id`` of this work and a
    string ``text``. A missing file is ``corpus-work-missing``; anything malformed is ``corpus-line``,
    ``corpus-locus`` or ``corpus-locus-duplicate``."""
    rel = f"{text_rp.repo_rel}/{slug}.jsonl"
    path = study.repo_root.joinpath(*rel.split("/"))
    if not os.path.lexists(path):
        corpus.findings.append(Finding("corpus-work-missing", rel, f"no text file for the work {q(slug)} (5.4)"))
        return
    data = _read(corpus, study.repo_root, rel)
    if data is None:
        return
    loci: dict = {}
    corpus.loci[slug] = loci
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    for n, raw in enumerate(lines, start=1):
        at = f"{rel}:{n}"
        if raw.endswith(b"\r"):
            raw = raw[:-1]
        doc, errs = load_json_strict(raw, at)
        if errs or not isinstance(doc, dict):
            corpus.findings.append(Finding("corpus-line", at, "each line is a JSON object (5.4, line 774)"))
            continue
        locus, text = doc.get("locus_id"), doc.get("text")
        if not isinstance(locus, str) or not isinstance(text, str):
            corpus.findings.append(Finding("corpus-line", at, "a line has a string locus_id and a string text "
                                           "(5.4, lines 774-775)"))
            continue
        m = LOCUS.fullmatch(locus)
        if m is None or m.group(1) != slug:
            corpus.findings.append(Finding("corpus-locus", at, f"{q(locus)} is not a locus <work slug>#p<N> of the "
                                           f"work {q(slug)} (5.4, line 775)"))
            continue
        if locus in loci:
            corpus.findings.append(Finding("corpus-locus-duplicate", at, f"the locus {q(locus)} is given twice"))
            continue
        loci[locus] = text


def read_author(corpus: Corpus, study, works_rp, slug: str) -> None:
    """Read ``<works>/<slug>.json`` and keep its ``author`` (5.4, line 776): a non-empty string."""
    rel = f"{works_rp.repo_rel}/{slug}.json"
    if not os.path.lexists(study.repo_root.joinpath(*rel.split("/"))):
        corpus.findings.append(Finding("corpus-work", rel, f"no works file for the work {q(slug)} (5.4, line 776)"))
        return
    data = _read(corpus, study.repo_root, rel)
    if data is None:
        return
    doc, errs = load_json_strict(data, rel)
    if errs or not isinstance(doc, dict) or not isinstance(doc.get("author"), str) or doc["author"] == "":
        corpus.findings.append(Finding("corpus-work", rel, "a works file is a JSON object with a non-empty string "
                                       "author (5.4, line 776)"))
        return
    corpus.authors[slug] = doc["author"]
