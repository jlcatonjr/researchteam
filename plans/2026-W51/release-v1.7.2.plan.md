---
type: plan
date: 2026-12-20
week: 2026-W51
topic: pin agentteams v1.7.4 (c91554f0), commit Gate 1 coord configs, and cut researchteam v1.7.2
state: active
outcome: pending
supersedes: none
---

# Plan: Pin `agentteams v1.7.4` (`c91554f0`), Commit Gate 1 Coord Configs, and Prepare `researchteam v1.7.2`

- **Date:** 2026-12-20
- **Week:** 2026-W51
- **Source Handoff:** `infrastructure-management` (`2026-W51-fleet-d1-d3-v174-cascade`, bus messages `20261220T230241Z-b2a65b1f76ff0` and `20261221T002814Z-c1f778f976089`)
- **Operator Direction (2026-12-20):** Check `agentteams-coord` inbox, pin signed `agentteams v1.7.4` (`c91554f0938e2a747f5d3ee67d509080f5893f29`), commit untracked Gate 1 coord configs (`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/`), cut signed `researchteam v1.7.2`, and reply to `infrastructure-management` on the bus.

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.2` → `v1.7.4`) & S-9/S-10 Verification
- `researchteam` is on the signed `agentteams 1.7` line and `jlcatonjr/agentteams` is a member of the verified first-party toolchain group (sequence 5).
- Verify SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) on `v1.7.4` (tag OID `b06d969d02da39901b73483188b5712cb4686567` → commit `c91554f0938e2a747f5d3ee67d509080f5893f29`), ancestry from `v1.7.2`, `agentteams --verify-toolchain-group`, and `agentteams --verify-toolchain-pin`.
- Update pins across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.
- Commit untracked Gate 1 coord configs (`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/agentteams-coord.json` — ensuring no personal home path is hardcoded if portable, or verifying against OPSEC rules).

### 2. Explicit 6-Surface Re-Render under `agentteams 1.7.4`
- Explicitly re-render all 6 surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) using `agentteams 1.7.4` (never `--all-surfaces`).
- Verify `build-log.json` reports `agentteams_version == "1.7.4"`, hub protections, and roster equality.

### 3. Release Documentation, Verification, PR Merge, Signing Handoff, and Bus Reply
- Author `docs/release/pin-agentteams-v1.7.4.decision-spec.json` and `docs/release/release-notes-v1.7.2.md`.
- Update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.2` install references + landing page index check.
- Run full test suite (`pytest`), `agentteams --verify-toolchain-pin`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, and `scripts/build_landing_index.py --check`.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` checks.
- Push `chore/agentteams-pin-1.7.4`, open PR, wait for green CI, obtain live operator approval for PR merge and signed tag `v1.7.2` on `release/1.7`, and reply to `infrastructure-management` on `agentteams-coord`.

## Steps

1. Verify `agentteams v1.7.4` (`b06d969d` → `c91554f0`) under S-9/S-10 and create `chore/agentteams-pin-1.7.4` from `main`.
2. Bump `agentteams` pins across `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`; stage Gate 1 coord configs (`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/agentteams-coord.json`).
3. Re-render all 6 agent surfaces explicitly under `agentteams v1.7.4` and verify `build-log.json`, hub protections, and roster equality.
4. Author `docs/release/pin-agentteams-v1.7.4.decision-spec.json` and `docs/release/release-notes-v1.7.2.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.2` install pins.
5. Run verification gates (`--verify-toolchain-pin`, `pytest`, `researchteam doctor`, bridge `validate`, landing index check) and `@security` / `@code-hygiene` / `@conflict-auditor` audits.
6. Push branch, open PR, wait for green CI, request live operator approval to merge to `main` and sign `v1.7.2` on `release/1.7`.
7. Acknowledge bus messages `20261220T230241Z-b2a65b1f76ff0` and `20261221T002814Z-c1f778f976089`, reply to `infrastructure-management`, and update `workSummaries/daily/2026-12-20.md`.

## Acceptance

- `agentteams v1.7.4` (`c91554f0938e2a747f5d3ee67d509080f5893f29`) passes SSH signature verification, ancestry check, `--verify-toolchain-group`, and `--verify-toolchain-pin`.
- All pin files and all 6 rendered agent surfaces reflect `agentteams 1.7.4`; Gate 1 coord configs are committed cleanly.
- Full `pytest`, `researchteam doctor`, `validate`, and `scripts/build_landing_index.py --check` pass.
- PR merges to `main` with green CI and live operator approval; signed `v1.7.2` is cut on `release/1.7`; `infrastructure-management` is notified on `agentteams-coord`.
