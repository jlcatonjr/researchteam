Patch release of the researchteam 1.7 line (tag `v1.7.6`, on `release/1.7`; following `v1.7.5` at `45508e0`). It pins the signed agentteams tag `v1.7.9` (tag object `250db4b398853ca681b638e3ee4ced15152f28e8`, peeled commit `41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`), superseding `v1.7.8` (`7f56fe62`), and re-renders all six agent surfaces explicitly under `agentteams 1.7.9` (`2026-W52-v179-researchteam-v176-build`).

- **agentteams 1.7.9 pin (intra-line 1.7 move).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` move to signed tag `v1.7.9` (`41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`). Pin review: `docs/release/pin-agentteams-v1.7.9.decision-spec.json`. `agentteams 1.7.9` ships M1 Layer 1 `comm_graph` + Dashboard Workflow Overlay, M2 R1–R4 existing-agent discovery & multi-LS GUI routing, M3 VisualKnowledge U1–U6 cascade remediation, and M4 opt-in Playwright application-tester specialist template.
- **Explicit 6-surface re-render.** All six agent surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) are re-rendered explicitly under `agentteams 1.7.9` (avoiding `--all-surfaces` duplicate `agents-md` emission in `.agents/`).

**Updating a derived repository on the 1.7 line** (`docs/release-policy.md`, intra-line patch move):

1. Verify the signed tags researchteam `v1.7.6` and agentteams `v1.7.9` against `~/.config/agentteams/allowed_signers` with repository config neutralised.
2. Install `researchteam[update]` at the commit researchteam `v1.7.6` peels to, and `agentteams[signing]` at `41dbfa6947881d3d6dc6fb463c0c08766cb50ef8` where signed governance or `.agentteams/toolchain-group.json` is active.
3. Run `researchteam update --ref v1.7.6` (if your repository carries both `.agents/agents` and `.agents/*.md`, render surfaces explicitly rather than passing `agentteams --all-surfaces`).
4. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.7.6 --tag agentteams=v1.7.9`.
5. Record your repository's `@security` review for the pin move.

Policy: `docs/release-policy.md`, "The 1.7 line". Full list: `CHANGELOG.md`.
