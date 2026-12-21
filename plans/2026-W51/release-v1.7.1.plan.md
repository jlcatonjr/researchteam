---
type: plan
date: 2026-12-20
week: 2026-W51
topic: pin agentteams v1.7.2 (38081d12) and prepare researchteam v1.7.1
state: closed
outcome: researchteam v1.7.1 signed at 55f1772a (tag OID 8a69157a) on release/1.7 pinning agentteams v1.7.2 (38081d12); PR #404 merged; infrastructure-management and baseagent notified for Stage 2.
supersedes: none
---

# Plan: Pin `agentteams v1.7.2` (`38081d12`) and Prepare `researchteam v1.7.1`

- **Date:** 2026-12-20
- **Week:** 2026-W51
- **Source Handoff:** `infrastructure-management` (`2026-W51-researchteam-v171-agentteams-v172-cascade`, correlation `2026-W51-v172-waterfall-cascade`, bus `20261220T213751Z-563e1eca38d11`, SHA-256 `50f4638f614e11ae1f8ba4024625b0294018f5a58a4739ec1a7e169c55092b14`)
- **Operator Direction (2026-12-20):** Review handoff, prepare and audit plan, revise if needed, and proceed with end-to-end implementation.
- **Audit Revisions Applied (2026-12-20):** Incorporated `@conflict-auditor` and `@adversarial` findings: added isolated-venv `agentteams[signing]@38081d12` install prerequisite before `--write-lock --tag`, verified `researchteam=` self-pin stays clean, documented `90a65bc` closeout-only justification + `merge-base --is-ancestor` guard for `release/1.7` fast-forward, explicitly forbade `agentteams --enable-coord` and `git add -A`, checked `CODEX_AGENTS_WITHOUT_THE_LIST` for narrowed `@repo-liaison`, checked `test_term_core_pin.py` fixture bump (`v1.7.2` → `v1.7.3`), and corrected `.steps.csv` agent roles.

## Design

