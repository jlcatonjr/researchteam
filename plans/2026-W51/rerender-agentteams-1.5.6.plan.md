# Plan: re-render the agent files under agentteams 1.5.6 (PR #353)

Operator's choice (picker, 2026-12-15): re-render and move the Notes regions, and publish the v1.5.1 release page.

1. Publish the GitHub release for the signed tag `v1.5.1` from `docs/release/release-notes-v1.5.1.md`.
2. Run `researchteam update --layer1-only` (agentteams `--update --merge`, never `--bridge-refresh`) from the full
   main checkout. agentteams 1.5.6 refuses gated verbs in a linked worktree.
3. Move the Project-Specific Notes region of `orchestrator.agent.md` and `security.agent.md` above the first fence,
   as `--doctor` recommends. In the orchestrator, place it above `## Invariant Core`.
4. Record the post-merge pin checks (C1, C2, C4, C7) in `docs/release/pin-agentteams-v1.5.6.decision-spec.json`,
   and the v1.5.6 move in `docs/release-policy.md`.
5. Get `@security` (PS-2: `.github/agents/`, `.claude/CLAUDE.md`) and `@conflict-auditor` reviews. Then merge on
   the operator's live answer.

Result expected: `--doctor` goes from 6 failures to 1. `AGENTS.md` stays over Codex's 32 KiB budget and needs an
upstream agentteams change.
