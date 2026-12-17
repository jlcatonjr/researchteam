---
type: plan
date: 2026-12-16
week: 2026-W51
topic: survey-new, the new-study template (row S5t of the survey toolkit completion plan)
state: closed
outcome: merged as a10510e (PR #389) on 2026-12-16
supersedes:
---

# Plan: `survey-new`

Branch `feat/survey-new` from `origin/main` at `1918549`. The design is section 6 of
`docs/design/survey-agents-and-template.design-note.md`; the operator chose this step in the picker on 2026-12-16.

1. `scripts/survey/survey_new.py`: a draft specification for each unit kind, with the folders it names.
2. Tests: the draft validates as written; each of the requester's three errors is reported when put back; every refusal
   writes nothing.
3. Register the command: bridge, manifest, references, contract table and status note.
4. Amend section 8 of the contract as ruling Q1 says.

Acceptance: the full suite passes; `@security`, `@code-hygiene` and `@conflict-auditor` review the diff; the merge
waits for the operator's answer naming the pull request and head.
