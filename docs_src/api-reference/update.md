# `_update_cmd` — ResearchTeam

Implementation of `researchteam update` and `researchteam materialize`. `update` syncs the layer-2 managed files from the upstream researchteam repository, using the merge strategy recorded for each file. It then syncs the upstream `researchteam:notes` blocks and runs the layer-1 `agentteams --update --merge` pass on every agent surface the repository has, followed by Codex and bridge refreshes. `materialize` is the separate, destructive path: an `agentteams --update --overwrite` re-render from `brief.json`, then a re-personalization of `README.md` / `CLAUDE.md`. Both run inside a frozen-surfaces guard. The guard refuses an unverified unfreeze, and it fails closed if anything under a frozen surface changed.

> *Source: `researchteam/_update_cmd.py`*

> **Stability.** This module is underscore-prefixed. The supported interface is the `researchteam` CLI ([CLI reference](../cli-reference.md)); the functions below are documented for contributors and may change between releases.

---

## Constants

| Name | Value / meaning |
|------|-----------------|
| `NATIVE_SURFACES` | `(("claude", ".claude/agents"), ("goose", ".goose/recipes"))`: native agent surfaces besides copilot-vscode (`.github/agents`) that a repo may carry. Each is a separate agentteams render target. |
| `TOOLCHAIN_HOOK_SCRIPT` | `"scripts/check_toolchain.py"`: the toolchain check looked for in `.claude/settings(.local).json` SessionStart hooks. |
| `TOOLCHAIN_HOOK_EXAMPLE` | `".claude/settings.toolchain.example.json"`: the file the operator is told to merge from. |
| `TERM_INDEX_HOOK_SCRIPT` | `"scripts/build_term_index.py"`: the term-index builder looked for in `.claude/settings(.local).json` hooks. |
| `TERM_INDEX_HOOK_EXAMPLE` | `".claude/settings.terms.example.json"`: the term-index hook example the operator is told to merge from. |
| `TERM_INDEX_PROTOCOL` | `"docs/term-index-protocol.md"`: the document the term-index messages point to. |
| `_P5A_FLAG` | `"--discard-user-regions"`: the agentteams flag that opts out of carrying user-editable regions across `--overwrite`. Its presence in `agentteams --help` is also the capability check for P5a. |
| `_LAYER1_OFF` | `{"off", "false", "no", "0"}`: values of `layer1 =` in `.researchteam` that disable layer 1. |
| `_LIMIT_KEYS` | `("tools", "agents")`: front-matter keys that limit an agent. Dropping one widens the grant. |
| `_GRANT_KEYS` | `_LIMIT_KEYS` plus `"allowed-tools"` and `"handoffs"`: keys whose names are compared, so that a name taken away is not reported. |
| `_INERT_KEYS` | Front-matter keys that grant nothing, such as `name` and `description`. A change to any other key counts as widening. |
| `_SCANNED_MANIFESTS` | `("pyproject.toml", "requirements.txt", "package.json", "Cargo.toml", "go.mod", "Gemfile")`: dependency manifests agentteams' project scan turns into tool agents. |
| `_CODEX_REFUSED` | Message printed (dry run) or used as the exit message (real run) when `.codex/agents` exists but `write_policy` does not put codex under orchestrator-only. |
| `_BACKUP_STAMP` | Per-run backup folder name (UTC `%Y%m%dT%H%M%S%fZ`). Set at import and reset at the start of every `update` run. |
| `_FROZEN` | `frozenset[str]`: the validated frozen-surface set of the current run; set by `_frozen_begin`, cleared by `_frozen_end`. |
| `_VERIFIED_LAUNCHERS` | `set[str]`: agentteams launchers that already passed `_preflight_agentteams` in this process, so several renders do not re-probe the same one. |

Merge strategies come from `_manifest.MERGE_STRATEGIES` (see [`manifest`](manifest.md)): `"fenced-preserve"` (`.gitignore`, `CLAUDE.md`), `"above-notes"` (`.github/agents/interpretation-advisor.agent.md`), and `"overwrite"` for any file not listed.

---

## Entry points

### `run_update(root, ref, yes, dry_run, layer2_only, layer1_only=False, accept_upstream=(), codex=True)`

> *Source: `researchteam/_update_cmd.py`*

`researchteam update`. Runs `_run_update_body` inside `_guarded` (the frozen-surfaces guard). Before the body runs, `codex` goes through `_codex_allowed`, which forces it to `False` (and says so) when `frozen_surfaces` lists `codex`.

**Args:**

