Patch release of the researchteam 1.7 line (tag `v1.7.5`, on `release/1.7`; following `v1.7.4` at `ef3448d`, and incorporating `v1.7.7` pin + Explorer/API Doc Auto-Sync merged in PR #408 at `c752560`). It pins the signed agentteams tag `v1.7.8` (tag object `25168ace8f45df8abcd7bd63c02f542d6f9c6a7c`, peeled commit `7f56fe62a336d37a90b71c03958a9d3debfd75c2`), superseding `v1.7.7` (`d56f4faa`) / `v1.7.6` (`2e69ac7c`), and re-renders all six agent surfaces explicitly under `agentteams 1.7.8` (`2026-W51-v178-researchteam-v175-build`).

- **agentteams 1.7.8 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.8` (`7f56fe62a336d37a90b71c03958a9d3debfd75c2`). Pin review: `docs/release/pin-agentteams-v1.7.8.decision-spec.json`. `agentteams 1.7.8` (building on `v1.7.7`'s H1–H5 daemon reliability, namespaced Antigravity MCP config, Mode 2B supervisor, default-on coord, `feature_catalog`, `--onboard`, Message Bus Explorer tab, and unified CI dashboard) ships the Zero-Missed-Messages protocol (`coord wait` filters), the `bus.db` optional ML-DSA-87 signing fix, and `launchd` `WorkingDirectory=/tmp`.
- **Explicit 6-surface re-render.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.8` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`).

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.5` and agentteams `v1.7.8` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.5` peels to, and `agentteams[signing]` at `7f56fe62a336d37a90b71c03958a9d3debfd75c2` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.5` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.5 --tag agentteams=v1.7.8`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
