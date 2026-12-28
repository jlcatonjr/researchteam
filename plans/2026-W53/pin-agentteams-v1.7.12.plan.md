---
type: plan
date: 2026-12-28
week: 2026-W53
topic: pin agentteams v1.7.12 (229dcf46) and prepare researchteam v1.7.7
state: open
outcome: pending
supersedes: none
---

# Plan: Pin `agentteams v1.7.12` (`229dcf46`) and Prepare `researchteam v1.7.7`

- **Date:** 2026-12-28
- **Week:** 2026-W53
- **Source Handoff:** `infrastructure-management` (`2026-W53-agentteams-v1.7.12-fleet-cascade`, bus message `20261228T224852Z-9915cbad4c264`, operator-signed directive `directive-ef3fb4620c0f46a1`)
- **Authorized Scope:** `draft and test researchteam v1.7.7 pinning agentteams v1.7.12` (no merge to `main`, no tag signing/pushing without live operator approval, and no cross-repository writes to derived repositories outside verified scope and `agentteams -> researchteam -> derived` release ordering).

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.9` -> `v1.7.12`) & S-9/S-10 Verification
- `researchteam` is on the signed `agentteams 1.7` line (`origin/main` at `34b78a9a`, which merged PR `#410` pinning `v1.7.9` / `41dbfa69` and bears tag `v1.7.6`), and `jlcatonjr/agentteams` is in the verified first-party toolchain group (sequence 5).
- Verify SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) on `v1.7.12` (tag OID `a929f4b5b4885f224eae8448d4c7d708ff4e1b91` -> peeled commit `229dcf46947431491a82ace17d91740e1afacba8`), ancestry from `v1.7.9` (`41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`), `pyproject.toml` dependency diff (`v1.7.9..v1.7.12`), OSV vulnerability check with `SSL_CERT_FILE` unset, `agentteams --verify-toolchain-group --output .github/agents`, and `agentteams --verify-toolchain-pin toolchain.lock`.
- Update pins across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.

### 2. Six-Surface Sync & Antigravity `ask_question` Picker Verification under `agentteams 1.7.12`
- Re-render all six surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) using host `agentteams 1.7.12` (testing explicit per-surface render and checking `--doctor`, avoiding duplicate `agents-md` emission in `.agents/` and preserving `.claude/agents/references/management-directives.log.csv` runtime state unstaged).
- Verify all 6 `build-log.json` files report `agentteams_version == "1.7.12"`.
- Verify `.agents/agents/orchestrator.md` declares `ask_question` + `mainAgent: true` while all `subagent: true` files under `.agents/agents/` omit `ask_question`.
- Verify hub protections (`tests/test_hub_protections.py`), roster equality, and `scripts/build_landing_index.py --check` + `scripts/check_explorer_feature_sync.py`.

### 3. Release Documentation, Verification, Governance Audits, PR & Bus Reply
- Author `docs/release/pin-agentteams-v1.7.12.decision-spec.json` and `docs/release/release-notes-v1.7.7.md`.
- Update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.7` install references (`README.md`, `CLAUDE.md`, `researchteam/scaffold/CLAUDE.template.md`, `docs/CONTRIBUTING.md`, `docs/researchteam-framework.md`, `docs_src/`).
- Run `pytest`, `agentteams --verify-toolchain-pin toolchain.lock` / local `verify_tag_pin`, `agentteams --doctor`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, `scripts/build_landing_index.py --check`, `scripts/check_explorer_feature_sync.py`, and `env_hygiene`.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
- Push `chore/agentteams-pin-1.7.12`, open PR into `main`, verify CI checks green, reply to `infrastructure-management` (`to_agent=orchestrator`) on `2026-W53-agentteams-v1.7.12-fleet-cascade` with PR number, head SHA, gate results, and derived-repo cascade boundary (`status=resolved-pending-merge`), and STOP without merging or tagging.

## Steps

1. Verify `agentteams v1.7.12` (`a929f4b5` -> `229dcf46`) under S-9/S-10 and branch `chore/agentteams-pin-1.7.12` from `origin/main` (`34b78a9a`).
2. Bump `agentteams` pins to `v1.7.12` (`229dcf46947431491a82ace17d91740e1afacba8`) in `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.
3. Re-render all 6 agent surfaces under host `agentteams 1.7.12`, verify all 6 `build-log.json` report `1.7.12`, and verify `.agents/agents/orchestrator.md` declares `ask_question` + `mainAgent: true` while all `subagent: true` files omit `ask_question`.
4. Author `docs/release/pin-agentteams-v1.7.12.decision-spec.json` and `docs/release/release-notes-v1.7.7.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.7` install/landing references.
5. Run verification gates (`pytest`, `--verify-toolchain-pin` / `verify_tag_pin`, `agentteams --doctor`, `researchteam doctor`, `validate`, landing/explorer checks) and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
6. Push `chore/agentteams-pin-1.7.12`, open PR into `main`, verify CI, reply on `2026-W53-agentteams-v1.7.12-fleet-cascade` (`status=resolved-pending-merge`) with PR number, head SHA, gate results, and derived-repo cascade review boundary, and keep background wait listener active.

## Acceptance

- `agentteams v1.7.12` (`229dcf46947431491a82ace17d91740e1afacba8`) passes SSH signature verification, ancestry check, OSV check, `--verify-toolchain-group`, and pin verification.
- All pin files and all 6 rendered agent surfaces reflect `agentteams 1.7.12` (`build-log.json == "1.7.12"`), and `.agents/agents/orchestrator.md` contains `ask_question` + `mainAgent: true` while all `subagent: true` files omit `ask_question`.
- `pytest`, `doctor`, `validate`, and governance audits (`@security`, `@code-hygiene`, `@adversarial`, `@conflict-auditor`) pass.
- PR is open against `main` with CI checks green and bus reply reports PR number and head SHA (`resolved-pending-merge`); no merge to `main`, tag signing, or unauthorized cross-repo derived writes occur.
