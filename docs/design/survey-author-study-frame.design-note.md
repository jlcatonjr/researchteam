# Design note: open point 2 — an author study's frame (`S7b`)

**Status:** ruled (operator, 2026-12-15, in the session's picker): Q1 Option B, build a minimal author-study frame in survey contract version 2; Q2 `author_kind` is `person` (no author-metadata file). The contract text is `docs/survey-toolkit.md` 13.13, which governs where this note is shorter. Built under `S7c`.

## 1. The problem

In survey contract version 1 (`docs/survey-toolkit.md`, sections 4.2 and 4.7), `unit.kind` may be `"passage"`, `"work"`, or `"author"`. Today:

- `survey-rollup` and `survey-frame` refuse `unit.kind == "author"` because there is no passage-to-author rollup step and no passage attribution table (`unit.attribution.file`).
- `survey-explorer` (`scripts/survey/survey_explorer.py`) therefore also refuses author studies.

Open point 2 asks whether and how an author-level study should produce a frame table (`survey-frame`) and explorer projection (`survey-explorer`). On 2026-12-11, the operator ruled (`R16`) that open point 2 is decided by design note first (`S7b`), and `S7c` builds it only if ruled.

## 2. How an author study differs from a passage or work study

| Aspect | Passage / work study | Author study (`unit.kind == "author"`) |
|---|---|---|
| Coding unit | Individual passage or work (`unit_id`) | The author directly (`unit_id == person_id`) |
| Attribution table | Required (`unit.attribution.file`) | Absent (author is the unit) |
| Rollup step | Aggregates unit codes to person (and optional `rollup_by` splits) | Identity pass-through: one final code row per `(person_id, outcome)` |
| Period placement | Derived from counted passages' years (`cell_period`) | Derived from evidence years for that author (or an optional author-period column in registry/evidence) |
| Counted / excluded | Determined by `unit.attribution` status and `counted_tiers` | Determined solely by `counted_tiers` (and whether evidence exists) |

## 3. Options

### Option A (Recommended): Defer implementation until a concrete author study exists (close `S7c` as not run)

Keep `survey-frame` and `survey-explorer` refusing `unit.kind == "author"` with a clear message pointing to contract v2, and implement an author-study frame only when an actual study specifies `unit.kind == "author"`.

- **Pros:** Zero speculative code or schema surface; avoids guessing author-level metadata fields (`author_kind`, period basis, exclusion reasons) without a real study fixture.
- **Cons:** The first author-level study will need to open a small feature PR before running `survey-frame` or `survey-explorer`.

### Option B: Define a minimal author-study frame in survey contract v2 now

Specify the minimal rules in contract v2 and build `S7c`:

1. `survey-frame` accepts `unit.kind == "author"` with no `unit.attribution` file; each registry person is one frame unit (`unit_id == person_id`).
2. Period placement uses `cell_period` over that author's counted-tier evidence rows (or the explorer's unestablished period if no year places the author).
3. `survey-rollup` acts as an identity check (verifying at most one final code per `(person_id, outcome)`), writing the standard rollup schema so `survey-explorer` can project `persons.csv`, `evidence.csv`, and `codes.csv` without `passages.csv`.
4. `author_kind` defaults to `"person"` unless declared in an optional author-metadata column.

- **Pros:** Completes `unit.kind == "author"` end-to-end across all stages.
- **Cons:** Adds code and tests with no active consumer today; risks mismatching the first real author study's period/kind conventions.

## 4. Questions for the operator's picker

- **Q1 (Author-study frame):** Adopt Option A (defer until a concrete author study needs it; close `S7c` as not run, recommended), or adopt Option B (build minimal author-study frame in contract v2 under `S7c`)?
- **Q2 (If Option B):** Should `author_kind` default to `"person"` or require an explicit author-metadata file?
