# Changelog

researchteam follows SemVer. The version comes from signed git release tags (setuptools-scm): `v1.0.0-rc.1`
builds `1.0.0rc1`, and `v1.0.0` builds `1.0.0`. See `docs/release-policy.md`.

## Unreleased

## 1.7.7 (tag `v1.7.7`, on `release/1.7`)

Patch release of the 1.7 line (following `v1.7.6`): pins `agentteams` `v1.7.12` (`229dcf46`) and re-renders all six
agent surfaces explicitly under `agentteams 1.7.12` (bringing `v1.7.10` sandboxed `secure-auto` & `DeterministicSecurityGate`,
`v1.7.11` `message_bus` governance/`Verdict` & Explorer section tabs, and `v1.7.12` Google Antigravity `ask_question`
interactive picker binding restricted to `orchestrator` / `mainAgent: true`, `interop_grant_check` hardening,
`operator-decision.reference.md` Antigravity row, `agentteams-onboard` alignment, and Gemini/Antigravity docs).

### chore (agentteams 1.7.12 pin and 6-surface re-render)

- **agentteams 1.7.12 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.9` (`41dbfa69`) to signed tag `v1.7.12` (tag
  object `a929f4b5`, peeled commit `229dcf46`), at `infrastructure-management`'s request
  (`2026-W53-agentteams-v1.7.12-fleet-cascade`, `directive-ef3fb4620c0f46a1`). The three copied term-index core files
  are byte-identical. Pin review: `docs/release/pin-agentteams-v1.7.12.decision-spec.json`.
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`), and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.12` (avoiding `--all-surfaces` duplicate `agents-md` detection in `.agents/`),
  verifying `.agents/agents/orchestrator.md` declares `ask_question` + `mainAgent: true` while all `subagent: true`
  files omit `ask_question`.

## 1.7.6 (tag `v1.7.6`, on `release/1.7`)

Patch release of the 1.7 line (following `v1.7.5`): pins `agentteams` `v1.7.9` (`41dbfa69`) and re-renders all six
agent surfaces explicitly under `agentteams 1.7.9` (bringing M1 Layer 1 `comm_graph` + Dashboard Workflow Overlay, M2
R1–R4 existing-agent discovery & multi-LS GUI routing, M3 VisualKnowledge U1–U6 cascade remediation, and M4 opt-in
Playwright application-tester specialist template).

### chore (agentteams 1.7.9 pin and 6-surface re-render)

- **agentteams 1.7.9 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.8` (`7f56fe62`) to signed tag `v1.7.9` (tag
  object `250db4b3`, peeled commit `41dbfa69`), at `infrastructure-management`'s request
  (`2026-W52-v179-researchteam-v176-build`, `directive-742ba060f76a450d`). The three copied term-index core files are
  byte-identical. Pin review: `docs/release/pin-agentteams-v1.7.9.decision-spec.json`.
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`), and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.9` (avoiding `--all-surfaces` duplicate `agents-md` detection in `.agents/`).

## 1.7.5 (tag `v1.7.5`, on `release/1.7`)

Patch release of the 1.7 line (following `v1.7.4` and including PR #408's Explorer/API Doc Auto-Sync and `v1.7.7`
pin): pins `agentteams` `v1.7.8` (`7f56fe62`) and re-renders all six agent surfaces explicitly under `agentteams 1.7.8`
(bringing `v1.7.7`'s H1–H5 daemon/Mode 2B reliability, default-on coord, `feature_catalog`, `--onboard`, Message Bus
Explorer tab, and unified CI dashboard plus `v1.7.8`'s Zero-Missed-Messages `coord wait` filters, `bus.db` optional
ML-DSA-87 signing fix, and `launchd` `WorkingDirectory=/tmp`).

### chore (agentteams 1.7.8 pin and 6-surface re-render)

- **agentteams 1.7.8 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.7` (`d56f4faa`) / `v1.7.6` (`2e69ac7c`) to signed
  tag `v1.7.8` (tag object `25168ace`, peeled commit `7f56fe62`), at `infrastructure-management`'s request
  (`2026-W51-v178-researchteam-v175-build`, `directive-4b07d2ab961c788f`). The three copied term-index core files are
  byte-identical. Pin review: `docs/release/pin-agentteams-v1.7.8.decision-spec.json`.
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`), and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.8` (avoiding `--all-surfaces` duplicate `agents-md` detection in `.agents/`).

## 1.7.4 (tag `v1.7.4`, on `release/1.7`)

Patch release of the 1.7 line (following `v1.7.3`, which was tagged at `46f7085` alongside `v1.7.2`): pins `agentteams`
`v1.7.6` (`2e69ac7c`) and re-renders all six agent surfaces explicitly under `agentteams 1.7.6` (bringing F1 default
detached ML-DSA-87 signing, F2 D2/D3/Mode 2B daemon wiring, F3 macOS `/etc/ssl/cert.pem` CA fallback eliminating
`Python.framework` `SSL: CERTIFICATE_VERIFY_FAILED`, live-soak A–C, and G1–G5 + G3b full cross-repo auto-reception).

### chore (agentteams 1.7.6 pin and 6-surface re-render)

- **agentteams 1.7.6 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.4` (`c91554f0`) to signed tag `v1.7.6` (tag object
  `6f64589b`, peeled commit `2e69ac7c`), at `infrastructure-management`'s request (`2026-W51-v176-fleet-pin-cascade`).
  The three copied term-index core files are byte-identical. Pin review:
  `docs/release/pin-agentteams-v1.7.6.decision-spec.json`.
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`), and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.6` (avoiding `--all-surfaces` duplicate `agents-md` detection in `.agents/`).

## 1.7.2 (tag `v1.7.2`, on `release/1.7`)

Patch release of the 1.7 line: pins `agentteams` `v1.7.4` (`c91554f0`), commits the Gate 1 `agentteams-coord` configs
(`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/agentteams-coord.json`), and re-renders all six agent surfaces
explicitly under `agentteams 1.7.4` (bringing D1–D3C safe cross-repo reception & routing, 6-gate operator-gated handoff,
framework-agnostic Mode 2B OS-sandboxed worker, and `v1.7.3`'s surface-aware directive paths).

### chore (agentteams 1.7.4 pin, Gate 1 coord configs, and 6-surface re-render)

- **agentteams 1.7.4 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.2` (`38081d12`) to signed tag `v1.7.4` (tag object
  `b06d969d`, peeled commit `c91554f0`), at `infrastructure-management`'s request (`2026-W51-fleet-d1-d3-v174-cascade`).
  Pin review: `docs/release/pin-agentteams-v1.7.4.decision-spec.json`.
- **Gate 1 coord configs.** Committed `.mcp.json`, `.agents/mcp_config.json`, and `.github/hooks/agentteams-coord.json`
  (with portable `$HOME` path).
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`), and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.4`.

## 1.7.1 (tag `v1.7.1`, on `release/1.7`)

Patch release of the 1.7 line: pins `agentteams` `v1.7.2` (`38081d12`), re-renders all six agent surfaces explicitly
under it (bringing PQ-HPKE + ML-DSA-87 message-bus E2EE and Invariants I-1 & I-2 message-agent sandboxing / narrowed
read-only `@repo-liaison`), and locks Codex `@repo-liaison` role-gate confinement into `tests/test_hub_protections.py`.

### chore (agentteams 1.7.2 pin and 6-surface re-render)

- **agentteams 1.7.2 pin.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md`, and
  `tests/test_term_core_pin.py` move within the 1.7 line from `v1.7.1` (`02102ddd`) to signed tag `v1.7.2` (tag object
  `93a6a8c5`, peeled commit `38081d12`), at `infrastructure-management`'s request (`2026-W51-v172-waterfall-cascade`).
  The three copied term-index core files are byte-identical. Pin review:
  `docs/release/pin-agentteams-v1.7.2.decision-spec.json`.
- **Explicit 6-surface re-render & R1 `@repo-liaison` narrowing.** Re-rendered `.github/agents` (`copilot-vscode`),
  `.claude/agents` (`claude`), `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`),
  and `.grok/agents` (`grok`) explicitly under `agentteams` `1.7.2` (avoiding `--all-surfaces` duplicate `agents-md`
  detection in `.agents/`). `@repo-liaison` is narrowed to read-only + bounded single-team messaging across all six
  surfaces, and `repo-liaison` is moved to `CODEX_AGENTS_WITH_THE_LIST` in `tests/test_hub_protections.py`.

## 1.7.0 (tag `v1.7.0`, on `release/1.7`)

First release of the 1.7 line: researchteam 1.7.0 pins `agentteams` `v1.7.1`, re-renders all six agent surfaces under
it, ships the Obsidian Signal unified landing page and CLI/API explorer, hardens `update` and `doctor` grant/keep
checks, and expands the survey toolkit (`survey-new`, `survey_validate` in bridge `validate`, `survey-packets --parts`
and `--adjudicate`, `survey-queryplan` 4 GiB corpus cap, and `survey-review --with-errors`).

### chore (agentteams 1.7.1, the 1.7 line, and 6-surface re-render)

- **agentteams 1.7.1 and the 1.7 line.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md` and
  `tests/test_term_core_pin.py` move from `v1.6.1` (`d1d0d79c`) to signed tag `v1.7.1` (tag object `d6a26e62`, peeled
  commit `02102ddd`), at `infrastructure-management`'s request (`fleet-v170-rollout`) and operator approval to pivot
  directly to final `v1.7.1`. Superseded PR #396 (`v1.6.2`) is closed without merging; `v1.7.1` includes the fix for
  GHSA-f53f-mvp6-6vjx (`>= 1.2.0, <= 1.6.2`: HALTs and signed governance missed for Antigravity, `agents-md` and `wasm`
  team directories) plus Option A local CI, minimized main/release cloud CI, coord auto-spawn, and scoped
  `auto_merge_on_green_ci`. The three copied term-index core files are byte-identical. Line and pin specs:
  `docs/release/release-line-agentteams-1.7.decision-spec.json` and
  `docs/release/pin-agentteams-v1.7.1.decision-spec.json`. `release/1.6` stays open for `v1.6.N` backports.
- **Explicit 6-surface re-render.** Re-rendered `.github/agents` (`copilot-vscode`), `.claude/agents` (`claude`),
  `.agents/agents` (`antigravity`), `.goose/recipes` (`goose`), `.codex/agents` (`codex`) and `.grok/agents` (`grok`)
  explicitly under `agentteams` `1.7.1` (avoiding `--all-surfaces` duplicate `agents-md` detection in `.agents/`),
  preserving canonical hub write protections, Goose tool limits, and Codex role-gate read-only confinement.

### feat (docs: Obsidian Signal unified landing page, CLI/API explorer and ecosystem integration; PR #399)

- **Unified landing page (`docs_src/landing/`, `docs_hooks/promote_landing.py`, `scripts/build_landing_index.py`).**
  Five-view interactive Obsidian Signal documentation root (`Overview`, `Workflow & Layers`, `Update & Provenance`,
  `CLI & API`, `Guides & Ecosystem`) with searchable index of all 18 API reference modules, CLI subcommands and bridge
  commands (`docs_src/landing/api-cli-index.json`), zero external network requests, WCAG 2.2 AA dark/light modes, and
  bidirectional deep-links with `agentteams` and `baseAgent`.

### feat (survey toolkit: a review page for a study that still has errors; PR #394)

- **`survey-review --with-errors`** writes the page although row checks fail, marked unfinished, with the open errors at
  the top and on the records they concern. Without the option nothing changes: a failed check refuses. Contract rule
  1.2 excepts this option (operator ruling).

### change (survey toolkit: `survey-queryplan` reads up to 4 GiB)

- **The total of text and works files one run may read is 4 GiB**, up from 1 GiB, at a derived repository's request: its
  store holds 1.5 GiB. Files are read one at a time, so memory does not grow with the total. The time limit stays
  3600 seconds; a large store may need `--time-limit`.
- **`survey-validate` notes a store over the limit** when the study has a JSON query plan. It is a note, not an error.

### feat (survey toolkit: studies checked in `validate`, split packets, an adjudicator's packet)

- **The bridge's `validate` checks survey studies**: `survey_validate = first-study, second-study` in `.researchteam`
  lists them. `survey-validate` errors fail it; gate states are printed and never do. Opt-in: without the setting
  nothing is checked. The output says how many were checked and names any study not listed. A repository that already
  runs `validate` in CI needs no workflow change. New module `scripts/survey/survey_ci.py`.
- **`survey-packets --parts N`** splits a packet that is too large for one prompt.
- **`survey-packets --adjudicate`** builds the adjudicator's packet: the outcomes on which the passes disagree, with
  both readings, without the coder, and every evidence row they cite. `--with-missing` adds those only one pass has
  coded. It shows codes, so it is refused in a folder that holds coding packets, and the reverse.
- `survey_validate.py`, `survey_status.py` and `survey_ci.py` are now security-relevant for `layer2_keep`.

### feat (survey toolkit: `survey-new` starts a study)

- **`survey-new <project> --unit passage|work|author --ledger <folder>`** writes a draft `study.json` that
  `survey-validate` passes as written, and the folders it names. It needs an existing sign-off ledger, writes nothing
  in it, and never overwrites a file.
- **Contract, section 8:** researchteam will ship the survey agents as managed files; `agentteams` does not render them
  from the brief (operator ruling, 2026-12-16). No agent is shipped yet.

### update and doctor (`layer2_keep` warns on security-relevant files; issue #370)

- **`researchteam update` and `researchteam doctor` warn when `layer2_keep` holds a security-relevant file**, such as
  `scripts/sign_security_decision.py`, the `scripts/term-index-core/` set or an agent file. A kept file also misses
  upstream's security fixes. The warning blocks nothing. `doctor` used to report these entries as OK.
- **A `layer2_keep` entry that names the `.claude` or `.goose` copy of an agent** now stops the Notes sync into that
  copy. Before, only the `.github` path was matched, and the entry was reported as ignored.
- **A `layer2_keep` entry with a control or other non-printable character is refused**, like any malformed entry. In
  `doctor` it could have erased a warning from the terminal.

### fix (update: widened grants, term-index core backup; issue #370)

- **The check for widened grants fails closed.** Under `--yes`, `update` keeps an agent file whose upstream front matter
  grants more than the local copy. The check read only `tools` and `agents` written as inline lists, and handoffs. Now
  every front-matter change counts, `hooks` and `mcp-servers` included, except descriptive keys and names taken off a
  grant; so does front matter that YAML readers may take differently. A dropped `tools` or `agents` line counts, because it lifts the limit. The check also covers `overwrite` files
  such as `.claude/skills/referee-lookup/SKILL.md`. It does not look at a file's body.
- **Updating from before 1.5.0:** that release dropped the `agents` limit of the interpretation advisor, so
  `update --yes` now keeps the older advisor. Run `researchteam update` without `--yes` to review and take it.
- **Replaced `scripts/term-index-core/` files are backed up** under `tmp/researchteam-backups/`, as exact bytes.
- **A locked commit that upstream does not have** is reported as not verified. Before, the message could say "customised
  locally". The file was kept either way.

## 1.6.2 (tag `v1.6.2`, on `release/1.6`)

Third release of the 1.6 line: `researchteam update` recognises unmodified files by released version, and the survey
toolkit gains `survey-basis`, `survey-review` and `survey-sweep`. The agentteams pin stays at 1.6.1.

### fix (update: unmodified layer-2 files recognised by released version; PRs #375 and #379)

- **No more false "customised locally" reports.** `researchteam update` compared a managed file only with upstream at
  the commit in `toolchain.lock`. It kept unmodified files, silently stale under `--yes`, when the lock already named
  the target version or was older than the installed files. A file that does not match there is now compared with the
  final releases no later than the target, newest first; a match means it is not customised, and `update` prints the
  release that matched. This applies to `overwrite` and `above-notes` files and to the Notes sync. For `above-notes`
  files, widened grants are still refused under `--yes`.
- **Every replaced `overwrite` file is backed up** under `tmp/researchteam-backups/`, a match at the locked commit
  included, except the pinned `scripts/term-index-core/` set. Before, only files taken with `--accept-upstream`, and
  customised or unverified files approved at the prompt, were.
- **A file held at an earlier release is now updated.** List it in `brief.json` `layer2_keep` to hold it.
- **Still kept, as "not verified":** a file that matches nothing when a release or the release list cannot be fetched,
  when the target is neither `main` nor a release, or when `toolchain.lock` pins a fork of researchteam. The commit of
  such a lock was compared before, so a file from a fork could count as unmodified.
- **Backups keep the first copy of a run.** The Notes sync no longer overwrites the backup that the layer-2 pass made of
  the same file.

### feat (survey toolkit: `survey-basis`, `survey-review` and `survey-sweep`)

- **`survey-basis`** (S10c, PR #374): counts an outcome's counted evidence rows by basis and lists each reporter of a
  `reported` row with its share of all counted rows. `--max-share` warns about a dominant reporter; there is no default.
- **`survey-review`** (S10d, PR #377): builds one self-contained HTML page of a study's open or ruled items from an
  items file, with the evidence rows and bibliography entries each item points to. The page is a reading aid and records no ruling.
- **`survey-sweep`** (S10e, PR #381): a blind second reading of chosen evidence rows. `--prepare` writes inputs that hold no
  code, coder or note, and a key in another folder; `--record` writes each reader's readings to a new file and never
  over another; `--compare` sets them beside the final codes. `--record` and `--compare` refuse files that are
  out of date (rule 4.6; a draft study reports them). It changes no code.
- **`survey-basis --out`** says what is wrong with a path it refuses, in `survey-review`'s words.
- **`scripts/bibtex_chicago.py`** is now synced to derived repositories, because `survey-review` reads the bibliography
  with it.
- Contract version 1 is unchanged.

### fix (survey-review follow-ups, issue #376 items 1 to 4; PR #378)

- **`scripts/bibtex_chicago.py`** refuses a `.bib` file whose `@string` abbreviations add more than 5,000,000 characters
  in all. An abbreviation built from itself could use up the memory. The file's hash in
  `templates/bibliography-explorer/FILES.sha256` changes: a project that vendors the explorer takes both files together.
- **`survey-review`** stops when all the patterns of one page have run for 300 seconds together. The limit of 30 seconds
  for each pattern stays.
- **`survey_plan_launch.launch`** stops its child process on every way out, not only at the time limit.
- The docs say that a review page keeps choices in the browser's `localStorage`.

## 1.6.1 (tag `v1.6.1`, on `release/1.6`)

Second release of the 1.6 line: researchteam 1.6.1 pins agentteams 1.6.1, keeps locally customised layer-2 files, and
ships bibliography explorer contract 1.3.

### chore (agentteams 1.6.1, and agent files re-rendered under it)

- **agentteams 1.6.1.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `docs/term-index-protocol.md` and
  `tests/test_term_core_pin.py` move from `v1.6.0` (`87735369`) to signed tag `v1.6.1` (tag object `792491ac`,
  peeled commit `d1d0d79c`), at `infrastructure-management`'s request (`2026-W51-researchteam-v1-6-1`). The three
  copied term-index core files are byte-identical. Unsigned review spec:
  `docs/release/pin-agentteams-v1.6.1.decision-spec.json`.
- **Re-render.** `researchteam update --layer1-only --yes` re-rendered the agent surfaces under `agentteams` `1.6.1`.
  `1.6.1` ships the GHSA-47vp-rmfr-xpq9 hardening preservation (`#760`) and F9 (`#773`), so `.goose/sandbox.sb`,
  `.claude/settings.hooks.example.json`, `.goose/recipes/team-builder.yaml` and `.codex/agents/security.toml` are
  preserved without manual restoration. Rendered Codex agents with `write_policy: "orchestrator-only"` now carry the
  role-gate `agentteams_readfs` restriction (`### Reading on Codex (role gate)`); `tests/test_hub_protections.py`
  guards both role-gate and legacy bespoke/unrendered read-only agents.

