---
type: plan
date: 2026-12-19
week: 2026-W51
topic: pin agentteams v1.7.0, audit PRs 395 and 394, and prepare researchteam v1.7.0
state: closed
outcome: researchteam v1.7.0 signed at 606bbaea (tag OID 448e0ff5) on release/1.7 pinning final agentteams v1.7.1 (02102ddd); PRs #395, #394, #400, #402 merged; #396, #401 closed; IM, agentteams, orthodoxllm, and baseagent notified.
supersedes: plans/2026-W51/pin-agentteams-v1.6.2.plan.md
---

# Plan: Pin `agentteams v1.7.0`, Include Survey PRs #395 & #394, and Prepare `researchteam v1.7.0`

- **Date:** 2026-12-19
- **Week:** 2026-W51
- **Source Handoff:** `infrastructure-management` (`fleet-v170-rollout`, bus `20261219T105033Z-b10c3a20` and `20261219T110534Z-458e91f6`)
- **Operator Rulings (2026-12-19, live session picker):**
  1. **Approve 1.7 line & close superseded PR #396:** Move `researchteam` to `agentteams v1.7.0` (tag object `afa545cb93c29ab6aabb0b5c8659c14127bc8f3a`, peeled commit `4cb47776574e6cd86823791ece74527eb6b0be51`) with tracked `release-line-agentteams-1.7` decision spec, and close PR #396 (`chore/agentteams-pin-1.6.2`) without merging.
  2. **Review & include PR #395 and PR #394 in `v1.7.0`:** Audit both open survey PRs (`#395` `fix/survey-corpus-cap` at `67d198735bc092efa13a16e356a03f12937e2e5c`, `#394` `docs/survey-review-open-errors` at `f93cf03f02a87df2ff73fb2250f38b1f3bfc4eb5`) and request live merge approval before cutting `v1.7.0`.

## Design

### 1. Pre-Release Queue Disposition & Survey PR Audits
- **PR #396 (`chore/agentteams-pin-1.6.2`):** Superseded by `agentteams v1.7.0` (and skipped per GHSA-f53f-mvp6-6vjx, patched in `>= 1.6.3` including `v1.7.0`). `@git-operations` closes PR #396 without merging; `@pr-manager` records the supersession comment.
- **PR #395 (`fix/survey-corpus-cap`, head `67d198735bc092efa13a16e356a03f12937e2e5c`) & PR #394 (`docs/survey-review-open-errors`, head `f93cf03f02a87df2ff73fb2250f38b1f3bfc4eb5`):** Both have green CI on `main`. Run `@security`, `@code-hygiene`, and `@conflict-auditor` reviews on both diffs, record review comments on the PRs, verify no active worktree conflict and clean mergeability (including whether #394 conflicts with #395 on `CHANGELOG.md` / `docs/survey-toolkit.md` / `docs_src/api-reference/scripts.md` once the first merges), and ask the operator for live merge approval naming each PR number and exact head SHA.

