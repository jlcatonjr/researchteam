# Bridge Reference

`scripts/claude_researchteam_bridge.sh` is the in-repo command surface for research checks. It is a layer-2
file, so every derived repo carries the same commands.

```
bash scripts/claude_researchteam_bridge.sh <command> [args]
```

An unknown command prints the help and exits 2.

## Repository commands

| Command | What it does |
|---|---|
| `help` | Show the command list |
| `status` | Show git status and the current branch |
| `validate` | Run `scripts/validate_agentteams_update.sh` (with `VALIDATION_SKIP_SCOPE=1`, so general edits outside the update allowlist pass), then every executable file directly in `scripts/validate.d/` in name order, then, when the term-index scripts are present, the term-index core check (`scripts/check_term_core.py`) and the term-index check. `scripts/check_term_index.py`, `scripts/term_index_engine.py`, `scripts/check_term_core.py` and `scripts/term-index-core/PINNED.json` are present together or not at all; a partial set is an error whose message says to upgrade researchteam before `researchteam update`. Fails if any of them fails. `scripts/validate.d/` is repo-owned and never synced |
| `plan-path` | Print the absolute path of the current ISO-week plan directory, `<repo>/tmp/by-week/YYYY-Www` |
| `open-claude-dir` | Print the path to `.claude/` |

## Research checks

These gate compilation of cited deliverables (see [Guides](guides.md)). A clean run means **well-formed**, not
proof of non-fabrication.

| Command | What it does |
|---|---|
| `citation-audit [project] [--bib PATH]` | The 2-fold citation & claim integrity detector (`scripts/check_citation_integrity.sh`): bibliography / URL structural integrity plus an in-text citation-backing signal. A DEFECT (duplicate key, missing title or author/editor, no link, reference without URL, no `.bib`) blocks; NEEDS-REVIEW is advisory. No argument scans all projects |
| `history-check [project]` | The historical-context detector (`scripts/check_historical_context.sh`): every interpretive map needs a `## Historical setting` register whose rows give a date and a basis. Structural only |
| `methodology-check [project]` | The interpretation-advisor methodology-coverage detector (`scripts/check_methodology_coverage.sh`). Exits 1 when a project lacks an interpretive map or a guide it references (warn-only with `METHODOLOGY_COVERAGE_ADVISORY=1`) |

## Term register and index