### update (preserve customised layer-2 files and `layer2_keep`)

- **Customised managed files are kept by default.** During `researchteam update`, default (`overwrite`) layer-2 managed
  files whose local contents differ from upstream at the repository's pinned `researchteam` commit (or whose pinned
  commit cannot be verified) are now kept unchanged under `--yes` and `--dry-run` instead of being silently
  overwritten. Interactive `researchteam update` prompts `[y/N]` with a diff; `--accept-upstream <path>` now covers
  these files too and backs up the local copy under `tmp/researchteam-backups/` before replacing it. Reported by
  `infrastructure-management` after Wave 2 (`v1.6.0`) overwrote `baseAgent`'s `scripts/sign_security_decision.py`.
- **Per-repo keep list (`brief.json` `layer2_keep`).** A repository can list repo-relative managed file paths in
  `brief.json` under `"layer2_keep"` (for example `["scripts/sign_security_decision.py"]`) to exclude them from layer-2
  syncing permanently (checked before fetching; also skips `scripts/term-index-core/` and `researchteam:notes` on kept
  files). Malformed values fail closed; `researchteam doctor` reports `layer2_keep` status.

### docs (survey toolkit: three command specifications)

- **`survey-basis`, `survey-review` and `survey-sweep`** (S10a and S10b; operator rulings of 2026-12-15): specifications
  in `docs/design/survey-basis-tally.design-note.md`, `survey-review-page.design-note.md` and
  `survey-reread-sweep.design-note.md`, generalising OrthodoxLLM's one-off tools. Not yet built; contract version 1 is
  unchanged.

### explorer (contract 1.3: passage browser and codebook display)

- **Bibliography explorer contract 1.3** (operator rulings D1 to D4, 2026-12-15;
  `docs/design/survey-explorer-contract-1.3.design-note.md`). Two new optional inputs: `passage_attributes.csv`
  (`passage_id, key, value`, with `vocab.passage_attributes` in `explorer.json`), written to each passage as
  `attributes`, and `codebook.json`, written to the file as `codebook`. The exporter checks both and, when a
  codebook is given, refuses a code whose outcome does not hold its `value_label`; it writes `schema_version` `1.3`.
  A 1.2 input exports unchanged apart from the version. The component adds a Passages view (filters by attribution,
  counted, each passage attribute and period; 200 to a page) and a Codebook view, with codes on a person's page
  linked to their level, and now refuses a file newer than 1.3. The example and `FILES.sha256` are updated.
- **`survey-explorer`** writes `codebook.json` from `study.json` in every run (a codebook file by path and SHA-256,
  never its text) and `passage_attributes.csv` beside `passages.csv` when `explorer.json` declares
  `vocab.passage_attributes` as the study's `LevelSet`s (`docs/survey-toolkit.md` 9.2).
- **Explorer browser test** (D4 B; operator ruling of 2026-12-15: the runner's own Chrome, no new package):
  `templates/bibliography-explorer/tests/browser.test.mjs` drives headless Chrome over the DevTools protocol with Node's
  built-in WebSocket, checks the example's views, filters, pages, focus, keyboard and 390 px layout, and writes
  screenshots at 390 and 1280 px. CI checks for Chrome and Node 22 or later in the existing test step, so the test
  never skips there; no artifact is uploaded.

## 1.6.0 (tag `v1.6.0`, on `release/1.6`)

First release of the 1.6 line (`docs/release-policy.md`, "The 1.6 line"): researchteam 1.6 pins agentteams 1.6.

### chore (agentteams 1.6.0, and agent files re-rendered under it)

- **agentteams 1.6.0.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref` and `scripts/term-index-core/PINNED.json` move from `v1.5.6` (`3347acb3`) to signed
  tag `v1.6.0` (tag object `3c55abbf`, peeled commit `87735369`), at infrastructure-management's request (Wave 1). The
  three copied term-index core files are byte-identical. Unsigned review spec:
  `docs/release/pin-agentteams-v1.6.0.decision-spec.json`.
- **Re-render.** `researchteam update --layer1-only` re-rendered `.github`, `.claude`, `.goose`, `AGENTS.md` and the
  instruction files under 1.6.0 (reworded fenced sections; the Goose orchestrator now lists the pandoc recipe). The
  1.6.0 render still drops project hardening (draft advisory GHSA-47vp-rmfr-xpq9; the Goose/Claude half of the fix is
  not in 1.6.0), so `.codex/`, `.goose/sandbox.sb`, `.claude/settings.hooks.example.json` and
  `.goose/recipes/team-builder.yaml` are kept from main, and `tests/test_hub_protections.py` passes.
  `.grok` (1.4.3) and `.agents` and `.agentteams/canonical` (1.4.1) are not rendered by `update`'s merge and keep their
  build logs; `researchteam doctor` reports the mixed versions. Line decision:
  `docs/release/release-line-agentteams-1.6.decision-spec.json` (PR #360).

### survey (an author study's frame, contract version 2, 13.13)

- A version 2 study whose `unit.kind` is `author` now rolls up, builds a frame and projects to the explorer
  (operator ruling, 2026-12-15; `docs/design/survey-author-study-frame.design-note.md`). The unit is the person:
  `survey-rollup` takes each person's single final code per outcome, `survey-frame` writes one cell per registry
  person (`unit_kind` `person`; period from the person's own `work_date` rows, then `life_dates`), and
  `survey-explorer` writes no `passages.csv`. `--passages` and `--registry` are refused there; the validator refuses
  `unit.attribution`, `unit.passage_attributes`, `unit.rollup_by`, `unit.rollup_types` and `unit.exclude_from_rollup`
  in such a study (`author-unit-key`). Version 1 and `"0"` author studies still refuse. The tools' own choices are in
  `docs/survey-toolkit.md` 13.14.

### doctor (agentteams version across agent surfaces)

- `researchteam doctor` compares `agentteams_version` in the `references/build-log.json` of every agent surface present
  (`.github/agents`, `.claude/agents`, `.agents/agents`, `.goose/recipes`, `.codex/agents`, `.grok/agents`,
  `.agentteams/canonical`) and warns when they differ, naming each version and its surfaces. Frozen surfaces are listed
  apart and not compared, and interop projection logs (`origin: "interop"`) are skipped. Informational: it never fails doctor. Requested by infrastructure-management after a fleet
  survey found mixed versions in 17 researchteam-lineage repositories.

### chore (agent files re-rendered under agentteams 1.5.6)

- `researchteam update --layer1-only` (`agentteams --update --merge`) re-renders the generated agent files of every
  surface (`.github`, `.claude`, `.codex`, `.goose`, `AGENTS.md`, `.goosehints`, `.github/copilot-instructions.md`)
  under the v1.5.6 pin; `--doctor`'s three "out of date" failures clear.
- The `## Project-Specific Notes` region of `.github/agents/orchestrator.agent.md` and `security.agent.md` moves to
  just before each body's first `AGENTTEAMS` fence, so Copilot's 30,000-character truncation no longer drops it.
- `docs/release/pin-agentteams-v1.5.6.decision-spec.json` records the post-merge checks C1, C2, C4 and C7 (all pass).
- Kept from `main`, not taken from the render: `.goose/sandbox.sb`, `.claude/settings.hooks.example.json` and
  `.goose/recipes/team-builder.yaml`. The 1.5.6 render dropped the hub protections PR #303 added (write denials for
  `.agentteams` and `.goose/recipes`, the `Edit(/.agentteams/**)` and `Edit(/.claude/agents/**)` denials, and the
  team-builder recipe's tool limits and read-only file extension); `tests/test_hub_protections.py` caught it.
- `.codex/` is kept from `main` as well. The 1.5.6 render dropped the read-only shell command list from 18
  read-only Codex agents and rewrote `@security`'s protected-agent-file list from `.github/agents/*.agent.md` to
  `.codex/agents/*.agent.md`. `--doctor` does not flag `.codex/` as out of date.
- `tests/test_roster_equality.py`: `interpretation-advisor` and `visual-designer` leave the AGENTS.md known-gap list;
  the re-render adds them to its roster.
- Still failing: `AGENTS.md` (37 KB) exceeds Codex's 32 KiB budget; needs an upstream agentteams change.

## 1.5.1 (tag `v1.5.1`, on `release/1.5`)

### security (agentteams 1.5.6)

- **agentteams 1.5.6.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `agentteams` `v1.5.3`
  (`d616ea9e`) to signed tag `v1.5.6` (tag object `3217636f`, peeled commit `3347acb3`). It fixes GHSA-56wg-549p-hvwm
  (signed merge and toolchain authorizations trusted a verify key read from the working copy; affected <= 1.5.5).
  A signed authorization and its verify key now count only once merged to the default branch, and gated verbs refuse
  a linked worktree. This repository already tracks its `opr-2026-11` verify keys on `main`. The three copied
  term-index core files are byte-identical at the new commit. Unsigned review spec:
  `docs/release/pin-agentteams-v1.5.6.decision-spec.json`.

### feat (an append-only S0 manifest archive for survey-queryplan --verify; plan row S2qb)

- `survey-manifest <project> S0` also writes the manifest's exact bytes to
  `<ledger folder>/manifests/S0/sha256-<hash>.json`, created exclusively without following a symbolic link; an
  existing archive file with other bytes refuses the command. No backfill of earlier manifests.
- `survey-queryplan --verify` accepts a round recorded under an earlier S0 manifest when the archived manifest
  hashes to its name, lists the specification and the plan's bytes, its sign-off verifies now (the gate module's
  `verify_signoff`, with the archive file as the request) and no HALT binds the action, the study's S0 scope or the
  gate. Such a round is always labelled "verified under earlier S0 sha256-<hash>" and counts as verified under
  `--strict`. An `UNAVAILABLE` check is "S0 not checked". New contract section 13.12; 13.9 updated.
- CI: `scripts/survey/check_manifest_archive.py` in the `survey sign-off` job fails when a tracked file under a
  `manifests/S0/` folder is modified or deleted relative to `HEAD^1`; the job's checkout now uses
  `fetch-depth: 2`. This touches `.github/workflows/tests.yml` (a PS-2 protected path).

### refactor (survey-queryplan follow-ups from PR #330; plan row S2ql)

- `survey_core.split_flags` now parses the value flags and switches for both `survey-enumerate` and
  `survey-queryplan`, and `survey_enumerate.locate_enumeration` does the shared setup: the study is well formed,
  the enumeration exists, and its log path has no symbolic link. Usage errors, exit codes and messages are
  unchanged.
- Tests: the cap on an oversized works file is now also checked through the real CLI in a subprocess
  (`--verify`, exit 1, `[query-plan-works]`, nothing written). The log and manifest symbolic-link refusals now
  check exit 1 and that no run record or log row is written, instead of the message text.
- CI (`survey-signoff`, the query-plan verify step): the `(project, enumeration id)` listing fails with a clear
  error when a project folder does not match `survey_spec.PROJECT_NAME` or an enumeration id does not match the
  spec's id pattern `^[a-z0-9][a-z0-9_-]*$`. Suggested by `@security` on PR #339. No actions or permissions added.

### ci (survey-queryplan --verify in CI; plan row S2qv)

- `survey-queryplan --verify --strict`: exits 1 when S0 is not checked ("S0 not checked" no longer passes) and
  when a query-plan round is not re-run because it names an earlier plan or corpus; a log with no query-plan
  round still exits 0. Plain `--verify` is unchanged.
- The `survey sign-off` job of `.github/workflows/tests.yml` runs `--verify --strict` for every enumeration with a
  `query_plan` in every `Projects/*/study.json`, where agentteams can read gate S0; a record that no longer
  verifies, or an unreadable specification, fails the build. No new action, no secret; the workflow stays
  `contents: read`. Contract section 13.9's status note and 4.4's text say so.

### fix (survey-fetch hidden text; plan row S2fl)

- `survey-fetch` closes @security's five advisories on PR #329 (contract 13.10 and 13.11). Mis-nested formatting
  elements are modelled as HTML does (the list of active formatting elements, re-creation, a simplified adoption
  agency, end tags that stop at special elements and scope), so visible text after a hidden region is kept and hidden
  text cannot leak. The adoption agency puts a clone of the formatting element inside the furthest block, so
  `<b hidden><div>x</b>LEAK</div>` shows no `LEAK`. Inside `svg`, `display="none"` and `visibility="hidden"` hide, and
  `desc`, `title`, `script` and `style` are dropped; an HTML start tag such as `b` breaks out of `svg`, as in a
  browser. The parse stays linear on hostile pages: the Noah's Ark check scans back only to the last marker, an open
  `p` is found without a scan, and past 10,000 open elements or 20 million scan steps the rest of the page is hidden. `iframe`, `noembed`, `noframes` and `title` text is dropped; `xmp` is kept, as it is rendered; no tag
  inside a raw text element is read as markup on any Python version. A receipt's temporary file is removed on every
  failure path, and one that cannot be removed is reported by name.
- SVG elements stay out of HTML's structures: an SVG `a` or `font` never joins the formatting list (a breakout
  `font` with `color`, `face` or `size` is HTML and does), formatting elements are not re-created inside `svg`, an
  end tag inside `svg` closes the nearest SVG element of that name before it is read as HTML, and a hidden-outright
  element or an SVG integration point (`foreignObject`, `desc`, `title`) keeps an open `p` open, so
  `<p><svg><desc><div>LEAK` shows no `LEAK`. The adoption agency searches the formatting list only after the
  formatting element, and every list walk counts toward the 20 million scan steps.

## 1.5.0 (tag `v1.5.0`, on `release/1.5`)

First release of the researchteam 1.5 line. Pins signed **agentteams `v1.5.3`**
(`d616ea9ef8146d5aa69fa8fa531025316baa041c`), which fixes GHSA-f5r8-788f-39f9 and GHSA-c747-wgxg-pgcw, and carries
everything merged to `main` since `v1.4.2`. Tagged directly, with no release candidate (operator ruling, 2026-12-13).

### security (agentteams 1.5.3)