### 2. Cross-Line Pin Move to `agentteams v1.7.0` & Explicit 6-Surface Render
- **Upstream Tag & S-9/S-10 Vetting:** `v1.7.0` (`afa545cb93c29ab6aabb0b5c8659c14127bc8f3a` → `4cb47776574e6cd86823791ece74527eb6b0be51`) carries a valid SSH RSA release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`), includes `v1.6.1` as an ancestor, patches GHSA-f53f-mvp6-6vjx (`>= 1.2.0, <= 1.6.2`), changes no dependencies in `agentteams/pyproject.toml`, and keeps the three `scripts/term-index-core/` files byte-identical.
- **Full Clone Discipline:** Work in this main full clone (never a linked worktree, which `agentteams >= 1.5.6` gated verbs refuse) on branch `chore/agentteams-pin-1.7.0` branched from updated `main`.
- **Toolchain & Pin Updates:**
  - Drop `agentteams.tag=v1.6.1` from `toolchain.lock`, install `agentteams[signing]` at `4cb47776574e6cd86823791ece74527eb6b0be51` and `researchteam` in an isolated venv, and run `python3 scripts/check_toolchain.py --write-lock --tag agentteams=v1.7.0 --sync-extras`.
  - Update `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` to `v1.7.0` (`4cb47776574e6cd86823791ece74527eb6b0be51`).
- **Explicit Surface Re-Render (Avoiding `--all-surfaces` Duplicate Detection):**
  - Because `.agents/agents` coexists with legacy `.agents/*.md`, `agentteams v1.7.0`'s `--all-surfaces` would also detect `.agents/` as `agents-md`. Instead, explicitly render the native surfaces (`.github/agents:copilot-vscode`, `.claude/agents:claude`, `.agents/agents:antigravity`, `.goose/recipes:goose`, `.codex/agents:codex`) and refresh `.grok/agents:grok` interop / verify `build-log.json` versions (`1.7.0`), Goose tool grants, Codex role-gate read-only confinement, and `tests/test_hub_protections.py` + `tests/test_roster_equality.py`.
- **Governance & Release Documentation:**
  - Author `docs/release/release-line-agentteams-1.7.decision-spec.json` and `docs/release/pin-agentteams-v1.7.0.decision-spec.json`.
  - Update `docs/release-policy.md` (`### The 1.7 line`), `CHANGELOG.md` (`## 1.7.0 (tag v1.7.0, on release/1.7)`), `docs/release/release-notes-v1.7.0.md`, versioned install examples (`README.md`, `CLAUDE.md`, `researchteam/scaffold/CLAUDE.template.md`, `docs/CONTRIBUTING.md`, `docs/researchteam-framework.md`, `docs_src/getting-started.md`, `docs_src/index.md`, `docs_src/landing/`), and rebuild `docs_src/landing/api-cli-index.json` if version references move.

### 3. Verification, PR Merge, Operator Signing Handoff, and Wave 2 Notification
- Run `agentteams --verify-toolchain-pin`, `agentteams --verify-toolchain-group`, `pip check` / `pip-audit` / OSV query, `pytest`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, and `scripts/build_landing_index.py --check`.
- Run `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` reviews; open the pin/release-prep PR, wait for green CI (`tests (3.10)`, `tests (3.13)`, `tests (3.14)`, `survey sign-off (3.13)`, `term-index core`), and ask the operator for live merge approval naming PR number and head SHA.
- Provide the operator handoff script to sign the Ed25519 `release-line-agentteams-1.7` row on `main` (before the cross-line pin PR merges, matching `docs/release-policy.md` §1.5/§1.6), branch `release/1.7` from `main` after the pin/release-prep PR merges, create and SSH-sign annotated tag `v1.7.0` on `release/1.7`, push `release/1.7` and `v1.7.0`, publish the GitHub Release, and forward-merge `release/1.7` into `main` if `release/1.7` carries any extra commit.
- Notify `infrastructure-management` on `agentteams-coord` (`correlation_id: fleet-v170-rollout`) with `v1.7.0`'s tag OID and peeled commit SHA, and update `workSummaries/daily/2026-12-19.md`.

## Steps

1. Commit plan (`plans/2026-W51/release-v1.7.0.plan.md` and `.steps.csv`), close superseded PR #396, and send progress notice to `infrastructure-management`.
2. Audit open survey PRs #395 and #394 (`@security`, `@code-hygiene`, `@conflict-auditor`), post review findings, ask operator for live merge approvals, merge cleanly into `main`, and verify green `main` CI.
3. Create `chore/agentteams-pin-1.7.0` from updated `main`, build isolated venv with `agentteams[signing]` at `4cb47776574e6cd86823791ece74527eb6b0be51`, update `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` (+ test/doc references).
4. Re-render the 6 surfaces explicitly under `agentteams v1.7.0` (never `--all-surfaces`), verify `agentteams_version == "1.7.0"` across `build-log.json` files, no Goose widening, and no unexpected trust-root changes.
5. Author `release-line-agentteams-1.7` and `pin-agentteams-v1.7.0` decision specs, `### The 1.7 line` in `docs/release-policy.md`, `CHANGELOG.md` `1.7.0` section, `docs/release/release-notes-v1.7.0.md`, and updated `v1.7.0` install pins/landing index.
6. Run S-9/S-10 verification (`--verify-toolchain-pin`, `--verify-toolchain-group`, OSV/pip-audit), full `pytest`, `researchteam doctor`, bridge `validate`, and `@security` + `@code-hygiene` + `@conflict-auditor` audits.
7. `@git-operations` pushes `chore/agentteams-pin-1.7.0`, `@pr-manager` opens the PR (and operator signs `release-line-agentteams-1.7` ahead of the cross-line pin merge per `docs/release-policy.md`), wait for green CI, ask operator for live merge approval naming PR and head SHA, and `@git-operations` merges into `main`.
8. Deliver operator handoff script for cutting `release/1.7`, SSH-signing annotated tag `v1.7.0`, pushing, publishing the GitHub Release, and forward-merging `release/1.7` into `main` if `release/1.7` has any extra commit; then notify `infrastructure-management` on `agentteams-coord` and record daily work summary.

## Acceptance

- PR #396 is closed without merging with a clear supersession note; PRs #395 and #394 are audited, operator-approved by number and head SHA, and merged cleanly to `main`.
- `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` pin `agentteams` `v1.7.0` (`4cb47776574e6cd86823791ece74527eb6b0be51`), and `agentteams --verify-toolchain-pin` + `--verify-toolchain-group` exit 0.
- All rendered surface `build-log.json` files report `agentteams_version == "1.7.0"`, `.agents/` receives no duplicate `agents-md` `.agent.md` files, Goose recipes do not widen, and `tests/test_hub_protections.py` + full `pytest` + `validate` pass.
- `docs/release-policy.md`, `CHANGELOG.md`, `docs/release/release-notes-v1.7.0.md`, `docs/release/release-line-agentteams-1.7.decision-spec.json`, and `docs/release/pin-agentteams-v1.7.0.decision-spec.json` are complete and consistent (`@conflict-auditor` clean, `@security` PASS naming all PS-2 paths).
- Operator cuts `release/1.7`, signs and pushes `v1.7.0`, publishes the GitHub Release, and `infrastructure-management` receives the `fleet-v170-rollout` completion notice with verified tag OID and peeled commit SHA.
