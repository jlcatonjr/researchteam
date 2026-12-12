# Design note: the survey query-plan format and runner

**Status:** draft for the operator's rulings (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`,
row S2q). It decides nothing. No code is written until the questions in section 11 are answered. The runner stays
held (operator ruling, 2026-12-12: "Hold the runner; design note first").

Sources: `docs/survey-toolkit.md` (rules 1.1 to 1.10; 4.4, the enumeration log and stopping rules; 5.4, the corpus
and the re-finder's wider comparison; section 7's status note on the held runner; 13.8; 13.9),
`scripts/survey/survey_enumerate.py`, `scripts/survey/survey_corpus.py`, `scripts/survey/survey_spec.py`, the
removed runner in commit `6c451a6` (`scripts/survey/survey_queryplan.py`), the invented study's fixture under
`tests/fixtures/survey/example/`, and OrthodoxLLM's plan, its study specification and the two scripts that apply
it (read only, as data).

## 1. Current state

| Item | What it is today |
|---|---|
| `enumerations[].query_plan` | An optional path (`survey_spec.py`, `PathStr`). Its format is not defined anywhere in the contract. |
| S0 cover | In a version 2 study, S0 must cover the query plan (13.8, `not-covered-s0`). Versions 0 and 1: not checked. |
| `exhaustive-corpus` | Met when "one round is recorded that ran the whole query plan over the corpus" (4.4). `survey-enumerate` always reports it not met while the runner is held. |
| Log rows | `survey-enumerate` refuses any row whose `method` begins `query-plan`, by hand and in the log (13.9). The log is not signed and not tamper-evident (4.4 status note). |
| Corpus | `corpus.text`: one `<work slug>.jsonl` per work, lines `{locus_id, text}`. `corpus.works`: one `<work slug>.json` per work with `author`, `stored_language` or `language`, and a composition year (5.4). `survey_corpus.py` reads the text store with size caps, no symbolic links, and a SHA-256 per file. |
| Folds | Rule 1.10's fold (NFD, marks removed, lower case, soft hyphens and line-break hyphens removed, white space made one space). The re-finder's wider comparison adds the long s made `s` (ruled 2026-12-12) and the ligatures `æ`, `œ`, U+FB00 to U+FB06 (not ruled). The ruling says the wider fold "is used for nothing else". |
| Removed runner (`6c451a6`) | Plan `{"kind": "survey-query-plan", "version": "1", "unit": "locus" \| "work" \| "author", "queries": [{"id", "terms"}]}`. A query matched when every folded term was a substring of the folded locus. No regular expressions, no language filter, the window not applied. The round's `method` was `query-plan plan-sha256:<hex> corpus-sha256:<hex>`. |

### 1.1 OrthodoxLLM's plan

One JSON object with `note` and `queries`. 13 queries, 25 patterns in all. Each query has `id`, `language` and
`patterns`; 9 of the 13 also have a `note`. Languages: `grc` (2 queries), `lat` (1), `syr` (1), `eng` (1),
`chu` (2), `rus` (3), `mul` (3; copies of the Greek and Latin queries for works stored as multilingual).

Every pattern is a Python regular expression, written already folded (no accents, lower case). The constructs
used:

| Construct | Example from the plan | Queries using it |
|---|---|---|
| Plain literal | `εκατοστ`, `лихоим` | most |
| Character class | `р[ѣе]зоим`, `рост[ъауы]?` | `chu`, `rus` |
| Non-capturing group of literal alternatives | `τοκ(?:ος\|ου\|ω\|...)` | `grc`, `lat`, `eng`, `mul` |
| `\b` word boundary | `\busur(?:y\|ies\|...)\b` | `lat`, `eng`, `mul` |
| One-character negative lookbehind | `(?<![α-ω])δανει`, `(?<!ܬ)ܪܒܝܬ` | `grc`, `syr`, `chu`, `rus`, `mul` |
| One-character negative lookahead | `рост[ъауы]?(?![а-яѣіъь])` | `rus` |
| `?` on one character | `въ? рост` | `rus` |
| `\w*` inside a group alternative | `(?:...\|erat\w*\|erator\w*)` | `lat`, `mul` |
| Bounded gap | `\blend...\b[^.]{0,40}\binterest\b` | `eng` |

