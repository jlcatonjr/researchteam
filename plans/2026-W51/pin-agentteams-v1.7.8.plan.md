---
type: plan
date: 2026-12-22
week: 2026-W51
topic: pin agentteams v1.7.8 (7f56fe62) and prepare researchteam v1.7.5
state: open
outcome: pending
supersedes: none
---

# Plan: Pin `agentteams v1.7.8` (`7f56fe62`) and Prepare `researchteam v1.7.5`

- **Date:** 2026-12-22
- **Week:** 2026-W51
- **Source Handoff:** `infrastructure-management` (`2026-W51-v178-researchteam-v175-build`, bus message `20261222T121222Z-4a4da02c32d8d`, operator-signed directive `directive-4b07d2ab961c788f`)
- **Authorized Scope:** `draft and test researchteam v1.7.5 pinning agentteams v1.7.8` (no merge to `main` and no tag signing/pushing without live operator approval).

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.7` → `v1.7.8`) & S-9/S-10 Verification
- `researchteam` is on the signed `agentteams 1.7` line (`origin/main` at `c7525608`, which merged PR #408 pinning `v1.7.7` / `d56f4faa`), and `jlcatonjr/agentteams` is in the verified first-party toolchain group (sequence 5).
- Verify SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) on `v1.7.8` (tag OID `25168ace8f45df8abcd7bd63c02f542d6f9c6a7c` → peeled commit `7f56fe62a336d37a90b71c03958a9d3debfd75c2`), ancestry from `v1.7.7` (`d56f4faa490ce73f02fb3afa1ac1582a580a5bf3`), `pyproject.toml` dependency diff (`v1.7.7..v1.7.8`), OSV vulnerability check with `SSL_CERT_FILE` unset, `agentteams --verify-toolchain-group --output .github/agents`, and `agentteams --verify-toolchain-pin toolchain.lock`.
- Update pins across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.

### 2. Explicit 6-Surface Re-Render under `agentteams 1.7.8`
- Explicitly re-render all 6 surfaces (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`) using host `agentteams 1.7.8` (never `--all-surfaces`, which would misclassify `.agents/` as `agents-md`), preserving `.claude/agents/references/management-directives.log.csv` runtime state unstaged.
- Verify all 6 `build-log.json` files report `agentteams_version == "1.7.8"`, confirm hub protections and roster equality, and run `scripts/build_landing_index.py` / `--check` + `scripts/check_explorer_feature_sync.py`.

### 3. Release Documentation, Verification, Governance Audits, PR & Bus Reply
- Author `docs/release/pin-agentteams-v1.7.8.decision-spec.json` and `docs/release/release-notes-v1.7.5.md`.
- Update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.5` install references (`README.md`, `CLAUDE.md`, `researchteam/scaffold/CLAUDE.template.md`, `docs/CONTRIBUTING.md`, `docs/researchteam-framework.md`, `docs_src/`).
- Run `pytest`, `agentteams --verify-toolchain-pin toolchain.lock`, `agentteams --doctor`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, `scripts/build_landing_index.py --check`, and `scripts/check_explorer_feature_sync.py` with `SSL_CERT_FILE` unset.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits, plus `@work-summarizer` closeout.
- Push `chore/agentteams-pin-1.7.8`, open PR into `main`, reply on thread `2026-W51-v178-researchteam-v175-build` with PR number/URL and head SHA (`status=resolved-pending-merge`), and STOP without merging or tagging.

## Steps

1. Verify `agentteams v1.7.8` (`25168ace` → `7f56fe62`) under S-9/S-10 and branch `chore/agentteams-pin-1.7.8` from `origin/main` (`c7525608`).
2. Bump `agentteams` pins to `v1.7.8` (`7f56fe62a336d37a90b71c03958a9d3debfd75c2`) in `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md:321`, and `tests/test_term_core_pin.py`.
3. Re-render all 6 agent surfaces explicitly under host `agentteams 1.7.8` and verify all 6 `build-log.json` report `1.7.8`.
4. Author `docs/release/pin-agentteams-v1.7.8.decision-spec.json` and `docs/release/release-notes-v1.7.5.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.5` install/landing references.
5. Run verification gates (`pytest`, `--verify-toolchain-pin`, `doctor`, `validate`, landing/explorer checks) and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
6. Push `chore/agentteams-pin-1.7.8`, open PR into `main`, reply on thread `2026-W51-v178-researchteam-v175-build` (`status=resolved-pending-merge`) with PR number and head SHA, and keep background wait listener active.

## Acceptance

- `agentteams v1.7.8` (`7f56fe62a336d37a90b71c03958a9d3debfd75c2`) passes SSH signature verification, ancestry check, OSV check, `--verify-toolchain-group`, and `--verify-toolchain-pin`.
- All pin files and all 6 rendered agent surfaces reflect `agentteams 1.7.8` (`build-log.json == "1.7.8"`).
- `pytest`, `doctor`, `validate`, and governance audits (`@security`, `@code-hygiene`, `@adversarial`, `@conflict-auditor`) pass.
- PR is open against `main` and bus reply reports PR number/URL and head SHA (`resolved-pending-merge`); no merge to `main` or tag signing occurs without live operator approval.
