# `x-discourse` — ResearchTeam

Implementation of `researchteam x-discourse`: governed project-local X-discourse and literature-discovery review
workspaces, static-first governance checks, and the mandatory 4-stage Double-Audit Protocol. The contract is fixed
in `templates/x-discourse-review/CONTRACT.md`.

> *Source: `researchteam/x_discourse/core.py`, `researchteam/x_discourse/_cmd.py`, `researchteam/x_discourse/__init__.py`*

> **Stability.** The supported interface is the `researchteam x-discourse` command ([CLI reference](../cli-reference.md#x-discourse))
> and `researchteam doctor` ([CLI reference](../cli-reference.md#doctor)). The functions below are documented for
> contributors and may change between releases.

---

## 4-Stage Double-Audit Protocol

Every X-discourse review workspace enforces citation segregation (Constitutional Rule 5 — strictly Rank 1–3 scholarly
sources in `references/bibliography.bib`; zero `x.com/`, `twitter.com/`, `t.co/`, blog, or repo URLs) and a mandatory
4-stage audit gate recorded in `AUDIT_LOG.md`:

1. **Stage 0 — Mechanical Quarantine (`--verify-scholarly`):** Partitions leads into `verified_primary_sources[]`,
   `segregated_project_urls[]`, and `quarantined_urls[]` under exact host allowlists with `follow_redirects=False`
   and C-4 `"content_authority": "tier-6-inert"` / `"non_citable_lead": true` framing.
2. **Pass 1 Audit (`@reference-manager` + `@adversarial`):** Verifies Rank 1–3 citation segregation and `web-confirmed`
   vs. `confirm-profile` handle status in `04-outreach-and-amplifier-directory.md`.
3. **Revision Pass:** Resolves all Pass 1 findings and populates the verbatim Citation-to-Sentence Verification Index
   in `AUDIT_LOG.md`.
4. **Pass 2 Audit (`@quality-auditor` + `@conflict-auditor`):** Verifies resolution of every Pass 1 finding and records
   both `**Status:** PASS` and `**Final Closeout Verdict:** PASS`.

---

## `core`: workspace lifecycle, static checks and opt-in selftest

| Name | Behaviour |
|------|-----------|
| `PROJECT_SLUG_RE` | Compiled regex `^[a-z0-9][a-z0-9_-]{0,63}$` for project slugs. |
| `validate_project_slug(slug) -> str` | Fail-closed slug validation; raises `XDiscourseError` on invalid input. |
| `validate_project_name(name) -> str` | Rejects multiline, empty, or non-printable display names to prevent heading/BibTeX injection. |
| `validate_hard_cap_usd(cap) -> float` | Validates `hard_cap_usd` as a finite float strictly in `(0, 100.0]`. |
| `sha256_file(path) -> str` | Streaming lowercase hex SHA-256 of a file. |
| `resolve_template_dir(repo_root) -> Path` | Locates `templates/x-discourse-review/` containing `CONTRACT.md`. |
| `resolve_worker_source(explicit_path) -> Path \| None` | Locates upstream `agentteams/data/x-discourse-worker.py`. |
| `init_workspace(...) -> dict` | Materializes `templates/x-discourse-review/`, copies integrity-pinned `scripts/grok_x_worker.py` (refusing SHA-256 mismatch and symlinks), and preserves user-owned `denylist.txt` and `bus/budget_ledger.json`. |
| `check_worker_integrity(worker_path, expected_sha256) -> tuple[str, str]` | Static SHA-256 check returning `("ok" \| "missing" \| "unpinned" \| "drift", actual)`. |
| `check_bib_leakage(bib_path) -> list[str]` | Scans `references/bibliography.bib` for `x.com`, `twitter.com`, `t.co`, and mirror URLs (collapsing BibTeX bracing/line wraps while avoiding false positives on unrelated domains). |
| `check_workspace_leaks(workspace) -> list[str]` | Statically scans workspace files for `XAI_API_KEY` assignments and machine-local home paths. |
| `check_audit_log(audit_log_path) -> dict` | Verifies distinct Pass 1 and Pass 2 sections (stripping fenced code blocks) and checks both `Status` and `Final Closeout Verdict` without masking `FAIL`. |
| `discover_x_discourse_workspaces(root) -> list[Path]` | Statically discovers workspaces containing `bus/xsearch.config.json` or `bus/x-discourse-provenance.json`. |
| `scrub_env(env) -> dict[str, str]` | Minimal allowlist (`PATH`, `LANG`, `LC_*`, `TMPDIR`/`TEMP`/`TMP`, `SYSTEMROOT`/`WINDIR`) stripping all API keys, tokens, and loader/Python injection variables. |
| `run_worker_selftest(worker_path, ...) -> tuple[bool, str]` | Opt-in only: refuses unless worker SHA-256 matches `_manifest.X_DISCOURSE_WORKER_SHA256` exactly, then runs `python -B -I <worker> --self-test` in `scrub_env()`. |
| `verify_workspace(workspace, ...) -> dict` | Static governance and double-audit verification for one workspace. |
| `XDiscourseError` | Fail-closed validation or governance refusal; `_cmd` prints it and exits `2`. |

## `_cmd`: the command layer

| Name | Behaviour |
|------|-----------|
| `add_parser(sub) -> None` | Adds `x-discourse` (`init`, `verify`, `status`) to the CLI parser. |
| `main(args) -> int` | Dispatches a parsed `x-discourse` command (`0` ok, `1` verification finding, `2` refusal/usage error). |

---

## See Also

- [CLI reference — `x-discourse`](../cli-reference.md#x-discourse)
- [CLI reference — `doctor`](../cli-reference.md#doctor)
- [`_manifest`](manifest.md) (`X_DISCOURSE_WORKER_RELPATH`, `X_DISCOURSE_WORKER_SHA256`)
