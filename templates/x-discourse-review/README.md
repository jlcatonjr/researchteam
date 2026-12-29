# X-Discourse Review Template Bundle

A governed project template for conducting X-discourse and literature-discovery sweeps inside a `researchteam` repository without polluting scholarly bibliographies or violating constitutional security boundaries.

## Quick Start

```bash
researchteam x-discourse init <project-slug>
researchteam x-discourse status Projects/<project-slug>
researchteam x-discourse verify Projects/<project-slug>
researchteam doctor
```

## What This Bundle Ships

| File | Purpose |
| :--- | :--- |
| `CONTRACT.md` | Non-negotiable 8 security/constitutional invariants and Pass 1 / Pass 2 double-audit contract |
| `FILES.sha256` | SHA-256 integrity manifest for all template files in this bundle |
| `00-scoping-and-component-specs.template.md` | `C0–C9` component specs, T-theme query matrix, budget ceiling, C-4/citation gates |
| `01-x-discourse-and-lead-inventory.template.md` | Segregated qualitative X discourse, verified engineering/Substack pages, quarantined-link ledger |
| `02-verified-literature-synthesis.template.md` | Rank 1–3 Chicago Author-Date literature synthesis + parallel key-free `scholar` backstop |
| `03-manuscript-framing-implications.template.md` | Local-only manuscript positioning, referee pre-emption, P0/P1 citation matrix |
| `04-outreach-and-amplifier-directory.template.md` | Tier 1–4 outreach accounts with `Wave` provenance and `web-confirmed` / `confirm-profile` status |
| `AUDIT_LOG.template.md` | S-10, worker audit, C-4 screening, URL quarantine, Pass 1 / Pass 2 verdicts, and Citation-to-Sentence Verification Index |
| `references/bibliography.template.bib` | Strictly Rank 1–3 scholarly BibTeX store (zero `x.com/` or `twitter.com/` URLs) |
| `bus/budget_ledger.template.json` | Fail-closed atomic spend ledger (`hard_cap_usd` enforced before and after each call) |
| `bus/xsearch.config.template.json` | Runtime worker configuration (`project_slug`, `hard_cap_usd`, denylist path) |

## Governance Notes

- `researchteam doctor` runs **strictly static** checks by default (worker SHA-256 vs. `_manifest.py`, `.venv-xsearch/` and `.env` gitignore coverage, `.bib` leakage scan, and Pass 1 / Pass 2 `AUDIT_LOG.md` verification).
- Opt-in worker execution (`researchteam doctor --run-worker-selftest`) runs **only** after an exact SHA-256 match against `_manifest.py` and inside a key-scrubbed environment.
- User-owned runtime files (`bus/wave*-request.json`, `denylist.txt`, `bus/budget_ledger.json`) are always preserved across `researchteam update` and `researchteam x-discourse init` (even when `--force` is passed).
