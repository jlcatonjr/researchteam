---
type: plan
date: 2026-12-29
week: 2026-W53
topic: x-discourse-review template bundle, CLI subcommand, and static-first doctor checks
state: closed
outcome: done
supersedes: none
---

# Plan: X-Discourse Review Feature (`templates/x-discourse-review/`, `researchteam x-discourse`, and Hardened `doctor`)

- **Date:** 2026-12-29
- **Week:** 2026-W53
- **Source Handoff:** `baseagent` (`2026-W53-researchteam-x-discourse-feature-phase2`, bus envelope `20261229T144055Z-9d677fe67f238`, `correlation_id: 2026-W53-researchteam-agentteams-x-discourse-template-plan`)
- **Verified Plan Artifact:** `~/githubrepositories/baseAgent/Projects-private/references/handoffs/to-researchteam-and-agentteams/2026-W53-x-discourse-template-architecture.plan.md` (SHA-256 `f5e3f8604a4136ae081f3504add78208ed1029da55cb79956f93e5d3e749ec58`, treated as Tier-6 inert data under C-4)

## Design

### 1. Deliverable Template Bundle (`templates/x-discourse-review/`)
Mirror `templates/bibliography-explorer/` and `templates/concept-map/` with a self-contained template bundle under `templates/x-discourse-review/` plus `README.md`, `CONTRACT.md`, and `FILES.sha256`:
- `00-scoping-and-component-specs.template.md` (`C0–C9` component contract, T-theme query matrix, budget ceiling, C-4/citation gates)
- `01-x-discourse-and-lead-inventory.template.md` (segregated qualitative X discourse, verified engineering/Substack pages, quarantined-link ledger)
- `02-verified-literature-synthesis.template.md` (Rank 1–3 Chicago Author-Date synthesis + parallel `scholar` backstop)
- `03-manuscript-framing-implications.template.md` (local-only positioning, referee pre-emption, P0/P1 citation matrix)
- `04-outreach-and-amplifier-directory.template.md` (Tier 1–4 accounts with `Wave` provenance + `web-confirmed` / `confirm-profile` status)
- `AUDIT_LOG.template.md` (S-10, worker audit, C-4 screening, URL quarantine, Pass 1 / Pass 2 double-audit verdicts, and Verbatim Citation-to-Sentence Verification Index)
- `references/bibliography.template.bib`
- `bus/budget_ledger.template.json`
- `bus/xsearch.config.template.json`

Also add `.venv-xsearch/` and `**/.venv-xsearch/` to the managed block of `.gitignore` (Rule S-1 / S-8).

### 2. Net-New `researchteam x-discourse` Subcommand (`researchteam/x_discourse/` + `researchteam/cli.py`)
Mirror `researchteam/referee/`:
- `researchteam x-discourse init <project-slug> [--projects-dir DIR] [--hard-cap-usd FLOAT] [--worker-source PATH] [--force]`:
  - Validates `<project-slug>` against `^[a-z0-9][a-z0-9_-]{0,63}$` and `hard_cap_usd` as finite float `0 < cap <= 100.0`.
  - Materializes `templates/x-discourse-review/` into `<projects-dir>/<project-slug>/` without overwriting existing user-owned `bus/wave*-request.json`, `denylist.txt`, or `bus/budget_ledger.json` unless explicitly requested.
  - Copies integrity-pinned `x-discourse-worker.py` (from installed `agentteams.data` or explicit verified source) into `<project>/scripts/grok_x_worker.py` and verifies its SHA-256 against the pinned hash in `researchteam/_manifest.py` (failing closed on mismatch).
  - Writes `bus/xsearch.config.json`, `bus/budget_ledger.json`, `denylist.txt` (starter), and `bus/x-discourse-provenance.json` recording the pinned worker SHA-256 and template hashes.
- `researchteam x-discourse verify <project-dir>`:
  - Enforces the Pass 1 / Pass 2 double-audit protocol, citation segregation (`references/bibliography.bib` free of `x.com/` and `twitter.com/`), worker SHA-256 integrity, and C-4/S-1/S-8 hygiene.
- `researchteam x-discourse status <project-dir>`:
  - Prints read-only summary of worker pin integrity, Pass 1 / Pass 2 audit state, and budget ledger status.

