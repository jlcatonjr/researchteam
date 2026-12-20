Patch release of the researchteam 1.7 line (tag `v1.7.1`, on `release/1.7`). It pins the signed agentteams tag `v1.7.2` (tag object `93a6a8c50b65041805d8c075bb7ebb8649332818`, peeled commit `38081d1280c72a8ba0c5c0658e7d550771bda0f3`), up from `v1.7.1` (`02102ddd`), and re-renders all six agent surfaces under `agentteams 1.7.2` as Stage 1 of the `v1.7.2` fleet cascade (`2026-W51-v172-waterfall-cascade`).

- **agentteams 1.7.2 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.2` (`38081d1280c72a8ba0c5c0658e7d550771bda0f3`). Pin review: `docs/release/pin-agentteams-v1.7.2.decision-spec.json`. The three copied term-index core files are byte-identical at `38081d1280c7`. `agentteams 1.7.2` ships PQ-HPKE + ML-DSA-87 message-bus E2EE (`enc_version=3`) and Invariants I-1 & I-2 message-agent sandboxing (R1–R4).
- **Explicit 6-surface re-render & narrowed read-only `@repo-liaison`.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.2` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`). `@repo-liaison` is narrowed to read-only + bounded single-team messaging across all 6 surfaces (retiring cross-repo writes), and `repo-liaison` is added to `CODEX_AGENTS_WITH_THE_LIST` in `tests/test_hub_protections.py` so Codex role-gate confinement is enforced by tests.

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.1` and agentteams `v1.7.2` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.1` peels to, and `agentteams[signing]` at `38081d1280c72a8ba0c5c0658e7d550771bda0f3` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.1` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.1 --tag agentteams=v1.7.2`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
