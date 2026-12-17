# Plan: Obsidian Signal Unified Landing Page, CLI/API Explorer & `agentteams` Ecosystem Integration

- **Date:** 2026-12-17
- **Branch:** `feat/obsidian-signal-landing-page`
- **Source Handoffs:**
  - `baseAgent` → `agentteams`: `2026-12-17-obsidian-signal-unified-landing-page-handoff.md`
  - `agentteams` → `researchteam`: `2026-12-17-obsidian-signal-researchteam-landing-handoff.md` (bus id `20261217T170426Z-c6a4b984`)

## Design

Build a unified, interactive **Obsidian Signal** landing page and CLI/Bridge/API Explorer for **`researchteam`**, promoted to `_site/index.html` via an MkDocs `on_post_build` hook while preserving `docs_src/index.md` and every existing Material for MkDocs page, and bidirectionally interconnected with **`agentteams`** (`https://jlcatonjr.github.io/agentteams/`) and **`baseAgent`** (`https://jlcatonjr.github.io/baseAgent/`).

### Key Components
1. **Index Generator (`scripts/build_landing_index.py`)**: Stdlib-only script (supporting `--check`) that extracts `researchteam` metadata, all 18 `docs_src/api-reference/*.md` module pages and their symbols, all CLI subcommands/options from `docs_src/cli-reference.md`, and all bridge commands from `docs_src/bridge-reference.md` into `docs_src/landing/api-cli-index.json`.
2. **MkDocs Promotion Hook (`docs_hooks/promote_landing.py`)**: Copies `_site/landing/index.html` to `_site/index.html` and unlinks `_site/landing/index.html` so relative `./` URLs only resolve from the site root. Registered via `hooks: [docs_hooks/promote_landing.py]` in `mkdocs.yml`.
3. **Unified 5-View Obsidian Signal App (`docs_src/landing/{index.html,runtime.mjs,controller.mjs}`)**:
   - **Design System**: Dark-first pure obsidian (`#050506` / `#0b0b0d`) + WCAG 2.2 AA light mode toggle (`#fafafa` / `#ffffff`), monochrome primary CTAs, warm amber focal accent (`#f59e0b` / `#b45309`), zero external font/CDN requests, dynamic `getComputedStyle` SVG theming.
   - **Bidirectional Interconnection**: Topbar `agentteams ↗` companion pill, Overview `03 // Connected Ecosystem` strip (`ResearchTeam` ↔ `agentteams` ↔ `baseAgent`), deep-link symmetry (`#/overview`, `#/topology`, `#/provenance`, `#/api`, `#/docs`), and cross-links to `agentteams/#/governance` and `agentteams/#/api`.
   - **5 Views**:
     1. `Overview (#/overview)`: Hero thesis, pinned `v1.6.2` install bar, Live Two-Layer Ownership Proof, Shared Live Scholarly Workflow Stage, 3-Property Bento, Honest Ceiling, 4-Audience Switcher, and Connected Ecosystem strip.
     2. `Workflow & Layers (#/topology)`: Interactive Research Pipeline & Layer Ownership Simulator across 4 archetypes (*Empirical Study*, *Literature Review*, *Derived-Repo Autosync CI*, *Referee Audit*), update mode selector, stage stepping, Read-Only Role/Ownership Inspector, and accessible `<details class="table-twin">` matrix.
     3. `Update & Provenance (#/provenance)`: Two-Layer Update & `toolchain.lock` Sandbox toggling signed tag verification, frozen fence drift, local customizations, `--dry-run`, `--yes`, `--accept-upstream`, and `--no-codex`, with deep-link to `agentteams/#/governance`.
     4. `CLI & API (#/api)`: Unified searchable browser over `api-cli-index.json` (CLI subcommands, Bridge commands, and all 18 API modules) with group filter, kind checkboxes, Reset, GitHub source links, and cross-link to `agentteams/#/api`.
     5. `Guides & Ecosystem (#/docs)`: Getting Started & Two-Layer Architecture card, `agentteams` Layer-1 Companion card, and 3-column docs directory.
   - **Accessibility**: Full ARIA combobox (`⌘K` / `/`), WCAG 1.4.13 hoverable `<dfn>` tooltips with `Escape` dismissal, `prefers-reduced-motion: reduce`, `0px` horizontal overflow at `390px`.
4. **Build Script & CI (`scripts/build_docs_site.sh`, `.github/workflows/docs.yml`)**: Location-agnostic build script and updated `docs.yml` trigger/check paths.
5. **Regression Tests (`tests/test_landing_index.py`)**: Verifies `--check` index freshness, `promote_landing` promotion + unlink behavior, `<dfn>` glossary completeness, and public-site exposure (0 local paths, 0 secrets).

## Steps

1. Write formal plan (`plans/2026-W51/obsidian-signal-landing-page.plan.md`) and steps CSV (`plans/2026-W51/obsidian-signal-landing-page.steps.csv`).
2. Implement `scripts/build_landing_index.py`, `docs_hooks/promote_landing.py`, and generate `docs_src/landing/api-cli-index.json`.
3. Author `docs_src/landing/index.html`, `docs_src/landing/runtime.mjs`, and `docs_src/landing/controller.mjs` implementing all 5 views, Obsidian Signal tokens, WCAG 2.2 AA interactions, and bidirectional `agentteams` integration.
4. Register `hooks` in `mkdocs.yml`, add `scripts/build_docs_site.sh`, and update `.github/workflows/docs.yml` to verify index freshness and promote-landing output.
5. Add `tests/test_landing_index.py`, run pytest, run `mkdocs build --strict`, run static link/exposure/snippet audits, and execute Playwright E2E + high-DPI screenshot validation over HTTP.
6. Visually inspect captured screenshots (desktop dark/light, all 5 views, 390px mobile), fix any defects, update plan statuses, and prepare closeout summary.

## Acceptance

- `python3 scripts/build_landing_index.py --check` exits 0 and indexes all 18 API reference modules, CLI commands, and Bridge commands.
- `mkdocs build --strict --site-dir _site` succeeds with zero warnings; `_site/index.html` serves the Obsidian Signal landing page and `_site/landing/index.html` does not exist.
- Every `./` `href`, generated API/CLI doc link, and `<dfn data-term="...">` glossary term resolves cleanly in `_site/`.
- `pytest tests/test_landing_index.py` passes; public-site exposure scan finds 0 local home paths, 0 private names, and 0 secrets in `_site/`.
- Playwright E2E over local HTTP asserts 0 console errors, 0 uncaught page errors, 0 failed requests, 0 external network requests, `0px` horizontal overflow at `390px`, working `⌘K` / `/` combobox, hoverable `<dfn>` tooltips, dark/light toggle, and all 5 views verified via screenshot inspection.
