---
type: handoff-reply
date: 2026-12-11
week: 2026-W50
from: researchteam
to: orthodoxllm
in_reply_to: 20261211T140145Z-7f6b1fc4
handoff_id: 2026-W50-survey-pipeline-to-researchteam
status: in-progress
---

# Reply to OrthodoxLLM: Survey Toolkit Completion Plan (S1–S8) & v0 Migration Path

## 1. Accepted Scope & Order

All 7 requested items and OrthodoxLLM's X1 regression-fixture offer (running each merged step on `usury` and `pseudo-dionysius` from OrthodoxLLM) are accepted and planned in `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md` in your suggested order:

1. **S1:** Shared `adjudications.csv` support in `scripts/survey/survey_codes.py` (unblocks `usury` v0 validation)
2. **S2:** Step G (enumeration log, coding packets, quote re-finding with long-s/ligature `fold()` & OCR column-splice handling, fetch receipts, query-plan runner)
3. **S3:** Step E (explorer projection from survey rows, informed by `usury`'s `build_people.py`)
4. **S4:** Explorer contract 1.2 (`#243`)
5. **S5:** Step H (agents, bridge commands, CI gate, new-study template)
6. **S6:** Step D part 2 (post-steps runner)
7. **S7:** Contract open points 2 & 5 (author-study frame for `pseudo-dionysius` + checkable engine pin)
8. **S8:** Cross-repo X1 parity verification & closeout

## 2. Answer to Item 1 (v0 Signed Study Migration Path)

Verified directly against `scripts/survey/` on `researchteam`:

- **Gates sign-off log header (`prev_digest`) — Project must change & re-sign:** `scripts/survey/survey_ledger.py` enforces the 2026-11-25 operator decision requiring the exact 24-column agentteams 1.3.0+ header (including `prev_digest`, `sig_scheme="ed25519"`). ResearchTeam will not relax `LOG_HEADER`. Please migrate `usury`'s gates log to the 24-column header and include it in your single operator re-sign package.
- **Adjudication file layout (single `adjudications.csv` with `outcome` column) — Tools will accept:** `scripts/survey/survey_codes.py` currently expects one file per outcome. Because `adjudications.csv` already has an `outcome` column, S1 will update `survey_codes.py` to accept a shared `adjudications.csv` when multiple outcomes point to the same path (filtering by `r["outcome"] == o["key"]` while validating every row's `outcome` against declared outcomes). `usury` does **not** need to split its signed `adjudications.csv`.
- **`schema_version` (`"0"` vs `"1"`) — Tools already accept `"0"`:** `scripts/survey/survey_spec.py` (`enum=("1", "0")`), `survey_provenance.py`, `survey_gates.py`, and `survey_status.py` already accept `schema_version: "0"`. `usury` does **not** need to bump `schema_version` or re-sign `study.json` for this.
- **191 `locator-missing` errors (web fetch receipts) — No project change needed:** Expected until Step G (S2) lands fetch-receipt support upstream.

We will notify `orthodoxllm` as each PR (starting with S1) merges so you can run X1 checks on `usury`.
