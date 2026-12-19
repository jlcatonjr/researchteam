---
type: plan
date: 2026-12-16
week: 2026-W51
topic: a review page that shows a study's open errors (row S5r of the survey toolkit completion plan)
state: closed
outcome: merged as 9c63abc (PR #394) on 2026-12-19 and shipped in researchteam v1.7.0; OrthodoxLLM notified.
supersedes:
---

# Plan: `survey-review --with-errors`

Branch `docs/survey-review-open-errors`, PR #394. The design, with the operator's rulings of 2026-12-16, is
`docs/design/survey-review-open-errors.design-note.md`.

1. The option, its tests, and the exception to contract rule 1.2.
2. Reviews by `@security`, `@code-hygiene` and `@conflict-auditor`.
3. Pull request; the merge waits for the operator's answer naming it and its head; then tell OrthodoxLLM.
