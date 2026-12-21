Patch release of the researchteam 1.7 line (tag `v1.7.2`, on `release/1.7`). It pins the signed agentteams tag `v1.7.4` (tag object `b06d969d02da39901b73483188b5712cb4686567`, peeled commit `c91554f0938e2a747f5d3ee67d509080f5893f29`), up from `v1.7.2` (`38081d12`), commits the Gate 1 `agentteams-coord` configurations (`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/agentteams-coord.json`), and re-renders all six agent surfaces under `agentteams 1.7.4` as Tier 1 of the `v1.7.4` fleet cascade (`2026-W51-fleet-d1-d3-v174-cascade`).

- **agentteams 1.7.4 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.4` (`c91554f0938e2a747f5d3ee67d509080f5893f29`). Pin review: `docs/release/pin-agentteams-v1.7.4.decision-spec.json`. `agentteams 1.7.4` ships D1–D3C safe cross-repo reception & routing, 6-gate operator-gated handoff, framework-agnostic Mode 2B OS-sandboxed worker, and `v1.7.3`'s surface-aware directive path fix.
- **Gate 1 `agentteams-coord` configs.** Commits `.mcp.json`, `.agents/mcp_config.json`, and `.github/hooks/agentteams-coord.json` (with portable `$HOME` path) for cross-repo Maildir bus coordination.
- **Explicit 6-surface re-render.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.4` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`).

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.2` and agentteams `v1.7.4` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.2` peels to, and `agentteams[signing]` at `c91554f0938e2a747f5d3ee67d509080f5893f29` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.2` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.2 --tag agentteams=v1.7.4`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