No pattern uses a backreference, a nested group, a quantifier on a group, an inline flag, or a lookaround longer than
one character. OrthodoxLLM's runner (`corpushits`) compiles each pattern with `re` and searches the folded locus
text. A query runs only on works whose `stored_language` equals its `language`. That runner also accepts `works`,
`authors` and `years` filters; this plan uses none of them. A second script re-runs the same plan over two extra
readings of each locus (long s as `s`, and long s as `f`; `œ` and `æ` expanded in both) and keeps only hits the
plain reading missed.

In OrthodoxLLM's study: the specification has no `version` field (so it is below version 2); `unit.kind` is
`passage`; the enumeration that names the plan uses a `saturation` stopping rule, not `exhaustive-corpus`; its
first round's `method` is `corpus-query-plan` and its `new_ids` are author ids; S0's manifest covers the plan.

### 1.2 The invented study's plan

`tests/fixtures/survey/example/plans/query_plan.md` is one markdown line ("Every logbook in the invented harbour
archive."). It is prose, not a plan any tool can run. The fixture declares no `corpus`, its stopping rule is
`saturation`, and it has `seeds`. A runner would refuse it at once (no corpus; not JSON), which is correct.

## 2. The plan format

### F1. File and header

A JSON file (path ends `.json`), UTF-8, read with the toolkit's strict loader (no repeated key, no NaN, size cap as
for other inputs). Top level:

| Field | Required | Meaning |
|---|---|---|
| `kind` | yes | exactly `"survey-query-plan"` |
| `version` | yes | exactly `"1"` (the format's version, not the study's) |
| `candidate` | yes | `"locus"`, `"work"` or `"author"`: what one hit adds to the round's candidates |
| `queries` | yes | a list of at least one query |
| `note` | no | free text, one string; never read by the tool |

Any other key is an error at every level, as in the specification (section 3). `candidate` replaces the removed
runner's `unit`, so the name does not collide with the study's `unit.kind`. OrthodoxLLM's round 1 recorded author
ids, which is `"author"`.

### F2. A query

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | slug `^[a-z0-9][a-z0-9_-]*$`, distinct in the plan |
| `language` | no | ISO 639-3 code, or `mul`. When present the query runs only on works whose `stored_language` (or `language`) equals it |
| `patterns` | yes | a list of 1 to 32 patterns (section 3) |
| `note` | no | free text; never read by the tool |

A locus is a hit of a query when **any** of its patterns matches. This is OrthodoxLLM's rule, and the removed
runner's `terms` (all must match) is dropped. A plan that needs "all of" writes it as one pattern with a bounded gap,
or as two queries screened by a reader.

### F3. Language handling

- A plan with any `language` needs `corpus.works`; without it the runner refuses (`query-plan-works-missing`).
- A work with no `stored_language` and no `language` is skipped by every query that has a `language`, and the run
  record counts the skipped works (Option L1 below).
- Language codes are compared exactly. `mul` is an ordinary code, matched only against works stored as `mul`. A
  plan that wants Greek patterns run on multilingual works says so with its own `mul` query, as OrthodoxLLM does.

**Option L1 (works without a language).** A: skip and count (recommended: a missing language is a data gap the
count makes visible; matching it against every language silently changes what a query means). B: run every query on
it. C: refuse the run until every work has a language.

### F4. Per-query filters

OrthodoxLLM's runner accepts `works`, `authors` and `years`. The usury plan uses none. Recommendation: leave them out
of format version 1. The enumeration already has a `window`, and author substring matching is the kind of inference
rule 1.3 forbids. The enumeration's `window` is not applied by the runner (as in `6c451a6`), because a work with no
year would need a rule the contract does not give; this is listed in section 10.

## 3. Patterns and their safety

Patterns are matched against folded locus text. A pattern that can take exponential or high polynomial time on a
crafted or unlucky text would hang a fail-closed tool, and rule 1.7 (standard library only) rules out RE2 and the
third-party `regex` module's timeouts.

### P1. Pattern language

- **A. Literals only.** Each pattern is a folded string, looked for as a substring (the removed runner). Safe and
  simple. OrthodoxLLM's plan cannot be expressed: lookbehinds, `\b`, alternations and the English bounded-gap
  patterns all need rewriting, and the bounded gap cannot be written at all.
