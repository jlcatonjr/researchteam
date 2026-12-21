---
type: plan
date: 2026-12-21
week: 2026-W51
topic: pin agentteams v1.7.6 (2e69ac7c) and prepare researchteam v1.7.4
state: open
outcome: pending
supersedes: none
---

# Plan: Pin `agentteams v1.7.6` (`2e69ac7c`) and Prepare `researchteam v1.7.4`

- **Date:** 2026-12-21
- **Week:** 2026-W51
- **Source Handoff:** `infrastructure-management` (`2026-W51-v176-fleet-pin-cascade`, bus message `20261221T182546Z-1270ea44f86ab`)
- **Operator Direction (2026-12-21):** Live operator approved proceeding on a feature branch with specialist agent delegation: verify signed `agentteams v1.7.6`, bump `toolchain.lock` and pin metadata, re-render all 6 agent surfaces under `agentteams 1.7.6`, verify `build-log.json == "1.7.6"` with `SSL_CERT_FILE` unset (F3), prepare the `researchteam v1.7.4` release PR, and reply to `infrastructure-management` on the bus (stopping before merge to `main` or tag signing/pushing).

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.4` → `v1.7.6`) & S-9/S-10 Verification
- `researchteam` is on the signed `agentteams 1.7` line and `jlcatonjr/agentteams` is a member of the verified first-party toolchain group (sequence 5).
- Verify SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) on `v1.7.6` (tag OID `6f64589b1daead924332c08514dccf1651913f76` → commit `2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f`), ancestry from `v1.7.4` (`c91554f0938e2a747f5d3ee67d509080f5893f29`), `agentteams --verify-toolchain-group --output .github/agents`, and `agentteams --verify-toolchain-pin toolchain.lock`.
- Update pins across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.

### 2. Explicit 6-Surface Re-Render under `agentteams 1.7.6`
- Explicitly re-render all 6 surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) using `agentteams 1.7.6` (never `--all-surfaces`).
- Verify `build-log.json` reports `agentteams_version == "1.7.6"` across all 6 surfaces, with `SSL_CERT_FILE` unset (verifying F3 macOS `/etc/ssl/cert.pem` fallback), and confirm hub protections and roster equality.

### 3. Release Documentation, Verification, Governance Audits, PR & Bus Reply
- Author `docs/release/pin-agentteams-v1.7.6.decision-spec.json` and `docs/release/release-notes-v1.7.4.md`.
- Update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.4` install references + landing page index (`scripts/build_landing_index.py --check`).
- Run full test suite (`pytest`), `agentteams --verify-toolchain-pin toolchain.lock`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, and `scripts/build_landing_index.py --check` with `SSL_CERT_FILE` unset.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
- Push `chore/agentteams-pin-1.7.6` via `@git-operations`, open PR, wait for CI, reply to `infrastructure-management` on `2026-W51-v176-fleet-pin-cascade`, and STOP for live operator approval before any merge to `main` or tag signing/pushing.

## Steps

1. Verify `agentteams v1.7.6` (`6f64589b` → `2e69ac7c`) under S-9/S-10 and create `chore/agentteams-pin-1.7.6` from `main`.
2. Bump `agentteams` pins across `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.
3. Re-render all 6 agent surfaces explicitly under `agentteams v1.7.6` and verify `build-log.json == "1.7.6"` with `SSL_CERT_FILE` unset (F3).
4. Author `docs/release/pin-agentteams-v1.7.6.decision-spec.json` and `docs/release/release-notes-v1.7.4.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.4` install pins.
5. Run verification gates (`--verify-toolchain-pin`, `pytest`, `researchteam doctor`, bridge `validate`, landing index check) and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
6. Push `chore/agentteams-pin-1.7.6`, open release PR for `researchteam v1.7.4`, reply to `infrastructure-management` on thread `2026-W51-v176-fleet-pin-cascade`, and stop for live operator approval before merge/tag.

## Acceptance

- `agentteams v1.7.6` (`2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f`) passes SSH signature verification, ancestry check, `--verify-toolchain-group`, and `--verify-toolchain-pin`.
- All pin files and all 6 rendered agent surfaces reflect `agentteams 1.7.6` with `SSL_CERT_FILE` unset.
- Full `pytest`, `researchteam doctor`, `validate`, and `scripts/build_landing_index.py --check` pass, and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` report PASS.
- Feature branch `chore/agentteams-pin-1.7.6` is pushed, PR is opened, `infrastructure-management` is notified on `2026-W51-v176-fleet-pin-cascade`, and no merge to `main` or tag signing occurs without live operator approval.
