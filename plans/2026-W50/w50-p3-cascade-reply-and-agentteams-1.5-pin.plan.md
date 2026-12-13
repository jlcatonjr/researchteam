# Plan P3: the 1.4 cascade request, and the agentteams 1.5 pin

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** reply sent (R3 ruled; see Progress); PR #331 (pin to agentteams v1.5.3, row P3.14) is open and blocked on C1, C4, the pip-audit part of C2, P3.7a/P3.7b (the line decision) and CI (C7).

**Status, 2026-12-13:** PR #333 (the signed line decision, P3.7a/P3.7b) merged as `381159c`, and PR #331 (the pin to
agentteams v1.5.3, P3.14) merged as `f39c26e`. `v1.5.0` was tagged at `e19607b` on `release/1.5` (P3.12; plan
`researchteam-release-1.5`). The status line above is kept as written on 2026-12-12.

## What was found

- The coordination inbox holds one open item from the managing repository, dated 2026-12-07:
  `2026-W50-researchteam-140-canonical-and-features-cascade`. The authority check found no signed directive, so
  it is a request and carries no authority (C-4).
- Its parts, against `origin/main` at `a55767b`:
  1. Pin agentteams 1.4.0 and set up the canonical hub: **done** by PRs #302 to #305 (the pin is now `v1.4.5`).
     `.agentteams/pin.json` lists six surfaces. Antigravity is not among them, although `.agents/` exists. The
     request said to leave it out until agentteams 1.4.1 fixed an adapter error.
  2. Eight feature settings in `brief.json`: **all present** on `main` (read back on 2026-12-11).
  3. Cascade to 15 derived repositories: **not done**. No reply is recorded in the request file.
- agentteams `v1.5.0` and `v1.5.1` are tagged upstream. The local tool install is 1.5.0; `toolchain.lock` pins
  `v1.4.5`. The managing repository's 1.5.0 fleet plan leaves researchteam out, so the pin move is this
  repository's own work.

## Limits that shape the plan

- PS-2 grants no writes to other repositories, and C-5 needs a clearance before any cross-repository action.
  This session therefore does not edit, commit to or open pull requests in the 15 derived repositories.
- Derived repositories refresh themselves: their AgentTeams Autosync installs researchteam and runs
  `researchteam update`. What researchteam can do is ship the right templates and defaults in a release.
- A pin move touches `toolchain.lock`, `pyproject.toml` and `.github/agents/`: `@security` PASS naming those
  paths, a signed-tag check (`agentteams --verify-toolchain-pin`), the vulnerability search, and the latest
  stable rule. The toolchain group lifts only the cooldown and the per-release decision row.
- Tags and release lines are the operator's.

## Approach

**Part A, the cascade request (no code).**
1. Check which of the eight settings a new or updated derived repository would get from researchteam's own
   scaffold and managed files, and which are per-repository brief keys that `researchteam update` never touches
   (`brief.json` is project-owned).
2. Reply in the request file's status log and on the bus: parts 1 and 2 done with commit and tag; part 3 as
   three options for the operator (below); antigravity state.
3. Operator ruling on part 3:
   - (a) each derived repository's own session applies its brief keys, with researchteam supplying a checklist
     and the template changes;
   - (b) the operator runs a handoff script per repository;
   - (c) a new `researchteam` command applies the defaults to a brief on request, shipped in the next release.

**Part B, antigravity.** With the pin at or above 1.4.1, try `--sync-init` including antigravity in a scratch
worktree. Land it with the next render if it works; report upstream if it does not.

**Part C, the agentteams 1.5 pin.**
1. Read the 1.5.0 and 1.5.1 release notes and check both tags' signatures. Pin the latest stable (1.5.1 unless
   a finding says otherwise).
2. Pin, re-vendor `scripts/term-index-core/` if it changed, render, run the tests and the gates.
3. Reviews, pull request, operator's answer, merge.
4. Whether this is researchteam 1.4.3 or the start of 1.5.0 is the operator's decision. It interacts with P2:
   the survey steps are features and belong in a minor release.

Part C starts only after P1, because P1 decides whether `main`'s render is consistent. Pinning on top of an
inconsistent render would mix two causes in one diff.

## Revision after the audits of 2026-12-11

Where this section and the approach above differ, this section and the steps CSV govern.

- **A move to agentteams 1.5 is a line move, and that is its own decision.** `docs/release-policy.md` gives
  each researchteam line its own agentteams line, says `release/1.4` does not move to the next one, and records
  the 1.3 to 1.4 move as a trust change with its own decision spec, separate from the pin review. The first
  draft had no such step and offered "researchteam 1.4.3" on agentteams 1.5, which the policy does not allow.
  Now: the operator is asked whether to open the 1.5 line (P3.7); if yes, the spec is drafted (P3.7a) and the
  operator signs it (P3.7b) before the pin branch is made.
- **R4 is asked once, after the tag check and the vulnerability search**, not at the start of the review.
- **The antigravity trial moves into the pin branch** (P3.5 after P3.8). Run under the outgoing 1.4.5 pin, its
  result would have been stale by the time it could land.
