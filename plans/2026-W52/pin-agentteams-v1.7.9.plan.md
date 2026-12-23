---
type: plan
date: 2026-12-23
week: 2026-W52
topic: pin agentteams v1.7.9 (41dbfa69) and prepare researchteam v1.7.6
state: open
outcome: pending
supersedes: none
---

# Plan: Pin `agentteams v1.7.9` (`41dbfa69`) and Prepare `researchteam v1.7.6`

- **Date:** 2026-12-23
- **Week:** 2026-W52
- **Source Handoff:** `infrastructure-management` (`2026-W52-v179-researchteam-v176-build`, bus message `20261223T164334Z-471e1aa3edcdb`, operator-signed directive `directive-742ba060f76a450d`)
- **Authorized Scope:** `draft and test researchteam v1.7.6 pinning agentteams v1.7.9` (no merge to `main` and no tag signing/pushing without live operator approval).

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.8` → `v1.7.9`) & S-9/S-10 Verification
- `researchteam` is on the signed `agentteams 1.7` line (`origin/main` at `45508e02`, which merged PR #409 pinning `v1.7.8` / `7f56fe62`), and `jlcatonjr/agentteams` is in the verified first-party toolchain group (sequence 5).
- Verify SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) on `v1.7.9` (tag OID `250db4b398853ca681b638e3ee4ced15152f28e8` → peeled commit `41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`), ancestry from `v1.7.8` (`7f56fe62a336d37a90b71c03958a9d3debfd75c2`), `pyproject.toml` dependency diff (`v1.7.8..v1.7.9`), OSV vulnerability check with `SSL_CERT_FILE` unset, `agentteams --verify-toolchain-group --output .github/agents`, and `agentteams --verify-toolchain-pin toolchain.lock`.
- Update pins across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.

### 2. Explicit 6-Surface Re-Render under `agentteams 1.7.9`
- Explicitly re-render all 6 surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) using host `agentteams 1.7.9` (never `--all-surfaces`, avoiding duplicate `agents-md` emission in `.agents/`), preserving `.claude/agents/references/management-directives.log.csv` runtime state unstaged.
- Verify all 6 `build-log.json` files report `agentteams_version == "1.7.9"`, confirm hub protections and roster equality, and run `scripts/build_landing_index.py` / `--check` + `scripts/check_explorer_feature_sync.py`.

### 3. Release Documentation, Verification, Governance Audits, PR & Bus Reply
- Author `docs/release/pin-agentteams-v1.7.9.decision-spec.json` and `docs/release/release-notes-v1.7.6.md`.
- Update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.6` install references (`README.md`, `CLAUDE.md`, `researchteam/scaffold/CLAUDE.template.md`, `docs/CONTRIBUTING.md`, `docs/researchteam-framework.md`, `docs_src/`).
- Run `pytest`, `agentteams --verify-toolchain-pin toolchain.lock`, `agentteams --doctor`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, `scripts/build_landing_index.py --check`, and `scripts/check_explorer_feature_sync.py` with `SSL_CERT_FILE` unset.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
- Push `chore/agentteams-pin-1.7.9`, open PR into `main`, wait for CI checks, reply to `infrastructure-management` (`to_agent=orchestrator`) on `2026-W52-v179-researchteam-v176-build` with PR number and head SHA (`status=resolved-pending-merge`), and STOP without merging or tagging.

## Steps

1. Verify `agentteams v1.7.9` (`250db4b3` → `41dbfa69`) under S-9/S-10 and branch `chore/agentteams-pin-1.7.9` from `origin/main` (`45508e02`).
2. Bump `agentteams` pins to `v1.7.9` (`41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`) in `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.
3. Re-render all 6 agent surfaces explicitly under host `agentteams 1.7.9` and verify all 6 `build-log.json` report `1.7.9`.
4. Author `docs/release/pin-agentteams-v1.7.9.decision-spec.json` and `docs/release/release-notes-v1.7.6.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.6` install/landing references.
5. Run verification gates (`pytest`, `--verify-toolchain-pin`, `doctor`, `validate`, landing/explorer checks) and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
6. Push `chore/agentteams-pin-1.7.9`, open PR into `main`, verify CI, reply on `2026-W52-v179-researchteam-v176-build` (`status=resolved-pending-merge`) with PR number and head SHA, and keep background wait listener active.

## Acceptance

- `agentteams v1.7.9` (`41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`) passes SSH signature verification, ancestry check, OSV check, `--verify-toolchain-group`, and `--verify-toolchain-pin`.
- All pin files and all 6 rendered agent surfaces reflect `agentteams 1.7.9` (`build-log.json == "1.7.9"`).
- `pytest`, `doctor`, `validate`, and governance audits (`@security`, `@code-hygiene`, `@adversarial`, `@conflict-auditor`) pass.
- PR is open against `main` with CI checks green and bus reply reports PR number and head SHA (`resolved-pending-merge`); no merge to `main` or tag signing occurs without live operator approval.
