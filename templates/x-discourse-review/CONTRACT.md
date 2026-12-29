# X-Discourse Review Contract (`v1`)

This contract defines the mandatory security, provenance, and audit invariants for every workspace materialized by `researchteam x-discourse init <project-slug>`.

## Eight Non-Negotiable Invariants

1. **Zero new base dependencies:** Base `researchteam` and `agentteams` remain dependency-free for X-search; optional worker dependencies live exclusively in an isolated, gitignored project venv (`.venv-xsearch/`).
2. **Narrow POLA tool surface (`CH-26` / C-3):** The worker (`scripts/grok_x_worker.py`) is a non-agentic Python CLI calling `https://api.x.ai/v1/responses` with `tools=[{"type": "x_search"}]` only (zero shell, filesystem, code-execution, or arbitrary HTTP tools). Never dispatch X-search inside a fail-open Grok Build session.
3. **Fail-closed spend & rate bounds (Rule S-9, Gate 6):** Atomic `bus/budget_ledger.json` checked before and after every API call, `max_output_tokens <= 8192`, bounded streaming byte caps, and Gate 6 wave batching (`<= 2` core waves/hour).
4. **Credential & path hygiene (Rules S-1, S-8):** `XAI_API_KEY` read solely from `os.environ` (never logged or serialized); `.venv-xsearch/` and `.env` / `.env.*` / `*.env` gitignored; zero machine-local home paths (`/Users/`, `/home/`).
5. **Fail-closed outbound IP scrubber:** Rejects unpublished project titles/slugs (via `denylist.txt`), numeric p-values, and machine paths (`IP_SCRUB_REJECTED`) prior to any network call.
6. **C-4 Tier-6 inert-data framing & injection scan:** Stamps `"content_authority": "tier-6-inert"` and `"non_citable_lead": true`, validates `$`-anchored canonical status URLs, strips control characters, and scans all returned text fields and HTML titles.
7. **Built-in Stage 0 mechanical quarantine (`--verify-scholarly`):** Uses `follow_redirects=False`, exact host allowlists (`api.x.ai`, `export.arxiv.org`, `api.crossref.org`, and `https://`-only `github.com` / `*.substack.com` / `*.github.io` rejecting userinfo/non-443 ports), percent-encoded CrossRef DOIs, and `X{4,}` placeholder rejection to partition `verified_primary_sources[]`, `segregated_project_urls[]`, and `quarantined_urls[]`.
8. **Citation segregation & Mandatory Double-Audit Gate (Constitutional Rule 5):**
   - X posts, blogs, and repositories stay strictly out of `references/bibliography.bib`.
   - Every review completes **Pass 1** (`@reference-manager` + `@adversarial`, enforcing `web-confirmed` vs. `confirm-profile` handle status) -> **Revision Pass** (with verbatim Citation-to-Sentence Verification Index in `AUDIT_LOG.md`) -> **Pass 2** (`@quality-auditor` + `@conflict-auditor`).

## Static-First Governance

- `researchteam doctor` verifies worker SHA-256 against `researchteam._manifest.X_DISCOURSE_WORKER_SHA256`, `.venv-xsearch/` and `.env` gitignore coverage, `.bib` leakage, and `AUDIT_LOG.md` Pass 1 / Pass 2 sections **without executing any workspace Python**.
- `researchteam doctor --run-worker-selftest` is opt-in, refuses to run on any SHA-256 mismatch (`DRIFT`), and strips all API keys/tokens/secrets from the subprocess environment before invoking `--self-test`.
