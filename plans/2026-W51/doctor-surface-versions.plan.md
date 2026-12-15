# Plan: `researchteam doctor` reports agentteams version drift across agent surfaces

Week: 2026-W51. Source: infrastructure-management request
`2026-W51-researchteam-checkout-off-main-and-surface-drift` (Tier-6 advisory), Request 2.

## Scope

- Add a doctor check that reads `references/build-log.json` under every agent surface present
  (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`,
  `.agentteams/canonical`) and compares their `agentteams_version`.
- Uniform versions: an ok line. Mixed versions: a warning naming each version and its surfaces. Frozen surfaces
  (brief.json `frozen_surfaces`) are listed apart, since `update` never writes them and their lag is expected. Interop projection logs (`origin: "interop"`) are skipped, as `update` does.
- Informational: the check never fails doctor.

## Out of scope (deferred)

- Making `researchteam update` re-render every surface in one pass. agentteams 1.5.6's `--update --merge` drops
  project hardening (Codex read-only command lists, sandbox and hook denials), reported to agentteams on
  2026-12-15 and being fixed there. Forcing more surfaces through that render now would widen the regression.
  Revisit when agentteams ships the fix.

## Reviews

`@code-hygiene` on the code change; `@conflict-auditor` at close.