- **The reply has its own small pull request**, after P1. It cannot ride P1's records pull request, which is
  merged before the operator has ruled on part 3. Whether the request file is published at all is the
  operator's per-file answer in P1.6b.
- **The security PASS for the pin also names `.github/agentteams-autosync-ref` and `.claude/CLAUDE.md`.**
- **The release step moves to the end** (after the survey steps of P2), so that a 1.5.0 can carry them.
- **Who runs what.** The orchestrator runs the tag check, the render and the tests; `@security` reads the
  outputs. `@security` clears the render before it runs.
- **2026-12-12, operator ruling in the picker: "Line decision blocks #331".** P3.7a and P3.7b are done before
  PR #331 (row P3.14) merges; P3.8a's dependency on P10.7 is unchanged.

## Acceptance

- The request file's status log has researchteam's reply, and the bus item is acknowledged, not left open.
- The operator's choice for part 3 is recorded.
- `toolchain.lock` pins a signed agentteams 1.5.x tag, CI is green on both test jobs, and
  `researchteam update --dry-run` on `main` reports no change.

## Risks

- A 1.5 render may change every agent file again. It must not be stacked on an unmerged P1 render.
- The cascade can look "done" when only templates shipped. The reply says what each derived repository still has
  to do itself.

## Second revision, 2026-12-11 (second audit round)

This section and the steps CSV govern over everything above.

- **If the operator keeps the 1.4 line (R4 = stay),** steps P3.7a to P3.11 are closed as not run, and P3.11
  counts as satisfied for the steps in other plans that wait for it (P2 S5a, P6.6, P7.1). The acceptance line
  about a 1.5.x pin then reads: the ruling is recorded and the lock is unchanged.
- **The tag check before the ruling** is `git verify-tag` against the release key. `agentteams
  --verify-toolchain-pin` checks the pins in the lock, so it runs in the pin branch once the lock is moved.
- **Clearance before the render has its own row** (P3.8a) and covers the antigravity trial, which adds a
  surface (`.agents/`, `.agentteams/pin.json`).
- **The reply's pull request has a merge row** (P3.4m). If the request file is not published, the reply is on
  the bus only.
- **"No change" for a dry run** means no difference outside the volatile generated files, as plan P1 defines.
- **Renders run in a clean worktree.** `@pr-manager` opens pull requests; `@git-operations` merges.

## Progress, 2026-12-11

- **R3 ruled: "Own sessions, after the hub fix".** The reply is on the bus (`20261211T180511Z-e6412df5`): parts 1
  and 2 done; part 3 by each repository's own session or infrastructureManagement, from a researchteam release;
  advice to wait until the update command reads the hub (plan P10).
- **Departures from the steps:** P3.1 (which settings come from the scaffold) was not run, and the reply
  promises a checklist with the release that carries the fix, so P3.1 is still owed for that checklist. (Superseded: done later the same day, see the
  second entry.) The
  operator ruled on options and a summary, not on the reply's text. No reply file or pull request was made.
- The pin steps (P3.5 on) are unchanged: they wait for R4 and for plan P10.

## Progress, 2026-12-11, second entry: P3.1, where each requested setting comes from

Nothing in researchteam delivers the hub or six of the eight settings to a derived repository. `brief.json` is
never synced, and the scaffold's template brief carries only two of them.

| Setting or artifact | In the scaffold template | Reaches a derived repository by |
|---|---|---|
| `project_rules_source`, `coordination_protocol`, `post_production_audit`, `pr_management`, `goose_tool_scoping` | no | an edit of that repository's own brief, then a layer-1 render |
| `github_management` | no | the render: agentteams treats a missing key as on |
| `vulnerability_scanning`, `enforce_decision_signing` | yes, same values | the scaffold for new repositories; a brief edit for existing ones |
| the hub (`.agentteams/canonical/`, `pin.json`) | no | a hand-run agentteams `--sync-init --pin` command only |
| the agentteams pin in `toolchain.lock` | not managed | the autosync gate writes it; a release-locked repository needs a new lock by hand |

Checklist for a derived repository's own session, in order: (1) toolchain (bootstrap, then
`check_toolchain.py`); (2) `researchteam update --layer2-only --yes`; (3) by hand: project rules into its
`.claude/CLAUDE.md`, then the missing brief keys; (4) `researchteam update --layer1-only --yes`; (5) by hand:
the hub; (6) **known problem:** any later `researchteam update` drops the hub's write protections, and the guard
test is not a managed file, so derived repositories do not have it; (7) verify with the doctor, the security
scan and the bridge's validate.

Not determined: what agentteams does when one of the first three keys is missing; whether `--sync-init` can be
re-run after a later render; what any of the 15 repositories has now. Step (5) is advised against until plan
P10 is settled (ruling R3).

## Progress, 2026-12-12

- agentteams v1.5.3 fixes GHSA-f5r8-788f-39f9 and GHSA-c747-wgxg-pgcw; v1.4.5 is affected. Operator ruling: plan
  the pin move now. PR #331 is open (row P3.14) with `@security` conditions C1 to C7; C2 (except pip-audit), C3, C5
  and C6 done; C1, C4, the pip-audit part of C2 and C7 are with the operator. The release (P3.12) waits on #331.
