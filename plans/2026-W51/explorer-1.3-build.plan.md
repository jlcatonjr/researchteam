# Plan: build bibliography explorer contract 1.3 (survey plan row S4g)

Source: `docs/design/survey-explorer-contract-1.3.design-note.md`, ruled 2026-12-15 (D1 A, D2 A, D3 A, D4 A and B).
Parent plan: `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md`, row S4g.

## Operator rulings of 2026-12-15 (picker), after the design rulings

- **Browser engine for D4 B:** use the runner's preinstalled Chrome if it can take screenshots, otherwise Playwright.
  Chrome can: the DevTools protocol's `Page.captureScreenshot` (and the `--screenshot` flag). So the browser test
  drives the runner's Chrome over the DevTools protocol with Node's built-in WebSocket: no new package and no pin,
  so no Rule S-10 dependency review. The workflow change still needs a `@security` PASS naming
  `.github/workflows/` (PS-2).
- **Two pull requests.** PR 1 (this plan, steps 1 to 8): contract 1.3, exporter, projection, page views, the Node
  component test, the example and docs. It touches no PS-2 path. PR 2 (steps 9 to 12): the real-browser test and
  the CI change, under a `@security` PASS.

## Scope of PR 1

1. Contract text 1.3: `vocab.passage_attributes`, `passage_attributes.csv` (`passage_id, key, value`), `codebook.json`
   input and its `codebook` object in the explorer file; the exporter checks; a section "Changes in 1.3".
2. Exporter (`scripts/build_bibliography_explorer.py`): read and check both inputs; write version `1.3`; a 1.2
   input exports unchanged apart from the version.
3. Projection (`scripts/survey/survey_explorer.py`): write `passage_attributes.csv` from the attribution file and
   the `LevelSet`s, and `codebook.json` from `study.json` (codebook file by repository-relative path and SHA-256).
4. Page (`templates/bibliography-explorer/explorer.js`, `explorer.css`): Passages view (filters: attribution,
   counted, each passage attribute, period; sort by person name then `passage_id`; 200 per page); Codebook view;
   code-to-level links; the page accepts 1.3 and refuses a newer minor (C8).
5. Tests: exporter and projection unit tests; Node component test extended.
6. Example data, README, `docs/survey-toolkit.md` cross-references, CHANGELOG.
7. Reviews: `@code-hygiene`, `@technical-validator`, `@conflict-auditor`.
8. Merge path under PS-2 (operator's live answer naming PR and head).

## Scope of PR 2

9. Node script driving runner Chrome over CDP: load the example page, check the Passages and Codebook views,
   filters and paging, keyboard focus, and take screenshots at 390 px and desktop width (CI artifacts).
10. Workflow: run it in `tests.yml` after checking `google-chrome --version`.
11. `@security` review and PASS naming `.github/workflows/tests.yml`.
12. Merge path under PS-2.
