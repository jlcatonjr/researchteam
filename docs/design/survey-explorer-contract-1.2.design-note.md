# Design note: bibliography explorer contract 1.2 and the survey passage outputs

**Status:** draft for the operator's rulings (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md`,
step S4a). Written as a draft that decides nothing; **ruled on 2026-12-11, see the section "Rulings"**. Where the
text of a choice and that section differ, the section holds.

Sources: issue #243 (body of 2026-11-21 and the agenticStats comment), `templates/bibliography-explorer/CONTRACT.md`
(explorer contract), `docs/survey-toolkit.md` (survey contract), `scripts/build_bibliography_explorer.py`,
`templates/bibliography-explorer/explorer.js`, `scripts/survey/survey_cells.py`, `scripts/survey/survey_frame.py`,
their tests, and the scope ruling of 2026-12-11 recorded in the plan's section "Progress, 2026-12-11, later".

## 1. Current state

There are two contracts with separate version lines.

| Item | What it says today | Implemented? |
|---|---|---|
| Explorer contract | Schema `researchteam.bibliography-explorer`, version `1.1` (`CONTRACT.md` lines 3-4). 1.1 added optional `basis`, `reporter`, `note` on `evidence.csv` and was additive (lines 353-365). | Yes. `SCHEMA_VERSION = "1.1"` (`build_bibliography_explorer.py` line 39); optional columns at line 55; test at `tests/test_bibliography_explorer.py` lines 221 and 231. |
| Codes | `codes.csv`: one row per person and key; a key given twice for one person is an error (`CONTRACT.md` lines 260, 316). | Yes, `_codes`, `build_bibliography_explorer.py` line 491. |
| Evidence | No unit id, no `attribution`, no `counted`. The projection drops `unit_id` (`docs/survey-toolkit.md` line 969). | Yes for the exporter. The projection (step E) does not exist yet (plan step S3). |
| Version check in the page | `explorer.js` line 18 `SCHEMA_MAJOR = "1"`; line 133 refuses a file whose major version differs. Minor versions are not checked. | Yes. |
| Survey contract | Version 1, frozen 2026-11-23. "From here a change to a shape, rule or command is a new version of this contract, not an edit" (`docs/survey-toolkit.md` line 10). | n/a |
| Passage list | Survey output of `survey-frame`, columns `unit_id, passage_id, evidence_id, person_id, attribution, counted, not_counted_reason`; reasons `tier-*`, `excluded-*-*`, `attribution-*`, `not-on-question` (lines 656-671). | Yes. `PASSAGE_COLUMNS`, `survey_cells.py` line 30; `passage_list`, lines 296-324; test `tests/test_survey_frame.py` lines 38 and 83. |
| Reader of the passage list | "A later explorer contract (1.2, not yet written)" (line 980); open point 3 (line 1052). | No reader exists. |
| `mixed` | Reserved output code of `mixed-if-conflict` (line 413); a spec may not declare it (`survey_spec.py` line 512). | Yes, `survey_final.py` line 186. |
| Attribution statuses | Declared per study (`unit.attribution.statuses`, `counted_statuses`, line 102). | Yes. |

Consequence: explorer 1.2 is a new explorer version and does not by itself touch the survey contract. Any change
to the passage list's columns, or a new survey output such as a passage registry, is a survey contract change
and, under line 10, needs a new survey contract version.

## 2. Choices

### C1. How `attribution` is represented

Issue #243 (operator decision, 2026-11-21) fixes an optional `evidence.csv` column with values exactly
`secure`, `disputed`, `spurious`. The survey contract lets a study declare its own statuses (line 102).

- **A. Closed set of three in the explorer; the projection maps study statuses to it** through a declared map.
  Contract: new optional column, one new error for any other value. Code: exporter check; projection map.
  1.1 inputs: unchanged.
- **B. Open string, shown as given** (like `basis`). No mapping, but the 2026-11-21 decision is not met.
- **C. A vocabulary in `explorer.json`** (like `tiers`) with ids and labels. Most general; more input.

Recommendation: **A**. It follows the recorded decision and the agenticStats proposal. Open: where the
study-status map lives (study spec field, which is a survey change, or a projection argument, which is not).

### C2. Several codes per person and outcome

Gap 2 of #243: a rollup split by a passage attribute needs several codes per person per outcome.

- **A. Repeated rows with a new optional `split` column** (for example `practice=loan`); uniqueness becomes
  (person, key, split). Counting: one code per (person, key, split); a person counts once per split value.
