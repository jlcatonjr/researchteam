---
type: plan
date: 2026-12-16
week: 2026-W51
topic: prepare and tag researchteam v1.6.2
state: closed
outcome: v1.6.2 signed at a397a40 (tag object 166ff2ee) and released on 2026-12-16; three teams told.
supersedes:
---

# Plan: researchteam v1.6.2

Operator ruling, 2026-12-16 (picker): prepare v1.6.2 next. It carries the work merged since v1.6.1 (PRs #374, #375,
#377, #378, #379 and #381) and keeps the agentteams v1.6.1 pin.

1. Branch `chore/release-prep-v1.6.2` from `main` at `fbac949`: changelog heading, release notes, install examples, the
   release-policy line, and the release status notes of `docs/survey-toolkit.md`. No code, no dependency and no pin changes.
2. Reviews: `@security` and `@conflict-auditor`. The merge waits for the operator's answer naming the pull request and
   head.
3. The operator's tag script fast-forwards `release/1.6` from `d7d8ba5` to the merge commit and signs `v1.6.2` there.
4. The release page, then notices to infrastructure-management, agenticstats and OrthodoxLLM.
