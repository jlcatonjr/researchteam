Patch release of the researchteam 1.7 line (tag `v1.7.7`, on `release/1.7`; following `v1.7.6` at `34b78a9`). It pins the signed agentteams tag `v1.7.12` (tag object `a929f4b5b4885f224eae8448d4c7d708ff4e1b91`, peeled commit `229dcf46947431491a82ace17d91740e1afacba8`), superseding `v1.7.9` (`41dbfa69`), and re-renders all six agent surfaces explicitly under `agentteams 1.7.12` (`2026-W53-agentteams-v1.7.12-fleet-cascade`).

- **agentteams 1.7.12 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.12` (`229dcf46947431491a82ace17d91740e1afacba8`). Pin review: `docs/release/pin-agentteams-v1.7.12.decision-spec.json`. `agentteams 1.7.12` ships `v1.7.10` sandboxed `secure-auto` & `DeterministicSecurityGate`, `v1.7.11` `message_bus` governance / `Verdict` & Explorer section tabs, and `v1.7.12` Google Antigravity `ask_question` interactive picker binding restricted to `orchestrator` (`mainAgent: true`), `interop_grant_check` unmapped-tool fail-closed hardening, `operator-decision.reference.md` Antigravity row, `agentteams-onboard` alignment, and Gemini/Antigravity privilege docs.
- **Explicit 6-surface re-render.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.12` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`), with `.agents/agents/orchestrator.md` declaring `ask_question` + `mainAgent: true` while all `subagent: true` files omit `ask_question`.

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.7` and agentteams `v1.7.12` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.7` peels to, and `agentteams[signing]` at `229dcf46947431491a82ace17d91740e1afacba8` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.7` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.7 --tag agentteams=v1.7.12`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