- **B. A list cell** (`value_label` as a `;` list). Loses per-value evidence and `established`.
- **C. Compound keys** (`<outcome>__<split>`), no contract change. Display cannot group them.

Each: exporter uniqueness rule changes (A) or not (B, C); tests for duplicate detection. 1.1 files load under A
(empty `split` keeps the old rule).

Recommendation: **A**. It keeps one row per value with its own evidence and is additive.

### C3. The `mixed` code

- **A. Display state derived by the page** from several codes. Not stable: the rollup rule, not the page,
  decides `mixed` (line 413).
- **B. A real code value carried from the rollup**, with a new optional `codes.csv` column `rollup_rule` so
  the page can say why. Counts as one value, never established on its own evidence (`evidence_ids` are
  the union of the units' rows).
- **C. A real code with no new column.** Works today, but the page cannot explain it.

Recommendation: **B**. The survey already emits `mixed` as an output code; the explorer should show it, not
recompute it. Counting rule to confirm: a `mixed` code is counted under its own label, not split among levels.

### C4. Shown-not-counted rows

Issue #243 names `counted` and `not_counted_reason`. agenticStats proposes `counted` boolean, reason required
when false, and a counted row must be `secure` with no reason.

- **A. Optional `counted` (default true when absent) and `not_counted_reason`**; reason required when false;
  tallies in the page (period counts, "nothing established") exclude uncounted rows. 1.1 files load: all rows
  counted.
- **B. As A, but default false when absent.** Breaks every 1.1 file's counts.
- **C. As A, plus agenticStats' rule "counted implies secure"** as an explorer error.

Recommendation: **A**, with the CSV spelling `true`/`false` (the survey passage list already uses it, lines 662-663).
Do not adopt C's coupling in the explorer: a study's `counted_statuses` may count more than one status.
Reason labels stay the survey's (line 663-671); agenticStats' examples (`lead`, `NA-only`) are free text and fit.

### C5. The passage-list reader

- **A. New optional input `passages.csv`** with the survey passage list's exact seven columns, plus optional
  `locator` and `quote` resolved by joining `evidence_id` to `evidence.csv`. Locator form: the evidence row's
  `locator` as given; no new form.
- **B. Fold passages into `evidence.csv`** via a `unit_id` column. Simpler files, but one evidence row then
  carries passage identity, and person-level rows (line 317) need a convention.

Each: new exporter checks (every `evidence_id` resolves; `person_id` matches the evidence row's). 1.1 files load.

Recommendation: **A**. It reads the survey output unchanged, so no survey version is needed for the reader.

### C6. Passage browser and codebook display (accepted 2026-12-11)

The operator's ruling of 2026-12-11 was "Accept both, in S4", that is, with contract 1.2. Option B below departs
from that ruling on timing only (the work stays accepted) and needs a new ruling to take effect.

Data needed. Browser: the passage list plus passage attributes (gap 1 of #243), which the passage list does not
carry. Codebook: outcome ids, levels with labels and order, NA and missing codes, rollup rule; today these live in
`study.json` and have no explorer field.

- **A. Both in 1.2**, adding `passage_attributes` to `passages.csv` and a `codebook.json` input.
- **B. Reader (C5) and attribution/counted in 1.2; browser and codebook in 1.3.**
- **C. Browser in 1.2 without filters; codebook in 1.3.**

Recommendation: **B**. 1.2 then closes open point 3 and the pilot's need; 1.3 adds the two views with their own
review. Size is the reason: both need page code that has no browser test yet (gap 8 of #243).

### C7. The passage-registry file for agenticStats

agenticStats' comment proposes fields `passage_id`, `unit_id`, `outcome_values`, `attribution`, `counted`,
`not_counted_reason`, and optional `practice, basis, reporter, label, value, quote, lang, citation, locator, tier`.
The survey passage list has no `outcome_values`, `quote` or `lang`.

- **A. A separate survey output with its own schema id and version** (for example
  `researchteam.passage-registry` `1.0`), JSONL, one object per passage, ordered by `passage_id` code point,
  written by a new flag of `survey-frame` beside the passage list; validated by researchteam before writing and
  by agenticStats on reading. Survey contract: a new output, so a new survey contract version (line 10).
- **B. Extend the passage list's columns.** Breaks the fixed columns (line 982 "its columns are fixed here").
- **C. Make the explorer file the registry.** Ties agenticStats to explorer releases.

Recommendation: **A**. Key fixed points to rule: identifier is `passage_id` (unique; agenticStats says so);
JSONL so `outcome_values` is a map; a top-line header record or file-level `schema_version` (pick one).

### C8. Versioning and compatibility

- **A. Explorer 1.2 additive over 1.1**: every new column and file optional; the exporter writes `1.2`; a 1.1
  input exports unchanged. The page keeps the major check (line 133) and adds a minor check that warns, in the
  page, when the file's minor version is newer than the page's.
- **B. As A, but the page refuses a newer minor.** Safer for rule 5 (provenance shown), stricter for hosts.
- **C. Explorer 2.0.** Not needed if all additions are optional.

Recommendation: **B**. 1.1's own note (lines 362-365) says an older page silently hides new fields, which
breaks rule 5; refusing closes that. The survey side needs a separate ruling: whether the registry output (C7)
is survey contract version 2 or a point release of version 1 (the 2026-11-24 precedent filled an open point
without a new version).

## Rulings (operator, 2026-12-11, in the session's picker)

| Choice | Ruling |
|---|---|
| C1 | A: closed set of three (`secure`, `disputed`, `spurious`); the projection maps a study's statuses through a declared map. Where the map is declared is still open. |
| C2 | A: repeated rows with an optional `split` column; a person counts once per split value. |
| C3 | B: `mixed` is a real code carried from the rollup, with an optional `rollup_rule` column; counted under its own label. |
| C4 | A: optional `counted`, true when absent; `not_counted_reason` required when false. "Counted implies secure" is not adopted. |
| C5 | A: a new optional `passages.csv` with the survey passage list's seven columns unchanged. |
| C6 | B: reader, `attribution` and `counted` in explorer 1.2; passage browser and codebook display in explorer 1.3. This changes the timing of the earlier ruling "Accept both, in S4"; the work stays accepted. |
| C7 | A: a separate JSONL output with its own schema id and version, written by a flag of `survey-frame`; recorded as **survey contract version 2**. The field list and where the version is carried were ruled later the same day (one object per attribution unit; the version in every object; only fields with a source); the text is `docs/survey-toolkit.md` 13.6. |
| C8 | B: explorer 1.2 is additive over 1.1; the page refuses a file with a newer minor version. |

Rulings of the same round on the survey contract, outside this note's choices: a shared adjudications file is
accepted in survey contract version 2, guarded (each outcome reads only its own rows; a row whose outcome does
not name the file stays an error); open point 5 (a declared, checkable engine pin) goes into version 2; open
point 2 (an author study's frame) gets its own design note first. Step D part 2 (running post-steps) was not
ruled in that round: the operator asked for an investigation first. After it, the operator ruled the same day
that running post-steps stays deferred, with verify-only noted as the form if a need arises.

## 3. Not decided here

- S6a: step D part 2, running post-steps: ruled later the same day (stays deferred); see "Rulings".
- S1a and S7a were ruled in the same round; see "Rulings".
- Gaps 3-7 and 9 of #243 (collective units, code `reporter`, `downgraded_from`, multilingual quotes,
  vantage slot, signed tag) are not covered by the choices above; they need their own rulings or a later round.

## 4. Proposed build order after the rulings

| # | Step | Size | Tests |
|---|---|---|---|
| 1 | Explorer contract text 1.2 (C1-C5, C8) | small | none (text) |
| 2 | Exporter: `attribution`, `counted`, `split`, `rollup_rule`, `passages.csv`, version 1.2 | medium | each new error; a 1.1 input exports unchanged; duplicate rule with `split` |
| 3 | Page: show new fields, minor-version check | medium | headless browser test (gap 8), refusal of a newer minor |
| 4 | Projection (S3) extended to 1.2 fields | medium | invented fixture end to end, status map |
| 5 | Survey contract text for the registry (C7) | small | none |
| 6 | Registry writer and schema | medium | ordering, uniqueness, byte-stable output, schema check |
| 7 | 1.3: passage browser and codebook | large | browser tests, codebook from a fixture spec |

## 5. Open facts

- Issue #243 does not say whether `counted` defaults to true when absent, nor how `mixed` is counted.
- Neither source says where the map from a study's statuses to the three explorer values is declared.
- The agenticStats page spec 0.2 was not read here (another repository); its rules are known only from the issue
  comment.
- Whether the frame's `not-on-question` drops and agenticStats' `NA-only` are the same set is not established.
- Whether a registry output counts as a new survey contract version or fills open point 3 is not stated anywhere.
  (Answered by ruling C7: survey contract version 2.)
- The explorer page has never been run in a browser (gap 8 of #243); the major-version refusal is read from code only.