- **B. A checked regular-expression subset (recommended).** The loader parses each pattern with its own small parser
  (not the private `sre_parse`) and refuses anything outside the subset below. A pattern that passes is compiled with
  `re`. All 25 of OrthodoxLLM's patterns pass unchanged.
- **C. Full Python `re`, with a time limit per run.** Everything OrthodoxLLM wrote passes, and so does anything else.
  Safety then rests only on the timeout, which makes the outcome depend on the machine (section 3, P3).

The subset for option B:

| Allowed | Limits |
|---|---|
| Literal characters, and `\` followed by a punctuation character | the literal must equal its own fold (no upper case, no combining mark) |
| Character classes `[...]`, `[^...]`, with ranges | no nested class, no set operations |
| `\w`, `\d`, `\s`, `\b`, `.` | |
| Quantifiers `?`, `*`, `+`, `{m,n}` | only on a single atom (a character, class or escape), never on a group; `n` at most 64 |
| Non-capturing groups `(?:a\|b\|c)` | no nesting; each alternative is a sequence of the above |
| Negative or positive lookbehind and lookahead | content is exactly one atom (one character or one class) |
| At most one *wide* quantifier (`*`, `+`, or a bound above 1) on any path through the pattern | this keeps the work per start position linear in the locus length |

Refused: capturing groups, backreferences, named groups, inline flags, `^` and `$` (a locus has no lines),
conditionals, possessive or lazy quantifiers, `\N`, `\x`, `\u` escapes (write the character).

### P2. Caps

| Cap | Value proposed | Why |
|---|---|---|
| Pattern length | 256 characters | OrthodoxLLM's longest is under 200 |
| Patterns per query | 32 | its largest query has 4 |
| Queries per plan | 128 | it has 13 |
| Bound in `{m,n}` | 64 | it uses 40 |
| Locus text | the corpus reader's existing per-file cap; a locus over 1 MB is refused | bounds the linear cost |

Each cap is a refusal with a rule id (`query-plan-cap`), not a truncation.

### P3. Time limit

- **A. No time limit (recommended with P1 B).** The subset and caps are the guarantee. Output stays a function of
  the inputs only (rule 1.5).
- **B. A wall-clock limit per run**, enforced by running the match in a child process and killing it. A run that
  hits it fails and writes nothing. It is a backstop, but whether a run passes then depends on the machine, which
  rule 1.5 does not allow for a recorded round. Needed only with P1 C.

## 4. Folds

Patterns are matched against rule 1.10's fold with spaces kept (one space per run of white space). OrthodoxLLM's own
fold is described the same way (accents and case, white space, line-break hyphens); whether it is byte-for-byte the
same on its corpus is an open fact (section 10).

The long s and the ligatures are a real gap: OrthodoxLLM's round 7 found 47 hits only in the variant readings.
The 2026-12-12 ruling says the wider fold "is used for nothing else", so using it here needs a ruling.

### G1. Which readings the runner searches

- **A. Rule 1.10's fold only.** Long-s and ligature text is missed; the plan's author has to write variants into the
  patterns.
- **B. Rule 1.10's fold, then the re-finder's wider fold, as a second reading (recommended).** A locus is a hit when
  either reading matches. The run record counts, per pattern, hits in the plain reading and hits found only in the
  wider one. One fold definition is shared with the re-finder, so the two tools cannot drift.
- **C. As B, plus a third reading with the long s made `f`.** This is what OrthodoxLLM did. It corrects an OCR
  error rather than folding a character, so it is a guess about the page, not a property of the text. If wanted, it
  should be a declared plan option (`"readings": ["plain", "wide", "long-s-as-f"]`), counted separately.

## 5. What a round records

### R1. The round row and the run record

The runner writes two things, and nothing else:

1. A **run record** (JSON, every key sorted, no timestamp) beside the log, named `<log stem>.<enumeration>.r<round>.query-plan.json`:

   | Field | Content |
   |---|---|
   | `plan` | repository path and SHA-256 of the plan's bytes |
   | `corpus` | SHA-256 of the corpus listing, and the listing: every text file and every works file read, as `[repo path, SHA-256]`, in code-point order |
   | `fold` | the fold version used, and the readings (G1) |
   | `counts` | per query and per pattern: loci matched, works matched, and (G1 B) loci matched only in the wider reading |
   | `skipped_works` | count and slugs of works skipped for want of a language (L1 A) |
   | `candidates` | the sorted, distinct candidate ids |
   | `s0` | the S0 manifest hash the runner checked |

2. A **log row** with `method` exactly `query-plan plan-sha256:<hex> corpus-sha256:<hex> record-sha256:<hex>`,
   `queries` the number of queries, and `candidates`, `new`, `new_share`, `new_ids` computed as for any round. The
   `date` is given by the author (`--date`), as today (rule 1.5).

The corpus hash is the SHA-256 of the listing's canonical JSON, so it changes when any text or works file read
changes, or when a file is added or removed.

### R2. Keeping the log rules

`survey-enumerate` keeps refusing a hand-written row whose `method` begins `query-plan`. When it reads the log, a
row with that prefix is accepted only when:

- the run record it names exists at its expected path and its SHA-256 equals `record-sha256`;
- the record's plan and corpus hashes equal those in the `method`;
- the record's `candidates` agree with the row's `candidates` count and with `new_ids` against earlier rounds.

`exhaustive-corpus` is then **met** when the log holds such a row whose plan hash equals the plan's current bytes
and whose corpus hash equals the current corpus listing (re-hashed, not re-run). A row for an older plan or corpus is
reported as "ran an earlier plan or corpus: not met".

This is a check of consistency, not of origin: someone who writes a matching record and row by hand is not detected.
That is the same limit 4.4 already states for the log. Options:

- **A. Re-hash only (recommended).** Cheap; the history of the record and the log in git is the audit trail, as for
  the log today.
- **B. Re-run the plan when reporting the stopping rule** and compare the candidates. Detects a forged record, at the
  cost of a full corpus pass whenever the rule is reported.
- **C. As A, and add `--verify` that re-runs on request** (for CI before a freeze). Recommended if B's cost is a
  concern but a check of origin is wanted at fixed points.

Existing hand rows such as OrthodoxLLM's `corpus-query-plan` do not begin `query-plan`, stay valid, and never meet
`exhaustive-corpus`.

## 6. Study version and gate S0

Section 7's status note requires one of two rules. Both close the same gap: in a version 0 or 1 study nothing checks
that S0 covers the plan, so a runner could record a round from a plan nobody signed.

- **A. The runner refuses a `query_plan` in a study below version 2** (`query-plan-version`). Version 2's validator
  already enforces S0 cover (13.8). OrthodoxLLM's study, which has no version, could not use the runner until it is
  migrated to version 2.
- **B. The runner requires S0 to cover the plan and be CLEARED, in every version (recommended).** The check lives in
  the runner, not the validator, so versions 0 and 1 keep their frozen validation rules; the runner is a new command,
  and its refusals are its own (section 7). OrthodoxLLM's S0 already covers its plan, so it can run without a
  migration. In a version 2 study the check is redundant with 13.8 and harmless.

B is recommended because it protects every version with one rule, does not force a migration on the one real user,
and gives the same guarantee A gives (the plan run is the plan signed). In both options the runner also requires S0
CLEARED before it runs, as `survey-enumerate` already does for recording a round.

## 7. Offline only

The runner reads the plan, `corpus.text`, `corpus.works` (when a query has a `language`), the log and the S0
manifest. It imports no network module, opens no socket and reads no clock. It writes only the run record and the
log, through the same write path as `survey-enumerate`, and writes nothing when any finding is raised (rule 1.2).
A test asserts that no network module is imported (as for step G's other tools).

## 8. How the two plans map

| Plan | What maps directly | What must change |
|---|---|---|
| OrthodoxLLM | `queries[].id`, `language`, `patterns`, `note`, top-level `note`; all 25 patterns pass the subset (P1 B); any-pattern-matches is its rule | add `"kind": "survey-query-plan"`, `"version": "1"`, `"candidate": "author"`. Under G1 C only: add `readings`. To meet `exhaustive-corpus`, change the enumeration's stopping rule, which is a change to a covered file and un-clears S0; it may also keep `saturation` and use the runner only to record rounds |
| Invented study | nothing: it is prose | the fixture keeps its markdown plan and stays a refusal case. A second fixture study gets a small corpus, a JSON plan and an `exhaustive-corpus` enumeration for the runner's tests |

Under P1 A instead, every OrthodoxLLM pattern with a lookaround, `\b`, a group or a gap would need rewriting, and the
three English patterns could not be expressed.

## 9. Test strategy

All on invented data in `tests/` (rule 1.8); nothing from OrthodoxLLM is copied in.

| Area | Tests |
|---|---|
| Loader | every required key; each unknown key at each level; duplicate id; bad slug; each cap at its limit and one over; a pattern not equal to its fold |
| Subset parser | each allowed construct accepted; each refused construct refused with its rule id; quantifier on a group; nested group; two wide quantifiers on one path refused, one per alternative accepted; patterns of the same shapes as OrthodoxLLM's (invented words) accepted |
| Matching | any-pattern semantics; language filter, `mul`, a work with no language (L1); each reading of G1 with long s and ligature text; candidate as locus, work and author |
| Determinism | two runs give byte-identical record and row; corpus file order does not change the hash |
| Run record and log | row's `method` form; R2's acceptance and each way it rejects (missing record, hash mismatch, count mismatch); hand row with `query-plan` still refused |
| Stopping rule | met with current plan and corpus; not met after a plan byte changes, a text file changes, a works file changes, a file is added |
| Gates | refused when S0 does not cover the plan, or is not CLEARED (section 6 B), in a version 1 and a version 2 study |
| Safety | a pathological text against an accepted pattern finishes within a fixed number of steps (measured by a counting harness, not wall clock); no network import |
| Refusals write nothing | each refusal leaves the log and folder unchanged |

## 10. Not decided here, and open facts

- Whether the enumeration's `window` is applied (needs a rule for works without a year).
- Whether a version 3 contract should move the plan format into the specification's schema.
- Open fact: whether OrthodoxLLM's fold and rule 1.10's fold agree on its corpus (for example Greek final sigma,
  which lower-casing leaves as `ς`). Checkable by folding its text store both ways and comparing; not done here.
- Open fact: run time of 25 patterns over OrthodoxLLM's store under P1 B; not measured.

## 11. Questions for the operator

1. **Pattern language (P1).** A: literals only. B: the checked regular-expression subset. C: full Python `re` with a
   time limit. Recommended: **B**.
2. **Time limit (P3).** A: none; the subset and caps are the guarantee. B: a wall-clock limit per run in a child
   process. Recommended: **A** (with Q1 B).
3. **Caps (P2).** A: the values in P2 (256 characters, 32 patterns per query, 128 queries, bound 64). B: tighter
   values chosen at implementation. Recommended: **A**.
4. **Match rule within a query (F2).** A: any pattern matches (OrthodoxLLM's rule). B: all patterns match (the
   removed runner's `terms`). Recommended: **A**.
5. **Works without a language (L1).** A: skip and count. B: run every query on them. C: refuse the run. Recommended:
   **A**.
6. **Readings (G1).** A: rule 1.10's fold only. B: plus the re-finder's wider fold as a second reading, counted
   apart (this extends the 2026-12-12 long-s ruling to the runner). C: B plus a declared long-s-as-`f` reading.
   Recommended: **B**.
7. **Per-query filters (F4).** A: none in format version 1. B: adopt OrthodoxLLM's `works`, `authors`, `years`.
   Recommended: **A**.
8. **Checking a query-plan round (R2).** A: re-hash only. B: re-run whenever the stopping rule is reported. C: A,
   plus a `--verify` re-run on request. Recommended: **A**, or **C** if a check of origin at fixed points is wanted.
9. **Study version and S0 (section 6).** A: refuse a `query_plan` below version 2. B: require S0 to cover the plan
   and be CLEARED in every version. Recommended: **B**.
10. **The invented study.** A: keep its markdown plan as a refusal case and add a second invented study with a
    corpus for the runner's tests. B: convert the existing fixture's plan to JSON and give it a corpus.
    Recommended: **A** (the existing fixture's S0 and gate tests stay as they are).
