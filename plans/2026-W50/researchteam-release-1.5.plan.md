# researchteam 1.5.0: the first release of the 1.5 line (agentteams v1.5.3)

Date: 2026-12-13. Status: done (2026-12-13). D1 to D4 ruled (operator, 2026-12-13, picker). PR #334 (release
prep) merged as `e19607b`. The operator ran the tag script: `release/1.5` was created at `e19607b`, and `v1.5.0` was
signed with the release key (tag object `c8172d9d7f9c2be314890faace5a72a0cb79daeb`, peeled
`e19607ba177e2fec6e9f7d68eca6bb6dd95f79e2`). The GitHub release is published and marked Latest. The release-prep branch was
`release-prep/1.5.0`. The operator approved preparing the release on 2026-12-13. The
operator alone creates and signs the tag (docs/release-policy.md, "Tags" and "Operator-only and delegated actions").
Parent row: plans/2026-W50/w50-p3-cascade-reply-and-agentteams-1.5-pin.steps.csv, P3.12.

## What the policy says

- **Version: `v1.5.0`.** "The 1.5 line": "The 1.5 candidate and final tags (`v1.5.N`) are cut and signed on
  `release/1.5` only". The 1.4 line was released without a candidate (v1.4.0 at the release-prep merge commit of
  PR #302). No candidate is cut (D1).
- **`release/1.5` exists** (created at `e19607b` by the operator's tag script, 2026-12-13). "`release/1.5` is cut from `main` after the agentteams 1.5 pin
  (PR #331) merges to `main`." PR #331 merged at `f39c26e`. Precedent (1.3.0-rc.1, 1.4.0): the line is created at
  the merge commit of a release-prep PR on `main`, by the operator's tag script, so `release/1.5` equals `main`
  there and no merge-forward is needed.
- **Target commit: the merge commit of the release-prep PR.** `f39c26e` lacks the release files:
  the `## 1.5.0` CHANGELOG section, `docs/release/release-notes-v1.5.0.md`, and the install examples (`CLAUDE.md`,
  `researchteam/scaffold/CLAUDE.template.md`, and the places the 1.4.0 prep also updated), which named `v1.4.2`.
- **Decision rows.** The line move: `release-line-agentteams-1.5`, signed (key `opr-2026-11`, PR #333); it must
  clear at the commit. The pin move is a first-party toolchain group move, so it needs no row; its review is
  `docs/release/pin-agentteams-v1.5.3.decision-spec.json` ("Pins", exception). No new row is needed for the tag.
- **Checks before tagging** (tag script, mirroring 2026-W48 scripts 29 and 35): PR merged at the reviewed head;
  `tests (3.10)` and `tests (3.13)` green on the commit; only release files and records differ from `f39c26e`;
  `v1.4.2` is the recorded tag object, verifies, and is an ancestor; agentteams `v1.5.3` verifies against the release
  key with the recorded object and peeled commit, and the lock, both extras, the autosync ref and the core manifest
  name it; `agentteams --verify-toolchain-pin` exits 0; the line row clears; no unretracted HALT or new pending
  condition in any surface's decisions log; the copied term-index core equals the signed tag; the tag does not
  exist; `release/1.5` does not exist. Reviews in the PR: `@security` (release files touch `CLAUDE.md`'s managed
  install block; see D4), `@code-hygiene` if code changes, `@conflict-auditor` after the multi-file change (PS-2).

## Steps

See `researchteam-release-1.5.steps.csv`. In short: open the release-prep PR; review and merge it with the
operator's live answer (PS-2); hand over the tag script; after the run, record the tag object and peeled commit;
create the GitHub release; capture the daily summary.

## Operator rulings (2026-12-13, picker)

- **D1:** tag `v1.5.0` directly, with no release candidate.
- **D2:** 1.5.0 carries everything now on `main` (as of `f39c26e`, plus the release files); the remaining survey
  steps go to 1.5.1.
- **D3:** no freeze of `main` and no pause of the autosync.

## Decisions answered after the plan was written

- **D4 GitHub release (answered 2026-12-13, picker: "Create it now").** The handoff script printed the
  `gh release create` command instead of asking (the precedent asked y/N). The session created the release after
  the tag (a publication command, through the gate); it is published and marked Latest.

## Not met yet (status 2026-12-13)

- Done: the release-prep PR was opened and merged as PR #334 (`e19607b`); the release files were written on
  `release-prep/1.5.0`.
- Done: the records PR #335 merged as `3c37b8c`.
- Still owed: the root-owned signer install is agentteams 1.3.2; the re-check of C4 after the op-2026 retirement re-run is an
  owed follow-up. Repeated PASS rows do not block anything: agentteams 1.5.3's `describe_duplicate_rows` finds no
  repeats in the log (the apparent pairs are op-2026 / opr-2026-11 re-signatures with different signatures), so
  the log is not edited.
- Done (R11): the tracked record of the tag script (PS-1) is in `references/plans/archive/2026-W50/operator/`, with
  machine paths scrubbed.