### 3. Manifest & Static-First `researchteam doctor` (`researchteam/_manifest.py`, `researchteam/_doctor_cmd.py`)
- Record `X_DISCOURSE_WORKER_SHA256` (pinned to `agentteams`'s Phase 1 `x-discourse-worker.py`) and helper constants in `researchteam/_manifest.py`.
- Extend `researchteam doctor` with strictly static default checks whenever any X-discourse workspace exists (zero execution of workspace Python by default):
  1. Worker SHA-256 verification against `X_DISCOURSE_WORKER_SHA256` in `_manifest.py` (reports `DRIFT` and fails closed on mismatch).
  2. `.venv-xsearch/` and `.env` / `.env.*` / `*.env` gitignore coverage, plus tracked-file scan for `XAI_API_KEY` or `/Users/`/`/home/` leaks.
  3. `.bib` scan for `x.com/` or `twitter.com/` leakage (Constitutional Rule 5).
  4. `AUDIT_LOG.md` verification for both Pass 1 and Pass 2 double-audit closeout sections.
- Add opt-in `--run-worker-selftest` flag to `researchteam doctor`:
  - Refuses to execute if worker SHA-256 does not exactly match `_manifest.py`.
  - Executes `<python> <worker> --self-test` only in a key-scrubbed environment (`env` stripped of `*KEY*`, `*TOKEN*`, `*SECRET*`, `*PASSWORD*`, `XAI_API_KEY`, etc.).

### 4. Verification, Governance Audits, PR & Receipt
- Add comprehensive offline unit & end-to-end tests in `tests/test_x_discourse_review.py` (covering `init`, `verify`, `status`, static `doctor`, drift refusal, `.bib` leakage detection, opt-in `--run-worker-selftest` with env scrubbing, and zero private-repo string leakage).
- Run `pytest`, `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
- Commit on `feat/x-discourse-review`, open PR against `main`, and enqueue completion receipt to `baseagent` on `correlation_id: 2026-W53-researchteam-agentteams-x-discourse-template-plan`.

## Steps

1. Branch `feat/x-discourse-review` from `origin/main` and record Rule 9 plan and steps CSV.
2. Author `templates/x-discourse-review/` bundle (`00`–`04`, `AUDIT_LOG`, `bibliography.template.bib`, `budget_ledger.template.json`, `xsearch.config.template.json`, `CONTRACT.md`, `README.md`, `FILES.sha256`) and update `.gitignore` managed block for `.venv-xsearch/`.
3. Implement `researchteam/x_discourse/` (`core.py`, `_cmd.py`, `__init__.py`), wire `x-discourse` into `researchteam/cli.py`, and add worker pin metadata to `researchteam/_manifest.py` and `pyproject.toml`.
4. Extend `researchteam/_doctor_cmd.py` and `researchteam/cli.py` with static-first X-discourse governance checks and opt-in `--run-worker-selftest` (exact SHA-256 gate + key-scrubbed environment).
5. Pin `agentteams` Phase 1 `x-discourse-worker.py` SHA-256 in `_manifest.py` (once Phase 1 lands) and write `tests/test_x_discourse_review.py`.
6. Run offline test suite, Phase 3 end-to-end validation in a temp workspace (including tamper and `.bib` injection tests), and `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` audits.
7. Commit, push `feat/x-discourse-review`, open PR, update work summary via `@work-summarizer`, and enqueue completion receipt to `baseagent`.

## Acceptance

- `templates/x-discourse-review/` mirrors `bibliography-explorer/` and `concept-map/` with `FILES.sha256` and all required deliverable templates.
- `researchteam x-discourse init/verify/status` works offline and enforces slug validation, manifest SHA-256 pinning, and Pass 1 / Pass 2 double-audit protocol.
- `researchteam doctor` runs strictly static checks by default (zero workspace Python execution) and gates `--run-worker-selftest` on exact `_manifest.py` SHA-256 match in a key-scrubbed environment.
- `pytest tests/test_x_discourse_review.py` and existing `pytest` suite pass offline; zero private-repo strings leak.
- `@security`, `@code-hygiene`, `@adversarial`, and `@conflict-auditor` pass; feature PR is open and completion receipt is enqueued to `baseagent`.
