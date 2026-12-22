---
type: plan
date: 2026-12-21
week: 2026-W51
topic: pin agentteams v1.7.7 (d56f4faa) and implement Explorer/API Doc Auto-Sync (M5a)
state: closed
outcome: success
supersedes: none
---

# Plan: Pin agentteams v1.7.7 + --enable-coord + Explorer/API Doc Auto-Sync (M5a)

- **Week:** `2026-W51`
- **Branch:** `chore/v177-and-explorer-doc-sync` (off `origin/main`)
- **Correlation / Handoff ID:** `2026-W51-obsidian-explorer-doc-sync`
- **Source Request:** Operator / `infrastructure-management` ping `20261222T030000Z-226072c53a2d6` (M5a for script 610)

## Design

Prepare a clean, local, uncommitted-free branch `chore/v177-and-explorer-doc-sync` off `origin/main` with zero trust-root edits so operator script 610 can run clean-tree `agentteams --local-ci`, push, open the PR, watch CI, and merge:

1. **Pin `agentteams` to signed stable `v1.7.7` (`d56f4faa490ce73f02fb3afa1ac1582a580a5bf3`)** across `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, and `tests/test_term_core_pin.py` (first-party toolchain group; no trust-root edits).
2. **Run `agentteams --enable-coord --project .`** using host `agentteams 1.7.7` and verify zero local home-path exposure (Rule S-2).
3. **Implement Automated Obsidian Explorer & API Documentation Sync Protocol (P1–P3):**
   - **P1 (`.github/workflows/docs.yml`):** Add `researchteam/**` to `pull_request.paths`, add `release: [published]` trigger, and run `scripts/check_explorer_feature_sync.py --check`.
   - **P2 (`.github/workflows/docs-sync-on-merge.yml`):** Add SHA-pinned post-merge/post-release sync workflow regenerating `docs_src/landing/api-cli-index.json` and opening/updating `chore/docs-explorer-sync` PR or `docs-feature-sync` advisory issue on drift.
   - **P3 (`docs_src/explorer-features.json` & `scripts/check_explorer_feature_sync.py`):** Declare the Obsidian Signal tab registry covering `researchteam` public modules/subpackages and delegate validation to `agentteams.explorer_sync`.
   - **Message Bus Landing Coverage:** Integrate `agentteams-coord` cross-repo Message Bus coverage into `docs_src/landing/index.html` (`Update & Provenance` / dedicated section with glossary parity in `runtime.mjs`) and rebuild `docs_src/landing/api-cli-index.json`.

### Prioritization (Net-Benefit Rating)
| Item | Severity | Breadth | Cost | Rationale |
|---|---|---|---|---|
| 1. `agentteams` v1.7.7 pin + `--enable-coord` | High | Fleet-wide | Low | Unlocks `agentteams.explorer_sync` and standardized coord hooks for script 610 |
| 2. Explorer/API Doc Auto-Sync (P1–P3) + Message Bus landing coverage | Medium | Repo docs & CI | Low | Prevents stale `api-cli-index.json` / unregistered features on merges and releases |
| 3. Verification, conflict audit & coord reply | High | Release gate | Low | Ensures clean-tree `--local-ci` and pytest pass before handing SHA to script 610 |

## Steps

1. Create `chore/v177-and-explorer-doc-sync` off `origin/main` and record this plan and steps CSV.
2. Bump `agentteams` pin to `v1.7.7` (`d56f4faa490ce73f02fb3afa1ac1582a580a5bf3`) and run `agentteams --enable-coord --project .` (verifying Rule S-2).
3. Implement P1–P3 (`docs.yml`, `docs-sync-on-merge.yml`, `docs_src/explorer-features.json`, `scripts/check_explorer_feature_sync.py`), integrate `agentteams-coord` Message Bus coverage into `docs_src/landing/`, and rebuild `docs_src/landing/api-cli-index.json`.
4. Run `pytest`, `scripts/build_landing_index.py --check`, `scripts/check_explorer_feature_sync.py --check`, `mkdocs build --strict` (if available), and conflict/hygiene checks; confirm zero trust-root edits.
5. Commit on `chore/v177-and-explorer-doc-sync` (no push), update daily work summary if needed, and reply to `infrastructure-management` on `agentteams-coord` with the committed HEAD SHA.

## Acceptance

- Branch `chore/v177-and-explorer-doc-sync` is clean, based on `origin/main`, with zero edits to trust roots.
- `scripts/build_landing_index.py --check` exits 0.
- `scripts/check_explorer_feature_sync.py --check` exits 0 (including exposure scan).
- `pytest` passes (including `test_workflow_action_pins.py`, `test_landing_index.py`, `test_term_core_pin.py`, `test_install_pins.py`).
- Head SHA is reported back on `agentteams-coord` (`handoff_id: 2026-W51-obsidian-explorer-doc-sync`) and to the operator.
