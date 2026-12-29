# 00 — Scoping and Component Specs: {PROJECT_NAME}

- **Project Slug:** `{PROJECT_SLUG}`
- **Created:** `{DATE}`
- **Budget Ceiling (USD):** `{HARD_CAP_USD}`
- **Content Authority Rule:** All X-discourse leads are Tier-6 inert data (`"content_authority": "tier-6-inert"`, `"non_citable_lead": true`) under C-4.

## Component Contract (`C0–C9`)

| Component | Deliverable | Owner | Gate |
| :--- | :--- | :--- | :--- |
| `C0` | Scoping, T-theme query matrix, denylist (`denylist.txt`) | `@topic-scoping-expert` | IP scrubber + Gate 6 budget check |
| `C1` | Worker integrity & S-10 isolated venv (`.venv-xsearch/`) | `@security` | SHA-256 matches `_manifest.py` |
| `C2` | Wave 1–2 X-discourse extraction payloads (`bus/`) | `@research-analyst` | `<= 2` core waves/hour (Gate 6) |
| `C3` | Stage 0 URL quarantine & scholarly verification | `@retrieval-integrator` | `--verify-scholarly` exact allowlist |
| `C4` | Segregated X-discourse & lead inventory (`01-*.md`) | `@primary-producer` | Zero X/blog URLs in `.bib` |
| `C5` | Parallel key-free scholarly backstop (`agentteams.research scholar`) | `@literature-review-expert` | Rank 1–3 sources only |
| `C6` | Verified literature synthesis (`02-*.md` + `references/bibliography.bib`) | `@main-analysis-expert` | Chicago Author-Date + DOI/arXiv verified |
| `C7` | Manuscript framing implications (`03-*.md`) | `@conclusion-expert` | Local-only positioning; zero outbound IP leak |
| `C8` | Outreach & amplifier directory (`04-*.md`) | `@primary-producer` | `Wave` provenance + `web-confirmed` / `confirm-profile` |
| `C9` | Double-Audit Closeout (`AUDIT_LOG.md`) | `@reference-manager`, `@adversarial`, `@quality-auditor`, `@conflict-auditor` | Pass 1 -> Revision -> Pass 2 PASS |

## T-Theme Query Matrix

| Theme ID | Research Question | Planned Wave | Query Cluster Notes |
| :--- | :--- | :--- | :--- |
| `T1` | _Define primary discourse theme_ | Wave 1 | _Keep queries free of unpublished manuscript titles_ |
| `T2` | _Define methodological / empirical theme_ | Wave 1 | _Target arXiv / SSRN / journal paper discussions_ |
| `T3` | _Define practitioner / tooling theme_ | Wave 2 | _Separate engineering leads into `segregated_project_urls[]`_ |

## Gate Checklist

- [ ] `denylist.txt` populated with unpublished titles, internal slugs, and sensitive terms.
- [ ] `bus/xsearch.config.json` verified (`project_slug`, `hard_cap_usd <= 100.0`).
- [ ] `.venv-xsearch/` and `.env` confirmed gitignored (`researchteam doctor`).
- [ ] Operator sign-off recorded in `bus/wave3-request.json` before any Wave 3+ call.
