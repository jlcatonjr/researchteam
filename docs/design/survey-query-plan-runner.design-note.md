# Design note: the survey query-plan format and runner

**Status:** ruled design (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`, row S2q). Written
as a draft for the operator's rulings; the questions in section 11 are now ruled, and so are the three points for the
operator in section 10. Revised after @security's design review of 4fdebdd (CONDITIONAL PASS; its conditions
are in section 3). **Ruled on 2026-12-12, see "Rulings" below.** Where the text of a choice and that section
differ, the section holds.

## Rulings (operator, 2026-12-12, in the session's picker)

Every question in section 11 was ruled as recommended.

| Question | Ruling |
|---|---|
| 1. Pattern language | B: checked subset, no `*` or `+`, branch-product cap 4096 |
| 2. Time limit | B: wall-clock limit in a child process; a killed run writes nothing |
| 3. Caps | A: as proposed in P2, with the branch-product cap |
| 4. Match rule within a query | A: any pattern matches |
| 5. Works without a language | A: skip and count |
| 6. Readings | B: standard fold plus the wider fold, counted apart |
| 7. Per-query filters | A: none in format version 1 |
| 8. Checking a round | C: re-hash plus `--verify`; CI runs `--verify` before any freeze |
| 9. Study version and S0 | B: S0 covers and clears the plan in every version; plan read once, hash-checked, then parsed |
| 10. Invented study | A: keep the markdown plan as a refusal case; add a second invented study with a corpus |

Also ruled: OrthodoxLLM is told of the two-pattern rewrite (`\w*` to `\w{0,64}`, section 3.1) and of the S0
re-signing it needs only once the runner merges.

Section 10's open points, ruled the same day:

| Point | Ruling |
|---|---|
| Contract 5.4's "used for nothing else" | 5.4 is amended to allow the runner's separate wider-fold counts only (Q6 B stands). A receipt's `found` stays on the standard fold. |
| Clock and the time limit | A separate launcher module: the timer lives in a small launcher module, named as an exemption in the `CLOCK_MODULES` test. The matching module and all other step modules stay clock-free. Rule 1.5's text is not changed beyond naming the exemption. |
| Zero-hit runs | Follow 4.4: refused, no run record, no log row; counts printed only. |

The 5.4 amendment and the `CLOCK_MODULES` exemption are made in the runner's implementation PR, not in this note.

The runner was held by operator ruling of 2026-12-12 ("Hold the runner; design note first"). This note is that
design. Whether the hold is now lifted, and when the runner is built, is the operator's call; the rulings above do not
say so.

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
| Folds | Rule 1.10's fold (NFD, marks removed, lower case, soft hyphens and line-break hyphens removed, white space made one space). The re-finder's wider comparison adds the long s made `s` (ruled 2026-12-12) and the ligatures `æ`, `œ`, U+FB00 to U+FB06 (not ruled). Contract 5.4 says the wider fold "is used for nothing else" (`docs/survey-toolkit.md`, 5.4). |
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
| `\w*` inside a group alternative (the only `*`; no `+` anywhere) | `(?:...\|erat\w*\|erator\w*)` | `lat`, `mul` (one pattern each) |
| Bounded gap | `\blend...\b[^.]{0,40}\binterest\b` | `eng` |

No pattern uses a backreference, a nested group, a quantifier on a group, an inline flag, or a lookaround longer than
one character. OrthodoxLLM's runner (`corpushits`) compiles each pattern with `re` and searches the folded locus
text. A query runs only on works whose `stored_language` equals its `language`. That runner also accepts `works`,
`authors` and `years` filters; this plan uses none of them. A second script re-runs the same plan over two extra
readings of each locus (long s as `s`, and long s as `f`; `œ` and `æ` expanded in both) and keeps only hits the
plain reading missed.

In OrthodoxLLM's study: the specification's `schema_version` (required, `survey_spec.py`) is `"0"`, so it is below
version 2; `unit.kind` is
`passage`; the enumeration that names the plan uses a `saturation` stopping rule, not `exhaustive-corpus`; its
first round's `method` is `corpus-query-plan` and its `new_ids` are author ids; S0's manifest covers the plan.

### 1.2 The invented study's plan

`tests/fixtures/survey/example/plans/query_plan.md` is a markdown heading ("Query plan (invented)") and one numbered
line ("Every logbook in the invented harbour archive."). It is prose, not a plan any tool can run. The fixture declares no `corpus`, its stopping rule is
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
  (not the private `sre_parse`) and refuses anything outside the subset below. Only a pattern that passes is given
  to `re.compile`; no other use is made of pattern text. 23 of OrthodoxLLM's 25 patterns pass unchanged; 2 need a
  one-token rewrite (section 3.1).
- **C. Full Python `re`, with a time limit per run.** Everything OrthodoxLLM wrote passes, and so does anything else.
  Safety then rests only on the timeout, which makes the outcome depend on the machine (section 3, P3).

The subset for option B:

| Allowed | Limits |
|---|---|
| Literal characters, and `\` followed by a punctuation character | the literal must equal its own fold (no upper case, no combining mark) |
| Character classes `[...]`, `[^...]`, with ranges | no nested class, no set operations |
| `\w`, `\d`, `\s`, `\b`, `.` | |
| Quantifiers `?` and `{m,n}` | only on a single atom (a character, class or escape), never on a group; `n` at most 64. **No `*` or `+`**: write `{0,n}` or `{1,n}` |
| Non-capturing groups `(?:a\|b\|c)` | no nesting; each alternative is a sequence of the above |
| Negative or positive lookbehind and lookahead | content is exactly one atom (one character or one class) |
| A **branch product** of at most 4096, computed by the loader | see below |

Refused: `*`, `+`, capturing groups, backreferences, named groups, inline flags, `^` and `$` (a locus has no lines),
conditionals, possessive or lazy quantifiers, `\N`, `\x`, `\u` escapes (write the character).

**Branch product.** The loader computes, for each pattern, an upper bound on the paths the matcher can try from one
start position:

- an atom or a lookaround counts 1;
- `?` counts 2; `{m,n}` counts `n - m + 1`;
- a sequence counts the product of its elements;
- a group counts the sum of its alternatives.

A pattern whose product exceeds 4096 is refused (`query-plan-cap`). This closes the two exponential shapes the
earlier draft let through: `a?` written n times then `a` n times (product 2^n), and `(?:a|a)` written 36 times then
`b` (product 2^36). With no `*` or `+`, the work of one search is bounded by the locus length times the branch
product times the longest match, all of them capped. A crafted 1 MB run against `erat\w*x` (about 10^11 steps under
the earlier draft) is no longer expressible.

### 3.1 OrthodoxLLM's 25 patterns against the revised subset

Re-checked against its plan, read again on 2026-12-12.

| Result | Patterns | Branch product |
|---|---|---|
| Pass unchanged | 23: all of `tokos-grc`, `tokos-mul` (3 each), `daneion-grc`, `daneion-mul`, `ribbitha-syr`, `likhva-chu` (2), `likhoimstvo-chu`, `rost-rus` (4), `likhoimstvo-rus`, `protsent-rus`, all 3 of `usury-eng`, and the first pattern (`\busur(?:a\|ae\|...)\b`) of `usura-lat` and `usura-mul` | at most 336 (`usury-eng`'s third pattern: 16 verbs times `[^.]{0,20}`); `usury-eng`'s second is 205; `въ? рост[ъауы]?` is 4 |
| Fail | 2: the second pattern of `usura-lat` and of `usura-mul`, the same string `\b(?:fe\|foe\|fae)n(?:us\|oris\|ori\|ore\|ora\|orum\|erat\w*\|erator\w*\|erar\w*)\b` | reason: three `\w*` |

Neither English gap pattern uses `\w*`; each has one bounded gap only.

Minimal rewrite of the failing pattern: each `\w*` becomes `\w{0,64}`. Branch product after: 3 times (6 + 3 x 65)
= 603, under the cap. The rewrite changes a match only where a word continues more than 64 characters after
`fenerat`, `fenerator` or `fenerar` (or the `foe`, `fae` spellings) before the closing `\b`: such a word would no
longer match. No Latin word is that long; on OCR text it could happen only where spaces were lost and words ran
together, and then the closing `\b` would not have been where the author meant either. On realistic text, no match
changes. (`erator\w{0,64}` is also covered by `erat\w{0,64}`; dropping it is optional and changes nothing.)

### P2. Caps

| Cap | Value proposed | Why |
|---|---|---|
| Pattern length | 256 characters | OrthodoxLLM's longest is under 200 |
| Patterns per query | 32 | its largest query has 4 |
| Queries per plan | 128 | it has 13 |
| Bound in `{m,n}` | 64 | it uses 40 |
| Branch product per pattern | 4096 | its largest is 603 after the rewrite |
| Locus text | a locus over 1 MB is refused | bounds the cost of one search |
| Corpus | each text file under the reader's per-file cap; a total cap over all files read in one run | bounds a run |

Each cap is a refusal with a rule id (`query-plan-cap`), not a truncation.

### P3. Time limit

- **B. A wall-clock limit per run, in a child process (recommended; @security's recommendation either way).** The
  match runs in a child process that is killed at the limit. A killed run fails and writes nothing. It is a backstop
  to the subset and caps. A run that completes gives the same output on any machine; only whether it completes can
  depend on the machine, and a run that does not complete records nothing, so rule 1.5 holds for every recorded
  round.
- **A. No time limit.** The subset and caps are the only guarantee. @security: acceptable only with the revised
  subset (no `*`/`+`, branch-product cap).

### @security's conditions, 2026-12-12 (design review of 4fdebdd)

@security gave a CONDITIONAL PASS. The first draft's claim that the subset ruled out catastrophic backtracking was
false. Its conditions, each now part of this design:

1. **Patterns.** No `*` or `+`; `{0,n}` with n at most 64; a static branch-product cap (4096); counting-harness tests
   for both exponential shapes (P1, section 9). The "all 25 pass" claim is corrected (3.1).
2. **Re-check of OrthodoxLLM's patterns** with counts, failures and rewrites (3.1).
3. **Time limit.** B (wall-clock limit in a child process, killed run writes nothing) as a backstop either way (P3).
4. **Caps** include the branch product (P2).
5. **S0 and version.** Option B of section 6 meets the earlier requirement only if the runner reads the plan bytes
   once, checks that their hash is the one S0 covers, and parses those same bytes (section 6).
6. **Checking a round.** Option C of R2 is required: re-hash, plus a `--verify` re-run, which CI runs before any
   freeze. Reports say `exhaustive-corpus` was checked for consistency, not re-run. The record's path is built from
   the enumeration slug and round number, never from row text. `method` is parsed with a strict pattern requiring 64
   lowercase hex characters per hash. The record's plan path must equal the enumeration's `query_plan` (R2).
7. **Reads and writes.** Plan, works files, log and S0 manifest resolve inside the study or the repository (rule
   1.6 allows `repo:` paths; the S0 manifest sits under the ledger, which may be `repo:`-rooted), with no `..` and no
   symbolic link in any component, and are regular files under size caps. The record is written through the existing
   write path without following links. Text files are streamed one at a time under a total corpus cap (section 7).
8. **Content is data (C-4).** Candidate ids are checked as slugs before they reach the record or the log. The record
   never holds locus text or notes. Patterns go only to `re.compile`, and only after the subset check (P1, R1).

## 4. Folds

Patterns are matched against rule 1.10's fold with spaces kept (one space per run of white space). OrthodoxLLM's own
fold is described the same way (accents and case, white space, line-break hyphens); whether it is byte-for-byte the
same on its corpus is an open fact (section 10).

The long s and the ligatures are a real gap: OrthodoxLLM's round 7 found 47 hits only in the variant readings.
Contract 5.4 says the wider fold "is used for nothing else" (`docs/survey-toolkit.md`, 5.4). Ruling Q6 B uses it in
the runner, so 5.4 needs amending before the runner is built (open point, section 10). The fetch design note has the
same need.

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

1. A **run record** (JSON, every key sorted, no timestamp) beside the log, named
   `<log stem>.<enumeration>.r<round>.query-plan.json`. The name is built from the enumeration's slug in the
   specification and the round number, never from text in a log row. It holds hashes, counts and slugs only: never
   locus text, never a plan or query `note`. Every candidate id is checked as a slug before it is written here or
   to the log.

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

A run with no candidates follows 4.4: it is refused and not logged, and no run record is written. The runner exits
non-zero and reports the per-pattern counts on its output only. (Following 4.4 needs no ruling; whether a zero-hit
run should leave any record is an open point, section 10.)

The corpus hash is the SHA-256 of the listing's canonical JSON, so it changes when any text or works file read
changes, or when a file is added or removed.

### R2. Keeping the log rules

`survey-enumerate` keeps refusing a hand-written row whose `method` begins `query-plan`. When it reads the log, a
row with that prefix is accepted only when:

- its `method` matches, in full, the strict pattern
  `query-plan plan-sha256:[0-9a-f]{64} corpus-sha256:[0-9a-f]{64} record-sha256:[0-9a-f]{64}`;
- the run record at the path built from the enumeration's slug and the row's round number exists, is a regular file
  reached through no symbolic link, and its SHA-256 equals `record-sha256`;
- the record's plan path equals the enumeration's `query_plan` (resolved, rule 1.6);
- the record's plan and corpus hashes equal those in the `method`;
- the record's `candidates` agree with the row's `candidates` count and with `new_ids` against earlier rounds.

`exhaustive-corpus` is then **met** when the log holds such a row whose plan hash equals the plan's current bytes
and whose corpus hash equals the current corpus listing (re-hashed, not re-run). A row for an older plan or corpus is
reported as "ran an earlier plan or corpus: not met".

This is a check of consistency, not of origin. A record and row forged together by direct file edit pass the
re-hash check; that is the same limit 4.4 already states for the log. Options:

- **C. Re-hash, plus `--verify`, which re-runs the plan and compares (recommended; required by @security).** CI runs
  `--verify` before any freeze. Every report that says `exhaustive-corpus` is met says it was checked for
  consistency and not re-run, unless `--verify` ran in that invocation.
- **B. Re-run the plan whenever the stopping rule is reported.** Detects a forged record every time, at the cost of a
  full corpus pass on each report.
- **A. Re-hash only.** Cheap, but a record and row forged together by direct file edit pass undetected until someone
  re-runs by hand. @security: not acceptable.

Existing hand rows such as OrthodoxLLM's `corpus-query-plan` do not begin `query-plan`, stay valid, and never meet
`exhaustive-corpus`.

## 6. Study version and gate S0

Section 7's status note requires one of two rules. Both close the same gap: in a version 0 or 1 study nothing checks
that S0 covers the plan, so a runner could record a round from a plan nobody signed.

- **B. The runner requires S0 to cover the plan and be CLEARED, in every version (recommended; meets @security's
  requirement on its condition below).** The check lives in the runner, not the validator, so versions 0 and 1 keep
  their frozen validation rules; the runner is a new command, and its refusals are its own (section 7). OrthodoxLLM's
  S0 already covers its plan, so it can run without a migration. In a version 2 study the check is redundant with
  13.8 and harmless.
- **A. The runner refuses a `query_plan` in a study below version 2** (`query-plan-version`). Version 2's validator
  already enforces S0 cover (13.8). OrthodoxLLM's study, at `schema_version` `"0"`, could not use the runner until it is
  migrated to version 2.

B is recommended because it protects every version with one rule, does not force a migration on the one real user,
and gives the same guarantee A gives (the plan run is the plan signed). In both options the runner also requires S0
CLEARED before it runs. This is stricter than `survey-enumerate`, whose `require_gate` lets an uncleared gate run
under build-only and an undeclared gate run in a legacy study (`survey_gates.py`); the runner overrides both.

**@security's condition on B.** The runner reads the plan's bytes once, checks that their SHA-256 is the hash S0's
manifest records for that file, and parses those same bytes. It never re-opens the plan after the check, so a file
swapped between check and parse cannot be run.

## 7. Offline only

The runner reads the plan, `corpus.text`, `corpus.works` (when a query has a `language`), the log and the S0
manifest. It imports no network module, opens no socket, and its matching module reads no clock and imports no clock module (as the
`CLOCK_MODULES` test checks for the other tools). The wall-clock limit (P3 B) is held by the parent process, which
starts the matching child and kills it at the limit; the parent's timer decides only whether the run is killed and
never reaches the record or the log. Whether the parent's timer needs a stated exemption from rule 1.5 and the
`CLOCK_MODULES` test, or the timer goes in a separate launcher module, is an open point (section 10). It writes only the run record and the
log, through the same write path as `survey-enumerate`, without following links, and writes nothing when any
finding is raised (rule 1.2). A test asserts that no network module is imported (as for step G's other tools).

Every file read (plan, works files, log, S0 manifest, text files) resolves inside the study or the repository by
rule 1.6, with no `..` segment. This note adds, beyond rule 1.6: no symbolic link in any component, and must be a regular file under its size
cap. Text files are streamed one at a time, each read and released before the next, and the run is refused when the
total bytes read pass the corpus cap (P2).

## 8. How the two plans map

| Plan | What maps directly | What must change |
|---|---|---|
| OrthodoxLLM | `queries[].id`, `language`, `patterns`, `note`, top-level `note`; 23 of 25 patterns pass the subset unchanged (P1 B, 3.1); any-pattern-matches is its rule | add `"kind": "survey-query-plan"`, `"version": "1"`, `"candidate": "author"`; in the second pattern of `usura-lat` and `usura-mul`, write each `\w*` as `\w{0,64}` (3.1). Editing the plan un-clears S0, which must be signed again. Under G1 C only: add `readings`. To meet `exhaustive-corpus`, change the enumeration's stopping rule, which is a change to a covered file and un-clears S0; it may also keep `saturation` and use the runner only to record rounds |
| Invented study | nothing: it is prose | the fixture keeps its markdown plan and stays a refusal case. A second fixture study gets a small corpus, a JSON plan and an `exhaustive-corpus` enumeration for the runner's tests |

Under P1 A instead, every OrthodoxLLM pattern with a lookaround, `\b`, a group or a gap would need rewriting, and the
three English patterns could not be expressed.

## 9. Test strategy

All on invented data in `tests/` (rule 1.8); nothing from OrthodoxLLM is copied in.

| Area | Tests |
|---|---|
| Loader | every required key; each unknown key at each level; duplicate id; bad slug; each cap at its limit and one over; a pattern not equal to its fold |
| Subset parser | each allowed construct accepted; each refused construct refused with its rule id, `*` and `+` included; quantifier on a group; nested group; branch product at 4096 accepted and at 4097 refused; `a?` x 13 then `a` x 13 refused; `(?:a\|a)` x 36 then `b` refused; patterns of the same shapes as OrthodoxLLM's (invented words) accepted |
| Counting harness | for both exponential shapes above, and for the largest accepted pattern against a crafted 1 MB locus, a harness that counts matcher steps (not wall clock) shows the step count within the static bound; the refused shapes are shown to exceed it |
| Reads and writes | `..`, a symbolic link in any component, a non-regular file and an oversized file each refused for plan, works file, log and S0 manifest; total corpus cap; the record write does not follow a link |
| Content is data | a non-slug candidate id refused before any write; the record holds no locus text and no `note`; a plan whose bytes differ from S0's hash is refused, and the parsed plan is the hashed bytes |
| Time limit (P3 B) | a run killed at the limit writes nothing |
| Matching | any-pattern semantics; language filter, `mul`, a work with no language (L1); each reading of G1 with long s and ligature text; candidate as locus, work and author |
| Determinism | two runs give byte-identical record and row; corpus file order does not change the hash |
| Run record and log | row's `method` form; R2's acceptance and each way it rejects (`method` not matching the strict pattern, uppercase or short hex, missing record, record path not the enumeration's `query_plan`, hash mismatch, count mismatch); hand row with `query-plan` still refused; `--verify` detects a record and row forged together |
| Stopping rule | met with current plan and corpus; not met after a plan byte changes, a text file changes, a works file changes, a file is added |
| Gates | refused when S0 does not cover the plan, or is not CLEARED (section 6 B), in a version 1 and a version 2 study |
| Safety | a pathological text against an accepted pattern finishes within a fixed number of steps (measured by a counting harness, not wall clock); no network import |
| Refusals write nothing | each refusal leaves the log and folder unchanged |

## 10. Not decided here, and open facts

- Whether the enumeration's `window` is applied (needs a rule for works without a year).
- Whether a version 3 contract should move the plan format into the specification's schema.
- Open fact: whether OrthodoxLLM's fold and rule 1.10's fold agree on its corpus (for example Greek final sigma,
  which lower-casing leaves as `ς`). Checkable by folding its text store both ways and comparing; not done here.
- Point for the operator: 5.4's "used for nothing else" must be amended to let the runner use the wider fold
  (ruling Q6 B); the fetch design note needs the same amendment. **Ruled 2026-12-12:** amended to allow the runner's
  separate wider-fold counts only; a receipt's `found` stays on the standard fold. Made in the implementation PR.
- Point for the operator: how the wall-clock limit's timer is reconciled with rule 1.5 and the `CLOCK_MODULES`
  test. **Ruled 2026-12-12:** a separate launcher module, named as an exemption in the `CLOCK_MODULES` test; all
  other step modules stay clock-free. Made in the implementation PR.
- Point for the operator: whether a refused zero-hit run (4.4) should leave any record of its counts. **Ruled
  2026-12-12:** no; refused, no run record, no log row, counts printed only.
- Open fact: run time of 25 patterns over OrthodoxLLM's store under P1 B; not measured.

## 11. Questions for the operator

The recommended option is listed first in each question. Letters match the sections above.

1. **Pattern language (P1).** B: checked subset (no `*`/`+`, branch product at most 4096). A: literals only.
   C: full Python `re` with a time limit. **Ruled: B.**
2. **Time limit (P3).** B: wall-clock limit in a child process; a killed run writes nothing (@security recommends).
   A: none (@security: acceptable only with the revised subset). **Ruled: B.**
3. **Caps (P2).** A: 256 characters, 32 patterns per query, 128 queries, bound 64, branch product 4096, 1 MB locus,
   a total corpus cap. B: tighter values set at implementation. **Ruled: A.**
4. **Match rule within a query (F2).** A: any pattern matches. B: all patterns match. **Ruled: A.**
5. **Works without a language (L1).** A: skip and count. B: run every query on them. C: refuse the run. **Ruled: A.**
6. **Readings (G1).** B: plain fold plus the re-finder's wider fold, counted apart. A: plain fold only. C: B plus a
   declared long-s-as-`f` reading. **Ruled: B.**
7. **Per-query filters (F4).** A: none in format version 1. B: adopt `works`, `authors`, `years`. **Ruled: A.**
8. **Checking a query-plan round (R2).** C: re-hash, plus a `--verify` re-run that CI runs before any freeze
   (@security requires). B: re-run on every report. A: re-hash only (@security: not acceptable). **Ruled: C.**
9. **Study version and S0 (section 6).** B: S0 must cover the plan and be CLEARED in every version; plan bytes read
   once, hash-checked against S0, then parsed (@security: meets its requirement on that condition). A: refuse a
   `query_plan` below version 2. **Ruled: B.**
10. **The invented study.** A: keep its markdown plan as a refusal case; add a second invented study with a corpus.
    B: convert the existing fixture. **Ruled: A.**
