Patch release of the researchteam 1.7 line (tag `v1.7.4`, on `release/1.7`; following `v1.7.3`, which was tagged alongside `v1.7.2` at `46f7085`, verified via `git ls-remote --tags origin` with `v1.7.4` unused). It pins the signed agentteams tag `v1.7.6` (tag object `6f64589b1daead924332c08514dccf1651913f76`, peeled commit `2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f`), superseding `v1.7.4` (`c91554f0`), and re-renders all six agent surfaces explicitly under `agentteams 1.7.6` as part of the `v1.7.6` fleet pin cascade (`2026-W51-v176-fleet-pin-cascade`).

- **agentteams 1.7.6 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.6` (`2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f`). Pin review: `docs/release/pin-agentteams-v1.7.6.decision-spec.json`. `agentteams 1.7.6` ships F1 default detached ML-DSA-87 signing, F2 D2/D3/Mode 2B daemon wiring, F3 macOS `/etc/ssl/cert.pem` CA fallback eliminating `Python.framework` `SSL: CERTIFICATE_VERIFY_FAILED`, live-soak A–C fixes, and G1–G5 + G3b full cross-repo auto-reception.
- **Explicit 6-surface re-render.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.6` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`).

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.4` and agentteams `v1.7.6` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.4` peels to, and `agentteams[signing]` at `2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.4` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.4 --tag agentteams=v1.7.6`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
