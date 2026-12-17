---
type: plan
date: 2026-12-16
week: 2026-W51
topic: survey checks in validate, split packets and the adjudicator's packet (row S5v of the survey toolkit completion plan)
state: closed
outcome: merged as 6342d8e (PR #391) on 2026-12-16
supersedes:
---

# Plan: survey checks in CI

Branch `feat/survey-ci-checks` from `origin/main` at `a10510e`. The design is sections 3.3 and 5 of
`docs/design/survey-agents-and-template.design-note.md`; the operator chose this step in the picker on 2026-12-16.

1. `scripts/survey/survey_ci.py`, run by the bridge's `validate` on each project `survey_validate` lists.
2. `survey-packets --parts N`.
3. `survey-packets --adjudicate [--with-missing]`.

Acceptance: the full suite passes; `@security`, `@code-hygiene` and `@conflict-auditor` review the diff; the merge
waits for the operator's answer naming the pull request and head.