- **agentteams 1.5.3.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras),
  `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `agentteams` `v1.4.5`
  (`5c2d1ac7`) to signed tag `v1.5.3` (tag object `42821025`, peeled commit `d616ea9e`). It fixes GHSA-f5r8-788f-39f9
  (key retirement not applied to the user verify-key store) and GHSA-c747-wgxg-pgcw (a single-use clearance could be
  reused; a waiver could outlive a retracted HALT). The three copied term-index core files are byte-identical at the
  new commit.

### docs (the agentteams 1.5 line)

- `docs/release-policy.md` gains "The 1.5 line": researchteam 1.5 pins agentteams `v1.5.3`, which fixes
  GHSA-f5r8-788f-39f9 and GHSA-c747-wgxg-pgcw (both affect the previous pin `v1.4.5`). The line decision
  (`docs/release/release-line-agentteams-1.5.decision-spec.json`) is signed by the operator with `opr-2026-11`
  (PR #333); by the operator's ruling of 2026-12-12 it was a precondition of PR #331. The signed-tag check (C1)
  passed on 2026-12-13.

### added (survey toolkit step G, fetch receipts)

- **`survey-fetch`** (new module `scripts/survey/survey_fetch.py`; contract 4.4, 13.10, 13.11; design note
  `docs/design/survey-fetch-receipts.design-note.md`, ruled 2026-12-12, with @security's conditions SN-1 to SN-14):
  writes the fetch receipt of each evidence row that cites one and has none. A dry run without `--network`; with it,
  https/443 only, hosts from the new version 2 field `fetch_hosts` (an allow-list gate S0 must cover, with the
  operator's terms-of-use judgement per host), gate S0 `CLEARED` whatever its `enforce`, address pinning to global
  unicast addresses, same-host redirects only, 10 s/30 s/5 MiB limits, `Accept-Encoding: identity`, robots.txt
  obeyed, `--limit` (default 50, at most 500). A receipt is a new file only, never overwritten; no page is cached.
  `--scan` checks receipts for S-1, S-8 and S-5 patterns before commit (it also runs after every fetch). It is the
  only survey module that imports a network library, and a named clock exemption beside the runner's launcher (rule 1.5).
- Review fixes (@security, code hygiene, 2026-12-12): the 30 s deadline is enforced at the socket on every receive
  and send, so headers, chunk framing and trailers are inside it; a malformed `Location` is `redirect-refused`; a
  charset that is not a text encoding falls back to UTF-8; `::/8` denied; obviously hidden HTML text and `noscript`
  dropped (operator ruling, 2026-12-12; contract 13.10); the allow-list and `--scan` use the strict JSON reader;
  13.11 lists every unruled choice, the proposed limit and `reason` words included.
- `survey-validate` notes (`receipts-covered`) a gate whose `covers` lists a file in the receipts folder (ruling Q5a).
- `scripts/survey/study.schema.json` is regenerated (`fetch_hosts`, version 2 only). Bridge arm `survey-fetch`.
  Tests: `tests/test_survey_fetch.py` (no network: `socket` is patched to raise; fake resolver, opener and clock).
### added (survey toolkit: the query-plan runner)

- **`survey-queryplan`** (new modules `scripts/survey/survey_plan.py`, `scripts/survey/survey_plan_launch.py`,
  `scripts/survey/survey_queryplan.py`; design note `docs/design/survey-query-plan-runner.design-note.md`, ruled
  2026-12-12): runs an enumeration's JSON query plan (format version 1) over the local text store and records the
  round as a run record beside the log and one log row naming the plan, corpus and record hashes. Patterns are a
  checked regular-expression subset (no `*` or `+`, a branch-product cap of 4096) given to `re.compile` only after
  the check. Gate S0 must cover and clear the plan in every study version; the plan's bytes are read once, checked
  against S0's manifest, then parsed. The matching runs in a child process under a wall-clock limit; a killed run
  writes nothing. `--verify` re-runs the plan and compares. Rule ids `query-plan-*`.
- **`survey-enumerate`** accepts a logged `query-plan` round only with its matching run record, and reports
  `exhaustive-corpus` met when such a round names the current plan and corpus (checked for consistency, not
  re-run). A hand-given `query-plan` method is still refused.
- **`docs/survey-toolkit.md`**: 5.4 amended (operator ruling, 2026-12-12) to let the runner count wider-fold hits
  separately; a receipt's `found` stays on the standard fold. 4.4 and section 7 gain status notes; 13.9 lists the
  runner's unruled choices. The clock test names the launcher as an exemption (with `survey_fetch`, above).
- Tests: `tests/test_survey_queryplan.py`, with a second invented study (`tests/fixtures/survey/plan_example/`) that
  has a text store and a JSON plan; the first study's prose plan stays a refusal case.

### added (survey toolkit step G, offline parts)

- **`survey-enumerate`** (new module `scripts/survey/survey_enumerate.py`; contract 4.4, 6.1): reports an
  enumeration's stopping rule from its log, and with `--date` records a round by hand (`--candidates` with
  `--method` or `--closed-list`; needs gate S0). The query-plan runner was held (operator ruling, 2026-12-12) and the
  hold was lifted the same day ("build both in parallel", after its design note merged); see the runner's entry above
  for how `exhaustive-corpus` is now met. Rule ids
  `enumeration-*`. Tests: `tests/test_survey_enumerate.py`.
- **Gate S0 covers a query plan in version 2 only** (operator ruling, 2026-12-12; `docs/survey-toolkit.md` 13.8): in
  a version 2 study the validator requires gate S0 to cover an enumeration's `query_plan` (`not-covered-s0`); version
  0 and 1 studies are checked exactly as before. `scripts/survey/study.schema.json` is regenerated.
- **`survey-packets`** (new module `scripts/survey/survey_packets.py`; contract 6.1, 7, 8): a blind coding packet
  for pass A or B (needs gate S5), JSON Lines named by its own hash. No codes row, note, adjudication, rollup,
  agreement figure or person-level row is ever in it. Rule ids `packets-*`. Tests: `tests/test_survey_packets.py`.
- **`survey-quotecheck`** (new module `scripts/survey/survey_quotecheck.py`; contract 5.4): re-finds each quotation
  at its locus in the local text store or in its fetch receipt's context, offline only; a row with no receipt to read is
  marked as needing one, and in a counted tier of a `draft` or `active` study that is a `quote-not-found` error
  and the run exits 1 (not ruled; the tool's choice: fail closed). It reads the text store through the new module `scripts/survey/survey_corpus.py`
  (rule ids `corpus-*`); the gate check `cleared_bytes` (`gate-bytes`) is used by `survey-packets`.
  **`docs/survey-toolkit.md` 5.4** gains a paragraph: a wider comparison fold used only to decide whether a quotation occurs; rule
  1.10's fold, receipt ids and quotation hashes are unchanged. The long s as a separate comparison fold is the
  operator's ruling (2026-12-12); the ligatures `æ`, `œ` and U+FB00 to U+FB06 are not ruled (the tool's choice).
  Tests: `tests/test_survey_quotecheck.py`.
- Not built in step G's offline parts: the fetcher and the writing of fetch receipts (since added as
  `survey-fetch`, above).

### fixed (a killed `update`/`materialize` no longer loses a frozen `AGENTS.md`, plan W50-P11)

- The frozen root `AGENTS.md` is snapshotted under the git directory (`<git-dir>/researchteam/frozen-agents-md.json`,
  mode 0600, atomic) before the render. The next run restores it when the file is what the killed render left,
  removes the snapshot when nothing changed, and otherwise refuses before rendering (a hand edit, a corrupt or
  symlinked snapshot). SIGTERM and SIGHUP now run the normal restore. Outside git, behaviour is unchanged (in memory only).
- Automatic restore after a hard kill follows exactly one rule: (A) the recorded rendered hash matches, or (B) with
  no hash recorded, `AGENTS.md`'s ctime (not its mtime, which `touch` can forge) lies between the run's start less
  1 s and the snapshot's last heartbeat plus 2 s. Rule B is refused on Windows and when the clock went back. The
  restore is atomic and keeps the file mode. A snapshot or folder not owned by the user, group- or other-writable,
  or over 64 MiB is refused; error messages carry no absolute path. `--dry-run` reports what it would do in one
  line, writes nothing (no snapshot either) and still exits non-zero on a refusal. Remaining risk: an edit saved
  within about 2 s of a hard kill can be overwritten. Resolve a refusal by deleting the snapshot or writing its
  `original_b64` back into `AGENTS.md` first.

### added (bibliography explorer contract 1.2)

- **`templates/bibliography-explorer/CONTRACT.md` 1.2** (operator rulings C1-C5 and C8, 2026-12-11, in
  `docs/design/survey-explorer-contract-1.2.design-note.md`). Additive over 1.1: optional `evidence.csv`
  columns `attribution` (exactly `secure`, `disputed` or `spurious`), `counted` (true when absent) and
  `not_counted_reason` (required when `counted` is false; a row not counted does not establish a value);
  optional `codes.csv` columns `split` (a code is unique per person, key and split) and `rollup_rule`
  (`mixed` is a real code counted under its own label); a new optional input `passages.csv` with the survey
  passage list's seven columns, written as `passages`.
- **`scripts/build_bibliography_explorer.py`** checks and carries them and writes `schema_version` `1.2`. For
  an unchanged 1.1 input the only change in the written file is `schema_version` (`1.1` to `1.2`).
- **`explorer.js`** shows the new fields and refuses a file whose minor version is newer than its own, with a
  message in the page. A Node component test (`templates/bibliography-explorer/tests/component.test.mjs`,
  run by pytest where Node is installed) covers the version check and the new fields.
- Not in this change: the passage browser and codebook display (1.3, ruling C6); the passage registry (C7).

### changed (`survey-explorer` at explorer contract 1.2; operator rulings of 2026-12-12)

- **`scripts/survey/survey_explorer.py`** projects to explorer contract 1.2 (`docs/survey-toolkit.md` 9.1, rules
  7 to 11). A study that declares `unit.rollup_by` is no longer refused: each rollup row is a code with `split`
  (`key=value`, several keys joined with `;` in declared order) and the evidence of that split's passages only.
  `codes.csv` gains `split` and `rollup_rule` (the outcome's rule, on every row). `evidence.csv` gains `counted`
  and `not_counted_reason` (from the passage list; empty on person-level rows) and, when `explorer.json` declares
  `attribution_map`, `attribution`; with the map it also writes `passages.csv`, the passage list with merged ids
  read as their person. An unmapped status, or a map value outside the three, refuses and writes nothing.
- **Explorer contract 1.2: `explorer.json` may carry `attribution_map`** (`{ <study status>: "secure" |
  "disputed" | "spurious" }`, operator ruling of 2026-12-12, which settles where C1's map is declared).
  `scripts/build_bibliography_explorer.py` accepts it and refuses a non-object or a value outside the three;
  it does not otherwise read it. `FILES.sha256` updated; the example's data file is unchanged.
- For a study without `rollup_by` and without a map, `codes.csv` gains `split` (empty) and `rollup_rule`, and
  `evidence.csv` gains `counted` and `not_counted_reason`; no `attribution` column and no `passages.csv` are
  written. This is more than new columns:
  - The explorer's exporter (contract 1.2, already on `main`) does not let a row with `counted` `false`
    establish a value, and the projection now writes that cell. In the invented study, guild-01's `duty`
    "lamp and bell" (ev-005) goes from established true to false, with `counted` false and reason
    `attribution-doubtful`.
  - Tables already on disk from the previous version are refused on re-run, because their bytes differ (an
    existing output is never overwritten); the user removes them first.
  - The command now builds the passage list with the frame even without a map, so it also refuses where the
    frame's own checks do (a bucket table that cannot be read, a cell that breaks the frame's checks). It
    does not take on `survey-frame`'s other refusals (post-steps, the frame-change log, the passage registry).
- Not ruled; the tool's choices (`docs/survey-toolkit.md` 9.1, rules 10 and 11): without a map, a
  `passages.csv` or its record left in `--out` refuses the run before any write (`explorer-passages-stale`;
  the user removes it, the tool never deletes it); a split value containing `;` or `=` is refused
  (`explorer-split-value`). The map is also checked against the declared `unit.attribution.statuses`: a
  declared status it does not hold, or a key that is not one, is refused (`explorer-attribution-unmapped`,
  `explorer-attribution-map-key`).

### added (survey contract version 2 in the survey tools)

- **Survey tools implement contract version 2** (`docs/survey-toolkit.md` section 13). A study may declare
  `"schema_version": "2"`; `"0"` and `"1"` are read exactly as before.
  - 13.3: in a version 2 study several coded outcomes may share one adjudications file, checked once as a whole;
    `adjudication-outcome` and `adjudication-duplicate` stay errors.
  - 13.4: the optional `engine_pin` path, checked (`engine-pin-path`, `engine-pin-missing`, `engine-pin-no-s6`,
    `engine-pin-uncovered`) and never parsed; a second covering gate is a note. An `unknown-key` in version 1.
  - 13.6: `survey-frame --registry <path>` writes the passage registry (new module
    `scripts/survey/survey_passage_registry.py`, rule ids `passage-registry-*`); refused in a version 1 study and
    an author study.
  - The generated `study.schema.json` accepts `"2"` and `engine_pin`. The shared invalid fixture
    `enum--schema-version-2.json` is now `enum--schema-version-3.json`.
  - Post-steps stay refused (13.5). Tests: `tests/test_survey_v2.py`.

### changed (survey contract section 9.1: the rules of the explorer projection)

- **`docs/survey-toolkit.md` 9.1** states six rules of the explorer projection that section 9 left unsaid,
  as `survey-explorer` implements them (operator ruling, 2026-12-11): `explorer.json` stays the project's file;
  tiers and periods must agree with the explorer's, else the projection refuses; a merged id's evidence is its
  person's; `mixed` is established; the records list gate S5. No tool changes.

### fixed (false "uncited" advisories in the citation check, issue #236)

- **`scripts/check_citation_integrity.sh`** no longer reports cited entries as `NEEDS-REVIEW[PE]`. The advisory
  matchers (`[CU]`, `[RM]`, `[PE]`) now read multi-author and "et al." groups and credit every author named,
  surnames with non-ASCII letters, bulleted or numbered reference-list entries, and Pandoc `[@key]` and `@key`
  citations (by exact key). They run under `LC_ALL=C`, so the result does not depend on the locale.
  - Subdirectory files stay out of scope by default. `CITATION_INTEGRITY_SUBDIR_CITES=1` lets them count as
    citing an entry for `[PE]` only.
  - No `DEFECT` changes: `[NOBIB]` and `[REFURL]` keep their own matching, and the blocking lines on the new
    fixture project (`tests/fixtures/citation_advisories/`) are byte-identical before and after.
  - Tests: `tests/test_citation_integrity_advisories.py`, under the C and a UTF-8 locale. Documented in
    `docs/citation-claim-audit-protocol.md`.

### added (survey contract version 2: draft text, no tools yet)

- **`docs/survey-toolkit.md` section 13** drafts survey contract version 2 from the operator rulings of
  2026-12-11, as deltas against version 1's numbered sections. Sections 1 to 12 are unchanged and still govern
  version 1 studies; pointer lines were added to the header, 4.5 and open points 3 and 5.
  - A passage-registry output (`researchteam.passage-registry` 1.0, JSONL) written by `survey-frame`; a shared
    adjudications file, guarded; a declared engine pin (`engine_pin`) that S6 must cover, closing open point 5 for a version 2 study.
  - States that `survey-frame` refuses a study that declares post-steps and writes no frame; running them stays
    deferred. An author study's frame and explorer 1.2/1.3 are out of scope.
  - Ruled by the operator on 2026-12-11: the version marker and how a study moves, the engine-pin field and
    its checks, and the registry's unit, version placement and field list. Also ruled that day: the one-pass
    check of a shared adjudications file and the registry's schema id and version, flag name, writing rule and
    rule ids. The attribution file's `basis` and `note` columns
    enter the registry as optional `attribution_basis` and `attribution_note` (ruled after the consuming team's
    comments), so no point is left PROPOSED. No
    tool, schema or test implements version 2 yet.

### added (survey toolkit step E: the explorer projection)

- **`scripts/survey/survey_explorer.py`** (bridge `survey-explorer <project> <final file> --rollup <rollup file> --out
  <dir>`): projects a passage or work study's evidence rows, registry and current rollup to the bibliography
  explorer's input tables at explorer contract 1.1 (survey contract section 9), each with a provenance record (4.6).
  - `evidence.csv` drops `unit_id` and appends `downgraded_from` to `audit`; `persons.csv` comes from the registry;
    `codes.csv` from the rollup, `established` false for the missing value.
  - `explorer.json` stays the project's; the tool reads it and refuses where its tiers or periods disagree with the
    study.
  - It refuses rather than guess: author studies, a declared `unit.rollup_by` (explorer 1.2's `split`), evidence rows
    the explorer refuses, persons with no `author_kind`.
  - Synced to scholarly derived repos (`SCHOLARLY_MANAGED_FILES`). Plan step S3 of
    `plans/2026-W50/orthodoxllm-survey-toolkit-completion.plan.md`.

### added (briefing records: the literature library's short-lived record class)

- **`scripts/briefing_library.py`** (`ingest`, `check`, `query`; bridge `briefing-ingest`, `briefing-check`,
  `briefing-query`) keeps dated external claims in a gitignored briefing library. It uses the literature library's
  layout, tokenizer and ceiling, with `artifact_type: "briefing-index"` and records of class `briefing`.
  - TTLs: reported and contested 7 days, web 30, scholarly 365. Ingest prunes expired records and replaces a
    topic's earlier records; query skips expired ones.
  - A git-tracked store is refused by `ingest` and `query` and reported by `check` (`DEFECT[TRACKED]`). Stretched TTLs, hand edits and malformed records are
    `DEFECT[SCHEMA]` or `DEFECT[STALE]`.
  - It is synced to scholarly derived repos (`SCHOLARLY_MANAGED_FILES`), and documented in
    `docs/literature-library-protocol.md` (Briefing records) and `docs_src/bridge-reference.md`.
  - From masterTeacher nx1f N22.5. It ingests the output of `agentteams.research.build_briefing`
    (agentteams #336). Brought forward from #135 (#311).

## 1.4.2 (tag `v1.4.2`, on `release/1.4`)

Patch release on the researchteam 1.4 line. Pins signed **agentteams `v1.4.5`** (`5c2d1ac7e18bfbc7b1801f86428c67078c830659`) to pick up the inter-agent / inter-repository coordination self-healing remediation (SH-1..SH-4):

- **agentteams 1.4.5.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `agentteams` `v1.4.4` (`9d63de80`) to signed tag `v1.4.5` (`5c2d1ac7`).

## 1.4.1 (tag `v1.4.1`, on `release/1.4`)

Patch release on the researchteam 1.4 line. Pins **agentteams `v1.4.4`** (`9d63de8081652917d26df64dc39b1989387ffeb1`) and ships the `1.4.x` canonical hub standardization merged in PR #303:

- **agentteams 1.4.4.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `agentteams` `v1.4.0` (`71b83790`) to signed tag `v1.4.4` (`9d63de80`).
- **Canonical multi-framework sync hub & uniform 1.4.x features** (PR #303). Standardizes the Claude-pinned canonical hub (`.agentteams/canonical/` + `.agentteams/pin.json`) projected across all 6 standard surfaces (`claude`, `copilot-vscode`, `goose`, `codex`, `grok`, `agents-md`), de-bridges all 16 previously stubbed agents (preserving `interpretation-advisor` notes), and aligns `scripts/survey/survey_ledger.py` (`LOG_HEADER` with `expires_at`) and `tests/test_conflict_log.py` with `agentteams 1.4.x`.

## 1.4.0 (tag `v1.4.0`, on `release/1.4`)

First release of the researchteam 1.4 line. Pins **agentteams `v1.4.0`** (`71b8379020e276cf9600c9a7d3255b5ec1985fa4`), updates `scripts/term-index-core/` to `v1.4.0`, regenerates the four-surface agent team, and ships the features landed on `main` since `v1.3.0`:

- **agentteams 1.4.0.** `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `agentteams` `v1.3.3` (`894d688a`) to `v1.4.0` (`71b83790`), with `scripts/term-index-core/_term_text.py` and `term_index.py` re-vendored byte-for-byte from signed tag `v1.4.0` (a symlinked `terminology/index/` now emits `DEFECT[SYMLINK]` instead of per-file `DEFECT[STALE]`).

- **Referee simulation: the protocol, the template catalog and `researchteam referee`** (draft).
  `docs/referee-simulation-protocol.md` is a field-agnostic procedure for simulating the peer review of an author's
  own manuscript against one journal's standards. Its reusable parts are templates in six layers, specified in
  `researchteam/referee/catalog/CONTRACT.md`.
  - `researchteam referee lookup` reports what the catalog holds for a journal, layer by layer, so that only the
    missing layers are built. It never returns another journal's standards.
  - `register` saves a template into a user store outside every repository. A change to an existing template stops
    with a question (keep, replace, save as a version); no flag skips it, and a replaced version is kept in
    `.history/`. `rule` settles a template two stores hold differently.
  - `attest` records the requester's declaration about the manuscript. A run does not start without it, or when
    the manuscript is held under a reviewer's confidentiality duty. `hash` fixes the run's inputs and `prompt`
    prints launch prompts from the hashed prompts file.
  - `harvest` lists user-store templates that are not bundled and runs a mechanical sanitising check. It fails
    closed without the user's deny list.
  - The bundled catalog is package data. It holds eleven templates: the core procedure and a single-referee
    variant, the report layouts, an economics field profile and referee team, two publisher profiles, and the
    standards of two economics journals with their addenda. The journal and publisher files were transcribed from
    pages read on 2026-11-30, several through archive captures.
  - `docs/referee-simulation-protocol.md` and the `referee-lookup` skill are scholarly managed files, and Working
    Rule 9 of the managed `CLAUDE.md` block sends an agent to `researchteam referee lookup` before it writes any
    referee material.

- **Survey toolkit, step D part 1: the frame** (`scripts/survey/survey_cells.py`, `survey_changelog.py`,
  `survey_frame.py`), with the operator's rulings of 2026-11-25. New bridge command
  `survey-frame <project> <final file> --out <frame> --passages <path>`: the frame of a passage or work study and its
  passage list (contract 4.7), from a current `survey-finalize` output checked as the rollup checks it. Each output
  has a provenance record listing gates S5 and S6, every file read and the legacy exceptions.
  - The frame has one row per cell: an author and one value of each `unit.rollup_by` attribute, made by its counted
    passages. Its columns, outcome cells, period and attribute evidence follow 4.7. Every cell is checked before
    anything is written. Every file is CSV with every cell quoted.
  - With the rule `not-on-question`, the dropped list is written at the frame's path with `.csv` replaced by
    `.dropped.csv`, with its own record and a header only when nothing is dropped. A frame path not ending in `.csv`
    is refused, and so is a dropped list left behind when the rule is not declared.
  - The frame must be the last entry of the frame-change log (4.4). Otherwise nothing is written and the entry the
    log needs is printed.
  - With `--change-id`, `--date`, `--reason` and `--results-seen yes|no`, the entry is appended in the same guarded
    write as the frame and its lists. The author gives the four facts and the tool the hash and unit lists. An id
    already in the log is refused, and so is a log whose last line has no line feed. The log has no record of its
    own; the records list it after the append. With an unchanged frame, no entry is written.
  - When the log names the new frame, `survey-frame` replaces its own earlier outputs at the same paths. That
    includes a changed passage list or dropped list beside an unchanged frame, with no new entry. Only files whose
    record is this command's, for this study, are replaced. Every other command still refuses to write over an
    output with other bytes.
  - A merged id counts as the person it was merged into, through the overrides file's recorded merges. This is one
    function shared with `survey-rollup`, **which changes with it**: a passage attributed to a merged id now counts
    for its person in the rollup too.
  - The command refuses in an author study, and where a bucketer is a plug-in, the identity source is a vantage
    module or the evidence is in a plug-in format.
  - Post-steps (4.5) are checked, each step's path and then the gates that cover it, but not run, and a study that
    declares them is refused.
  - The final-codes loader and the writer of several outputs are now shared by the rollup and the frame. The check
    table is `references/plans/post-1.3.0-h5-step-d-check-table.md`.
