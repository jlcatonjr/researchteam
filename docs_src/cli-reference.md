# CLI Reference

The `researchteam` console script (`researchteam.cli:main`). Every subcommand and flag below is defined in
[`researchteam/cli.py`](https://github.com/jlcatonjr/researchteam/blob/main/researchteam/cli.py); the test
suite fails if this page and the parser drift apart.

```
researchteam [--version] <command> [options]
```

| Command | Description |
|---|---|
| [`init`](#init) | Scaffold a new project from the researchteam template |
| [`update`](#update) | Sync layer-2 managed files from upstream, then run agentteams update |
| [`personalize`](#personalize) | Regenerate project-specific `README.md` and `CLAUDE.md`'s header from `brief.json` |
| [`materialize`](#materialize) | Re-render the agent team from `brief.json` on every agent surface, then re-personalize |
| [`status`](#status) | Show marker info and CLI version |
| [`doctor`](#doctor) | Diagnose researchteam ↔ agentteams toolchain health |
| [`referee`](#referee) | Referee template catalog and run checks for a simulated peer review |

`update`, `personalize` and `materialize` run only inside a derived repo (they walk up from the current directory
for a `.researchteam` marker and exit 1 without one). `status` and `doctor` also work in the upstream repo.
`referee` works from any directory: its catalog is in the installed package and the user's store is under the
home folder.

---

## `init`

```
researchteam init [name] [--ref REF] [--remote URL] [--vulnscan-level off|scan] [--adopt]
```

| Option | Default | Meaning |
|---|---|---|
| `name` | current directory | Directory name for the new project |
| `--ref REF` | `main` | Upstream branch, tag or commit (short or full SHA) to scaffold from. A commit must be on `main` or a `release/*` branch (checked with the GitHub API; refused when it cannot be confirmed) and is recorded in full in `.researchteam` |
| `--remote URL` | none | Git remote URL to set as `origin` after init |
| `--vulnscan-level` | `scan` (the scaffold's) | `vulnerability_scanning.level` written into the seeded `brief.json`: `off` or `scan`. `remediate` is an operator choice, made later with `agentteams --set-vulnscan` |
| `--adopt` | off | Scaffold into an existing, non-empty directory (default: the current one) without overwriting any existing file. Existing files, including `README.md`, `brief.json` and `docs/`, stay byte-identical. The one exception: an existing `CLAUDE.md` or `.gitignore` with no `researchteam:managed` block gets the block appended below its unchanged content. Symlinked paths are never written through. Runs `git init` only if there is no repository, and never stages or commits. Prints an adopt report: added, kept, appended and conflicting paths, with a warning for kept files on framework-managed paths, which a later `update` or `materialize` will replace. Refused when `.researchteam` already exists (use `update`) |

Implementation: [`init`](api-reference/init.md).

---

## `update`

```
researchteam update [--yes] [--dry-run] [--layer2-only | --layer1-only] [--ref REF]
                    [--accept-upstream PATH]... [--no-codex]
```

| Option | Meaning |
|---|---|
| `--yes`, `-y` | Apply all file changes without interactive confirmation (required in CI) |
| `--dry-run` | Show what would change without writing any files |
| `--layer2-only` | Only sync layer-2 files; skip `agentteams --update --merge` |
| `--layer1-only` | Only run the agentteams merge (union descriptor); skip layer-2 file sync. Safe on the upstream repo; used by the auto-integration git hook |
| `--ref REF` | Upstream git ref to fetch from. Default: a release-locked `toolchain.lock`'s verified researchteam tag, else the `.researchteam` marker's `ref`, else `main`. With `--layer1-only` the lock is not consulted (marker ref, else `main`) |
| `--accept-upstream PATH` | Replace a locally customised managed file with upstream's copy anyway (previous file backed up; for `above-notes` files, Notes stay intact). Repeatable. Without it a locally customised or unverifiable file is kept unchanged, also under `--yes`. A file counts as un-customised when it matches upstream at the locked commit or at a final release no later than the target. Every `overwrite` file that `update` replaces, and every `above-notes` file it changes, is first backed up under `tmp/researchteam-backups/`. The pinned `scripts/term-index-core/` set is applied as one unit; its replaced files are backed up too. An agent or skill file whose upstream front matter may widen its grants is still kept under `--yes` |
| `--no-codex` | Skip refreshing the Codex surface (`.codex/agents`, `.agents/skills`); for repositories that keep Codex frozen for 1.0 |

When `toolchain.lock` release-locks researchteam but its tag does not verify, `update` refuses (fail closed; it
never falls back to `main`). Pass `--ref` to choose a ref deliberately.

The resolved ref must be a plain branch, tag or commit name; otherwise `update` exits 1 with a message
naming the ref, before fetching anything. A commit ref (other than the verified release-locked one) must be on
researchteam's `main` or a `release/*` branch, because GitHub serves a fork's commits under this repository's URL
too: `update` refuses a commit GitHub says is on neither, and warns and continues when GitHub cannot answer
(offline or rate-limited; a `GITHUB_TOKEN` raises the limit).

Implementation: [`update`](api-reference/update.md).

---

## `personalize`

```
researchteam personalize [--force]
```

| Option | Meaning |
|---|---|
| `--force` | Overwrite generated regions even if they were hand-edited since generation |

Refuses in the upstream repository (`is_upstream = true` in `.researchteam`). Implementation:
[`personalize`](api-reference/personalize.md).

---

## `materialize`

```
researchteam materialize [--yes] [--dry-run] [--copilot-only] [--adopt-orphans]
                         [--discard-user-regions] [--no-codex]
```

| Option | Meaning |
|---|---|
| `--yes`, `-y` | Skip the destructive-overwrite confirmation prompt |
| `--dry-run` | Show what would change without writing any files |
| `--copilot-only` | Re-render only the copilot-vscode surface (`.github/agents`); skip native surfaces |
| `--adopt-orphans` | Keep bespoke agents (no agentteams template) in every surface's roster (passes `agentteams --adopt-orphans`) |
| `--discard-user-regions` | Drop the user-editable `## Project-Specific Notes` / `## Project-Specific Rules` regions instead of carrying them into the re-rendered files (passes `agentteams --discard-user-regions`) |
| `--no-codex` | Skip refreshing the Codex surface after rendering |

Plain `update` merges with `--shrink-policy preserve` and will not re-brand enriched agent bodies; use
`materialize` after a domain or identity change in `brief.json`. Implementation:
[`update`](api-reference/update.md) (`run_materialize`).

---

## `workflow-sync`

```
researchteam workflow-sync [--workflow autosync|validate] [--yes] [--dry-run]
```

Rewrites a workflow from the installed researchteam's scaffold and keeps this repository's own top-level `on:` block. It prints a diff and asks before writing. With no answer on standard input (a script, a pipe, CI) it writes nothing, says so and exits 1; pass `--yes` there.

- `autosync` (the default) is `.github/workflows/agentteams-sync.yml`. Its schedule stays as the repository has it (#186). With no workflow present it writes the scaffold as shipped, whose weekly schedule is commented out.
- `validate` is `.github/workflows/researchteam-validate.yml`, a read-only workflow that runs `bash scripts/claude_researchteam_bridge.sh validate` on pull requests and on pushes to `main`. It is opt-in: `init` does not install it and `update` never touches it. With it, the checks inside `validate`, the term-index gate among them, cannot be skipped.

| Option | Effect |
|--------|--------|
| `--workflow autosync\|validate` | Which workflow. Default `autosync`. |
| `--yes` | Write without asking. |
| `--dry-run` | Show the diff only; write nothing. |

It refuses a symlinked path, a non-regular file, and a workflow without a block-style top-level `on:` key. For `validate` it also refuses an `on:` block that names `pull_request_target` or `workflow_run`. A workflow change gets the repository's own `@security` review.

---

## `status`

```
researchteam status
```

Prints the CLI version and the contents of the `.researchteam` marker, or a note that none was found.

---

## `doctor`

```
researchteam doctor [--drift] [--run-worker-selftest]
```

| Option | Meaning |
|---|---|
| `--drift` | Also check drift that needs the network or agentteams: seeded files vs upstream at the pinned commit, and `--bridge-check` per bridge (rewrites the gitignored bridge-check reports) |
| `--run-worker-selftest` | Opt-in: execute workspace `scripts/grok_x_worker.py --self-test` only after an exact SHA-256 match against `_manifest.py`, using `python -B -I` in a minimal allowlisted environment |

Implementation: [`doctor`](api-reference/doctor.md).

---

## `referee`

The template catalog and run checks of the
[Referee Simulation Protocol](https://github.com/jlcatonjr/researchteam/blob/main/docs/referee-simulation-protocol.md).
The rules are in the catalog contract, `researchteam/referee/catalog/CONTRACT.md`.

```text
researchteam referee lookup [--journal NAME] [--issn ISSN]... [--publisher NAME] [--field NAME]
                            [--subfield NAME] [--article-type TYPE] [--review-model single|double|open]
                            [--conference] [--run RUN_FOLDER] [--json]
researchteam referee register FOLDER [--answer keep|replace|version --diff-sha256 HASH [--new-id ID]]
researchteam referee rule LAYER/ID [--winner STORE]
researchteam referee harvest [--json]
researchteam referee attest RUN_FOLDER --manuscript FILE [--status STATUS --statement TEXT]
researchteam referee hash RUN_FOLDER [--verify]
researchteam referee prompt RUN_FOLDER PROMPT_ID
```

| Subcommand | What it does |
|---|---|
| `lookup` | Reports, for each layer L0 to L5, whether the catalog holds a template for the journal: `found`, `stale`, `missing`, `collision` or `damaged`. Run it before writing any referee material. It never returns another journal's standards. With a run folder it also applies the standing check |
| `register` | Saves a template folder into the first user store. If a different template of that layer and id exists, it shows the differences and asks: keep, replace (the stored version moves to `.history/`), or save as a new id. No flag skips the question |
| `rule` | Records which store `lookup` uses for a template that two stores hold differently |
| `harvest` | Lists user-store templates that are not bundled, with a mechanical sanitising check. Reads only. Fails closed without `deny-list.txt` in the first user store |
| `attest` | Records the requester's declaration about the manuscript in the run folder, once |
| `hash` | Fixes the SHA-256 of the run's inputs, once; with the verify flag, lists inputs changed since |
| `prompt` | Prints one launch prompt from the hashed prompts file, byte for byte |

Stores are read in this order: each folder in `RESEARCHTEAM_TEMPLATE_PATH`, each folder in `template_path` of
`~/.researchteam/config.json`, the default store `~/.researchteam/templates/`, then the bundled catalog. A user
store may not be inside a git worktree.

Without a terminal, `register` and `attest` write nothing when an answer is needed. They print the question and
exit `3`. The agent puts the question to the user and passes the answer back with the answer options shown above.

| Exit | Meaning |
|---|---|
| 0 | Done |
| 1 | A finding: a missing or stale layer, a changed input, a failed sanitising check, or an attestation whose status stops the run |
| 2 | A refusal or a usage error |
| 3 | An answer is needed and there is no terminal to ask in |

Implementation: [`referee`](api-reference/referee.md).

---

## `x-discourse`

Governed X-discourse literature and outreach review workspace lifecycle (`templates/x-discourse-review/CONTRACT.md`).

```text
researchteam x-discourse init PROJECT_SLUG [--projects-dir DIR] [--name NAME]
                              [--hard-cap-usd FLOAT] [--template-dir DIR]
                              [--worker-source PATH] [--require-worker] [--force] [--json]
researchteam x-discourse verify WORKSPACE [--require-pass] [--json]
researchteam x-discourse status WORKSPACE [--json]
```

| Subcommand | What it does |
|---|---|
| `init` | Materializes `templates/x-discourse-review/` into `<projects-dir>/<project-slug>/`, verifies any worker source against `_manifest.py`, and preserves user-owned `denylist.txt` and `bus/budget_ledger.json` |
| `verify` | Statically verifies worker SHA-256 integrity, Rule 5 `.bib` segregation (`x.com/` / `twitter.com/` / mirrors), workspace credential/local-path leaks, and distinct Pass 1 / Pass 2 `AUDIT_LOG.md` sections (`--require-pass` requires both `PASS`) |
| `status` | Prints a read-only summary of worker pin status, Pass 1 / Pass 2 audit states, and `bus/budget_ledger.json` spend vs. cap (failing closed on corrupt ledger JSON) |

Implementation: [`x-discourse`](api-reference/x-discourse.md).

---

## `--version`

```
researchteam --version
```

Prints `researchteam <version>`. The version comes from git tags via setuptools-scm.
