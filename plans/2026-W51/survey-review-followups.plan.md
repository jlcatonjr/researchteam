---
type: plan
date: 2026-12-16
week: 2026-W51
topic: survey-review follow-ups, issue #376 items 1 to 4
state: closed
outcome: Items 1 to 4 of issue 376 merged in PR 378 (a6fc2a5). Item 5 stays with the survey-sweep build.
supersedes:
---

# Plan: survey-review follow-ups (issue #376, items 1 to 4)

Branch `fix/survey-review-followups` from `origin/main` at `ad45350`. Item 5 (a shared helper for the opening steps of
`survey_basis.py` and `survey_review.py`) belongs to the `survey-sweep` build and is not done here.

1. `scripts/bibtex_chicago.py`: cap the text that `@string` abbreviations add over one file, checked before any value
   is joined. Rewrite its hash in `templates/bibliography-explorer/FILES.sha256` in the same commit.
2. `survey-review`: one total time limit over all patterns. The clock stays in `survey_plan_launch.py`, the module
   the clock test already exempts.
3. `survey_plan_launch.launch`: stop and reap the child on every way out.
4. Say in the docs and on the page where choices are kept.

Acceptance: a test for each of 1 to 3; the full suite passes; `@security` and `@code-hygiene` review the diff; the merge
waits for the operator's answer naming the pull request and head.