- **Survey toolkit, step C part 2: final codes and the rollup** (`scripts/survey/survey_final.py`,
  `survey_finalize.py`, `survey_rollup.py`), by the operator's decisions of 2026-11-25 (D2-D6, O1-O3). New bridge
  command `survey-finalize <project> --out <path>`: the final codes of every coded outcome (contract 4.2 lines
  397-400), written to a file of their own inside the study's folder (never a declared or covered file; the passes file
  is only read), with the codes columns and `pass` = `final`. An agreed unit takes pass A's row with coder `agreed` and
  the note `agreed`, or `agreed; evidence differed` (evidence ids compared as sets); a disagreement or a single pass
  takes its adjudication's row. These cases refuse, and nothing is written:
  - a disagreement or single pass without an adjudication;
  - a unit with no pass at all (stricter than the reference tool; every such unit listed);
  - a `final` row in the codes file that is not, cell for cell, the derived row, or that has no derived row.
  New bridge command `survey-rollup <project> <final file> --out <path>`: passage or work codes rolled up to their
  author by the rules of 4.2 lines 403-422, from a final file whose bytes are what finalising gives, in every status.
  Its record must be current; in a draft study a stale record is reported and the rollup runs. `<outcome>__types`
  lists each value once, in the attribute's declared level order. Two codes at the deciding `order` are an error. The
  rollup reports how many authors were left out. An existing output with the same bytes is "unchanged"; one with
  other bytes is refused. Both commands also refuse an output named as a provenance record, and a file at a record's
  path that is not this command's record of that output. Both records list every file read, gate S5 only, and the
  legacy-exception count. Neither command reads a fetch receipt: `check_row_files` gains a `citations` switch, off for
  these two, that skips the 5.4 citation check, which stays with `survey-validate` and `survey-rows`. Neither command
  is a refusing stage. Printed findings are now
  capped by the exact file each is about. The check table is `references/plans/post-1.3.0-h5-step-c2-check-table.md`.
- **Survey toolkit, step C part 1: codes and agreement** (`scripts/survey/survey_codes.py`, `survey_agreement.py`).
  `survey-validate` now also checks each coded outcome's codes file and adjudications file (contract 4.2): passes
  `A`, `B` and `final`, allowed codes, evidence and basis for every code but the missing value, reporters, evidence
  that exists and belongs to the coded unit's author, one row per unit, outcome and pass, a final row only with both
  passes or from a missing-pass adjudication, a coder on every row; adjudications with a coder and a note, none for a
  unit on which the passes agree, and a `missing pass: A, ` or `missing pass: B, ` note with a reason where a pass is
  missing. New bridge command `survey-agreement <project>`: raw agreement, Cohen's κ and Gwet's AC1 per outcome
  (contract 4.2 line 400), by the operator's standard definitions of 2026-11-25: over the units with both passes,
  every code its own category, κ unweighted, AC1 over the codes the specification allows, computed exactly and
  printed to three decimals rounded half to even, and `undefined` where a statistic is (n = 0, a zero denominator).
  One line per outcome, in declared order: `<outcome>: n=… raw=… kappa=… AC1=…`, then the units with one pass only.
  It writes nothing. At most 1000 findings are printed per file, then one line saying how many more. Finalising and
  the rollup are step C part 2. A batch cell with NEL (U+0085) is refused in every column, and no first exceptions draft is printed
  for an id holding a character the printed draft would escape. The check table is
  `references/plans/post-1.3.0-h5-step-c-check-table.md`.

- **Survey toolkit: the sign-off log's header is a set of columns, not an order** (operator decision, 2026-11-25).
  The header of `<ledger>/references/security-decisions.log.csv` must hold exactly the columns of agentteams 1.3.0's
  new-log header (`survey_ledger.LOG_HEADER`), each once, in any order; the hash-chain column `prev_digest` stays
  required. A header with a column missing, extra or repeated (a leading space, a byte-order mark and an empty cell
  count as such) is a malformed ledger (`ledger-log`) whose message names those columns. Every rule reads a row by
  column name, so a reordered log decides exactly as before; every row must still be Ed25519. This replaces the
  exact-order rule.

- **Survey toolkit, step B part 2b: the batch merge** (`scripts/survey/survey_rows.py`). New bridge command
  `survey-rows <project> <batch>`: a batch of evidence rows (a file inside the study's folder, with the evidence
  columns) is checked together with the evidence file it joins, every row check of the merged file included, and
  appended in batch order; no legacy exception covers a batch row, and a merge into a plugin format is refused. The
  merge refuses unless the registry is built and a build over the merged file gives the registry's present rows (so a
  registry edited by hand is found); then it writes the evidence file and renews the registry's provenance record,
  last. Everything is checked before anything is written; a refusal changes nothing. The merged file must read
  back, cell for cell, as the file's rows followed by the batch's; every row file is now read as strict CSV (an
  unterminated quote is an error); the files a merge read are checked again just before it writes, so two merges at
  once cannot lose one; a batch is read without following a link; a batch cell follows the file's rules (a line
  break or TAB in a text cell is accepted; an identifier cell, a lone CR, and control, format or line-separator
  characters are refused); a registry whose bytes differ from what a build gives is refused. `survey-rows <project>
  --draft-exceptions` prints a first exceptions file of a legacy study's current breaches for a person to review, and
  writes nothing. Messages that quote sign-off log cells now cut long values like every other message. The check
  table is `references/plans/post-1.3.0-h5-step-b3-check-table.md`.

- **CI: the survey sign-off tests run with agentteams installed** (operator decision, 2026-11-25). The `tests` job
  installs no agentteams, so every test in which a survey gate reads `CLEARED` was skipped in CI. A second job in
  `.github/workflows/tests.yml`, `survey sign-off (3.13)`, installs agentteams at the commit `toolchain.lock` pins
  (from its git commit, with `--no-deps`) and its signing backend from a new hash-locked file,
  `.github/ci/requirements-agentteams.txt`, then runs `tests/test_survey_verify.py` and
  `tests/test_survey_gates.py` and fails if any of them is skipped. The locked versions are those of
  `docs/release/constraints-2026-11-13.txt` plus the one build requirement agentteams pins;
  `tests/test_ci_survey_signoff.py` keeps the two equal. The job is read-only, like `tests`. It is not a required
  check: making it one is a ruleset change, which is the operator's.

