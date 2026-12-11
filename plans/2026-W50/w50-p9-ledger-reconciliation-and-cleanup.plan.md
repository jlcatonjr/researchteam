# Plan P9: plan-ledger reconciliation, the close-out audit, and branch and worktree cleanup

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** planned.

## Part A: rows that look open but are probably finished

A scan of every steps file on 2026-12-11 found rows that are not `done`. Some describe work that the git
history shows as finished. Each is verified before its status is changed; none is changed on inference.

| Steps file (under `references/plans/`) | Row | Evidence to check |
|---|---|---|
| `open-1119-p4-unreproduced-test-failure` | 4, in progress | "recorded in the records PR" (2026-11-20) |
| `open-items-execution-2026-11-20` | 25, in progress | PR #240 is merged |
| `open-items-metaplan-2026-11-19` | 12, blocked | agentteams 1.3.x was signed and pinned; the 1.3 line moved |
| `survey-tools-2026-11-23` | A to H, pending | A to D part 1 and F shipped in 1.3.x and 1.4.0; E, G, H are now plan P2 |
| `post-1.3.0-h5-survey-tools-a-d` | X1, pending | now P2 step S8 |
| `post-1.3.0-high-items.metaplan` | M11, M13, pending | M11 is P8 item 1; M13 is part B below |
| `wave-1.3.3-pr-management-integration` | B1 to B4, deferred | now plan P7 |
| `hidden-material`, `ps2-repo-management`, `post-1.3.0-h3` | one row each | operator-held: P8 items 4 to 6; left as they are |

Working copies under `tmp/by-week/` that still show open rows (the 1.3.0 release tracks, `fix-172-173`,
`open-1119-p3-branch-hygiene`, `release-prep-v1.1.2` and `v1.1.5`) are ignored files. Issues #172 and #173 are
closed, PR #234 is merged, and those releases shipped. The tracked copy is the record (PS-1), so they are
not edited. Where a working copy has no tracked copy at all, that is listed for the operator, not fixed
silently.

One more check from the open-items record of 2026-11-14: item 2, the frozen `AGENTS.md` restore that does not
survive a killed run. Find whether it was fixed; if not, it becomes a small plan of its own.

## Part B: the close-out audit of the post-1.3.0 metaplan (row M13)

Read-only. `@conflict-auditor` checks each of that metaplan's rows against the merged pull requests and the
work summaries, and `@adversarial` reads the result. The output is one note under `references/plans/`.

## Part C: where plans live

Two rules disagree. PS-1 (2026-11-14) says plans are committed to `references/plans/`. The generated section
"Plans are committed" says `plans/YYYY-Www/`. Today's plans are in `plans/2026-W50/`. The operator chooses one;
PS-1 is then amended, or these files are moved. An amendment of `.claude/CLAUDE.md` needs a `@security` PASS
naming it.

## Part D: branches and worktrees

Counts on 2026-12-11: 206 local branches, 194 of them merged into `main`; 68 remote heads, about 50 merged
(outside `main`, `release/` and `archive/`); 11 linked worktrees, two with uncommitted files and four with
commits that are not on `main`.

- Nothing is deleted by this plan without a clearance. Remote deletion needs the operator's signed
  `branch-delete` grant or a recorded `@security` `--branch-cleanup` PASS. Local deletion follows S-4 and the
  operator's confirmation. The automatic deletion at merge covers only merged pull-request heads.
- Step 1 is a list, not a deletion: each branch and worktree with its merge state, open pull request, last
  commit date and whether another session may be using it.
- Worktrees with unmerged commits or uncommitted files (`governance/agentteams-1.1`,
  `chore/authorize-infrastructure-management`, `docs/install-pins-v1.1.2`, `chore/root-owned-agentteams-1.3.0`,
  `governance/fleet-agent-tier1`, `feat/briefing-records`) are listed with what they hold and are kept.
  `governance/fleet-agent-tier1` belongs to H4 and `feat/briefing-records` to P4.
- The deletion script is built from the cleared list on the model of the earlier ones and handed to the
  operator.

## Acceptance

- Every row in part A's table has a verified status and a citation, or a note saying why it stays open.
- The M13 note exists.
- The operator's choice for part C is recorded and the two rules agree.
- The branch and worktree list is tracked. Deletions, if any, are the operator's run of a cleared script.

## Risks

- Marking a row `done` from memory. Each change cites a commit, a pull request or a tag.
- Deleting a branch another session is using. The list carries that column, and unknown means keep.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **One owner per row.** Rows that a W50 plan has taken over are only annotated here ("moved to P2", "moved to
  P7"), and the owning plan closes them: the X1 row and survey steps E, G and H by P2, rows B1 to B4 by P7.
  This plan closes only rows that no W50 plan owns.
- **The close-out audit does not wait for H4.** In the record, M13 depends on M11 (H4), which the operator
  holds. The audit note records M11 as carried to P8 item 1 and closes out the rest.
- **Part C's acceptance is corrected.** If the operator chooses `plans/YYYY-Www/`, PS-1 is amended and the two
  rules agree. If the operator chooses `references/plans/`, the generated section cannot be hand-edited, so
  PS-1 is given a sentence saying that it governs here, and the disagreement is reported upstream as
  information.
- **Part D's worktree list is corrected.** `feat/briefing-records` was clean on 2026-12-11 (3 commits ahead).
  The worktrees with uncommitted files were `governance/agentteams-1.1` and
  `chore/authorize-infrastructure-management`. The list of P9.6 covers every linked worktree, including the
  ones on `release/1.4` and `chore/agentteams-140-canonical-debridge`.
- **The operator is asked about deletions** (P9.10) before any clearance is sought or script built.
- **Who runs what.** The orchestrator gathers git and pull-request evidence; `@conflict-auditor` and
  `@navigator` read it.
- **Ruling R2 (operator, picker, 2026-12-11): `plans/YYYY-Www/`.** Part C is settled: PS-1 is amended. The
  operator is shown the exact wording before the merge question (P9.9). Handoffs are a script plus one complete
  command (PS-3). `@git-operations` commits; `@pr-manager` opens the pull request.
