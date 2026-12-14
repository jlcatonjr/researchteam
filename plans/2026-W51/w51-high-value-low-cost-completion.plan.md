---
type: plan
date: 2026-12-14
week: 2026-W51
topic: w51 pending-items inventory, net-benefit ranking, and execution of high net-benefit and low-cost items
state: closed
outcome: All 9 actionable high-net-benefit and low-cost items (W1-W9) completed, tested, audited, and committed on feat/w51-high-value-low-cost-items.
supersedes:
---

# Plan: W51 High Net-Benefit and Low-Cost Pending Items

**Date:** 2026-12-14 (2026-W51). **Basis:** `origin/main` at `f653edc` (`researchteam v1.5.0`, `agentteams` pin `v1.5.3`).

## Design

An inventory on 2026-12-14 across `plans/2026-W50/`, open GitHub issues (`#243`), open pull requests (`#347`), the cross-repo coordination inbox (`20261214T160629Z-b1363aa9`), and `workSummaries/daily/2026-12-13.md` identified all pending and incomplete items in `researchteam`.

Items are separated into two groups:

1. **Actionable in this session (unblocked, no security-boundary paths, no operator signing, no conflict with active worktrees):**
   - `P10.8` — Audit PR #347 (AgentTeams Autosync) against `render-local:w50-agentteams-1.4.5` stop conditions (read-only; do not merge under R21).
   - `P6.9` — Revise `tests/test_roster_equality.py` to separate pinned directory-surface file checks, root `AGENTS.md` roster text, and unpinned `.agents/agents/`.
   - `S2k` — Fix stale `"agentteams 1.3.0's"` refusal text in `scripts/survey/survey_ledger.py:282`, verify and test expired sign-off handling in step F, confirm `-I` `PYTHONPATH` isolation, and close the overtaken `v1.4.5` version note.
   - `P9.12` (design note) — Draft `docs/design/survey-identity-vantage-source.design-note.md` (declared identity source vs vantage module) to unblock OrthodoxLLM's X1 parity run for operator ruling and `@security` review.
   - `S2l` — PR #325 low follow-ups: deduplicate `refuse()` across 10 survey scripts (import from `survey_core`) and add edge-case tests (empty seeds, duplicate seeds, valid row followed by bad closed-list row, time bound on splice detection).
   - `S4c2l` — PR #324 low follow-ups in `scripts/survey/survey_explorer.py`: extract helpers from `main()` and evaluate frame refusal (kept because `evidence.csv` always emits `counted`/`not_counted_reason` from `survey_cells.build`), with tests.
   - `S2ql` (deferred) — Deferred PR #341 follow-ups: refuse `--`-prefixed flag values in shared survey CLI parsing and consolidate enumeration log reading, with tests.
   - `P9.4` & `P9.17` — Adversarial review of `w50-p9-ledger-verification.md` and resolution of the unrelayed upstream observation.
   - `S7b` (design note) — Draft `docs/design/survey-author-study-frame.design-note.md` (open point 2: author-study frame) for operator ruling.

2. **Deferred / blocked / in progress elsewhere (recorded in the inventory, not modified on this branch):**
   - `chore/agentteams-pin-1.5.6` (`GHSA-56wg-549p-hvwm`, bus `20261214T160629Z-b1363aa9`): ~80% complete in a locked worktree held by another session; left untouched.
   - `P10.4`–`P10.7`, `P1.5`, `P3.8a`/`P3.8`/`P3.5`/`P3.13`, `S5a`/`S5`/`S5m`, `P9.16`, doctor budget failures: blocked on upstream `agentteams` hub-protection decoupling (R21) and cleared renders.
   - `P9.7`–`P9.9` (PS-1 amendment in `.claude/CLAUDE.md`) and `P9.14` (Python 3.14 in `.github/workflows/tests.yml`): touch PS-2 security-boundary paths and require dedicated `@security` PASS + operator approval.
   - `P9.13` (open-HALT listing): blocked on upstream `agentteams` exposing a public open-HALT listing API.
   - `P7` (integration branch `dev` Part B): waits for operator ruling R19 (W3–W7).
   - `S4f`/`S4g` (explorer 1.3), `S10a`–`S10m` (three one-off tools): medium/high-cost items outside the high-net-benefit and low-cost cut.
   - Operator-only / external items: `P8`, `P9.15`, `S2fx`, 35 unsigned `@security` clearances, making `survey sign-off (3.13)` required, and the 2027-02-18 reminder.

All work runs on branch `feat/w51-high-value-low-cost-items` (never committing to `main`, per PS-2).

## Steps

See `plans/2026-W51/w51-high-value-low-cost-completion.steps.csv` for the rated, dependency-ordered steps (`W1` through `W10`, ordered by computed net benefit via `python -m agentteams.plan_priority`).

## Acceptance

- `python -m agentteams.plan_header --check` passes on this plan and `python -m agentteams.plan_priority --require` passes on the steps CSV.
- Every actionable high-net-benefit (`do-now`) and low-cost (`C <= 2`) step (`W1`–`W9`) is implemented, tested, and verified on `feat/w51-high-value-low-cost-items`.
- All affected pytest suites pass under Python 3.13.
- `@code-hygiene`, `@adversarial`, and `@conflict-auditor` close-out audits complete with no unresolved high-severity findings.
- W50 plan CSVs, this W51 steps CSV, and `workSummaries/daily/2026-12-14.md` are updated and committed on the work branch with no secrets or machine-specific paths (S-1, S-8).