Coded term definitions per project under `Projects/<project>/terminology/`, with a generated index of
every occurrence. A clean check means **well-formed and current**, not that terms are used in their defined
sense. Codes and the ceiling: the [Term Index protocol](https://github.com/jlcatonjr/researchteam/blob/main/docs/term-index-protocol.md).

| Command | What it does |
|---|---|
| `term-init <project>` | Write a starter register (`scripts/build_term_index.py init`). Never overwrites one |
| `term-build [project]` | (Re)build the index and glossary (`scripts/build_term_index.py build`). No argument rebuilds every project that has a register |
| `term-check [project]` | The gate (`scripts/check_term_index.py`): a DEFECT exits 1. Read-only |
| `term-query <project> "<label, variant or id>"` | List where a registered term occurs (`scripts/query_term_index.py`) |
| `term-core-check` | Check the pinned agentteams term-index core (`scripts/check_term_core.py`) against `scripts/term-index-core/PINNED.json`, offline. `term-build`, `term-check` and `term-query` run the same check before they do anything |

## Position survey

The survey toolkit's first commands (`scripts/survey/`), against the frozen contract
[`docs/survey-toolkit.md`](https://github.com/jlcatonjr/researchteam/blob/main/docs/survey-toolkit.md), version 1.
Each takes a project whose specification is `Projects/<project>/study.json`. They are synced to scholarly-profile
repositories only; without `scripts/survey/` each exits 1 and says to upgrade researchteam. No command verifies a
signature yet: a gate reads `UNCLEARED` (its files changed since its manifest file was written) or `UNAVAILABLE`,
never `CLEARED`. The commands work on the repository the bridge is in; a `--root` argument is refused (exit 2).

| Command | What it does |
|---|---|
| `survey-new <project> --unit passage\|work\|author --ledger <folder>` | Start a study: write a draft `Projects/<project>/study.json` (contract version 2) that `survey-validate` passes as written, and the folders it names. `<folder>` is an existing sign-off ledger, as a path from the repository's root; it is checked, and nothing in it is written. Refuses, writing nothing, when the study exists, the ledger has errors, files already there would make the study fail, or another study has the same id. Never overwrites a file |
| `survey-validate <project>` | Check the specification (every check of section 3, and the path rule), the ledger folder's structure (6.2) and the gates' manifest files. Writes nothing. Exit 1 on any error |
| `survey-status <project>` | Print each gate's manifest hash, state, `enforce` and `mode`, and any reason the gates read `UNAVAILABLE`. A gate reads `CLEARED` only where agentteams 1.3.0 or later verifies its sign-off, and `UNAVAILABLE` without a usable agentteams. Exit 0 whatever the states; 1 only when the specification, a manifest file or the ledger is malformed |
| `survey-manifest <project> <gate>` | Write the gate's manifest into the ledger folder's `references/`, beside the log, and print the scope and action the operator signs. Signs nothing and writes no ledger row |
| `survey-rows <project> <batch>`, `survey-rows <project> --draft-exceptions` | Check a batch of evidence rows (a regular file inside the study's folder, with the evidence columns) together with the evidence file it joins, and append it in batch order, then renew the registry's provenance record, last. Refused, writing nothing, unless every row of the merged file passes, the registry is built (its record current), and a build over the merged file would give the registry's present rows. `--draft-exceptions` prints a first exceptions file of a legacy study's current breaches for a person to review and save; it writes nothing and refuses when the exceptions file already exists |
| `survey-agreement <project>` | Report, per coded outcome in declared order, raw agreement, Cohen's κ and Gwet's AC1 between passes A and B over the units with both passes (`<outcome>: n=… raw=… kappa=… AC1=…`, three decimals, or `undefined`), and the units with one pass only. Writes nothing; refuses when the study, a row file or a code file has an error |
| `survey-finalize <project> --out <path>` | Write the final codes of every coded outcome to `<path>` (inside the study's folder, not a file the study declares or a gate covers), with a provenance record listing gate S5. Agreed passes give pass A's row marked `agreed` (`agreed; evidence differed` where the passes cite other evidence); a disagreement or a unit with one pass takes its adjudication. Refuses, writing nothing, when a unit lacks a needed adjudication or has no pass at all, a `final` row in the codes file is not the derived one, or a row or code file has an error. An existing output is "unchanged" when identical and refused otherwise |
| `survey-rollup <project> <final file> --out <path>` | Roll the final codes of a current `survey-finalize` output up to the author (counted, not excluded units; NA codes and the missing value skipped; each outcome's rule), one row per author and `unit.rollup_by` values, with a provenance record listing gate S5. A passage attributed to a merged id counts for the surviving person it was merged into, through the overrides file's recorded `merge` rows (the rows stay as written; the frame reads ids the same way). Refuses when the final file is not what `survey-finalize` gives from the study's inputs, or (outside a draft study) its record is not current |
| `survey-frame <project> <final file> --out <frame> --passages <path> [--change-id <id> --date <date> --reason <text> --results-seen yes\|no]` | Write the frame of a passage or work study and its passage list (4.7) from a current `survey-finalize` output, and, where the study declares `not-on-question`, the dropped list at the frame's path with `.csv` replaced by `.dropped.csv` (header only when nothing is dropped); each has a provenance record listing gates S5 and S6. A merged id counts as the person it was merged into, as in `survey-rollup`. Refuses, writing nothing: in an author study; for a frame path not ending in `.csv`; for a dropped list left at that path when the rule is not declared; when a cell breaks the frame's checks; and when the frame-change log does not end with this frame's entry. In that last case it prints the entry needed. With the change arguments it instead appends that entry to the log in the same write as the frame, the author giving `id`, `date`, `reason` and `results_seen` (the log has no record of its own; the records list it after the append). With the change arguments and an unchanged frame, it writes no entry and says so. Because the log then names the new frame, it replaces its own earlier frame, passage list and dropped list at the same paths; a file there without this command's record for this study is refused. With an unchanged frame, a changed passage list or dropped list is replaced too, with no new log entry (the log follows the frame alone). It also refuses where the study declares post-steps (checked, not run in this version) or a plug-in bucketer |
| `survey-explorer <project> <final file> --rollup <rollup file> --out <dir>` | Project a passage or work study to the bibliography explorer's input tables at explorer contract 1.1 (section 9): `evidence.csv` (one row per survey row, `unit_id` dropped, `downgraded_from` appended to `audit`), `persons.csv` (the registry's persons, their `author_kind` and period) and `codes.csv` (from a current `survey-rollup` output), each with a provenance record listing gate S5. It reads the project's own `explorer.json` in `<dir>` and never writes it. Refuses, writing nothing, wherever it would have to guess: an author study, a declared `unit.rollup_by`, an `explorer.json` whose tiers or periods disagree with the study, an evidence row the explorer must refuse, a person with no `author_kind` |
| `survey-enumerate <project> <enumeration id> [--date <date> (--candidates <file> (--method <text> [--queries <text>] \| --closed-list)) [--note <text>]]` | Without `--date`, print the enumeration's stopping rule as its log's rows give it; writes nothing. With `--date`, record one round in the enumeration's log (4.4), every cell quoted, the tool computing `round`, `candidates`, `new`, `new_share` and `new_ids`; it needs gate S0 (6.1). The candidates are the ids in `<file>`; with `--closed-list`, exactly the enumeration's `seeds`. An `exhaustive-corpus` stopping rule is met only by a round `survey-queryplan` recorded over the current plan and corpus, reported as checked for consistency, not re-run. Refuses, writing nothing: a round with no candidates, a malformed log, a hand-given `closed-list` or `query-plan` method |
| `survey-queryplan <project> <enumeration id> (--date <date> [--note <text>] \| --verify) [--time-limit <seconds>]` | Run the enumeration's JSON query plan (format version 1: a checked regular-expression subset, any pattern matches, rule 1.10's fold plus the re-finder's wider fold counted apart) over the local text store, in a child process under a wall-clock limit, and record the round: a run record `<log stem>.<enumeration>.r<round>.query-plan.json` beside the log (hashes, counts and slugs only) and one log row whose `method` names the plan, corpus and record hashes. Gate S0 must cover the plan and be `CLEARED` in every study version; the plan bytes are read once, checked against S0's manifest and parsed. `--verify` re-runs the plan and compares it with the recorded rounds; it writes nothing. Refuses, writing nothing: a run with no candidates (its counts printed only), a killed run, any pattern outside the subset or over a cap |
| `survey-packets <project> --pass A\|B --out <dir>` | Build a blind coding packet for one pass (needs gate S5, 6.1) into `<dir>`, an existing folder inside the study's folder: `packet-<hash>.jsonl`, one JSON object per attribution unit the pass has not coded yet, with the unit's evidence rows, and a provenance record listing gate S5. It holds no codes row of either pass, no note or rationale, no adjudication, no rollup, no agreement figure and no person-level row, and its name does not say which pass it is for. Refuses, writing nothing, in an author study and when a row or code file has an error |
| `survey-basis <project> [--max-share <fraction>] [--out <file>]` | For each outcome whose source is an evidence attribute, count its counted rows by `basis` and its `reported` rows by `reporter`, with each reporter's share of all counted rows of the outcome. The evidence checks run first and any finding refuses. With `--max-share` (0 to 1) a share above it prints `WARN: dominant reporter` and still exits 0; without it no share is judged. `--out` writes the tally as canonical JSON with its `provenance` field to a file inside the study's folder, refusing one that exists with other bytes |
| `survey-review <project> <items file> --out <file.html>` | Write one self-contained HTML page of the items in the JSON items file: each with its problem, options ("Other" added), and the records it points to (bibliography entries by key, evidence rows by id, and every row a pattern matches, with the count). Both files and the bibliography the items file names lie inside the study's folder. The page makes no network request, keeps choices in the browser and exports them as JSON; an exported choice is a proposal, not a ruling. A provenance record goes beside the page. Refuses, writing nothing: an invalid items file, an evidence file that fails its checks, a pointer that resolves to nothing, an invalid pattern or one that runs for more than 30 seconds (300 for all of a page's patterns), or an existing output with other contents |
| `survey-sweep <project> --prepare <selection file> --input-dir <dir> --key-dir <dir> [--parts N]`, `survey-sweep <project> --record <result file> --sweep <sweep file> --input-file <file> --reader <name> --readings-dir <dir>`, `survey-sweep <project> --compare --key-file <file> --readings-dir <dir> --report-file <file.csv>` | A blind second reading of chosen evidence rows, in three steps. `--prepare` takes a CSV of `unit_id` or `evidence_id` values and writes `sweep-<hash>.jsonl` (N slices with `--parts`), with no code, coder, adjudication or evidence note, and a key with the final codes in a separate folder; neither the output of a successful run nor an input's provenance record says where the key is. `--record` and `--compare` refuse a file whose record no longer matches what it was made from (a draft study reports it), so keep every result file. `--record` checks one reader's JSON results against the input and the classes and confidence levels of the sweep file, and writes `<input hash>.<reader>.readings.jsonl`; `<name>` is 1 to 64 of `a-z`, `0-9`, `-` and `_`. `--compare` writes a CSV of the final codes and every reader's reading side by side and prints each reader's counts by class. Folders must exist, and every path lies inside the study's folder. Nothing is ever overwritten: a file with the same bytes is `unchanged`, other bytes are refused, and a readings file that exists is always refused. No evidence, codes or adjudications file is written |
| `survey-quotecheck <project>` | Re-find each quotation of the evidence file: at its text-store locus (`<work slug>#p<N>` in `corpus.text`), or in the `context` of its fetch receipt already in `evidence.receipts`. Rule 1.10's fold first, then the wider fold of contract 5.4 (long s, `æ`, `œ`, the ligatures U+FB00 to U+FB06), and each line says which matched; a suspected column splice is reported, never accepted. Nothing is fetched: a row with no receipt is reported as needing one. Writes nothing. Exit 1 when a counted quotation is not re-found (reported only in a legacy study), or a receipt or the text store is malformed |
| `survey-fetch <project> [--network] [--limit N]`, `survey-fetch <project> --scan` | Write the fetch receipt (contract 4.4) of each evidence row that cites one and has none. Without `--network` a dry run that writes nothing. With it: a version 2 study's `fetch_hosts` allow-list, gate S0 `CLEARED`, https/443 only, checked global addresses, same-host redirects, robots.txt obeyed, at most N rows (default 50, at most 500). A receipt is never overwritten and no page is kept. `--scan` reports, by class, receipts matching secret, machine-detail or injected-instruction patterns before they are committed. Exit 1 on a refusal, a receipt that could not be written, or a scan finding |
| `survey-registry <project> [--candidates]` | Build the identity registry (`identity.registry`) from the evidence and attribution files, applying the recorded overrides, and write its provenance record beside it, last. With `--candidates`, list possible matches (`same-id`, `exact`, `similar`) for a person to decide in the overrides file; nothing is written and nothing is applied. Refuses, writing nothing, on any error, and in a study with a vantage module or plugin evidence (not loaded in this version) |

## Literature library

A per-project, stdlib TF-IDF index over the agents' relevance summaries, under
`Projects/<project>/references/library/`. Records ship UNVERIFIED; similarity is **navigation, not evidence**.

| Command | What it does |
|---|---|
| `library-build <project>` | (Re)build the library (`scripts/build_literature_library.py`) |
| `library-query <project> "<terms>"` | Lexical-similarity candidates (`scripts/query_literature_library.py`) |
| `library-check <project>` | Integrity gate (`scripts/check_literature_library_integrity.sh`): a DEFECT exits 1; no library yet (NEEDS-BUILD) exits 0 |
| `briefing-ingest <store> <briefing.json>` | Add one topic's dated external claims to a gitignored briefing library (`scripts/briefing_library.py`); refuses a tracked store |
| `briefing-check <store>` | Briefing-library gate: TRACKED, SCHEMA, STALE or CEILING exits 1; EXPIRED is advisory |
| `briefing-query <store> "<terms>"` | Lexical candidates among unexpired briefing claims (navigation only) |

Script arguments are documented in [`scripts`](api-reference/scripts.md).

## Code & API index

| Command | What it does |
|---|---|
| `code-query "<terms>" [--code-kind K] [--code-query-k N]` | K is `local`, `api`, `doc` or `all`. Ranked candidates for "where is this function / which API does this script call", via `agentteams --query-code … --description brief.json --output .github/agents`. Needs the optional `agentteams` extra on `PATH` (exits 1 without it; exits 2 without a query). Navigation only |