- **Survey toolkit, step B part 2a: the identity registry** (`scripts/survey/survey_provenance.py`,
  `survey_identity.py`, `survey_registry.py`). New bridge command `survey-registry <project>`:
  - it builds `identity.registry` from the persons of the evidence and attribution files, applying the overrides file
    (a `link` sets `identity_id`, a `merge` folds one id into another), and writes the registry's provenance record
    beside it, last; a run interrupted anywhere leaves the registry "not built";
  - `--candidates` lists possible matches (`exact`, `similar`, with the study's stop words) for a person to decide in
    the overrides file; nothing is applied and nothing is written;
  - every check of the overrides file (a named author and a reason in every row, one link or merge per alias, no
    repeated or self pairs, no `distinct` row for a linked or merged pair) refuses the build and writes nothing;
    `survey-validate` reports them too.
  The provenance record of contract 4.6 is written in one shared module (`make_record`, `check_current`,
  `write_all`, `check_output_target`), for later steps' outputs too. A record also lists a declared input that was
  absent at build, so its appearing later makes the output stale. An output and its record are written only inside
  the study's own folder (checked by path, real path and device and inode), never over the specification or a file
  it declares, never inside a declared folder or the ledger folder, and never under `.git`, `.github` or a team
  location; where the platform allows, the write is made relative to the folder that was checked. The registry holds
  the ids a merge folded in, so evidence keeps them (a merge alias must be an id of the project's rows); it records
  how many legacy exceptions the evidence is read with; a value with a control, format or line-break character
  refuses the build. The build reads only its declared inputs.
  Candidates are indexed by word; only undecided ones are listed, at most 1000 shown. A study with a vantage module, or with evidence in a plugin format,
  is refused: this version loads no project code. The batch merge (`survey-rows`) is step B part 2b. The check table
  is `references/plans/post-1.3.0-h5-step-b2-check-table.md`.
- Survey toolkit, step B part 1 follow-ups: `B.C`, `B.C.E` and `B. C.` count as BC; a century range
  (`4th-5th centuries`) reads both centuries; a number grouped by thousands (`1,750`, `1,750.5`) gives no year, while
  a list (`450,500`, `12.03.1750`) gives one from each run; quoted
  values are cut in every message, step A's included.
- **Survey toolkit, step F: sign-off verification and stage refusal** (`scripts/survey/`, contract 6.1 and 6.2;
  check table `references/plans/post-1.3.0-h6-step-f-check-table.md`). A gate can now read `CLEARED`.
  - **agentteams is reached only as a child process.** The new `survey_verify.py` runs `sys.executable -B -I -c`, one
    fixed snippet calling agentteams' public `check_file_clearance`, with an allowlisted environment: a minimal
    `PATH`, `LC_ALL`, and an empty temporary `HOME` and `TMPDIR`. No `AGENTTEAMS_*`, `XDG_*` or `GIT_*` variable
    passes through, so no shared-secret key is found. It decides from the exit status and one JSON line, never from
    message text.
  - **The tools' own rules come first.** They enforce the contract's rules themselves, in addition to agentteams'
    check:
    - every row of the folder's log is `ed25519` (`ledger-scheme`);
    - the row that decides names exactly the action the tools computed (so a row for a study id that extends this
      one never decides) and is a `PASS`, or a `CONDITIONAL PASS` whose conditions are verified;
    - it does not carry agentteams' checkout-signing mark;
    - its `derives_from`, `scope` and `effect_*` columns are empty;
    - its `key_id` is a plain stem naming a key file in the folder;
    - its author is on the folder's list.
  - **The interim family-HALT rule.** A HALT row on a family name in any log the HALT scan covers blocks the gates
    it names (`UNAVAILABLE`), signed or not, retracted or not. A study's exact scope, optionally with exactly
    `:sha256-<64 hex>`, is exempt, judged on the raw cell. Every other id is squashed (NFKD, non-spacing marks and
    format characters dropped, lower-cased, only `a-z0-9` kept): it names gate `g` when it contains
    `surveysignoff<g>`, else every gate when it contains `surveysignoff`. No public
    call exists yet to judge a retraction under each log's own rules (asked of agentteams).
  - **Other states.**
    - More than one git root above the ledger folder: `UNAVAILABLE`.
    - No request: `UNCLEARED`, also when the manifest cannot be built.
    - Otherwise, agentteams absent (always on Python 3.10), older than 1.3.0, or without `cryptography`:
      `UNAVAILABLE`, before the tools' row rules (rule 1.7).
  - **Stages.** A `build-only` gated stage now refuses when the sign-off folder is malformed (`stage_decision`, new
    `require_gate`).
  - **Output.**
    - `survey-status` prints where the verifying agentteams is installed (inside or outside the work tree), what a
      sign-off proves (6.2), and that no tool can detect every edit to a log's history.
    - `survey-manifest` prints the operator's signing spec and command, with placeholders.
    - Every value read from a log is escaped before it is printed.
  - **The child.** It runs with `-B -I` in a session of its own; on a timeout or an over-long answer the whole
    process group is stopped. Its answer counts only with `cleared` exactly true, the package exactly at
    `<purelib>/agentteams/__init__.py`, and its output read through a bounded read. `survey-status` says whether the
    verifier and its interpreter are inside the work tree. No message names an absolute path.
  - **Tests.** The signing tests generate an Ed25519 key pair at run time. They skip, with the reason, where
    agentteams 1.3.0 or `cryptography` is absent, which includes the current CI.

- **Survey toolkit: the sign-off log's header is agentteams' own.** Step A required only some signature columns,
  and its test fixture wrote a header without `timestamp` and `requesting_agent`. agentteams 1.3.0 refuses such a log
  as malformed, and `--sign-decision` will not extend it, so an operator who copied the fixture could not sign.
  The header of `<ledger>/references/security-decisions.log.csv` must now be exactly the one agentteams 1.3.0 writes
  for a new log (`survey_ledger.LOG_HEADER`; operator decision, 2026-11-25); any other header is a malformed ledger
  (`ledger-log`), and a header-only log is valid. The fixture writes that header.

- **Survey toolkit, step B part 1: the row files** (`scripts/survey/survey_tables.py`, `survey_attribution.py`,
  `survey_evidence.py`). `survey-validate` now also checks every row file contract sections 4.1, 4.3 and 4.8 define
  that is present:
  - evidence rows, with the contract's rule ids (`columns`, `id-empty`, … `vocabulary`), and a legacy study's
    exceptions file (a listed breach is counted and does not fail; an exception that no longer applies is an error);
  - the attribution file of a passage or work study;
  - the registry's presence and shape ("a missing registry is itself an error"); the registry is not built yet;
  - the forbidden vocabulary, matched on folded text;
  - bucket tables, with the bucketer (`match` first and all) and the year and period rule as functions for later
    steps (a run of three or four digits, else a stated century in any of its usual spellings; a year marked BC or
    BCE is negative and not read);
  - the form and presence of a fetch-receipt citation (a row whose locator is not a `<work slug>#p<N>` locus; a
    receipt must carry the ten required keys of 4.4). Nothing re-finds a quotation yet: that is step G.
  Row files are streamed (at most 64 MiB) and opened at their resolved place under rule 1.6. Every output line
  escapes control characters, so a file cannot forge a line. Project patterns are capped in length and number, and
  every compile failure is a finding. The excused breaches and the quotations not re-found are printed on every run.
  Evidence in a `plugin` format is not read (the reader plug-in is not loaded: not implemented), and
  `survey-validate` fails for it.
  The batch merge (`survey-rows`), the identity registry (`survey-registry`) and writing a first exceptions file
  are step B part 2. The check table is `references/plans/post-1.3.0-h5-step-b-check-table.md`.
- Survey toolkit, step A follow-ups: a `parent_team` with a `..` segment says so; the example study's S0 manifest
  hash is pinned in a test; a `study.json` reached through a link inside the repository is tested to load.

- **Survey toolkit, step A** (`scripts/survey/`, against the frozen contract `docs/survey-toolkit.md`, version 1).
  The specification validator makes every check of section 3, with the path rule (1.6), and stable error ids of its
  own (the contract gives none for section 3). A JSON Schema of `study.json` (`scripts/survey/study.schema.json`)
  is generated from the validator's rule table; a test keeps the tracked file equal to the generator's output. The
  gate list, the manifest builder (6.1), the rule that turns a gate's state into "runs" or "refuses", and the
  structural checks of the ledger folder (6.2). Three bridge commands, each taking a project: `survey-validate`,
  `survey-status` and `survey-manifest <gate>`; the bridge refuses a `--root` argument. Standard library only,
  Python 3.10 to 3.13. The files, and the contract `docs/survey-toolkit.md` they cite, are synced with the
  scholarly profile.
  - **Nothing verifies a signature yet.** A gate reads `UNCLEARED` when its files changed since its manifest file
    was written (step A's stand-in for the `agentteams` sign-off request, which it does not read), and
    `UNAVAILABLE` otherwise; it never reads `CLEARED`. A team directory reached through a symbolic link (or with a
    link inside it), or a `parent_team` with one of the faults 6.2 lists, leaves the gates `UNAVAILABLE` without
    failing a command; a `parent_team` value that is no path at all is a malformed ledger. No command of this step
    is a gated stage.
  - The manifest file is written beside the ledger's log, as `<ledger>/references/<study id>.<gate>.manifest.json`.
    A manifest carries each path as declared, so a path with a `.` or empty segment is refused. Two spellings of one
    file are one file (by device and inode). Every capped read opens without following a link or blocking on a FIFO
    and checks the open file is regular. The ledger's keys and approvers are compared with a team directory only when
    it has both an approver and a verify key; one that lacks either "has neither" (6.2). A ledger inside `.git` or a
    generated team location is refused, by case-folded name and by device and inode.
  - Not in this step: the row checks of section 4 (step B), sign-off verification and the HALT scan (step F), and
    the CI gate (step H). The check table, with the points where the contract is silent, is
    `references/plans/post-1.3.0-h5-step-a-check-table.md`.

- **Docs: the release policy gives the order for moving a derived repository to a new line.** No rule changes.
  `docs/release-policy.md` told a derived repository to run `--write-lock` with both tags and did not say that a
  locked repository must first drop both `.tag=` lines (said in the 1.2.0 and 1.3.0 changelog sections), that the
  lock writer needs the new agentteams installed, or that a workspace with signed rows needs agentteams'
  `signing` extra (both said only in the 1.3.0 section). The policy now has one passage, "Moving a derived
  repository to a new line", that the 1.1, 1.2 and 1.3 line sections point to. It also covers a move within a
  line: plain researchteam is installed, and the agentteams already locked is kept. The three bullets about
  researchteam's own lock now say whose lock they mean. "Autosync and Layer 2" says the workflow is enabled,
  proposes the agentteams update as one evergreen pull request and merges nothing, and keeps the 1.0-era pause
  and the pause during the 1.3.0 cut as dated history; `docs/CONTRIBUTING.md` says the same.

## 1.3.1 (tag `v1.3.1`, on `release/1.3`)

A patch of the 1.3 line whose one change is the agentteams pin: this release pins agentteams **`v1.3.3`**
(`894d688a`), up from `v1.3.0`. It is `1.3.0` plus the pin files, the agent team regenerated with agentteams 1.3.3,
this section, the release notes and the install instructions. No package code and no workflow differs from
`1.3.0`. The survey tools merged to `main` since `1.3.0` are not in this release; they follow in the next minor.

- **The pin.** `toolchain.lock`, the `update` and `research` extras and the autosync ref name agentteams `v1.3.3`.
  The copied term-index core is unchanged, because agentteams did not change it; its manifest names the new tag
  and commit. Review record: `docs/release/pin-agentteams-v1.3.3.decision-spec.json`.
- **What agentteams 1.3.1 to 1.3.3 change for a repository that updates.** The `agentteams` command now starts at
  `agentteams.cli.entry:main`, and `agentteams --merge-pr` requires `--team-id` (both since 1.3.2). 1.3.3 adds
  agents and a module for teams whose brief turns pull-request management on; a brief that does not set it renders
  the same team as before. See agentteams' own changelog for the full list.
- **Install instructions** name `v1.3.1`.
- **The trust state of `release/1.3` is unchanged from `1.3.0`.** The retirement of an earlier decision key on
  `main` (2026-11-26) is not part of this line.

Derived repositories on the 1.3 line take it as they took `1.3.0`: verify both signed tags first (Rule S-9),
researchteam `v1.3.1` and agentteams `v1.3.3`, each in a clone, against the release key and with repository config
neutralised (`docs/CONTRIBUTING.md`, "Verifying a release"); install `researchteam[update]` at the commit the
researchteam tag peels to; run `researchteam update`; then record the pin in `toolchain.lock` with the tags. A
pin move is a security event in the repository that makes it (`docs/agentteams-update-policy.md`).

## 1.3.0 (tag `v1.3.0`, on `release/1.3`)

The first release of the 1.3 line. It is `1.3.0rc1` plus: this section, the release notes, the cut record and the
operator's cut script (a tracked copy under `references/plans/`), the install instructions (below) with a new test
that guards them, and one wording correction in `docs/term-index-protocol.md`. Nothing that runs in a derived
repository differs from the candidate: no synced script, no workflow, no package code. What a derived repository
does receive differently is text: `docs/researchteam-framework.md`, `docs/term-index-protocol.md` and the install
line in the managed `CLAUDE.md` block (and its scaffold template). researchteam 1.3 pins agentteams 1.3: this release pins
agentteams **`v1.3.0`** (`536306d2`). The changes and the five upgrade notes are listed under `1.3.0rc1` below.

Derived repositories take it in this order, because an older researchteam does not sync the term-index core and
the lock writer runs the installed code:
1. Verify both signed tags first (Rule S-9): researchteam `v1.3.0` and agentteams `v1.3.0`, each in a clone,
   against the release key in `~/.config/agentteams/allowed_signers` and with repository config neutralised
   (`docs/CONTRIBUTING.md`, "Verifying a release", gives the command). Note the commit each peels to; agentteams
   `v1.3.0` peels to `536306d2502e3db338846677f2d37489531ac8e7`.
2. Install both with the interpreter that runs `check_toolchain.py` (Python 3.11 or later):
   `python3 -m pip install "researchteam[update] @ git+https://github.com/jlcatonjr/researchteam.git@<peeled commit>"`.
   The `update` extra installs agentteams at the commit above. The lock writer refuses `--tag agentteams=v1.3.0`
   while another agentteams is installed, and `researchteam update` would regenerate the team with the old one.
   A workspace with signed decision rows or a toolchain-group file also needs agentteams' `signing` extra in that
   interpreter, as `scripts/bootstrap_toolchain.sh` installs it. Without it the group file does not verify, and
   the S-10 cooldown applies to the release (seen in a downstream dry run against the candidate).
3. `researchteam update --ref v1.3.0`, then
   `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.3.0 --tag agentteams=v1.3.0`. A locked
   repository leaves two release lines at once, researchteam 1.2 and agentteams 1.2, and `check_toolchain.py`
   refuses a cross-line `--tag` for each pin. So drop both the `researchteam.tag=` and the `agentteams.tag=` line
   from `toolchain.lock` before `--write-lock`. Both line moves are trust changes and get that repository's own
   `@security` review.

`release/1.2` stays open for `v1.2.N` backports.

- **Install instructions name the newest stable release** (reported by a derived repository, 2026-11-12).
  - **Defect:** `docs/researchteam-framework.md`, which `researchteam update` syncs to every derived repository,
    still installed `researchteam.git@v1.0.2` and called it the newest `v1.0.N`, in every release from 1.1.1 to
    1.2.1. The same stale tag was in `README.md`, `docs/CONTRIBUTING.md`, the docs site (`docs_src/`) and the
    managed `CLAUDE.md` block (and its scaffold template), and `CONTRIBUTING.md` still described the 1.1 line as
    release candidates.
  - **Fix:** they name `v1.3.0`. A repository on an older line installs that line's newest tag.
    `CONTRIBUTING.md` describes the four release branches, the backport request, the rulesets and the autosync as
    they are.
  - **Guard:** `tests/test_install_pins.py` fails when these files name any tag other than the highest final
    release heading in this file, so the release-prep pull request that adds a heading must move them too.
- **Docs: the term-index repair note names the right version.** `docs/term-index-protocol.md` said a researchteam
  "older than 1.3.0" lacks the core's file list; the candidate `1.3.0rc1` already has it, so the text now says
  "older than 1.3.0rc1".

## 1.3.0rc1 (tag `v1.3.0-rc.1`, on `release/1.3`)

The first release candidate of the 1.3 line. researchteam 1.3 pins agentteams 1.3: this candidate pins agentteams
**`v1.3.0`** (`536306d2`). `release/1.3` is cut at this commit; `release/1.2` stays open for `v1.2.N` backports and
keeps agentteams 1.2. It is a candidate: derived repositories wait for `v1.3.0`, apart from the dry-run pin check
the next repository in the release order runs against it.

**Upgrading a derived repository (at `v1.3.0`, not at this candidate).**

1. **Install the new researchteam first, then run `researchteam update`.** An older researchteam does not sync
   `scripts/term-index-core/`, and the term index refuses to run without it; `validate`, `term-check` and
   `researchteam doctor` say "upgrade researchteam first" in that state. A repository that has not yet synced the
   new engine keeps working, and doctor only warns there.
2. **The term index runs a pinned copy of agentteams' core.** It is checked against its manifest before it runs
   and needs no installed agentteams. Do not edit the files under `scripts/term-index-core/`: a changed byte stops
   `term-check`, `term-build` and `validate`, and doctor reports a failure. Two edge cases read differently (a
   linked or oversized `terms.json`; a symlinked `terminology/index/`); see the term-index entry below.
3. **agentteams 1.3.0.** The agent team is regenerated. An overwrite render (`researchteam materialize`,
   `agentteams --overwrite`) now stops before any write when it would drop agents the orchestrator routes to,
   unless they are named with `--accept-routing-loss`. A file-bound clearance checked in any team directory is
   now refused by an unretracted HALT in the repository's other team logs. Both are in agentteams' own changelog
   for 1.3.0 (its issues #392 and #578); read it before an overwrite.
4. **The autosync workflow** fetches a release tag shallowly. It reaches a repository through
   `researchteam update --workflow` and that repository's own review.
5. **Python.** researchteam still supports Python 3.10; agentteams 1.3.0 itself needs 3.11 or later, so the
   `update` and `research` extras do too.

- **Derived autosync workflow: the release-locked check fetches the tag shallowly.**
  `researchteam/scaffold/agentteams-sync-derived.yml` fetched researchteam's whole history to verify one tag. It
  now fetches with `--depth=1 --filter=tree:0` and retries once with `--depth=1`, as `verify_tag` does; a fetch
  that fails both ways fails the check. Every check after the fetch is unchanged, and no credential is involved.
  A derived repository receives the new workflow only through its own sync (`researchteam update --workflow`)
  and its own review of that change.

- **Survey toolkit: the per-study sign-off log is specified (open point 1 closed).** Section 6.2 of
  `docs/survey-toolkit.md` now gives the log's folder layout, a gates-only team dir as agentteams 1.3.0 documents
  it, and the HALT rule: an unretracted HALT in the repository's team logs binds a study's sign-off. Only an
  Ed25519 row by a key in the folder clears a gate, and a waiver file there is an error. The text says what a
  sign-off proves while its keys live in the repository; a trust root outside it is a new open point. The
  sign-off tools will require agentteams 1.3.0 or later. The contract stays version 1.

- **Governance: the term-index loader and engine join the paths that need a `@security` PASS (PS-2).**
  `scripts/check_term_core.py` decides which bytes of the pinned core run, and `scripts/term_index_engine.py` decides
  whether that loader is used, so a pull request that touches either is merged only with a `@security` PASS naming
  it (operator ruling, 2026-11-24). The projected copies of the project rules are re-synced.

- **Term index: the engine now runs a pinned copy of agentteams' term-index core.** `scripts/term-index-core/` holds
  `term_index.py` and `_term_text.py` from the signed agentteams tag `v1.3.0` as exact bytes, its MIT licence and a
  manifest (`PINNED.json`) naming the tag, the commit and each file's sha256. `scripts/term_index_engine.py` is
  reduced to adapters over that core. The core is loaded only after its bytes match the manifest, it needs no
  installed agentteams, and it may import nothing but the standard library and its own two modules.
  - `term-check`, `term-build` and `validate` refuse to run on a copy that does not match its manifest, and
    `researchteam doctor` reports a mismatch as a failure. `term-core-check` runs the check alone.
  - `python -m researchteam._term_core_upstream` compares the copy with the signed tag over the network; the
    offline check proves only that the copy matches its manifest.
  - `researchteam update` syncs the directory byte for byte, as one set that is checked against its manifest
    before anything is written, and refuses to write through a symlink.
  - CI: a new workflow, `term-core.yml`, runs the network comparison on every pull request and push that touches
    the directory or the code that checks it. It takes the comparing code from the base branch, so a pull
    request cannot pass by changing that code alone. Three limits: a pull request that edits the workflow file
    itself runs its own version of it (PS-2's `@security` PASS for workflow paths covers that); the pull request
    that introduced the job ran its own copy of the code; and the job is not a required check.
  - A repository still on the engine from before the switch gets a doctor warning, not a failure.
  - Generated indexes, findings and exit codes are unchanged, with these exceptions. A register that is a link, not
    a regular file, or larger than the size limit is refused with one combined message. A symlinked
    `terminology/index/` is now reported as `[STALE]` instead of passing.
  - `assess` takes `reuse` by keyword only.

- **Governance: `scripts/term-index-core/` joins the paths that need a `@security` PASS (PS-2).** The directory
  holds the term-index core copied from agentteams and its manifest. A pull request that touches it is merged
  only with a `@security` PASS naming it (operator ruling, 2026-11-24). The rule was in place before the
  directory landed. The projected copies of the project rules are re-synced.

- **Toolchain: agentteams v1.3.0 is pinned, the first pin on the 1.3 line.** `toolchain.lock`, the `update` and
  `research` extras and the autosync ref name `536306d`, the commit the signed tag `v1.3.0` peels to. The move off
  the 1.2 line is recorded by the operator-signed row `release-line-agentteams-1.3`; the review of the pin itself is
  `docs/release/pin-agentteams-v1.3.0.decision-spec.json`. The agent team is regenerated on all four surfaces: the
  generated instruction sections say more exactly what `agentteams --verify-toolchain-pin` proves and name
  `@git-operations` as the owner of the pull-request lifecycle, and the work-summary hook and the codex role gate
  are stricter. A derived repository receives the pin at its next sync.

- **Synced files no longer name other repositories.** Eleven files that `researchteam update` copies into every
  derived repository (eight protocol and policy documents under `docs/`, and three scripts' header comments) named
  particular derived repositories, their projects or their commits as the origin of a pattern. They now say "a
  derived research repository" or similar. No behaviour changes. A derived repository receives the new wording at
  its next sync.

- **CI: the concept-map layout and component tests now run.** `tests.yml` installs Graphviz from the runner's
  Ubuntu archive and checks that Node 20 or later is present, and fails when either is missing, so those tests no
  longer skip in CI. The pytest summary lists any test that was skipped.

- **Survey toolkit: the contract is frozen as version 1.** `docs/survey-toolkit.md` is no longer a draft. The first
  project had its S0 and S5 gates signed and merged its first evidence rows on 2026-11-23, which was the condition
  for the freeze. Ten changes that project's run brought out are taken (section 12): the frame of a passage or work
  study and its passage list (new section 4.7), the cell as the frame's unit, a registry seeded from the attribution
  file and renewed by an evidence merge (or the merge is refused), person-level rows with new row checks, no empty
  enumeration rounds, period columns named after the period attribute, an analysis-engine pin that may be a file
  only S6 covers, and a plain statement of what a re-found quotation proves. Bucket tables and the year rule are
  written down for the first time (4.8). `schema_version` is `"1"`; `"0"` is read identically. No survey tool is
  implemented yet.

- **Governance: the toolchain-group file is re-signed for this repository alone (sequence 5).**
  `.agentteams/toolchain-group.json` is now signed with the decision key `opr-2026-11` and lists this workspace only;
  the group and its `derives_from` are unchanged. The exception registry's `toolchain_group_sequence` is 5, so the
  sequence 1 file (signed with `op-2026`) is refused as a rollback. Part of the key rotation.

- **Concept map: a reusable, interactive map of a debate (#247).** `templates/concept-map/` adds a contract
  (`researchteam.concept-map`, version 1.0), an exporter (`scripts/build_concept_map.py`) and a dependency-free
  component (`concept-map.js`, `concept-map.css`). A project writes one JSON spec of actors (writers or groups, each
  tied to person ids from its register), topics (claims and findings) and typed lines (in the example: affirms,
  denies, documented, inferred). The exporter checks it fail-closed, writes the Graphviz DOT and SVG for the static
  figure, gets the layout from Graphviz and computes who each topic ties to, with direction. A line between a group
  box and a topic must say whom it speaks for (`only`) or be marked reviewed (`all_members`); until then the build
  lists it under REVIEW. The component draws the map, makes every node a focusable button and reports the selection;
  the host lists the people in its own panel. The procedure around it (drafting, a two-round independent audit, a
  second pass and an audit log) is `docs/concept-map-protocol.md`, synced to scholarly derived repositories. Like the
  bibliography explorer, the template is vendored, not synced. A `/concept-map` skill (`.claude/skills/concept-map/`)
  is hand-written in this repository and `researchteam update` does not sync it either. Tests:
  `tests/test_concept_map.py` and a Node component test; the Graphviz and Node tests skip where those programs are
  missing. First integrated by a derived project.

- **Governance: merged pull-request heads may be deleted automatically (#234).** PS-2 in `.claude/CLAUDE.md` has
  a new exception: once the operator turns on the repository setting "Automatically delete head branches", GitHub
  deletes a pull request's head branch when it merges, with no deletion record and no hold checks for that one
  deletion. The agent checks holds by hand before it asks for a merge approval, and a deleted head is restored
  from `refs/pull/<n>/head`. Every other deletion is gated as before. The exception rests on the operator-signed
  decision `repo-setting:delete-branch-on-merge:jlcatonjr/researchteam` and ends on 2027-02-18, or earlier on a
  HALT, or when the decision stops verifying or its registry entry is no longer active. Nothing switches the setting off automatically; the operator does that with a handoff script.
- **Governance: the legacy cooldown exemption for agentteams is retired (#234).** The exception registry entry
  `s10-cooldown-exempt:jlcatonjr/agentteams` is now `sunset`. It was redundant with the operator-signed
  first-party toolchain group, which still lifts the Rule S-10 cooldown for agentteams releases. The registry
  allows one active relaxing exception, and the slot now holds the decision above.
- **Bibliography explorer: contract 1.1.** `evidence.csv` may carry three optional columns, `basis`, `reporter`
  and `note`. The exporter (`scripts/build_bibliography_explorer.py`) carries them into the explorer file and the
  component shows them beside each piece of evidence. One new error: a `reporter` on a row with no `basis`. The
  change is additive: inputs written for 1.0 still export, and the file's `schema_version` is now `1.1`. A
  project that vendors the explorer takes the exporter and the component from the same commit
  (`templates/bibliography-explorer/CONTRACT.md`, section 7). This is step 2 of `docs/survey-toolkit.md`,
  section 10; no survey tool is added.
- **Docs: the cut script's identity and signing-key checks are release policy (#231).** `docs/release-policy.md`,
  "Tags", now says the cut script sets the tagger email itself (the operator account's GitHub no-reply address),
  refuses to sign unless the release key is registered as a signing key on that account, and reports GitHub's
  verification after the push. The report never stops a release, and GitHub's badge is not the consumer check:
  consumers still verify against the allowed-signers file. The checks shipped in the `v1.2.1` cut script.
- **Tests: the update and materialize tests pass when run alone (#233).** `tests/test_update_native_surfaces.py`
  and `tests/test_materialize_surfaces.py` failed when run by themselves, because `researchteam._frozen` binds
  `subprocess.run` at import and was first imported after a test had faked it. `tests/conftest.py` now imports
  it before any test runs. One test no longer reaches the network. No code under test changed.
- **Tests: characterization tests for the term index (#232).** `tests/test_term_index_characterization.py` pins
  the behaviour at the points the switch to the agentteams term-index core (1.3.0) could change.

## 1.2.1 (tag `v1.2.1`, on `release/1.2`)

A patch release on the 1.2 line. It still pins agentteams **`v1.2.1`** (`a7ab95e2`); the pin does not move in
this release. A derived repository locks agentteams separately and may be on a later `v1.2.N`.

Derived repositories take it as an ordinary patch release, in this order, because the lock writer runs the
installed code:
1. Verify the signed tag `v1.2.1` first (Rule S-9): in a clone, `git verify-tag v1.2.1` against the release key in
   `~/.config/agentteams/allowed_signers`, and note the commit it peels to.
2. Install that commit with the interpreter that runs `check_toolchain.py`:
   `python3 -m pip install "git+https://github.com/jlcatonjr/researchteam.git@<peeled commit>"`.
3. `researchteam update --ref v1.2.1`, then
   `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.2.1 --tag agentteams=<the v1.2.N it uses>`.

- **Fix: verifying a release tag no longer downloads the pinned repository's history.** `researchteam._release`
  `verify_tag` (used by `check_toolchain.py --write-lock` and `--verify-tag`, and so by `researchteam update` on
  a release-locked pin) fetched the tag with the repository's full history under a
  300-second limit. On a slow link that timed out, and the lock could not be written. It now fetches only the
  tag object and the commit it names (`--depth=1 --filter=tree:0`, retried once with `--depth=1` alone for a git
  or a server without object filters). Every check is unchanged: an annotated tag, the fetched object equal to
  the advertised one, a good signature from a release key, and the peeled commit. Reported by the fleet's sync
  wave.
- **Docs: the pin-move record in a workspace without decision signing (#213).** No rule changes.
  `docs/agentteams-update-policy.md` said a first-party member's release needs no decision-log row only where
  the operator-signed group file lists the workspace. It now also names a workspace where decision signing is
  off and the brief lists the member in `s10_cooldown_exempt_repos`. There the record is the same `@security`
  review in the pin-move PR, and the tag is verified with `scripts/check_toolchain.py --verify-tag` or
  `git verify-tag`, because `agentteams --verify-toolchain-pin` checks nothing without a group file.

## 1.2.0 (tag `v1.2.0`, on `release/1.2`)

The first release of the 1.2 line. It is `1.2.0rc1` plus release files only (this section, the release notes and
the cut record). researchteam 1.2 pins agentteams 1.2: this release pins agentteams **`v1.2.1`** (`a7ab95e2`). The
changes are listed under `1.2.0rc1` below.

Derived repositories take it with `researchteam update --ref v1.2.0`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.2.0 --tag agentteams=v1.2.1`. A locked
repository leaves two release lines at once, researchteam 1.1 and agentteams 1.1, and `check_toolchain.py` refuses a
cross-line `--tag` for each pin. So drop both the `researchteam.tag=` and the `agentteams.tag=` line from
`toolchain.lock` before `--write-lock`. Both line moves are trust changes and get that repository's own `@security`
review. Before moving, read the generated "GitHub
management" section against the repository's own project rules (merges into the default branch need the operator's
live approval), and give any unscoped Claude agent an explicit `tools:` line (agentteams #511). `release/1.1` stays
open for `v1.1.N` backports.

## 1.2.0rc1 (tag `v1.2.0-rc.1`, on `release/1.2`)

The first release candidate of the 1.2 line. researchteam 1.2 pins agentteams 1.2: this candidate pins agentteams
**`v1.2.1`** (`a7ab95e2`). `release/1.2` is cut at this commit; `release/1.1` stays open for `v1.1.N` backports and
keeps agentteams 1.1. It is a candidate: derived repositories wait for `v1.2.0`, apart from the dry-run pin check
the next repository in the release order runs against it. The term-index core switch is not in the 1.2 line; it
is planned for researchteam 1.3 (`docs/term-index-protocol.md`, "Planned placement").

- **agentteams 1.2 (the researchteam 1.2 line).** The agent team is regenerated with agentteams 1.2.1, and
  `toolchain.lock` and the `update` / `research` extras move from agentteams `v1.1.4` to **`v1.2.1`** (`a7ab95e2`). New in the
  rendered team: a "GitHub management" section and an "Integration-branch merge authorization" section in the
  instruction files, an updated constitutional gate hook, a work-summary stop hook (an example the operator may
  merge into `settings.json`), and new reference files. agentteams 1.2 changes an unscoped Claude agent's fallback
  grant to read-only (`Read`, `Grep`, `Glob`; agentteams #511); every agent researchteam renders already declares
  `tools:`, so no grant changes. A derived repository with its own unscoped agents must add an explicit `tools:`
  line. Policy: `docs/release-policy.md`, "The 1.2 line".
- **Merges into `main` and `release/*` need the operator's live approval** naming the PR and head, under the
  generated "GitHub management" section. Project rule PS-2 and the release policy say the same (#216). A repository
  that delegated merges to an agent session should read that section against its own project rules before it moves
  to 1.2.

- **Bibliography explorer (#210).** A reusable view of a project's people and sources: period, person, bio with
  the evidence behind each attribute, and source detail with a Chicago-style citation and summary.
  `scripts/build_bibliography_explorer.py` (with `scripts/bibtex_chicago.py`) builds one data file from a project's
  input tables and its `.bib`; `templates/bibliography-explorer/` holds the data contract, the display component and
  an invented example. Standard library only; no third-party JavaScript. `researchteam update` does not sync these
  files: a derived repository vendors them at a pinned commit (`templates/bibliography-explorer/README.md`). A clean
  export means well-formed and consistent, not that any value or citation is true.

## 1.1.9 (tag `v1.1.9`, on `release/1.1`)

A patch release on `release/1.1`. It still pins agentteams **`v1.1.4`** (`b82d78e7`). Derived repositories take it
with `researchteam update --ref v1.1.9`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.9 --tag agentteams=v1.1.4`. To take the
workflow change, run `researchteam workflow-sync` (it keeps the repository's own `on:` block; add `--yes` where
there is no terminal to answer from) and give the result the repository's own `@security` review. Read the cache rule below against the repository's other
workflows.

- **Autosync and `workflow-sync`: small hardening (#205).** From this repository's `@security` reviews of #182
  and from derived repositories that took v1.1.8. No behaviour changes for a normal run.
  - `open_pr` now requires the gate's `new_sha` to be a full commit id (40 hex characters). The gate always
    emitted one; 7 to 40 was accepted.
  - `open_pr` counts changed names from the listing itself, so a name that ends in line breaks is also treated
    as sensitive.
  - The gate step reads the `force` input and the event name from `env:`; no expression is expanded inside its
    script.
  - `researchteam workflow-sync` with no answer on standard input (a script, a pipe, CI) now says that nothing
    was written and that `--yes` applies without asking. It still exits 1.
  - `scripts/check_toolchain.py --release-candidate` / `--verify-tag` (which the autosync gate's `--check-only`
    uses) now names the interpreter that cannot import researchteam and says to run with the project
    environment.
  - `docs/agentteams-update-policy.md` states a rule for every repository that runs autosync: a workflow that
    holds a write token or a secret restores no cache, and neither does a read-only one whose result gates a
    merge, a release or a publication. The read-only gate job can still write Actions caches, and no code
    change here can take that away.
  - A derived repository takes the workflow change with `researchteam workflow-sync` and its own `@security`
    review.

- **Docs: where a pin move is recorded; Working Rule 8 without a managed block.** Two points raised by derived
  repositories moving to v1.1.8. No rule changes.
  - `docs/agentteams-update-policy.md` now says where the record of a pin move goes. For a release of a
    first-party toolchain-group member it is the repository's own `@security` review in the pin-move PR: no
    decision-log row, and no decision row is signed; the signed-tag check still applies. For any other move it is a row in the decisions log, which the
    operator signs where decision signing is on. This restates `docs/release-policy.md`, "Pins".
  - `docs/term-index-protocol.md` now says that a repository whose root `CLAUDE.md` has no `researchteam:managed`
    block does not receive Working Rule 8, and how to add it.

## 1.1.8 (tag `v1.1.8`, on `release/1.1`)

A release on `release/1.1`. It still pins agentteams **`v1.1.4`** (`b82d78e7`). It is numbered as a patch release
by operator ruling (2026-11-17), but it also carries a new feature, the term register and term index; the
feature is additive and changes nothing for a repository that has no term register. Derived repositories take it
with `researchteam update --ref v1.1.8`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.8 --tag agentteams=v1.1.4`. To take the
autosync workflow change (#182), run `researchteam workflow-sync` (it keeps the repository's own `on:` block) and
give the result the repository's own `@security` review; the new workflow uses two more pinned actions.
On researchteam 1.1.x the term index now takes bug fixes only (see `docs/term-index-protocol.md`, "Planned
placement").

- **Autosync: the gate job cannot write (#182).** In both autosync workflows the gate, which runs integrated
  agentteams and researchteam code, now runs in a job with `contents: read`. A new job, `open_pr`, holds the
  write token and runs no integrated code.
  - The gate job uploads one patch and the PR body as an artifact. `open_pr` checks out the run's branch, confirms it is the gate's
    commit, checks the gate's outputs, applies the patch with `git apply`, and opens the evergreen PR.
  - `open_pr` refuses a `.git` path, a symbolic link, a submodule entry and a `.gitattributes` filter. It decides
    the `security-review-required` label itself, with the repository's committed gate script; the gate job's
    answer can only add the label.
  - The PR body is passed by path, so its text no longer goes through a step output.
  - New pinned actions: `actions/upload-artifact` v7.0.2 and `actions/download-artifact` v8.0.2 (both released
    2026-10-07; OSV search 2026-11-16 found no advisory for either version).
  - Residual: the patch and the body still come from the job that runs integrated code, so the review of the
    PR's diff remains the control on its content.
  - A derived repository receives the new workflow with `researchteam workflow-sync`, which keeps its `on:`
    block. That is a workflow change, so the repository's own `@security` review applies.
- **Term register and synced term index.** Operator ruling, 2026-11-16: every project defines its terms as
  coded definitions, every appearance of a registered term is indexed, and the index is kept in sync by a
  reliable trigger.
  - Each project keeps a register at `Projects/<project>/terminology/terms.json` (one record per concept:
    preferred label, definition, accepted variants, discouraged forms, source). `scripts/build_term_index.py`,
    using the engine in `scripts/term_index_engine.py`, finds every occurrence in the project's documents by matching plain prose and writes a manifest of
    content hashes, one index file per document and a glossary beside the register.
  - `scripts/check_term_index.py` is the gate. It blocks on a malformed register, a form claimed by two
    terms, a `source` key missing from the `.bib`, an empty or unsafe scope, a stale or hand-edited index,
    index files left without a register, a missing register where one is required, and a discouraged form used outside a quotation with no recorded exception. A clean
    run means well-formed and current, not that terms are used in their defined sense.
    `scripts/query_term_index.py` lists where a term occurs.
  - New bridge commands: `term-init`, `term-build`, `term-check`, `term-query`. **`validate` now runs the
    term check** when `scripts/check_term_index.py` is present, so a stale index fails validation. A
    repository with no register is unaffected. Setting `term_index_require = true` in `.researchteam`
    makes a register compulsory for every research project; upstream sets it.
  - `.claude/settings.terms.example.json` holds optional Claude Code hooks that rebuild the index after
    edits and at session start. The operator merges them by hand. Hooks run outside the sandbox.
  - `CLAUDE.md` gains Working Rule 8. Protocol: `docs/term-index-protocol.md`. Six files join the
    scholarly managed set. After a later update changes the builder, `term-check` reports an advisory
    `[REBUILD]`; run `term-build` and commit.
  - A derived repository's CI does not run `validate` unless its owner adds the step, so there the gate is
    local. The protocol says how to add it.
  - **Follow-ups.** `researchteam workflow-sync --workflow validate` writes an opt-in, read-only workflow
    (`.github/workflows/researchteam-validate.yml`) that runs the bridge validator on pull requests and on
    pushes to `main`; `init` does not install it and `update` never touches it. `researchteam doctor`
    reports on the term index: the gate's summary, whether the rebuild hooks are wired, and whether a
    workflow runs the validator. `researchteam update` prints a reminder while a project has a register
    and the hooks are not wired. All three are advisory.
  - Research basis and audit record: `Projects/CodedTermIndexing/` and
    `references/plans/term-index-2026-11-16.design.md` (`tests/test_term_index.py`).

## 1.1.7 (tag `v1.1.7`, on `release/1.1`)

A patch release on `release/1.1`. It still pins agentteams **`v1.1.4`** (`b82d78e7`). Derived repositories take it
with `researchteam update --ref v1.1.7`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.7 --tag agentteams=v1.1.4`. To take the
workflow change, run `researchteam workflow-sync` (it keeps the repository's own `on:` block) and give the result the
repository's own `@security` review.

- **Derived autosync schedule off by default; `researchteam workflow-sync` (#186).** Operator ruling, 2026-11-16.
  The derived scaffold (`researchteam/scaffold/agentteams-sync-derived.yml`) now ships with its weekly
  `schedule:` commented out, so a new derived repository runs autosync only when dispatched, and turning the weekly
  run on is a deliberate edit there. The upstream researchteam workflow keeps its schedule. The new command
  `researchteam workflow-sync [--yes] [--dry-run]` rewrites an existing repository's
  `.github/workflows/agentteams-sync.yml` from the installed scaffold but keeps that repository's own top-level
  `on:` block, so a repository running autosync keeps its schedule and one without it stays off. It shows a
  diff, asks before writing, refuses a symlinked path or a file without a block-style `on:`, and never writes
  through a link (`tests/test_workflow_sync.py`).

- **Docs: taking a scaffold change keeps the repo's `on:` block (#186).** The 1.1.5 and 1.1.6 entries and the
  v1.1.6 release notes tell an existing derived repository to copy `researchteam/scaffold/agentteams-sync-derived.yml`
  over its workflow. The scaffold up to 1.1.6 ships the weekly `schedule:` live, so a whole-file copy turns autosync back on
  in a repo that had removed it (reported by mathagents-2e through infrastructuremanagement-65). Port only the
  `permissions:` / `jobs:` changes and keep the repo's own `on:` block; `docs/agentteams-update-policy.md` now says
  so. The released entries are left as released.

## 1.1.6 (tag `v1.1.6`, on `release/1.1`)

A patch release on `release/1.1`. It pins agentteams **`v1.1.4`** (`b82d78e7`). Derived repositories take it with
`researchteam update --ref v1.1.6`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.6 --tag agentteams=v1.1.4`.

- **agentteams pin v1.1.3 -> v1.1.4 (#180).** agentteams 1.1.4 pins its isolated build to `setuptools==84.2.1`
  (Rule S-10). Its installed code is 1.1.3's; only the version strings and the build requirements change. The
  `update` and `research` extras and `toolchain.lock` move together. The move rests on the first-party toolchain
  group (`agentteams --verify-toolchain-pin` passes). The same sync regenerated the agent surfaces with the PS-1 to
  PS-3 rules projection. `@security` passed it, with five conditions, all verified (OSV: no advisory on the vetted
  dependency set).
- **Autosync token scope (#179).** Both autosync workflows (`.github/workflows/agentteams-sync.yml` and the
  derived scaffold) now grant nothing at workflow level. The evergreen-PR lookup from #172 runs in its own job,
  `evergreen_pr`, with `contents: read` / `pull-requests: read`, and passes `open` to the `autosync` job as a job
  output. If the lookup fails, the gate still treats the state as unknown and uses the current branch's ref.
  `actions/checkout` now runs with `persist-credentials: false`, so the job's write token is not left in
  `.git/config` while the gate runs integrated code; the PR step authenticates with its own token input. The
  separate evergreen fetch step is gone, since `fetch-depth: 0` already fetches that branch. Derived repositories
  get the scaffold only at `init`, so an existing one copies `researchteam/scaffold/agentteams-sync-derived.yml`
  to `.github/workflows/agentteams-sync.yml` itself (a workflow change: its own `@security` review applies).
  Reported by Batallion's `@security`.

## 1.1.5 (tag `v1.1.5`, on `release/1.1`)

A patch release on `release/1.1`. It still pins agentteams **`v1.1.3`** (`cbd41a74`); moving to agentteams v1.1.4
is a separate step. Derived repositories take it with `researchteam update --ref v1.1.5`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.5 --tag agentteams=v1.1.3`.

- **`researchteam update` never replaces an unfenced `CLAUDE.md` or `.gitignore` (#173).** When the local file
  had no `researchteam:managed` fence and differed from upstream, approving the interactive prompt wrote the
  whole upstream file over it, behind a diff preview cut at 50 lines. Adopting repositories lost their own
  `CLAUDE.md` this way. Approving now appends the fenced managed block below the unchanged content, as
  `researchteam adopt` does; `--yes` still keeps the file as it is. Reported through infrastructuremanagement-40.
- **The autosync gate no longer strands an update on a branch with no PR (#172).** The gate took its baseline
  from `chore/agentteams-autosync` whenever that branch existed. After a failed PR step, or a PR closed without
  merging, a re-run reported "nothing to integrate" and finished green, and no PR was ever opened. The branch's
  ref now counts only while an open PR has the branch as its head. Both workflows look that up in a step of
  its own (`AUTOSYNC_EVERGREEN_PR_OPEN`), so no token reaches the gate step; if the lookup fails, the gate warns
  and uses the current branch's ref (`tests/test_autosync_evergreen_baseline.py`). Reported through
  infrastructuremanagement-40.
- **`python -m researchteam` and `python -m researchteam.cli` run the CLI (#165).** Before this, `python -m
  researchteam.cli` imported the module, did nothing and exited 0, so a script using it silently skipped every
  step. This adds `researchteam/__main__.py` and a `__main__` guard in `cli.py` (`tests/test_module_entry.py`).
- **Docs: no `--researchteam-tag` flag.** Earlier entries say derived repositories move with
  `--researchteam-tag <tag>`, but no researchteam command has that flag. The command is `researchteam update
  --ref <tag>`, followed by `python3 scripts/check_toolchain.py --write-lock --tag researchteam=<tag> --tag
  agentteams=<agentteams tag>`, which records the release lock. Batallion and SocialScienceHumanities
  reported this through infrastructuremanagement-40. The 1.1.4 entry is corrected; older entries are left as
  released.
- **Build requirements re-vetted (S-10, 2026-11-14; #161).** setuptools `84.1.0` → `84.2.1` and vcs-versioning
  `2.5.0` → `2.6.0`, both latest, past the cooldown and OSV-clean. setuptools-scm `10.3.4` and packaging
  `26.3` stay. This ends the in-cooldown setuptools 84.1.0 exception of 2026-10-24
  (`docs/release/build-requirements-2026-11-14.md`).

## 1.1.4 (tag `v1.1.4`, on `release/1.1`)

A patch release on `release/1.1` that pins agentteams **`v1.1.3`** (`cbd41a74`) and adopts the operator-signed
first-party toolchain group. Derived repositories take it with `researchteam update --ref v1.1.4`, then
`python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.1.4 --tag agentteams=v1.1.3`.

- **agentteams pin: `v1.1.1` (`2fe79c05`) → `v1.1.3` (`cbd41a74`, tag object `1f1ffe6b`).** `toolchain.lock` and
  the `update`/`research` extras move together. agentteams 1.1.2 introduced the first-party toolchain group
  (`--verify-toolchain-pin`, `--verify-toolchain-group`, `--sign-toolchain-group`), and 1.1.3 adds its lineage
  check. researchteam skips 1.1.2. 1.1.3's declared dependencies differ from 1.1.1 only in the `signing` extra:
  `cryptography==50.0.0` → `50.0.2`.
- **First-party toolchain group (operator rulings R9, T1-T3).** `.agentteams/toolchain-group.json` is the fleet's
  operator-signed group file: sequence 1, key `op-2026`, sha256 `a38d0484…a80a`. It covers agentteams, researchteam,
  baseAgent and mathAgents across 15 workspaces. It derives from the new root row `s10-first-party-releases-2026-11`
  in `security-decisions.log.csv`. Releases of group members skip S-10's 14-day cooldown. A pin move to one needs
  this repository's own `@security` review and a verified signed tag, with no per-release operator row
  (`docs/release-policy.md`). The vulnerability search, the S-9 tag check and the latest-stable rule still apply.
  The legacy `s10-cooldown-exempt:jlcatonjr/agentteams` entry stays until it lapses on 2027-02-01.
- **The autosync gate checks group pins.** After it writes the lock, the gate runs
  `agentteams --verify-toolchain-pin toolchain.lock --allowed-signers … --output .github/agents --description brief.json`:
  - exit 0: the group exemption applies;
  - exit 2 (no group file): no exemption is claimed and ordinary S-10 applies at review. This fails in upstream
    mode (researchteam is a group member) and passes in derived mode with a `::warning::` and a PR-body notice;
  - exit 1 and any other code fail, and so does an exit 0 for an untagged agentteams pin;
  - an agentteams without the flag fails with its own message.

  Before the check, a trust-root guard refuses a regen that moves `HEAD` or touches the group file, the verify
  keys or the decision log (untracked, ignored, skip-worktree and assume-unchanged entries count too). The guard
  stops accidents, not a hostile candidate; on release-locked runs the signed-tag check is the trust anchor.
- **S-10 re-vet (2026-11-13), `docs/release/constraints-2026-11-13.txt`:** rpds-py `2026.6.3` → `2026.9.1` (the
  cooldown hold lifts), cryptography `50.0.0` → `50.0.2` (50.0.0 was an oversight, not a hold), and pycparser `3.0` →
  `3.12`. The other six are unchanged and already latest, and OSV is clean for all nine. The gate and
  `bootstrap_toolchain.sh` use the new set, and the 2026-10-16 files stay because signed rows cite them.
- **Re-render with v1.1.3.** The constitution gains the self-contained "First-party toolchain group" rule on every
  surface. `@security`'s S-10 bullet becomes the toolchain-group form (`jlcatonjr/agentteams`, `baseagent`,
  `mathagents`), and the dangling "Rule 15" citations are gone. The exception registry records
  `toolchain_group_sequence: 1`, and the `AGENTS.md` install line moves to v1.1.3. Derived data is regenerated
  (memory index, build logs, vulnerability intel, bridge-manifest hashes).
- `scripts/check_toolchain.py`: the lock-format example now reads `v1.1.3`.

## 1.1.3 (tag `v1.1.3`, on `release/1.1`)

A patch release on `release/1.1` that pins agentteams **`v1.1.1`** (`2fe79c05`). Derived repositories take it with
`--researchteam-tag v1.1.3`.

- **agentteams pin: `v1.1.0` (`9b16fb54`) → `v1.1.1` (`2fe79c05`).** `toolchain.lock` and the `update`/`research`
  extras move together, and the lock records `agentteams.tag=v1.1.1`. agentteams 1.1.1 is 1.1.1-rc.2 plus release
  files: Claude teams get model defaults (orchestrator `claude-fable-5-2`, every other agent `opus`), and operator
  signing finds its key from the spec's `key_id`. Its declared dependencies are unchanged from 1.1.0. The re-render
  (Autosync run 43442533987, `--mode upstream`) changes no rule text on the four `@security` surfaces (only their
  vulnerability intel), moves the `AGENTS.md` install line, and regenerates derived data (build logs, memory index,
  bridge-manifest hashes, delivery receipt). S-10's local-repository carve-out for `jlcatonjr/agentteams` is present
  on all four.
- **Claude model defaults adopted.** All 33 front-mattered `.claude/agents/*.md` files gain a `model:` line
  (`orchestrator.md` → `claude-fable-5-2`, the others → `opus`) via infrastructureManagement's
  `scripts/operator/65-adopt-claude-model-lines.py`, one added line per file. `model` is a privileged key, so
  `--update --merge` only reports it, and researchteam's `--bridge-merge` does not re-emit the 18 bridge stubs
  (it does not pass the `bridge:copilot-vscode-to-claude:subagents` feature), so the lines are added once here and
  kept afterwards.
- **The autosync gate installs agentteams' signing backend, so CI renders keep operator-signed relaxations**
  (found 2026-11-12 in Autosync run 43324602697, PR #153).
  - **Defect:** the gate's vetted set left out `cryptography`/`cffi`/`pycparser`. Without them agentteams cannot
    verify an Ed25519-signed decision row, so it fails closed (correctly) and drops the relaxation that row
    authorizes. The CI render of the four `@security` surfaces therefore lost the S-10 carve-out for
    `jlcatonjr/agentteams` (registry entry active until 2027-02-01), while a `bootstrap_toolchain.sh` venv, which
    requires `cryptography`, kept it. The two renders differed, and every autosync PR over-tightened S-10.
  - **Fix:** `AGENTTEAMS_DEPS` is now the full vetted set from `docs/release/constraints-2026-10-16.txt`,
    including `cryptography==50.0.0`, `cffi==2.1.1` and `pycparser==3.0` (still `--only-binary=:all: --no-deps`).
    The gate fails before the regen if `cryptography` is not importable. Tests require the full set and cover the
    failure.

## 1.1.2 (tag `v1.1.2`, on `release/1.1`)

A patch release on `release/1.1`. It still pins agentteams `v1.1.0` (`9b16fb54`). Derived repositories take it with
`--researchteam-tag v1.1.2`, which re-syncs `scripts/agentteams_autosync_gate.sh`; the derived workflow's pip line
is a manual edit (see below).

- **Autosync installs are S-10 cooldown-safe** (request from infrastructureManagement, 2026-11-12; found in
  Batallion).
  - **Defect:** the autosync workflows (`.github/workflows/agentteams-sync.yml` and the derived
    `scaffold/agentteams-sync-derived.yml`) ran `pip install --upgrade pip`, which installs the newest pip. The
    gate also installed agentteams with its `jsonschema>=4.20` chain resolved unconstrained. In a derived
    repository under the 14-day cooldown, either could install a release published days earlier.
  - **Fix:** both workflows install `pip==26.2.2`. `scripts/agentteams_autosync_gate.sh` installs the vetted
    base set from `docs/release/constraints-2026-10-16.txt` (embedded as `AGENTTEAMS_DEPS`, because derived
    repositories do not receive that file) with `--only-binary=:all: --no-deps`. It then installs agentteams
    `--no-deps` and runs `pip check`. If an agentteams commit needs a dependency outside the set, the gate
    fails, so no PR opens and nothing unvetted is installed.
  - **Reach in existing derived repositories:** `researchteam update` syncs the gate script but not
    `.github/workflows/agentteams-sync.yml`, which a derived repository receives from
    `scaffold/agentteams-sync-derived.yml` only at `init`/`adopt` and owns afterwards. A release therefore
    brings the gate fix, but an existing repository keeps `pip install --upgrade pip` until its team edits that
    line to `python -m pip install "pip==26.2.2"` (the scaffold is the reference), or re-adopts.
  - **rpds-py hold:** the set keeps rpds-py at 2026.6.3, below the latest stable 2026.9.1 (past the cooldown
    since 2026-10-18, OSV none on 2026-11-12). See the vetting doc for the reason.

## 1.1.1 (tag `v1.1.1`, on `release/1.1`)

A patch release on `release/1.1`. It still pins agentteams `v1.1.0`. Derived repositories take it with
`--researchteam-tag v1.1.1`, which also re-syncs `scripts/check_toolchain.py`.

- **A final-release lock is no longer offered a release candidate** (agentteams row 691; found by
  infrastructureManagement on 2026-11-09).
  - **Defect:** `researchteam._release.newest_on_line` kept every tag on the line that sorted after the locked
    one, and `v1.1.1-rc.1` sorts after `v1.1.0`. So `check_toolchain.py --release-candidate` offered a stable
    lock a release candidate, and the autosync gate integrated it: baseAgent #324 moved `v1.1.0` to
    `v1.1.1-rc.1`. That broke the latest-stable rule.
  - **Fix:** from a final release, only final releases are candidates now. From a release candidate, newer
    candidates and finals stay eligible, and a newer final always wins over a candidate.
  - **New:** `is_prerelease(tag)`, and `newest_on_line(..., include_prerelease=None)`. The opt-in is
    `check_toolchain.py --release-candidate NAME --include-prerelease`, which the gate never passes. A
    deliberate rc pin (`--write-lock --tag name=<rc>`, with its own signed row) is unchanged.
  - **Compatibility:** `check_toolchain.py` applies the same rule itself when the installed researchteam is
    older than 1.1.1, so a re-synced script is safe on its own.
  - **Tests:** stable→rc refused, stable→newer stable past candidates, rc→final, rc→rc, the opt-in, and the
    older-package path.

## 1.1.0 (tag `v1.1.0`, on `release/1.1`)

The first stable 1.1 release, cut with agentteams `v1.1.0` in the coordinated order agentteams → researchteam →
derived repositories. It is `1.1.0rc5` plus the changes below. agentteams `v1.1.0` is its `v1.1.0-rc.17` code plus
release files only, and researchteam's checks against rc.17 (coordinated-release step RT-4) and v1.1.0 were green.
Derived repositories take it by pinning this tag (`--researchteam-tag v1.1.0`). It also carries every 1.0.4 fix
(merged forward, #146).

- **The pin moves to the signed agentteams `v1.1.0`** (tag object `093c38fd`, peeled `9b16fb54`; was
  `v1.1.0-rc.16`, `a036d09f`), in `toolchain.lock` (release-locked) and both extras. agentteams' declared
  dependencies are unchanged from rc.16 and rc.17, and OSV lists nothing for agentteams 1.1.0 or the installed set.
  The advisory researchteam self-pin moves to `903cfd1a`. Rows: `pin-agentteams-v1.1.0`.
- **Render:** researchteam is re-rendered on agentteams `v1.1.0`. One rule text changes, in the Copilot
  `@security` agent (`.github/agents`): the file-deletion rule no longer points to agentteams' Operator Decision
  Query, which is on agentteams `main` only and is deferred to 1.2 by operator ruling (2026-11-09). The Claude,
  Codex and Goose `@security` agents already lacked the pointer. Explicit operator confirmation for every
  deletion is still required. That agent's `security_rules_invariant` fence reads `v=20` where `main`'s render
  read `v=21`; the 1.1 line numbers that fence differently. S-10's local-repository carve-out is present on all
  four surfaces.
  The rest is churn: timestamps, vulnerability-watch data and build logs. Machine-path files are scrubbed (S-8).
- **infrastructure-management is an authorized manager team** (#148). `brief.json` lists
  `authorized_managers: ["infrastructure-management"]`, and each of the four surfaces' roster names exactly that
  team, with `is_management_repo` false and an empty directives ledger. A management directive still needs a valid
  HMAC signature and an exact, non-destructive task scope (C-4). The operator rendered and committed the roster.
  Rows: `management-roster-enroll:infrastructure-management`.
- **`researchteam init` names one signing step per agent surface** (#142). `materialize` gates each surface on
  its own decisions log, so the next-steps note now prints one `sign_security_decision.py --log <surface>/…` line
  for each surface the new project has, in place of a single clearance that left the others uncleared.

- **`researchteam init --adopt` scaffolds into a non-empty directory** (#59; masterTeacher handoff ticket 4.6). It is
  in 1.1.0 by operator ruling of 2026-11-06.
  - **Never overwrites.** No existing file is changed. `README.md`, `brief.json` and everything under `docs/` stay
    byte-identical.
  - **One exception.** An existing `CLAUDE.md` or `.gitignore` with no `researchteam:managed` block gets the block
    appended below its unchanged content, so the framework's rules reach Claude sessions and `update` can keep them
    current.
  - **Symlinks.** Paths that are symlinks are never written through. New files are created with
    `O_EXCL | O_NOFOLLOW`, so even a dangling link is refused at the moment of the write.
  - **Fails before writing.** A symlinked or non-regular key file, an unreadable `brief.json`, or a non-UTF-8
    `CLAUDE.md` / `.gitignore` is refused with nothing written. The `.researchteam` marker is written last, so a
    failed run can be retried.
  - **Git.** It runs `git init` only when the directory is not already inside a repository, and it never stages or
    commits, so uncommitted work is never swept into a scaffold commit. Inside an enclosing repository, `--remote`
    is ignored.
  - **Adopt report.** It lists the files added, kept, appended to and in conflict. It warns about kept files on paths
    the framework manages, because `researchteam update` or `materialize` will replace those later.
  - masterTeacher can retire `tools/bootstrap_researchteam.sh`, its move-aside workaround.

- **The bootstrap pins pip** (S-10; found by mathAgents, 2026-11-03). `scripts/bootstrap_toolchain.sh` upgraded pip to
  the newest release, which on 2026-11-03 was pip 26.3, published 2026-11-02 and so inside the 14-day cooldown. It now
  installs `pip==26.2.2`, the latest stable release past the cooldown, which has no OSV advisory. A test keeps the pin.

## 1.1.0rc5 (tag `v1.1.0-rc.5`, on `release/1.1`)

The fifth 1.1 release candidate. It moves agentteams to `v1.1.0-rc.16`, which closes the S-10 gap noted under 1.1.0rc4.
Derived repositories take it by pinning this tag (`--researchteam-tag v1.1.0-rc.5`).

- **The pin moves to the signed agentteams `v1.1.0-rc.16`** (tag object `75df2268`, peeled `a036d09f`), in
  `toolchain.lock` and both extras. In a governed project, rc.16 authorizes S-10's local-repository carve-out against
  `.github/agents` on every surface (agentteams #378/#379), so one signed `s10-cooldown-exempt:<owner/name>` row now
  covers Copilot, Claude, Goose and Codex. researchteam's Claude, Goose and Codex `@security` agents now name
  `jlcatonjr/agentteams` too. They use the registry entry the existing row created, so no new row was needed. The
  sandbox-relaxation, WASM-widen and adopt-merge gates stay per-surface. agentteams' declared dependencies are
  unchanged from rc.15, and OSV lists nothing for 1.1.0rc16. Rows: `pin-agentteams-v1.1.0-rc.16`.

## 1.1.0rc4 (tag `v1.1.0-rc.4`, on `release/1.1`)

The fourth 1.1 release candidate. It moves agentteams to `v1.1.0-rc.15`, which brings back the S-10 release cooldown
with two carve-outs, makes renders honour `frozen_surfaces`, and adds baseAgent's cross-surface fixes. Derived
repositories take it by pinning this tag (`--researchteam-tag v1.1.0-rc.4`).

- **The pin moves to the signed agentteams `v1.1.0-rc.15`** (tag object `167c8933`, peeled `9900fbd3`), in
  `toolchain.lock` and both extras (#139; supersedes the unmerged rc.14 pin #137 and the rc.12 autosync #136). Since
  rc.11 agentteams adds:
  - Project-Specific Rules projected onto every instruction surface;
  - `references/agent-surface-matrix.md` (now allowed in `validate_agentteams_update.sh`'s update scope);
  - a read-only `--query-index`;
  - renders that never write a path a frozen surface owns;
  - the restored S-10 cooldown (fence v20).
  
  Its declared dependencies are unchanged apart from the research extra's `pypdf>=6.21.2` floor, a CVE remediation
  since rc.12. The fresh OSV/GHSA search found nothing. Rows: `pin-agentteams-v1.1.0-rc.15`.
- **The S-10 release cooldown is in force again** (operator ruling 2026-11-03, signed row
  `s10-release-cooldown-restored`, #138), reversing the 2026-10-26 deprecation. It has two carve-outs:
  - **Vulnerability remediation.** A release that fixes a vulnerability that `pip-audit`, `npm audit`, `cargo audit` or
    an OSV.dev query found may be adopted inside the cooldown.
  - **Local interdependent repositories.** The cooldown does not apply to releases of this toolchain's own
    repositories.
  
  `docs/release-policy.md` is updated to match.
- **researchteam exempts `jlcatonjr/agentteams` from the cooldown** (`brief.json` `s10_cooldown_exempt_repos`, signed
  row `s10-cooldown-exempt:jlcatonjr/agentteams`; a 90-day sunset, re-checked on every render). Known gap: in rc.15
  only the Copilot surface's `@security` names it. The Claude, Goose and Codex surfaces read their own decision logs and
  still apply the cooldown to agentteams. That is stricter than intended, never looser. agentteams' fix (one canonical
  governance log for S-10) is planned for `v1.1.0-rc.16`, and needs no new row here.
- **Managed docs, from mathAgents' 2026-10-28 handoff.**
  - `docs/agentteams-update-policy.md` gains *Derived Repositories*: in a derived repo, an update is a refresh plus
    a projection to every unfrozen surface; a repo can state its own procedure in `CLAUDE.md` after the managed
    block; and a paused schedule means dispatch only.
  - `docs/retrieval-surfaces.md` no longer names one fixed bridge pair.

## 1.1.0rc3 (tag `v1.1.0-rc.3`, on `release/1.1`)

The third 1.1 release candidate. It moves agentteams to `v1.1.0-rc.11`, so derived repositories can take the
vulnscan-executor fixes by pinning this tag (`--researchteam-tag v1.1.0-rc.3`).

- **The pin moves to the signed agentteams `v1.1.0-rc.11`** (tag object `242add53`, peeled `19ba0943`), in
  `toolchain.lock` and both extras (#132, via the agentteams C1 rollout). rc.8–rc.11 change only vulnscan's remediation
  pipeline (daily agent, gateway, executor). They add goose 1.54 wire compatibility, repo aliases, `close-superseded`
  with a merge digest, the handoff gate, git-lfs, `agent.reasoning`, refusal of `includeIf.*` git config, and `open-pr`
  reuse of an open PR that carries the same change. The only rendered change is the `@security`
  agent's vulnscan S-VM text and the vulnerability-watch references. agentteams' declared dependencies are unchanged, and
  the fresh OSV/GHSA search found nothing (pypdf is now 6.21.4). Rows: `pin-agentteams-v1.1.0-rc.11`.
- **The autosync fails loudly instead of quietly (#127, #129; dependency-audit F-5).** The unlocked gate path fails when
  `git ls-remote` cannot resolve agentteams `main`. A detected change that opens no PR now fails the run, unless
  `create-pull-request` reports `none`. Existing derived repos copy the new workflow step from
  `researchteam/scaffold/agentteams-sync-derived.yml` by hand, because the scaffold isn't synced.
- **Other hardening from the 2026-10-27 open items (#127).** GitHub Actions are SHA-pinned in both workflows, and a
  test enforces it (F-4). `fetch_raw` and `fetch_tarball` retry once on a network error (F-9). `doctor` reports pandoc
  and the scholarly tooling, for information only (F-2, P3-12). The literature-library suite and an end-to-end
  retrieval smoke test run under pytest (P1-2), and `conflict-log.csv` is seeded (OI-2026-10-19-11).
- **Docs and housekeeping.** The stale-fact audit was refreshed for the 1.1 line (#124). The orphaned
  egyptian-cosmopolitanism plans were removed (#125). The 1.0.3 entry was merged forward (#128).

## 1.1.0rc2 (tag `v1.1.0-rc.2`, on `release/1.1`)

The second 1.1 release candidate. It moves agentteams to `v1.1.0-rc.7` and retires the S-10 release cooldown, so derived
repositories that pin this tag get the deprecation (their gates refuse rc.7 until researchteam pins it).

- **The pin moves to the signed agentteams `v1.1.0-rc.7`** (tag object `2c6b25fc`, peeled `decbcda8`), in `toolchain.lock`
  and both extras, by the autosync gate (`--write-lock --sync-extras`). It brings agentteams #299 (the S-10 cooldown is
  deprecated; the rendered `@security` rule is now fence v17 on every surface) and #296 (root-brief `sandbox/` sync;
  researchteam's `sandbox/` files already match the rc.7 templates). Rows: `pin-agentteams-v1.1.0-rc.7`.
- **The S-10 release cooldown is deprecated** (operator ruling 2026-10-26, signed row `s10-release-cooldown-deprecated`).
  A release is adopted once its exact version passes the known-vulnerability search and, for a release-key tag, the
  signature checks; every pin row still records that search. `docs/release-policy.md` and the vetting record are
  updated; the earlier cooldown exemptions stay in the log as history. This closes the `research` extra's cooldown gap
  noted under 1.1.0rc1; its packages had no OSV advisory.
- **Correction to the signed `s10-release-cooldown-deprecated` row:** its text says the deprecation ships in agentteams
  "v1.0.3+/v1.1.0-rc.7+". On the 1.0 line it ships in **v1.0.4** (v1.0.3 predates the ruling and carries only #296).
  The row is signed and stays as is; what it authorizes is unaffected. Pin v1.0.4 or later for the deprecation on 1.0.

## 1.1.0rc1 (tag `v1.1.0-rc.1`, on `release/1.1`)

The first 1.1 release candidate. researchteam 1.1 supports agentteams 1.1, which adds dependency-vulnerability
scanning (`python -m agentteams.vulnscan`) and per-project scanning intent in the brief. `release/1.1` is cut from
`main` here; `release/1.0` stays open for `v1.0.N` backports. Derived repositories move to 1.1 only by pinning this
tag (`--researchteam-tag v1.1.0-rc.1`), keeping the order agentteams → researchteam → derived.

### agentteams 1.1 (#114, #115, #116, #120)
- **The pin is the signed agentteams `v1.1.0-rc.6`** (tag object `7645e308`, peeled `0ef4404c`), in
  `toolchain.lock` (release-locked on the 1.1 line) and in both the `update` and `research` extras (#120). It
  includes agentteams' rc.4 security fixes (Copilot agent-file bypass, DLP secrets failing closed, goose recipe
  hidden-key check), rc.5 (Linux agent mode) and rc.6 (prefixed requirements scanned, macOS gate-8 fix). The line
  first moved to `v1.1.0-rc.2` (#116). Every move is covered by operator-signed `@security` rows:
  `release-line-agentteams-1.1` (the trust change from the 1.0 to the 1.1 line) and `s10-release-key-exemption-1.1`
  (the 14-day cooldown is waived for verified 1.1-line release-key tags only; third-party packages keep it, with a
  fresh OSV/GHSA search at every pin) (#115), and one pin row per tag (`pin-agentteams-v1.1.0-rc.2`,
  `pin-agentteams-v1.1.0-rc.6`). The rc.2 render refreshed the Claude and Codex orchestrators'
  `available_workflows` (held by the shrink guard since a hand-splice) and the team builder, which now asks for a
  scanning level.
- **Known gap:** the `research` extra is outside the S-10 vetting; it resolves packages inside the cooldown
  (`docs/release/s10-dependency-vetting-2026-10-16.md`). Use the `update` extra, or decide constraints first.
- **The upstream lock and extras move together.** `check_toolchain.py --write-lock --sync-extras` also points the
  `update`/`research` extras in researchteam's own `pyproject.toml` at the new agentteams commit, and refuses to
  write the lock when an extra cannot follow (another repository). The autosync gate passes it in `--mode
  upstream` only; a derived repository's `pyproject.toml` is never rewritten. `pyproject.toml` is now a
  security-relevant path in the gate's PR body.
- **`toolchain.lock` keeps its comments.** `--write-lock` rewrites an existing lock in place, so a project's own
  policy header and notes between pins survive (mathAgents' header was replaced before). Only a new lock gets the
  fixed header.
- **Dependency-scanning intent.** `brief.json` and the scaffold brief carry `"vulnerability_scanning": {"level":
  "scan"}` (agentteams 1.1). `researchteam init --vulnscan-level off|scan` sets it; `remediate` stays an operator
  choice (`agentteams --set-vulnscan`, which edits only that block of the user-owned brief).
- **Docs.** The release policy gains the 1.1 line (`release/1.1`, the line-move row, the 1.1 S-10 exemption); the
  pyproject comment and the update policy no longer name a pinned version, so they cannot go stale.

### Documentation site (#111)
- **Documentation site.** An MkDocs Material site (`mkdocs.yml`, `docs_src/`) with a CLI reference, a bridge
  reference and a per-module API reference, deployed to GitHub Pages at https://jlcatonjr.github.io/researchteam/
  by `.github/workflows/docs.yml` (pinned actions, hash-locked build dependencies in
  `.github/ci/requirements-docs.txt`, strict build with anchor checks on pull requests, deploy from `main` only),
  the same pipeline as agentteams. The README links it at the top. `tests/test_docs_site.py` keeps the site in
  step with the code, in both directions: a module without a page, a public name missing from its page, a CLI
  command or flag missing from the CLI reference (or documented but gone), and bridge commands that differ from
  the bridge reference all fail it. These files stay in this repository: none is synced by `update`, and `init`
  now skips `mkdocs.yml`, `docs_src/` and `.github/ci/requirements-docs.txt`, as it already skipped
  `.github/workflows/`.

### Fixes found while writing and auditing the API reference (#111)

- **`init --ref <commit>` works.** The help promised a SHA, but only branch and tag archives were tried. A 7–40 hex
  ref now falls through to the commit archive, and the marker records the full SHA. Fetch failures are a
  one-line error and exit 1 (was a traceback), and a ref with `.`/`..` segments, a `refs/pull/` head or other
  unsafe text is refused first.
- **Commits must be reviewed history.** GitHub serves every commit in a repository's fork network under the
  parent's URLs, so a SHA alone does not prove a commit was reviewed. `init --ref <commit>` now requires the
  commit to be on `main` or a `release/*` branch (asked through the GitHub API; refused when that cannot be
  confirmed). `update` with a commit ref refuses one GitHub says is on neither and warns when GitHub cannot
  answer. A `GITHUB_TOKEN` or `GH_TOKEN` raises GitHub's limit of 60 unauthenticated requests an hour.
- **`init` writes nothing until the archive checks out.** The download and a check of every member happen
  before the directory is created, so a failed fetch no longer leaves an empty directory. An archive with an
  absolute or `..` member is refused whole. Extraction confirms every destination is inside the target, and
  link members are skipped with a warning. A later failure names the incomplete project; nothing is deleted.
- **One `.researchteam` reader.** `update`'s fetch ref and the drift / pristine-check ref could disagree on
  `ref=foo` or `ref = "foo"`. `ref`, `layer1` and `is_upstream` are now all read by `_personalize.read_marker`:
  first occurrence wins, a trailing ` #comment` is dropped, and one pair of quotes is stripped. Note:
  `is_upstream = "true"` now counts as true. `update` refuses an unsafe resolved ref.
- **The agentteams provenance guard refuses unverifiable installs.** A VCS install now passes only from
  `github.com/jlcatonjr/agentteams`. A fork or mirror, a remote archive install, or an index install (agentteams
  is not on PyPI) is refused unless `RESEARCHTEAM_ALLOW_UNVERIFIED_AGENTTEAMS=1`, and so is an agentteams commit
  that GitHub reports is not on its `main` or a `release/*` branch (a fork's commit installed through the upstream
  URL); when GitHub cannot answer, the install runs with a warning. URLs with an unexpected port are not treated as
  the canonical repository. This includes a non-default
  `AGENTTEAMS_GIT` in the autosync gate. `RESEARCHTEAM_ALLOW_AGENTTEAMS_SNAPSHOT` still covers local snapshots
  only.
- **`library-query -k N`** no longer drops query words or a project name equal to `N`. A missing, non-integer
  or < 1 value is a usage error, and every usage error exits 2.
- **Removed `open-reader` / `open-summary`** from the bridge. They printed fixed `Projects/ZeldaTimeline/` paths
  that no derived repo has. Derived repos lose them on their next sync, and a call now prints the help and
  exits 2.

### CI
- The docs build pins certifi 2026.10.19, which fixes the critical GHSA-6q48-6c7w-9gw2, adopted inside the S-10
  cooldown on the operator's instruction (#112, #118). setuptools 84.1.0 for the test build (#117).

## 1.0.4 (tag `v1.0.4`, on `release/1.0`)

A patch release on `release/1.0`. It moves agentteams to `v1.0.7` and brings the 1.0 line up to the S-10 policy the
1.1 line adopted in 1.1.0rc4 and rc5. Derived repositories that stay on 1.0 take it by pinning this tag
(`--researchteam-tag v1.0.4`).

- **The pin moves to the signed agentteams `v1.0.7`** (tag object `37531c96`, peeled `8b934600`; was `v1.0.0`,
  `cc5b8c9e`), in `toolchain.lock` and both extras. agentteams' declared dependencies are unchanged from `v1.0.0`,
  and OSV lists nothing for the installed set. The advisory researchteam self-pin moves to `v1.0.3` (`2764f7c8`).
  Rows: `pin-agentteams-v1.0.7`.
- **S-10 cooldown restored, with the local-repository carve-out.** The 14-day release cooldown is back in force.
  It never blocks fixing a vulnerability, and it does not apply to releases of the operator's local,
  interdependent repositories. `brief.json` now lists `s10_cooldown_exempt_repos: ["jlcatonjr/agentteams"]`. The
  decisions log and `exception-registry.json` now match `main`'s: the log is append-only, and it already holds
  the signed `s10-release-cooldown-restored` and `s10-cooldown-exempt:jlcatonjr/agentteams` rows, so neither is
  signed again. The `@security` agents on all four surfaces (Copilot, Claude, Goose, Codex) name
  `jlcatonjr/agentteams` in Rule S-10, and a HALT in any one surface's own log still removes it there.
- **The bootstrap pins pip** (#141). `scripts/bootstrap_toolchain.sh` installs `pip==26.2.2` in place of the
  newest pip, which on 2026-11-03 was inside the cooldown.

## 1.0.3 (tag `v1.0.3`, on `release/1.0`)

A patch release on `release/1.0` that backports two fixes from `main`. The agentteams pin is unchanged (`v1.0.0`,
`cc5b8c9e`), so there is no new pin row. The agentteams #249 fix (the Codex write-policy fence) is not in any
agentteams 1.0.x release yet, so it goes in a later 1.0.x (operator ruling 2026-10-27).

- **Frozen Goose owns its extras (#98).** agentteams' Goose emitter writes `.goosehints`,
  `scripts/goose-run-resilient.py`, `scripts/goose-openrouter-route-proxy.py` and
  `scripts/goose-coordination-mcp.py` outside `.goose/`. researchteam skipped the Goose render and every bridge
  while `goose` is frozen, so nothing wrote these files. A frozen `goose` now owns them too, so a write to any of them fails closed.
- **The release trust root accepts only the release key (#102).** The "Release trust root" step in both
  `.github/workflows/agentteams-sync.yml` and the derived scaffold wrote whatever `AGENTTEAMS_ALLOWED_SIGNERS`
  held. It now requires exactly one `<principal> namespaces="git" <type> <key>` line whose key matches the
  pinned release-key fingerprint (`RELEASE_FP`), and fails closed otherwise. Rotating the key is a reviewed edit
  to `RELEASE_FP`, never a secret change. Existing derived repos must hand-copy the step from
  `researchteam/scaffold/agentteams-sync-derived.yml`, because that file isn't synced
  (`docs/agentteams-update-policy.md`).

## 1.0.2 (tag `v1.0.2`, on `release/1.0`)

A patch release on `release/1.0` with two fixes found during Batallion's v1.0.0 sync. The agentteams pin is
unchanged (`v1.0.0`, `cc5b8c9e`), so there is no new pin row.

- **Bootstrap installs `agentteams[signing]` (#100).** `scripts/bootstrap_toolchain.sh` installed agentteams
  without its `signing` extra, so every Ed25519 gate check in a derived repo's `.venv` failed closed. It now
  installs the extra under the S-10 vetted `cryptography==50.0.0`, `cffi==2.1.1` and `pycparser==3.0`
  (embedded, because derived repos don't receive `docs/release/`; a test keeps them equal to
  `docs/release/constraints-2026-10-16.txt`), and fails if `cryptography` still isn't importable.
- **`CLAUDE.md` managed block (#101).** The layer-1 pass is described as skipped under `layer1 = off`, and a
  release-locked `toolchain.lock` as syncing layer 2 from the verified tag. The `docs/release-policy.md` link
  points upstream, since derived repos don't receive that file.

## 1.0.1 (tag `v1.0.1`, on `release/1.0`)

A patch release on `release/1.0`. It fixes the 1.0.0 known limitation, so consumers can resume the AgentTeams
Autosync once they pin 1.0.1. The agentteams pin is unchanged (`v1.0.0`, `cc5b8c9e`), so there is no new pin row.

- **Frozen surfaces (#94).** `brief.json` `frozen_surfaces` is the contract shared with agentteams 1.0.x.
  - It takes ids from `copilot-vscode`, `copilot-cli`, `claude`, `goose`, `agents-md`, `codex` and `grok`. An
    unknown id, a duplicate or a non-array value refuses the run.
  - researchteam never renders, merges, projects, bridges, Notes-syncs or managed-syncs into a listed surface's
    paths. `codex` behaves like `--no-codex`.
  - The root `AGENTS.md` is frozen when `codex`, `goose` or `agents-md` is listed. While it is frozen, **no
    bridge is refreshed**, because every `--bridge-merge` writes `AGENTS.md`.
  - `update` and `materialize` check every frozen path on every exit. A frozen `AGENTS.md` that an unfrozen
    render wrote is restored; any other change fails the run closed.
  - An unfreeze is constraint-relaxing. It needs an Ed25519-signed `unfreeze-<surface>` decision row that the
    pinned agentteams itself derives as relaxing. agentteams v1.0.0 can't make that derivation, so every
    unfreeze refuses until agentteams 1.0.x.
  - `doctor` reports the frozen set and any pending unfreeze.
  - Known limitation: a reviewed commit that removes a surface and its `.researchteam` record together isn't
    caught here. agentteams' freeze manifest covers it.
- **Environment files ignored (#85).** The managed `.gitignore` block ignores `.env`, `.env.*` and `*.env`, and
  allows `.env.example` and `.env.template`.
- **Docs (#84, part of #92).** A neutral release-lock example; collaborators need `allowed_signers` too. The
  citation-audit protocol, the orchestrator's notes and the bridge help now describe the defect classes
  added in 1.0.0 (#87), exit 2 and `--bib`. Two more citation-integrity scenarios.
- **Self-pin:** the advisory `researchteam=` line moves to `v1.0.0` (`a21e7db7`).

## 1.0.0 (tag `v1.0.0`, on `release/1.0`)

The first stable release, cut with agentteams `v1.0.0` in the joint order agentteams → researchteam →
mathAgents → baseAgent. It is `1.0.0rc3` plus the release changes below and one fix made after rc.3. By
operator ruling (2026-10-18) there is no rc.4 and no further soak.

- **agentteams pin:** `v1.0.0` (tag object `5b0ac774`, peeled `cc5b8c9e`), in the lock (release-locked) and
  both extras. The operator-signed `@security` row `pin-agentteams-v1.0.0` names the tag object and the
  peeled commit. pyproject changes only the pin lines, so the S-10 vetting carries over.
- **Self-pin:** researchteam's own advisory `researchteam=` line moves to rc.3 (`3358b6c2`), the release it
  was last verified with.
- **Render:** researchteam is re-rendered on agentteams `v1.0.0`. The change is churn only: the agentteams
  version and commit, timestamps and the live vulnerability-watch data. Machine-path files are scrubbed,
  as the autosync gate does (S-8).

### Changed after rc.3

- **The citation audit no longer reports PASS without checking (#87).** `scripts/check_citation_integrity.sh`
  (`bridge citation-audit`), the fail-closed gate before compiling cited deliverables, could print PASS and
  exit 0 in two cases:
  - **No writable temp dir.** This happens in a sandboxed agent, for example. The audit now honours
    `TMPDIR` and exits **2** ("nothing was checked") when it can't write its work or output.
  - **The bibliography is outside the project.** This includes the scaffold default
    `references/bibliography.bib`. The DUP, META, LINK, CU, RM and REFURL checks never ran. The audit now
    looks for `--bib PATH` first, then the project's own `*.bib`, then the repo-level `references/*.bib`.
  - **Intended behaviour change:** a deliverable that cites sources but has no `.bib` anywhere now gives
    `DEFECT[NOBIB]` (exit 1), and an audit that passed vacuously may now report real defects.
  - This change was not in an RC. It ships in 1.0.0 by operator ruling (2026-10-18), because the defect was a
    false PASS on the anti-fabrication gate. CI runs its 57 scenarios. Backported by `cherry-pick -x` of
    `f8b7523`.

### Known limitation

- **The managed autosync gate does not honour frozen Codex and Goose surfaces.** The fix ships in
  researchteam 1.0.1. Keep the AgentTeams Autosync paused until consumers pin 1.0.1.

### Held for 1.0.1 (on `main`)

- #84 (update-policy docs) and #85: the managed `.gitignore` block will ignore `.env`, `.env.*` and `*.env`,
  and allow `.env.example` and `.env.template`. Until then, derived repos keep their own env-file ignore lines.

## 1.0.0rc3 (tag `v1.0.0-rc.3`, on `release/1.0`)

The third release candidate, required by the shared release policy (§6, 2b) once agentteams cut `v1.0.0-rc.14`.

- **agentteams pin:** `v1.0.0-rc.14` (peeled `c22aca0e`), in the lock (release-locked) and both extras. rc.14
  changes agentteams' proposal runner, MCP grant revocation and the integrity check for a clean Claude team.
  pyproject changes only the version line, so the S-10 vetting carries over. researchteam is re-rendered on
  rc.14 (churn only).
- **Notes sync leaves bespoke agents alone (#79; mathAgents).** An agent whose upstream-owned part is
  customised (the same check as #50), or that `brief.json` lists under `researchteam_notes.exclude`, is
  skipped on every surface and left byte-identical. A malformed `researchteam_notes` syncs no Notes block
  at all until it is fixed.
- **Derived repos verify a release-locked researchteam before installing it (#77, #78).** The derived
  workflow's trust-root step now runs first. For a lock with `researchteam.tag`, the runner's own `git`
  checks that the tag is in researchteam's refs, is annotated, verifies against `AGENTTEAMS_ALLOWED_SIGNERS`
  and peels to the locked commit. Only then is that commit installed. The derived workflow isn't synced, so
  derived repos adopt this step in their first release-lock PR.
- **CI runs the tests (#75, #76).** `.github/workflows/tests.yml` runs pytest and the bridge validator on
  `main` and `release/**`, on Python 3.10 and 3.13. The actions are SHA-pinned and the test dependencies are
  hash-locked and S-10-vetted.

## 1.0.0rc2 (tag `v1.0.0-rc.2`, on `release/1.0`)

The second release candidate. The joint soak moved to agentteams `v1.0.0-rc.13` (operator ruling 2026-10-17),
so it tests exactly what ships.

- **agentteams pin:** `v1.0.0-rc.13` (peeled `03592ea2`), in the lock (release-locked) and both extras. rc.13
  changes only agentteams' macOS proposal runner, which researchteam does not use. pyproject changes only the
  version line, so the S-10 vetting carries over. researchteam is re-rendered on rc.13.
- **The rc.1 soak's findings (#70):**
  - `check_toolchain`'s version probe runs isolated (`python -I`), so an editable build's `*.egg-info` can no
    longer make a release-locked `--write-lock` fail closed;
  - the upstream sync workflow installs the commit being synced, not `main`.
- Closing-audit fixes for rc.1. researchteam's own `toolchain.lock` self-pin moves to the rc.1 commit
  (advisory; no `researchteam.tag` upstream). The autosync ref records agentteams rc.12. The release policy
  states the frozen-Codex exception (shared policy §5) and the upstream self-pin rule. Doc wording is
  corrected.
- Note for operators: once a decisions log is migrated to the signing schema and `enforce_decision_signing`
  is on, older **unsigned** rows (such as researchteam's own `commit-scaffold-fixes` from 2026-09-30) no
  longer clear any action. Sign a fresh row instead.

## 1.0.0rc1 (tag `v1.0.0-rc.1`, on `release/1.0`)

The first 1.0 release candidate. It is cut jointly with agentteams `v1.0.0-rc.12`, mathAgents and baseAgent
under the shared v1.0.0 release policy. The 1.x line supports agentteams 1.x.

### Release-locked pins (#49, #67, formerly #52)
- The agentteams pin moves to the signed `v1.0.0-rc.12` (peeled `69fe9447`), in `toolchain.lock` and in
  both the `update` and `research` extras. `check_toolchain.py` fails when an extra and the lock disagree.
- A `<name>.tag=vX.Y.Z` line in `toolchain.lock` release-locks that pin. The autosync gate then follows
  the newest verified signed tag on the `vX.Y` line, never `main`. It never rewrites a locked pin to an
  untagged commit, and it fails closed when verification or the lock write fails.
- Tag verification (`researchteam/_release.py`) requires all of these:
  - an annotated tag;
  - `git tag -v` passing against `allowed_signers`, with repository, global and system git config
    neutralised;
  - a pinned release-key fingerprint, read from git's stderr only;
  - the tag object the remote advertises.
- `researchteam update` syncs Layer 2 from the lock's verified researchteam tag instead of `main`.
- The S-10 release-key cooldown exemption and the dependency vetting (rc.10, carried over to rc.11 and rc.12) are
  recorded under `docs/release/`.

### Fixes
- `update` no longer replaces a derived repo's customised `interpretation-advisor.agent.md`. It compares
  against the template at the repo's pinned researchteam commit, keeps customised files under `--yes`, and
  adds `--accept-upstream PATH` (#50; reported by mathAgents).
- Codex is orchestrator-only (agentteams #210). `brief.json` sets `write_policy: orchestrator-only` for
  codex with a confined `privilege_profile`. The interop projection path now fails fast with a clear
  message instead of agentteams' opaque refusal. Skills still project (#51). After a native render,
  `update` names any `.codex/agents` agent file the render didn't generate, such as the stale projected
  `tool-pandoc.toml`, which is removed in the rc.12 render (#56, #63).

### Versioning and derived repos
- The version is derived from git release tags (setuptools-scm). A commit between tags builds the next
  version as `.devN`, so `pip install --upgrade` always sees a change. Build requirements are S-10-vetted
  exact pins (#57; masterTeacher 4.5).
- Expert handles in upstream-shipped text and Notes sync follow the derived repo's own components (masterTeacher 4.3).

- `scripts/sign_security_decision.py` refuses an HMAC key under 32 bytes or that looks like a placeholder,
  matching agentteams 1.0.0rc12 (#60; masterTeacher 4.1).
- `update` warns when `brief.json` omits fields the native surfaces infer by scanning the repo
  (`retrieval_integration`, `tools`), because the surfaces' rosters can then differ. This is a known 1.0
  limitation; one scan rule for every surface is planned for 1.0.1 (#62, #61; masterTeacher 4.4).

- `researchteam update --no-codex` leaves Codex unchanged, for repos that keep Codex frozen in 1.0 because
  their roster has adopted agents (shared policy §5) (#64).

### Signing and the rc.12 render
- Operator decision signing is set up: the `op-2026` Ed25519 verify key is provisioned, the decisions log
  is migrated to the signing schema with `text_digest`, and six operator-signed rows are recorded
  (release-policy-1.0, the S-10 exemption, the rc.12 pin, and the #210 Codex decision on two teams) (#65).
- `enforce_decision_signing` is back on for every surface. It had been off since #48, until keys and a
  signing workflow existed; an unsigned authorizing row is now refused (#66).
- researchteam is rendered on agentteams rc.12. Codex is native and orchestrator-only, the stale projected
  `tool-pandoc.toml` is removed, and the Codex interpretation-advisor is synced from `.github` once (#66).

### Hygiene and review
- Drift and above-notes now split at the same CRLF-safe Notes heading, and the package has one lock
  parser (#54, #67).
- CODEOWNERS routes the release trust paths (pins, tag verification, signed decisions, verify keys) to
  the operator (#55).

### Since 0.2.0
- Toolchain pinning per repository, and the agentteams beside researchteam is run (#35, #39).
- Drift reporting: frozen fences, seeded-file drift and stale bridges (#36, #43).
- The managed interpretation-advisor and upstream-authored Notes blocks (#38).
- The historical-context protocol, its detector and advisor duties (#30).
- Native claude/goose surfaces stay current in merge mode, and bridges refresh after layer 1 (#34, #42).
- The autosync gate runs from a private copy, admits every surface layer 1 writes, and flags
  security-boundary paths (#31, #33).
- `layer1 = off` for hand-maintained repos (#41).
- Renders continue under orchestrator-only writes (#45, #46).
- `materialize` renders only reviewed agentteams code (#29).
