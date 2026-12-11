# Plan P7: the integration branch model (part B of the 1.3.3 wave)

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** waiting for the
operator.

## What was found

- `references/plans/wave-1.3.3-pr-management-integration.steps.csv` has four deferred rows, B1 to B4. The
  operator ruled "Wait for 1.4.0" on 2026-11-29, and the rows say "carried to the 1.4.0 plan".
- 1.4.0, 1.4.1 and 1.4.2 have been released. No tracked 1.4.0 plan exists, and part B was not done:
  `brief.json` on `main` has no `git_workflow` key, there is no `dev` branch, and `tests.yml` runs on `main`
  and `release/**` only.
- The condition the operator set has passed, so the item is open again and needs a new ruling.

## What part B is

- B1: create `dev` at `main`'s tip with its ruleset. Repository settings and rulesets are the operator's
  (PS-2), so this is a handoff script.
- B2: workflows run on `dev` (`tests.yml`, `term-core.yml`, the docs pull-request trigger); the autosync's
  redesign is separate. `@security` PASS naming `.github/workflows/`.
- B3: release policy, `CONTRIBUTING` and the PS-2 text. `@security` PASS naming `.claude/CLAUDE.md`.
- B4: the `git_workflow` keys in the brief, and the render.
- Afterwards the operator may sign `.agentteams/dev-merge-authorization.json`, which lets
  `agentteams --merge-pr` merge into `dev` without the prompt under the conditions the rules list. Signing is
  the operator's alone.

## Approach

1. Ask the operator: do part B now, after the 1.5 pin (P3), or drop it.
2. If it goes ahead, order is B3 and B2 (reviewed text and workflows on `main`), then B1 (operator's script),
   then B4 (brief and render). Starting with B1 would create a branch that no workflow tests.
3. B4's render must not overlap P1's or P3's render. It runs after both.
4. Every other plan here assumes pull requests into `main`. If part B lands mid-way, open pull requests are
   retargeted one by one, and each merge question says which base it has.

## Acceptance

- The operator's ruling is recorded. If "drop", the four rows are closed as withdrawn with the ruling's date.
- If done: `dev` exists with its ruleset, both test jobs run on pull requests into `dev`, the policy text and
  the brief agree, and `researchteam update --dry-run` reports no change.

## Risks

- A base-branch change in the middle of eight parallel plans multiplies merge questions. The metaplan places
  part B last for that reason.
- The merge authorization relaxes a constraint. It is not requested by this plan; the operator decides
  separately.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **The deferred questions are asked, not skipped.** The record's row B0 says decisions W3 to W7 (the default
  branch, how `dev` reaches `main`, where release lines are cut, the required checks for `dev`, who creates
  `dev`) are asked with the plan that does part B. Step P7.1 asks them if the operator says go.
- **The order differs from the record's, on purpose.** The record lists B1, B2, B3, B4. This plan does B3 and
  B2 first, then B1, then B4, so that `dev` is never a branch that no workflow tests. The operator sees that
  change in P7.1.
- **PS-2's wording is approved as text.** PS-2 records the operator's rulings, so the operator is shown the
  exact new wording, not only asked about timing (P7.5).
- **"Drop" has a step** (P7.1a) that closes the four rows as withdrawn. This plan owns those rows; plan P9
  only notes that they moved here.
- **Waiting for the pin** applies to B2 and B3 only if the ruling is "after the pin". B4 renders, so it always
  follows the pin's render.
- **Ruling R5 (operator, picker, 2026-12-11): "After the 1.5 pin".** The status line and approach step 1 above
  are superseded: the timing is settled. P7.1 now asks only W3 to W7, after the pin decision. B2 and B3 wait for
  it too. The render of B4 has its own clearance row and runs in a clean worktree. Handoffs are a script plus
  one complete command (PS-3).