### 1. Intra-Line Pin Move (`agentteams v1.7.1` → `v1.7.2`) & S-9/S-10 Verification
- **Intra-line patch move:** `researchteam` is already on the signed `agentteams 1.7` line (`release-line-agentteams-1.7`, signed on `main` in PR #402 / `606bbae`), and `jlcatonjr/agentteams` is a member of the operator-signed first-party toolchain group (`.agentteams/toolchain-group.json`). Moving from `v1.7.1` (`02102ddd77b80a412d1a3147f60b01837c69b884`) to `v1.7.2` (`38081d1280c72a8ba0c5c0658e7d550771bda0f3`, tag OID `93a6a8c50b65041805d8c075bb7ebb8649332818`) therefore requires no new Ed25519 line-decision row, but **does** require:
  1. Verified SSH release-key signature (`SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`) against `~/.config/agentteams/allowed_signers` (`git tag -v`, `agentteams --verify-toolchain-pin`, `researchteam._term_core_upstream`).
  2. Known-vulnerability search (OSV/GHSA, `pip check`), ancestry check (`v1.7.1` ancestor of `v1.7.2`), `pyproject.toml` dependency diff check, and latest-stable check.
  3. A tracked decision spec `docs/release/pin-agentteams-v1.7.2.decision-spec.json` and `@security` PASS recorded on the PR.
- **Full Clone & Untracked File Discipline:** Execute all changes and verification from this main full clone on branch `chore/agentteams-pin-1.7.2` branched from updated `main` (`@git-operations`). Never run `agentteams --enable-coord` (which would mutate `.mcp.json` / `.claude/settings.json`) and never run `git add -A` so untracked local files (`.mcp.json`, `.github/hooks/agentteams-coord.json`) remain untouched.
- **Isolated Venv & Pin Files to Update:**
  - Build an isolated venv installing `agentteams[signing]` at `38081d1280c72a8ba0c5c0658e7d550771bda0f3` and `researchteam` from clean `main`, then run `python3 scripts/check_toolchain.py --write-lock --tag agentteams=v1.7.2 --sync-extras` (keeping `agentteams.tag=` in place for an intra-line patch move). Confirm `researchteam=` in `toolchain.lock` does not move to an unmerged SHA.
  - Update `.github/agentteams-autosync-ref` (`38081d1280c72a8ba0c5c0658e7d550771bda0f3`).
  - Update `scripts/term-index-core/PINNED.json` (`tag: v1.7.2`, `commit: 38081d1280c72a8ba0c5c0658e7d550771bda0f3`; the three copied files are verified byte-identical).
  - Update `docs/term-index-protocol.md` and `tests/test_term_core_pin.py` (including bumping any `v1.7.2` "future/mismatch" test fixture to `v1.7.3`).

### 2. Explicit 6-Surface Re-Render & R1–R4 Sandboxing Alignment
- Because `.agents/agents` (`antigravity`) coexists with legacy `.agents/*.md`, never use `agentteams --all-surfaces` (which would also detect `.agents/` as `agents-md`). Instead explicitly re-render all 6 surfaces under `agentteams 1.7.2`:
  - `.github/agents` (`copilot-vscode`)
  - `.claude/agents` (`claude`)
  - `.agents/agents` (`antigravity`)
  - `.goose/recipes` (`goose`)
  - `.codex/agents` (`codex`)
  - `.grok/agents` (`grok`)
- Verify every rendered surface's `build-log.json` reports `agentteams_version == "1.7.2"`, zero duplicate `.agents/references/` or `.agents/*.agent.md` files, narrowed read-only `@repo-liaison` (`Read`, `Grep`, `Glob` + bounded single-team messaging) and R1–R4 templates, preserved hub write protections (`tests/test_hub_protections.py`), and roster equality (`tests/test_roster_equality.py`).
- Check `tests/test_hub_protections.py` (`CODEX_AGENTS_WITHOUT_THE_LIST` vs `CODEX_AGENTS_WITH_THE_LIST` for `repo-liaison`): if R1 narrows Codex `repo-liaison` to read-only with the write-forbid list, move `repo-liaison` into `CODEX_AGENTS_WITH_THE_LIST` so read-only confinement is actively guarded by tests.

### 3. Release Documentation, Verification, PR Merge, and Operator Signing Handoff
- Author `docs/release/pin-agentteams-v1.7.2.decision-spec.json` and `docs/release/release-notes-v1.7.1.md`.
- Update `docs/release-policy.md` (`### The 1.7 line` noting `v1.7.1` pinning `agentteams v1.7.2`), `CHANGELOG.md` (`## 1.7.1 (tag v1.7.1, on release/1.7)`), and versioned `v1.7.1` install references (`README.md`, `CLAUDE.md`, `researchteam/scaffold/CLAUDE.template.md`, `docs/CONTRIBUTING.md`, `docs/researchteam-framework.md`, `docs_src/getting-started.md`, `docs_src/index.md`, `docs_src/landing/controller.mjs`, `docs_src/landing/index.html`, `docs_src/landing/runtime.mjs`). Verify `scripts/build_landing_index.py --check`.
- Run full verification (`agentteams --verify-toolchain-pin`, `agentteams --verify-toolchain-group`, `pip check` / OSV, `pytest`, `researchteam doctor`, `scripts/claude_researchteam_bridge.sh validate`, `scripts/build_landing_index.py --check`) and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` reviews.
- Push `chore/agentteams-pin-1.7.2` (`@git-operations`), open PR (`@pr-manager`), wait for green CI, ask operator for live in-session merge approval naming PR number and exact head SHA (and confirming head-branch deletion per PS-2), and merge via `gh pr merge <n> --match-head-commit <sha>`.
- **`release/1.7` Fast-Forward Justification:** Currently `origin/release/1.7` is at `606bbae` (`v1.7.0`) and `main` has only one additional commit `90a65bc` (`docs/release-1.7.0-closeout`, closeout docs only, zero post-1.7 features). Fast-forwarding `release/1.7` to the merged `main` commit (guarded by `git merge-base --is-ancestor origin/release/1.7 main` before `git merge --ff-only`) follows `docs/release-policy.md` (`v1.6.1`/`v1.6.2` precedent) and avoids cherry-picking generated output.
- Deliver operator handoff script to fast-forward `release/1.7`, SSH-sign and push annotated tag `v1.7.1` on `release/1.7`, and publish GitHub Release `v1.7.1`; once signed, notify `infrastructure-management` (CC `baseagent`) on `agentteams-coord` (`2026-W51-v172-waterfall-cascade`) and invoke `@work-summarizer` for `workSummaries/daily/2026-12-20.md`.

## Steps

1. Verify `agentteams v1.7.2` (`93a6a8c5` → `38081d12`) under Rule S-9 and Rule S-10, and send progress notice to `infrastructure-management` on `agentteams-coord`.
2. Create `chore/agentteams-pin-1.7.2` from `main` (`@git-operations`), install `agentteams[signing]@38081d12` in an isolated venv, and bump pins across `toolchain.lock`, `pyproject.toml` (`update`/`research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py`.
3. Re-render all 6 agent surfaces explicitly under `agentteams v1.7.2` (never `--all-surfaces`, never `--enable-coord`), verify `build-log.json` versions (`1.7.2`), narrowed `@repo-liaison`, hub protections (`CODEX_AGENTS_WITH_THE_LIST`), and roster equality.
4. Author `docs/release/pin-agentteams-v1.7.2.decision-spec.json`, `docs/release/release-notes-v1.7.1.md`, and update `docs/release-policy.md`, `CHANGELOG.md`, and `v1.7.1` install pins + landing page index check.
5. Run S-9/S-10 verification (`--verify-toolchain-pin`, `--verify-toolchain-group`, OSV, `pip check`), full `pytest`, `researchteam doctor`, bridge `validate`, landing index check, and `@security` + `@code-hygiene` + `@adversarial` + `@conflict-auditor` audits.
6. Push `chore/agentteams-pin-1.7.2` (`@git-operations`), open PR (`@pr-manager`), wait for green CI, obtain live operator merge approval naming PR number and head SHA, and merge to `main` (`@git-operations`).
7. Deliver operator handoff script (guarded by `merge-base --is-ancestor`) to fast-forward `release/1.7`, SSH-sign and push `v1.7.1`, and publish GitHub Release `v1.7.1`; notify `infrastructure-management` on `agentteams-coord`.
8. Invoke `@work-summarizer` to record `workSummaries/daily/2026-12-20.md` and close out the plan once `v1.7.1` is signed.

## Acceptance

- `agentteams v1.7.2` (`93a6a8c50b65041805d8c075bb7ebb8649332818` → `38081d1280c72a8ba0c5c0658e7d550771bda0f3`) passes SSH signature verification, OSV/GHSA check, ancestry check, `agentteams --verify-toolchain-pin`, and `agentteams --verify-toolchain-group`.
- `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and `tests/test_term_core_pin.py` all pin `agentteams v1.7.2` (`38081d1280c72a8ba0c5c0658e7d550771bda0f3`), and `researchteam=` in `toolchain.lock` does not move to an unmerged SHA.
- All 6 agent surfaces report `agentteams_version == "1.7.2"`, carry narrowed read-only `@repo-liaison` and R1–R4 templates, have zero duplicate `.agents/` `agents-md` files, leave untracked `.mcp.json` and `.github/hooks/agentteams-coord.json` untouched, and pass `tests/test_hub_protections.py`, `tests/test_roster_equality.py`, full `pytest`, `researchteam doctor`, `validate`, and `scripts/build_landing_index.py --check`.
- `docs/release/pin-agentteams-v1.7.2.decision-spec.json`, `docs/release/release-notes-v1.7.1.md`, `docs/release-policy.md`, `CHANGELOG.md`, and versioned `v1.7.1` install docs are consistent (`@security` PASS naming PS-2 paths, `@code-hygiene` PASS, `@conflict-auditor` PASS).
- PR merges cleanly to `main` with green CI and live operator approval; operator handoff script enables signing `v1.7.1` on `release/1.7`, notifying Stage 2 (`infrastructure-management` / `baseagent`), and closing out the daily work summary.
