# Design note: bibliography explorer contract 1.3: passage browser and codebook display

**Status:** ruled on 2026-12-15, see the section "Rulings" (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md`,
step S4f). Where the text of a choice and that section differ, the section holds.

Sources: ruling C6 of 2026-12-11 (`docs/design/survey-explorer-contract-1.2.design-note.md`, section "Rulings"),
issue #243 (gaps 1 and 8), `templates/bibliography-explorer/CONTRACT.md` (contract 1.2, sections 2.7, 3, 5 and 8),
`templates/bibliography-explorer/explorer.js`, `templates/bibliography-explorer/tests/component.test.mjs`,
`scripts/survey/survey_explorer.py` (the projection), and `docs/survey-toolkit.md` (study specification,
sections 4.3, 4.7 and 9).

## 1. What was accepted, and what is missing

Two views were accepted on 2026-12-11 (scope ruling on round 2; plan, section "Progress, 2026-12-11, later"): a
**passage browser** and a **codebook display**. Ruling C6 put them in explorer 1.3. agenticStats declined both and
asked whether researchteam would take them (plan, section "Third revision, 2026-12-11"). Contract 1.2 already gives
each piece of evidence the passages behind it (`passages.csv`, section 2.7). It has no view that lists passages on
their own, and no way to show what a code means.

| Need | Where the data is today | In the explorer file? |
|---|---|---|
| Passage attributes (gap 1 of #243: evidence type, economic practice, ...) | The study's attribution file: one column per key of `unit.passage_attributes`, each cell one of that attribute's level codes (survey 4.3). Labels and order: the `LevelSet` in `study.json`. The passage registry (survey contract version 2, 13.6) also carries each passage's `passage_attributes`, as level codes without labels (`survey_passage_registry.py`). No page code shows them yet. | No. `passages.csv` has the survey passage list's seven columns, which the survey contract fixes (4.7; 9.1). |
| A list of all passages | `passages.csv` (1.2) | Yes, as `passages`, but only shown under each piece of evidence. |
| What a code means | `study.json`, each outcome: `label`, `scale`, `levels` (code, label, and order where given), `na_codes`, `missing`, `merges`, `rollup`, `present_code`. Each outcome may also name a `codebook` file, which the toolkit reads only as bytes (it hashes it for gate S5; `survey_packets.py`). It has no fixed format. | No. `codes.csv` carries `key`, `label` and `value_label` per row, and `rollup_rule` (1.2). |
| A page test | `component.test.mjs`: a Node test with a small DOM shim. CI checks that the runner's Node is present (version 20 or later), so pytest runs it on every PR to `main` or `release/**` (`.github/workflows/tests.yml`). Layout is checked by hand. | n/a |

The two views therefore need two new inputs. Both can be built by the projection from files the study already
has, so neither needs a change to the survey contract.

## 2. Choices

### D1. Where passage attributes go

- **A. A new optional input `passage_attributes.csv`**, in long form: `passage_id, key, value`. One row per passage
  and attribute. Keys and their levels, with labels and order, are declared in a new vocabulary
  `vocab.passage_attributes` (like `attribute_kinds`). The exporter checks that every `passage_id` is one of
  `passages.csv`, every key is declared, every value is one of the key's levels, and that no passage has a key
  twice. The projection writes it from the attribution file and the `LevelSet`s.
- **B. Extra columns on `passages.csv`** (`attr:<key>`), written by the projection only. This fits a wide table,
  but the explorer's `passages.csv` would then no longer be the survey passage list's seven columns, which ruling
  C5 fixed.
- **C. Attributes on the evidence row.** Several passages can share a person but not an evidence row (one row
  each, 2.7), so this works, but it mixes passage facts into evidence, which ruling C5 kept apart.

Recommendation: **A**. It leaves `passages.csv` as ruled, matches the long form of `codes.csv`, and carries labels
through a vocabulary, as tiers and attribute kinds already do.

### D2. What the passage browser shows

- **A. A new top-level view "Passages"**, reached from the period list. It is a table of every passage: person,
  period, attribution, counted (with reason), each attribute's label, and a link to the evidence and the person.
  Filters: attribution, counted, each passage attribute, and period. Rows are sorted by person name, then
  `passage_id`, and shown 200 per page.
- **B. As A, without filters.** Smaller, but gap 1 of #243 asks for filtering by attribute.
- **C. No new view; attribute badges are added to the passages already shown under each piece of evidence.**

Recommendation: **A**. Filters are what make the attributes useful, and paging keeps a study with thousands of
passages usable at 390 px.

### D3. What the codebook display shows, and where it comes from

- **A. A new optional input `codebook.json`, written by the projection from `study.json` only**: for each outcome,
  its key, label, scale, levels (code, label, and order where given), NA codes, missing code, merges, rollup rule
  and `present_code`, and, where the outcome names a `codebook` file, that file's repository-relative path and
  SHA-256 (not its text). The page shows one "Codebook" view, which lists the outcomes, and links each code on a
  person's page to its level. `codes.csv` carries the display text (`value_label`: the level's label, or the code
  itself for the missing value and `mixed`), not the code, so the link goes by outcome key and label. When
  `codebook.json` is given, the exporter checks each `codes.csv` row whose `key` is an outcome there, and refuses
  one whose `value_label` is none of that outcome's level labels, its NA codes, its missing code or `mixed`. Rows
  with other keys (flags, whose `value_label` is yes/no wording, CONTRACT 2.3) pass unchecked.
- **B. As A, and also embed the codebook file's text**, shown as plain text. This is fuller, but the file has no
  fixed format, may be large, and may hold coding notes a project does not mean to publish.
- **C. A hand-written `codebook.json`**, with the projection not involved. This needs more work from each project,
  and the codebook could then disagree with `study.json`.

Recommendation: **A**. Everything it shows is already structured and checked in `study.json`; the free-form file is
identified by path and hash only, so a reader can tell which version was used.

### D4. How the page is tested

- **A. Extend the Node component test** (`component.test.mjs`) to cover the new view, filters, paging and codebook
  links. It already runs in CI on every PR to `main` or `release/**`. Layout is still checked by hand in a browser before the merge.
- **B. Add a real headless browser** (for example Playwright) to CI. That is a new dependency under `@security`
  Rule S-10 (cooldown, vulnerability search, review), and a change under `.github/workflows/`, which needs a named
  `@security` PASS under PS-2.

Recommendation: **A**. It covers what 1.2 covered in the same way. Gap 8 of #243 (a test in a real browser) stays
open, as it is in 1.2.

### Fixed by earlier rulings (not asked again)

- **Versioning.** 1.3 is additive over 1.2: both new inputs are optional, the exporter writes `1.3`, and a 1.2
  input exports unchanged apart from the version. Under ruling C8, a 1.2 page refuses a 1.3 file, so a host updates
  the page with the data.
- **Survey contract.** Neither choice changes a survey output: the projection reads the attribution file and
  `study.json`, which it already reads. No survey contract version 3 is needed.

## 3. Proposed build order after the rulings (row S4g)

| # | Step | Size | Tests |
|---|---|---|---|
| 1 | Contract text 1.3 (sections 2, 3, 4 and a new section 9 "Changes in 1.3") | small | none (text) |
| 2 | Exporter: `passage_attributes.csv`, `vocab.passage_attributes`, `codebook.json`, version 1.3 | medium | each new error; a 1.2 input exports unchanged |
| 3 | Projection: write both inputs from the attribution file and `study.json` | medium | invented study end to end |
| 4 | Page: Passages view with filters and paging; Codebook view; code-to-level links | large | the Node component test; check by hand at 390 px and by keyboard |
| 5 | Example data and README | small | the example loads in the component test |

One pull request, merged under PS-2. No path in it needs a `@security` PASS under PS-2 unless D4 B is chosen.

## 4. Open facts

- The size of OrthodoxLLM's passage list is not known here; the page size of 200 in D2 is a guess to rule on or
  change.
- Whether any project's `codebook` file holds text it would not publish is not known. D3 A avoids the question by
  not embedding it.
- Gaps 3 to 7 and 9 of #243 stay outside this note, as in the 1.2 note.

## Rulings (operator, 2026-12-15, in the session's picker)

| Choice | Ruling |
|---|---|
| D1 | A: a new optional `passage_attributes.csv` (`passage_id, key, value`), with `vocab.passage_attributes`; `passages.csv` keeps its seven columns. |
| D2 | A: a top-level Passages view with filters (attribution, counted, each passage attribute, period), sorted by person name then `passage_id`, 200 per page. |
| D3 | A: `codebook.json` projected from `study.json` only; a study's `codebook` file by path and SHA-256, not its text; the exporter checks `codes.csv` against it when given. |
| D4 | A and B: extend the Node component test, **and** add a real headless browser test in CI (closing gap 8 of #243). |

Consequences of D4 B for the build (row S4g), from the rules this note cites under D4:

- The browser-test dependency (for example Playwright and its browser) is a new dependency under `@security`
  Rule S-10: cooldown, vulnerability search, latest-stable and a `@security` review before it is pinned.
- Under PS-2 the pull request needs a `@security` PASS naming every listed path it touches: `.github/workflows/` for
  the CI change, and `pyproject.toml` or `toolchain.lock` if the dependency's pin lands there. This is in addition to
  the review of the dependency.
- Step 4 of the build order adds the browser test; the size of row S4g grows accordingly. The dependency choice and its
  pin are proposed to `@security` before any workflow is edited.

Later rulings the same day (picker; recorded in `plans/2026-W51/explorer-1.3-build.plan.md`) change two points of
this note. Where they differ, they hold:

- **Two pull requests**, not one (section 3): PR 1 builds contract 1.3, the exporter, the projection, the page and
  the Node test; PR 2 adds the real-browser test and the CI change.
- **Browser engine:** the runner's preinstalled Chrome, driven over the DevTools protocol with Node's built-in
  WebSocket, because Chrome can take screenshots. No new package or pin, so no Rule S-10 dependency review; the
  workflow change still needs a `@security` PASS naming `.github/workflows/` (PS-2).