- `root` (`Path`) — Repository root (holds `.researchteam`).
- `ref` (`str`) — Upstream git ref to fetch layer-2 files and Notes blocks from (resolved by `cli.main`).
- `yes` (`bool`) — Apply without interactive prompts.
- `dry_run` (`bool`) — Report what would change; write nothing.
- `layer2_only` (`bool`) — Sync layer 2 and Notes, skip everything from the agentteams pass on.
- `layer1_only` (`bool`) — Skip the layer-2 sync; run only the agent-side passes.
- `accept_upstream` (`list[str] | tuple[str, ...]`) — `overwrite` and `above-notes` paths to take from upstream although the local copy is customised or cannot be verified. An `above-notes` file keeps its Notes. The previous file is backed up.
- `codex` (`bool`) — `False` skips the Codex step (`--no-codex`).

**Returns:** `None`.

**Sequence.** `_guarded` first calls `_frozen_begin` (see [Frozen-surface guard](#frozen-surface-guard)). `_run_update_body` then does the following, in order:

1. Starts a new backup stamp. Exits if both `layer1_only` and `layer2_only` are set.
2. Reads `layer1_enabled(root)`. With `layer1_only` and layer 1 off, prints that there is nothing to do and returns. With layer 1 off otherwise, prints that only layer 2 is synced.
3. **`layer1_only` path** (then returns):
   1. `_run_agentteams(root, yes, dry_run)` — copilot-vscode merge pass.
   2. `_render_native_surfaces(..., overwrite=False)` — claude/goose merge passes.
   3. `_refresh_codex_unless_frozen(root, dry_run, codex)`.
   4. `_merge_bridges(root, dry_run)`.
   5. On the upstream repository only (`_personalize.is_upstream`), `_sync_notes(root, None, yes=True, dry_run)`, which copies its own `.github` Notes blocks into its other surfaces.
   6. `_print_frozen_summary(root, dry_run)`.
4. **Layer-2 sync.** Gets the profile from `brief.json` (`_read_brief_profile`), validates `layer2_keep` via `load_layer2_keep(root)` (exits non-zero on `Layer2KeepError`), and gets the file list from `managed_files_for(profile)`. `--accept-upstream` paths that are not overridable managed files (or are listed in `layer2_keep`) are reported and ignored. For each managed file:
   - Under a frozen surface: reported as `[frozen]`, skipped.
   - Listed in `brief.json` `layer2_keep`: reported as `[keep]`, skipped without fetching (also skips the byte-exact `scripts/term-index-core/` set). Before the loop, `_classify_keep` sorts the entries: one with no effect is reported as ignored, and security-relevant ones get one `[keep] WARNING` line (`_keep_warning`).
   - Fetched with `fetch_raw(UPSTREAM_REPO, ref, rel_path)`. A `RuntimeError` is recorded as a fetch error and the loop continues.
   - **Local file missing:** created (`[dry-run] Would create` under dry run).
   - **`above-notes`:** `_reconcile_above_notes` builds upstream's head plus the local Notes tail. If the upstream copy has no Notes heading, the file is kept and counted as skipped. Unless the path is in `accept_upstream`, `_above_notes_pristine` checks whether the local head still equals upstream at the pinned commit or at a released version. A customised or unverifiable file is kept under `--yes` or `--dry-run`, with `--accept-upstream` and `layer2_keep` hints. Interactively it goes to the prompt, whose default (No) keeps it. If upstream's front matter may widen a grant (`_grant_widening`), that is printed, and under `--yes` the file is kept (`Would keep` with a dry run). Before writing, the previous file is backed up to `tmp/researchteam-backups/<stamp>/<rel_path>`, and under `--yes` the first 50 diff lines are printed.
   - **`fenced-preserve`:** `_reconcile_fenced` replaces only the managed block (details below). Any warning is printed, and a kept file counts as skipped.
   - **`overwrite`:** when local differs from remote, `_is_pristine` checks whether local still equals upstream at the pinned commit or at a released version (unless listed in `accept_upstream`). A file that matched is updated; when a release matched, that release is printed. A locally customised or unverifiable file is kept under `--yes` or `--dry-run` (with `--accept-upstream` and `layer2_keep` hints) and goes to the `[y/N]` prompt interactively. Every replaced file is first backed up to `tmp/researchteam-backups/<stamp>/<rel_path>` and the path is printed, also after a match at the locked commit: the lock may name a fork's commit under the upstream repository name, or a version newer than the target. Under `--yes` the first 50 diff lines are printed only for an `accept_upstream` path. Widened grants are printed and refused under `--yes` as for `above-notes`, `--accept-upstream` included.
   - With a change pending: under dry run prints `Would update`. Interactively it shows up to 50 diff lines and asks `Apply? [y/N]`. Otherwise it writes the file and adds the execute bits to `.sh` files.
5. **Notes sync.** Unless the profile is `generic`, runs `_sync_notes(root, ref, yes, dry_run)`.
6. Prints a `Fetch errors:` header (stdout) and each fetch error (stderr), a summary (`N updated, N skipped, N errors`), `_toolchain_hook_note` when the toolchain check exists but is not wired to SessionStart, and `_term_index_hook_note` when a project has a term register and the term-index hooks are not wired.
7. Returns here if `layer2_only` or layer 1 is off.
8. **Layer 1:** `_run_agentteams` (copilot-vscode merge), `_render_native_surfaces(overwrite=False)`, `_refresh_codex_unless_frozen`, `_merge_bridges`, `_print_frozen_summary`.

Finally `_frozen_end` runs from a `finally`, whether the body succeeded or not.

**Exit behaviour:** exits non-zero on mutually exclusive flags, an invalid `frozen_surfaces` or `layer2_keep`, a refused unfreeze, a missing/unrunnable/unreviewed agentteams, a placeholder brief (real run), a non-zero agentteams exit, a Codex refusal (real run), or a changed frozen path.

**Example:**

```bash
researchteam update --dry-run
researchteam update --yes --accept-upstream .github/agents/interpretation-advisor.agent.md
researchteam update --layer1-only --no-codex
```

---

### `run_materialize(root, yes, dry_run, copilot_only=False, adopt_orphans=False, codex=True, discard_user_regions=False)`

> *Source: `researchteam/_update_cmd.py`*

`researchteam materialize`. Runs `_run_materialize_body` inside `_guarded`, with `codex` filtered through `_codex_allowed`.

**Args:**

- `root` (`Path`) — Repository root.
- `yes` (`bool`) — Skip the overwrite confirmation and pass `--yes` to agentteams.
- `dry_run` (`bool`) — Pass `--dry-run` to agentteams; skip the prompt and the re-personalization.
- `copilot_only` (`bool`) — Re-render only `.github/agents`; skip native surfaces.
- `adopt_orphans` (`bool`) — Pass `--adopt-orphans` to every render.
- `codex` (`bool`) — `False` skips the Codex refresh.
- `discard_user_regions` (`bool`) — Pass `--discard-user-regions` to every render.

**Returns:** `None`.

**Sequence** (`_run_materialize_body`, after `_frozen_begin`):

1. Exits if `layer1 = off`, if the repo is the upstream repository (`is_upstream = true`), or if `brief.json` still contains `BRIEF_PLACEHOLDER`.
2. `_require_p5a(_preflight_agentteams())`. Before any prompt, this checks that agentteams is reviewed code and supports `--discard-user-regions`.
3. Prints that the run replaces generated agent bodies. Unless `dry_run` or `yes`, asks `Proceed with the overwrite re-render? [y/N]`. Any answer but `y` prints `Aborted; nothing changed.` and returns.
4. `_run_agentteams(..., overwrite=True, adopt_orphans, discard_user_regions)` on copilot-vscode. On success (not dry run) this includes the `_reconcile_manifest_back` write-back.
5. Unless `copilot_only`: `_render_native_surfaces(..., overwrite=True, label="materialize")`.
6. If `codex`: `_refresh_codex(root, dry_run)`. When `codex` is `False` the body prints nothing (`_codex_allowed` still prints its frozen-codex notice when `codex` is in `frozen_surfaces`).
7. If not dry run: `_personalize.run_personalize(root, force=False, quiet=False)`. Otherwise prints what it would re-personalize.

`_frozen_end` then runs from a `finally`.

**Exit behaviour:** as for `run_update`, plus the three refusals in step 1 and the P5a check.

**Example:**

```bash
researchteam materialize --dry-run
researchteam materialize --adopt-orphans --yes
```

---

## Frozen-surface guard

### `_guarded(root, dry_run, body)`

Calls `_frozen_begin(root)`, runs `body(frozen)`, and always calls `_frozen_end(..., succeeded=<body returned normally>)` from a `finally`.

### `_frozen_begin(root)`

Validates `brief.json` `frozen_surfaces` via `_frozen.load`. A `FrozenSurfacesError` exits with `Nothing was changed.` A surface counts as dropped when it is in `_frozen.recorded(root) | _frozen.at_head(root)` but no longer frozen. For each dropped surface it calls `_frozen.verify_unfreeze(root, surface, launcher)`, which needs an operator-signed `unfreeze-<surface>` decision row. If that fails it exits. It prints the frozen set and the paths researchteam will not write. If `AGENTS.md` is frozen and present, it saves the file's bytes, then takes `_frozen.snapshot` and sets `_FROZEN`.

**Returns:** `tuple[frozenset[str], dict[str, str], bytes | None]` — frozen set, snapshot, saved `AGENTS.md` bytes.

### `_frozen_end(root, state, *, dry_run, succeeded)`

Clears `_FROZEN` and computes `_frozen.changed_since`. If a frozen `AGENTS.md` changed, for example because an unfrozen Goose or Codex render wrote it, the saved bytes are written back and it re-checks. If any frozen path still differs it exits with `FAILED CLOSED` and lists up to 20 paths. On a successful, non-dry run it records the frozen set in `.researchteam` (`_frozen.record`).

### `_codex_allowed(frozen, codex)`

Returns `False`, printing `frozen_surfaces lists codex: same as --no-codex.`, when `"codex"` is frozen and `codex` is `True`. Otherwise returns `codex`.

### `_is_frozen(rel)`

`True` when `_FROZEN` is non-empty and `_frozen.is_frozen_path(rel, _FROZEN)`.

---

## Layer-2 reconciliation

### `_reconcile_fenced(rel_path, local_content, remote_content, yes)`

Reconcile a `fenced-preserve` file without deleting lines that exist only in the derived repo.

**Args:**

- `rel_path` (`str`) — Path used in diff labels.
- `local_content` (`str`), `remote_content` (`str`) — Local and upstream text.
- `yes` (`bool`) — Non-interactive mode.

**Returns:** `tuple[str | None, list[str], str]` — `(write_content, preview_diff, warn)`:

| Case | Result |
|------|--------|
| Upstream has no `researchteam:managed` fence | `None`, keep local, warn (never a wholesale overwrite). |
| Both fenced, managed blocks equal | `None`, no warning (no-op). |
| Both fenced, blocks differ | local pre + upstream managed block + local post. The diff covers only the managed block. |
| Local unfenced, equal (after `strip()`) to upstream's fence body | Upstream file as-is (first-time wrap). |
| Local unfenced and divergent, `yes=True` | `None`, keep local, warn to add the fence markers. |
| Local unfenced and divergent, `yes=False` | Local file with the managed block appended, the diff, and a warning that approval appends the block and keeps every existing line. |

### `_split_fence(text)`

Split `text` around the first `FENCE_CORE_BEGIN` line and the next `FENCE_CORE_END` line. A marker line is matched when the stripped line contains the core string, so both `# >>> …` and `<!-- >>> … -->` work.

**Returns:** `tuple[str, str, str] | None` — `(pre, managed, post)`, where `managed` includes both marker lines. Returns `None` when there is no well-formed BEGIN-then-END pair.

### `_reconcile_above_notes(rel_path, local, remote)`

Build upstream's part above the Notes heading (`_drift.NOTES_HEADING_RE`) plus the local heading and tail. If the local file has no Notes heading, upstream's tail is adopted.

**Returns:** `tuple[str | None, list[str]]`:

- `(None, [warning])` when upstream has no Notes heading. The warning is also printed.
- `(None, [])` when nothing changes.
- Otherwise `(new_content, diff)`, where the diff covers only the part above Notes.

### `_is_pristine(root, rel_path, local, ref, remote, *, normalize=None)`

Check whether the local file is an unmodified upstream copy. It compares, in this order:

1. **The locked commit** (`_drift.pinned_ref`: the `toolchain.lock` pin, else the marker ref, else `main`). When the lock names `ref`, by commit or by tag, it reuses `remote` instead of fetching. A lock that names another repository is not compared, because GitHub serves a fork's commits under the upstream URL.
2. **The final releases no later than the target `ref`**, newest first, when step 1 gave no match. Each is fetched from `UPSTREAM_REPO` by its peeled commit (`_release.remote_release_commits`). This covers a lock that already names the target, and a lock older than the installed files.

A 404 at the locked commit means that the file did not exist there, or that upstream does not have the commit. `_upstream_has` tells them apart, and an unknown commit makes the verdict `None` unless a release matches. A 404 at a release means the file did not exist there, and the check goes on to the next. After any other failure it also goes on, but only a match with another release can then give a verdict. After three failed release fetches in one run no further release is fetched.

**Returns:** `tuple[bool | None, str, str | None]` — the verdict, a detail string, and the tag of the release that matched (`None` when the locked commit matched, or nothing did). `True` means un-customised. `False` means that every copy was read and none matches. `None` means it cannot tell: a pin that fails `is_safe_ref`, a lock on another repository, a failed fetch or tag listing, a target that is not a release, or no upstream copy at all. Only `True` lets an unattended update replace the file.

### `_compare_releases(rel_path, ref, remote, same, *, compared_commit)`

Step 2 of `_is_pristine`. `same` is the comparison, and `compared_commit` (the locked commit, when it was read and did not match) is not read again.

**Returns:** `tuple[tuple[str, str] | None, list[str], list[str]]` — `(tag, commit)` of the first release that matches, or `None`; what was read and differs; what could not be told.

### `_finals_up_to(ref, releases)`

The releases a file may be compared with. One rule: a release counts when its version is not higher than the target's version.

| Target `ref` | Its version |
|---|---|
| A release tag, final or candidate | That release. |
| A commit (7–40 hex) a release tag peels to | That release; the highest when several tags share the commit. |
| `main` | Above every release, because each release is merged back to `main`. |
| Any other commit, branch or name, or an ambiguous short SHA | None. No release is compared, and a file that does not match the locked commit is kept as not verified: a match could be with a release newer than the target, and the update would be a downgrade. |

Release candidates can place a target but are never compared. A repository on a candidate normally has it as its locked commit. If its lock already names the target, an unmodified candidate file is reported as customised and kept; use `--accept-upstream` for it. Leaving candidates out can only keep a file, never replace one.

**Returns:** `tuple[list[str], str | None] | None` — the final release tags, newest first, and the target's own release commit (`None` for `main`); or `None` when the target has no version.

### `_UpstreamCopies`

What the check has read in one run, reset by `_run_update_body`: files by commit and path, and the release list, which is looked up at most once and only when step 2 is reached. Failures are remembered too.

### `_above_notes_pristine(root, rel_path, local, ref, remote)`

`_is_pristine` for an `above-notes` file, comparing with `_drift.comparable_body` (the part above Notes). Same return value.

### `_grant_widening(local, remote)`

List what upstream's front matter may grant beyond the local copy (C-3). It fails closed: every difference counts, except in `_INERT_KEYS` (while the value is one plain line) and names taken off one of `_GRANT_KEYS`. Front matter that readers may take differently, such as an unclosed block, an unusual line break or a character YAML refuses, counts as a whole: an agent whose front matter cannot be parsed may be left with no limit. Entries read like `"tools: +a, b"`, `"tools: no longer limited"`, `"hooks: added"` or `"tools: not readable for certain"`. A result that is not empty is never applied under `--yes`. The body of the file is not compared.

**Returns:** `list[str]`.

### `_sync_notes(root, ref, yes, dry_run)`

Write each upstream `researchteam:notes` block into every surface file its agent has in this repo (`_notes.agents_for`, `_notes.surfaces`). With `ref=None` it reads this repo's own `.github` copies; otherwise it fetches from upstream at `ref`.

The run stops before touching any agent when `brief.json` `researchteam_notes.exclude` or `layer2_keep` is malformed. An agent is skipped when any of these holds:

- It is listed in `exclude`.
- Its canonical `.github` file is listed in `layer2_keep`.
- Its block is unavailable (`OSError`, `RuntimeError`, `NotesError`) or absent.
- Its canonical file is an `above-notes` file the repo customised (`_notes_customised`). This check runs only when `ref` is set and the repo is not upstream.

Each surface path under a frozen surface, or listed in `layer2_keep`, is skipped. Before each write the previous file is backed up to `tmp/researchteam-backups/<stamp>/`. Interactively, each file shows a diff and asks `Apply? [y/N]`. Repo-owned Notes outside the block are not touched.

### `_notes_customised(root, rel, ref, source)`

Return why the Notes block for `rel` must not be synced, or `None`. Only `above-notes` files inside `root` are judged. A file matching `source` is un-customised. Otherwise `_above_notes_pristine` decides, and an unverifiable file counts as customised.

---

## Layer-1 (agentteams)

### `_run_agentteams(root, yes, dry_run, overwrite=False, framework=None, adopt_orphans=False, discard_user_regions=False)`

Run one agentteams render.

**Args:**

- `root` (`Path`) — Repository root (agentteams runs with `cwd=root`).
- `yes` (`bool`), `dry_run` (`bool`) — Appended as `--yes` / `--dry-run`.
- `overwrite` (`bool`) — `False` runs a merge render, `True` an overwrite render (materialize).
- `framework` (`str | None`) — `None` means copilot-vscode. Otherwise `"claude"`, `"goose"` or `"codex"`.
- `adopt_orphans` (`bool`), `discard_user_regions` (`bool`) — Overwrite mode only.

**Behaviour:**

1. Returns without rendering when the surface is frozen. For `framework=None` the surface counts as frozen when `copilot-vscode` or `copilot-cli` is.
2. If `brief.json` holds `BRIEF_PLACEHOLDER`, a dry run prints the message and returns, and a real run exits.
3. `_preflight_agentteams()`, then `_resolve_descriptor(root)`.
4. Builds the command:
   - merge: `agentteams --description <d> --update --merge --shrink-policy preserve`
   - overwrite: `agentteams --description <d> --update --overwrite`, plus `--adopt-orphans` and/or `--discard-user-regions`
   - with `framework`, both modes add `--framework <fw> --project . --materialize-native`
   - then `--yes` / `--dry-run` as set.
5. When not a dry run, calls `_drift.prepare_report(root, framework)`. In merge mode it also sets `AGENTTEAMS_SHRINK_REPORT` to that report path in the child environment.
6. Runs the command. Any exception (for example a missing executable or Ctrl-C) calls `finish_report(succeeded=False)` when not a dry run and re-raises. The temporary descriptor is always deleted.
7. Calls `finish_report(succeeded=<returncode == 0>)` when not a dry run. A non-zero return prints `agentteams update exited non-zero.` and exits with that code.
8. On success, when not a dry run and `framework is None`, calls `_reconcile_manifest_back(root)`.

### `_preflight_agentteams()`

Resolve the agentteams launcher (`_resolve_agentteams`) and check it before use. A launcher already in `_VERIFIED_LAUNCHERS` is returned at once. It exits with an actionable message in three cases:

- No launcher is found.
- `agentteams --version` returns non-zero. This is usually a stale editable install.
- `_agentteams_provenance.check(exe)` is non-zero: an unmerged or dirty checkout (CA-033), an unallowed local snapshot, or an unverified install (another repository's VCS install, an archive or an index install) without `RESEARCHTEAM_ALLOW_UNVERIFIED_AGENTTEAMS=1`.

**Returns:** `str` — the launcher path, which is also added to `_VERIFIED_LAUNCHERS`.

### `_resolve_agentteams()`

**Returns:** `tuple[str | None, str]` — the `agentteams` file beside `sys.executable` when it exists and is executable, else `shutil.which("agentteams")`, together with a "where" label. `sys.executable` is not resolved through symlinks, so a venv's `bin/` is used.

### `_resolve_descriptor(root)`

Build the descriptor passed to agentteams as a union of the two descriptor files, so neither loses data.

- No `brief.json`: uses `.github/agents/_build-description.json` if present, else exits with guidance (`layer1 = off` or `--layer2-only`).
- No manifest, a parse error (a warning goes to stderr), or nothing to inject: uses `"brief.json"`.
- Otherwise: copies `selected_archetypes` / `governance_agents` from the manifest into the brief's data where they are non-empty and different. The result is written to a temp file `.rt-descriptor-*.json` in `root`.

**Returns:** `tuple[str, Path | None]` — the descriptor argument relative to `root`, and the temp file to delete (or `None`).

### `_reconcile_manifest_back(root)`

RT-5 write-back: copy every `brief.json` key except `selected_archetypes` / `governance_agents` onto `_build-description.json`, and write it (indent 2) only when something changed. It does nothing when either file is missing or unreadable. A write error is printed to stderr.

### `_render_native_surfaces(root, *, yes, dry_run, overwrite, adopt_orphans=False, discard_user_regions=False, label="update")`

Render each non-frozen surface returned by `_native_surfaces` with `_run_agentteams(framework=fw)`. When there are any, it first prints `_warn_scan_divergence`. On a `SystemExit` it prints which surfaces were rendered and which were not attempted, then re-raises. With no surfaces it prints `no native claude/goose surfaces present.`

### `_native_surfaces(root)`

**Returns:** `list[tuple[str, str]]` — each `NATIVE_SURFACES` entry whose `<dir>/references/build-log.json` is a readable JSON object without `origin: "interop"`. An unreadable log is reported to stderr and skipped. A bare bridge directory, or an interop projection marker, is never treated as a native team.

### `_require_p5a(exe)`

Exits unless `agentteams --help` output contains `--discard-user-regions` (agentteams P5a, f113f5d or later). An older agentteams would drop user-editable regions on `--overwrite`.

### `_sync_byte_exact_set(root, rels, ref, *, yes, dry_run)`

Layer-2 sync of the managed files under `BYTE_EXACT_PREFIXES` (the pinned term-index core) as one set: all files or none. Each file is fetched with `fetch_raw_bytes` and never decoded. Nothing is written when a fetch fails, when any component of a target path under the repository is a symbolic link or a parent resolves outside it, or when the fetched files do not match the fetched `PINNED.json` (checked with `_term_core_upstream.parse_pinned` and `sha256_mismatch`, not with the repository's own check script). Interactively one prompt covers the set and shows each file's old and new sha256. Before the first write, every file that is replaced is backed up as exact bytes. After writing, `_term_core_upstream.local_mismatches` checks the files on disk; a failure is reported as an error. A frozen path in the set skips the whole set. Returns `(updated, skipped, errors)`.

### `_merge_bridges(root, dry_run)`

Refresh each recorded copilot-vscode bridge (`_drift.bridge_frameworks`) with `agentteams --bridge-from .github/agents --framework <fw> --output . --bridge-merge`. It skips frameworks in these cases:

- If `AGENTS.md` is frozen, no bridge is refreshed, because every bridge merge writes it.
- A frozen framework is skipped.
- A framework covered by `write_policy: orchestrator-only` (`_drift.write_policy_frameworks`) is skipped, and its remaining bridge outputs are listed for removal through `@cleanup`. Nothing is deleted.

It warns (stderr) for each covered framework other than codex that has no native team. A failed `--bridge-merge` is reported to stderr and is not fatal; the `_preflight_agentteams` check that runs before the merges can still exit. A dry run only lists what it would refresh.

### Codex

| Function | Behaviour |
|----------|-----------|
| `_refresh_codex_unless_frozen(root, dry_run, codex)` | With `codex=False`, prints that the Codex surface was left unchanged. Otherwise calls `_refresh_codex`. |
| `_refresh_codex(root, dry_run)` | Does nothing without `.codex/agents/`. If `write_policy_frameworks` lacks `codex`, a dry run prints `_CODEX_REFUSED` and returns, and a real run exits with it. Otherwise runs `_run_agentteams(yes=True, overwrite=False, framework="codex")`, then `_project_codex_skills`, then `_warn_codex_leftovers` (not on a dry run). |
| `_project_codex_skills(root, dry_run)` | If `.claude/skills/` exists, runs `agentteams --interop-from .claude/agents --interop-source-framework claude --framework codex --interop-skills-only --output . --overwrite --yes [--dry-run]`. A failure is reported to stderr, not raised. |
| `_warn_codex_leftovers(root)` | Returns, and warns about, the `.codex/agents/*.toml` files that are neither in the native build-log's `file_hashes` nor named by `agent_slug_list`. Deletes nothing. Returns `[]` for a missing, unreadable or interop log. |

---

## Private helpers

| Function | Purpose |
|----------|---------|
| `layer1_enabled(root)` | `False` when the marker's `layer1` value, as parsed by [`_personalize.read_marker`](personalize.md#read_markerroot-path-dictstr-str) (first occurrence wins, trailing ` #comment` dropped, one pair of quotes stripped), is `off`, `false`, `no` or `0` (case-insensitive). `True` otherwise, including when the key is absent, the marker is missing, or it is unreadable (`OSError`). |
| `_fence_body(managed_block)` | The managed block without its first and last (marker) lines. |
| `_split_above_notes(text)` | `(head, tail)` split at the Notes heading, or `None`. |
| `_front_matter(text)` | `(front matter, certain)`. `certain` is `False` when readers may disagree on where it starts or ends, or on its lines. |
| `_scalar(value)` / `_is_plain(block)` | A one-line value that every reader takes the same way, else `None` / `False`. |
| `_is_list(block)` | Whether a grant value is a YAML list, not comma-separated text. A change between the two counts: a host may ignore the type it does not expect. |
| `_handoff_names(lines)` | The agents of a `handoffs` list, and whether one is sent without asking. |
| `_front_matter_blocks(inner)` | The lines of each top-level front-matter key. A line it does not recognise as a key goes under `_UNRECOGNISED`. |
| `_grant_names(key, block)` | The names a grant key lists, or `None` when the value cannot be read for certain. |
| `_widening_kept(prefix, rel_path, local, remote, *, yes, dry_run)` | Prints the widened grants. Returns `True` when the file must be kept (`--yes`; with a dry run it prints `Would keep`). |
| `_upstream_has(commit)` | Whether upstream has `commit`: it is a release commit, or `README.md` can be read there. Each is read at most once per run. |
| `_new_backup_stamp()` | UTC timestamp with microseconds, used as the backup folder name. |
| `_backup(root, rel_path, content)` | Writes `content` to `tmp/researchteam-backups/<_BACKUP_STAMP>/<rel_path>` and returns that path. The first copy of a run is kept: a later call for the same path writes nothing. |
| `_backup_and_report(root, rel_path, content, prefix, what)` | `_backup`, then prints what was replaced and where the previous file is. |
| `_keep_customised(prefix, rel_path, verdict, *, yes, dry_run, accept_desc, backup_note)` | Acts on an `_is_pristine` verdict. Prints the release that matched, or why the file counts as customised or unverified. Returns `True` when the file must be kept (under `--yes` or `--dry-run`). |
| `_sync_managed_files(root, ref, managed, kept, *, profile, accept_upstream, yes, dry_run)` | The loop of step 4. Returns `(updated, skipped, errors)`. |
| `_report_keep_and_accept(root, managed, kept, *, profile, accept_upstream)` | Prints the notes on `layer2_keep` and `--accept-upstream` before the loop. Returns the normalised accepted paths. |
| `_byte_exact_set_held(group, kept)` | `True`, with a message, when a frozen surface or a keep entry holds the byte-exact set. |
| `_sync_managed_file(root, rel_path, remote, ref, *, accepted, yes, dry_run)` | One file: create, or reconcile, ask, back up and write. Returns `_UPDATED`, `_SKIPPED` or `_CURRENT`. |
| `_plan_above_notes`, `_plan_fenced`, `_plan_overwrite` | One function per merge strategy. Each returns `(outcome, content, diff lines)`; `outcome` is `None` when `content` is to be written. |
| `_approved(rel_path, diff_lines)` | Shows up to 50 diff lines and asks `Apply? [y/N]`. |
| `_write_managed(path, content)` | Writes the file, creates its folder and adds the execute bits to `.sh` files. |
| `_read_brief_profile(root)` | `brief.json` `layer2_profile` if it is a string, else `None` (missing or unreadable brief). |
| `_brief_has_placeholder(root)` | `True` when `brief.json` contains `BRIEF_PLACEHOLDER` (`"<YOUR PROJECT NAME>"`). |
| `_toolchain_hook_installed(root)` | `True` when a SessionStart hook command in `.claude/settings.json` or `settings.local.json` mentions `TOOLCHAIN_HOOK_SCRIPT`. |
| `_toolchain_hook_note(root)` | A note to merge `TOOLCHAIN_HOOK_EXAMPLE` when the script exists but the hook is not installed; otherwise `""`. researchteam never edits `settings.json`. |
| `_hook_installed(root, event, script)` | `True` when a hook for `event` in `.claude/settings.json` or `settings.local.json` has a command that mentions `script`. Unreadable settings count as not installed. |
| `term_registers(root)` | Every `terminology/terms.json` under `Projects/`, links not followed. A count for messages; the gate decides which is a real register. |
| `_term_index_hook_installed(root)` | `True` when a `PostToolUse` hook command mentions `scripts/build_term_index.py`. |
| `_term_index_hook_note(root)` | A note to merge `.claude/settings.terms.example.json` while the script exists, a register exists and the hook is not installed; otherwise `""`. |
| `_scan_divergence(root)` / `_warn_scan_divergence(root)` | Lists (and warns on stderr about) brief fields whose absence lets native surfaces' repo scan give a different roster from copilot-vscode: `retrieval_integration` when it is missing, and `tools` when it is missing and a `_SCANNED_MANIFESTS` file exists. |
| `_print_frozen_summary(root, dry_run)` | Prints `_drift.frozen_summary(root)`, the sections agentteams' shrink guard kept unchanged, per surface report. Skipped on a dry run. This is unrelated to frozen surfaces. |

---

## See Also

- [`index`](index.md) — API reference overview.
- [`cli`](cli.md) — parses the flags and resolves `ref` before calling `run_update` / `run_materialize`.
- [`manifest`](manifest.md) — `managed_files_for`, `MERGE_STRATEGIES`, fence cores, `BRIEF_PLACEHOLDER`.
- [`fetch`](fetch.md) — `fetch_raw`.
- [`drift`](drift.md) — `pinned_ref`, `comparable_body`, shrink reports, bridge and write-policy helpers.
- [`frozen`](frozen.md) — the frozen-surfaces contract used by the guard.
- [`notes`](notes.md) — `researchteam:notes` block extraction and application.
- [`personalize`](personalize.md) — `run_personalize`, `is_upstream`.
- [`agentteams-provenance`](agentteams-provenance.md) — the provenance check in `_preflight_agentteams`.
- [`release`](release.md) — release-locked refs.
- [`init`](init.md), [`doctor`](doctor.md) — sibling commands.
- [CLI reference](../cli-reference.md) — user-facing flags for `update` and `materialize`.
