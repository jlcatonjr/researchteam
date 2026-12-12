# Plan P8: items that wait for the operator

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** a register, not
work. Nothing here starts without the operator.

Each item below is open in a tracked plan and was left with the operator on purpose. This plan does one thing:
ask once whether each still stands, and record the answer where the item lives.

| # | Item | Where it is recorded | State | What the session may do |
|---|---|---|---|---|
| 1 | **H4, the App authorization** (ten steps; the operator signs with script 26) | `references/plans/post-1.3.0-h4-app-authorization.steps.csv`; metaplan row M11 | "Leave H4 waiting" (2026-11-26); "regenerate when asked" (2026-11-25) | Steps 2 to 6 (re-date the spec, checks without signing, the operator's copy) when asked. Never sign. |
| 2 | **Return the exception cap to one** | H4 step 9 | Due by 2027-02-18, or when either exception ends | Remind; the operator's script does it. |
| 3 | **The automatic head-branch deletion exception** | PS-2; signed decision `repo-setting:delete-branch-on-merge` | In force; expires 2027-02-18; the setting is on (read back 2026-12-11) | Tell the operator at expiry or on a HALT. Only the operator changes the setting. |
| 4 | **Disposition of the old private key** (`op-2026`) | `references/plans/post-1.3.0-h3-retire-op-2026.steps.csv`, step 17 | Pending since 2026-11-26 | Nothing. The session never reads, moves or deletes it. |
| 5 | **Scrubbed copies in the managing repository's worktree** | `references/plans/hidden-material-2026-11-14.steps.csv`, step 4 | `@security` HALT; left for the operator or that repository's session | Nothing (C-2). The row is closed only when the operator says how it ended. |
| 6 | **Delete the unscrubbed `tmp/` originals** | `references/plans/ps2-repo-management-2026-11-14.steps.csv`, step 4 | Kept; optional; S-4 needs a confirmation per deletion | Nothing unless asked. |
| 7 | **The run logs of the release cuts** | work summaries of 2026-11-28 and 2026-11-29 | Exist only in the ignored working folder | With the operator's review of each file (PS-1: may hold machine details), scrub and commit, or record that they are not kept. |
| 8 | **Adopting a derived repository with `init --adopt`** (masterTeacher ticket 4.6) | `tmp/by-week/2026-W42/v1.0.0-phase-r.steps.csv`, step 24 | "Deferred to 1.1" by the operator; 1.1 is long released | Ask whether it is still wanted. The work would be in another repository. |
| 9 | **A new security research repository** (14 steps) | `tmp/by-week/2026-W42/security-repo-bootstrap.steps.csv` | All pending in an ignored working copy; a repository of that name now exists in the fleet | Ask whether the plan was carried out elsewhere. If so, mark it superseded in P9. |
| 10 | **Referee simulation follow-ups** (multi-model referees; fields beyond economics) | work summary of 2026-11-30, "Not done" | Listed, never planned | Plan only if the operator wants them. |

## Rulings of 2026-12-11

- **Item 1 (H4):** still waiting.
- **Item 8 (`init --adopt`):** closed as already done. It was built in this repository (`researchteam/_adopt.py`,
  commit `bf4f493`, issue 59 closed); the table's "the work would be in another repository" was out of date.
- **Item 9 (security repository plan):** closed as already done in that repository; the tracked copy under
  `references/plans/archive/2026-W42/` was already marked superseded. Nothing is left for researchteam. The
  evaluation did not confirm that its citation audit came back clean.
- **Item 10 (referee follow-ups):** not planned; opened on demand. No issue or request asks for either part. A new
  field needs sourced journal standards and no code; multi-model referees need outside model services,
  credentials and a `@security` review.
- Items 2 to 7 were not opened. Items 2 and 3 fall due on 2027-02-18.

## Approach

1. One picker round for the items where an answer changes work this month: 1, 8, 9 and 10. Items 2 to 7 are
   listed in the review and asked only if the operator opens them.
2. Record each answer in the item's own steps file through plan P9's records pull request.
3. Set one reminder in the daily summary for 2027-02-18 (items 2 and 3).

## Acceptance

- Every row above has a dated answer or a dated "still waiting", in a tracked file.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **Item 9 has a tracked copy.** The security repository plan is also at
  `references/plans/archive/2026-W42/security-repo-bootstrap.*`. If the operator says it was carried out
  elsewhere, the note goes on that tracked copy. Ignored working copies are not edited.
- **Item 1 and the post-1.3.0 close-out.** The close-out audit in plan P9 records H4 as carried to this
  register; it does not wait for H4.
