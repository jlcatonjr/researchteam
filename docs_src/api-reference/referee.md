# `referee` — ResearchTeam

Implementation of `researchteam referee`: the referee template catalog and the run checks of the Referee Simulation
Protocol. The behaviour is fixed by the catalog contract, `researchteam/referee/catalog/CONTRACT.md`. Where this page
and the contract differ, the contract is right.

> *Source: `researchteam/referee/core.py`, `researchteam/referee/run.py`, `researchteam/referee/_cmd.py`*

> **Stability.** The supported interface is the `researchteam referee` command ([CLI reference](../cli-reference.md#referee)).
> The functions below are documented for contributors and may change between releases.

Standard library only. `core` and `run` never read the clock, the environment or the terminal: `_cmd` passes them in.

---

## `core`: stores, templates, lookup and the write path

| Name | Behaviour |
|------|-----------|
| `Store(root, kind, label)` | One place templates are read from. `root` holds the layer folders; `kind` is `"user"` or `"bundled"`. |
| `stores(env, home) -> list[Store]` | Every store in reading order: `RESEARCHTEAM_TEMPLATE_PATH`, the user config's `template_path`, the default user store, the bundled catalog. |
| `bundled_root() -> Path` | The bundled catalog inside the installed package. |
| `user_config(home) -> dict`, `freshness_days(config) -> int` | The user config and its freshness window (default 90 days). |
| `inside_git_worktree(path) -> Path \| None` | The worktree that contains `path`, if any. A user store may not be inside one. |
| `validate_record(record) -> list[str]` | Every way a template record breaks contract section 3. |
| `load_template(store, folder) -> Template` | Reads a template and checks its files against its record. Problems are listed, not raised. |
| `templates_in(store) -> list[Template]` | Every template of a store. |
| `content_hash(record, folder) -> str` | One hash for "the same template": the record without `version` and `files`, plus the files on disk. |
| `lookup(query, all_stores, today, window_days) -> dict` | Contract section 4: the state of each layer and the exit code. |
| `register(source, store, *, today, answer, diff_sha256, new_id, from_terminal) -> Written \| Pending` | The single write path (contract section 6). Returns `Pending` with the differences and their hash when an existing template differs and no valid answer was given. |
| `record_collision_ruling(all_stores, name, winner, *, today, from_terminal) -> dict` | Records which store `lookup` uses for a template two stores hold differently. |
| `read_rulings(store)`, `append_ruling(store, ruling)` | The store's `rulings.jsonl`. |
| `instance_names(layer, files) -> list[str]` | Files whose names mark them as one run's material. |
| `symlinks_in(folder) -> list[str]` | Symbolic links under a folder. Templates, stores and run folders hold real files only. |
| `RefereeError` | A refusal. `_cmd` prints it and exits 2. |

## `run`: the standing check, run integrity and harvest

| Name | Behaviour |
|------|-----------|
| `run_folder(raw) -> Path` | The run folder as an absolute path. |
| `refuse_tracked_run_folder(folder, is_ignored) -> None` | Refuses a run folder inside a repository unless git ignores it. |
| `attest(folder, manuscript, status, statement, today) -> Path` | Writes `attestation.json`, once. The status and statement are the requester's. |
| `check_attestation(folder) -> list[str]` | Why a run may not start; empty when the standing check holds. |
| `write_hashes(folder) -> Path`, `verify_hashes(folder) -> list[str]` | Fix the inputs once; list those changed, removed or added since. |
| `prompt_sections(text) -> dict`, `launch_prompt(folder, prompt_id) -> str` | A launch prompt from the hashed prompts file, byte for byte, after the standing check and the hash check. |
| `read_deny_list(store) -> list[str]` | The user's deny list. Raises when it is missing or empty. |
| `sanitising_findings(template, deny_terms) -> tuple[list[str], list[str]]` | The mechanical check of contract section 8: findings that fail the template, and notes that do not. A deny term is reported by its place in the list, never printed. |
| `harvest(all_stores) -> dict` | Every user-store template not bundled at the same content, with its check. Reads only. |

## `_cmd`: the command layer

| Name | Behaviour |
|------|-----------|
| `add_parser(sub) -> None` | Adds `referee` and its subcommands to the CLI's parser. |
| `main(args) -> int` | Dispatches a parsed `referee` command and returns the exit code (contract section 10). |

---

## See Also

- [`cli.md`](cli.md) — dispatches `researchteam referee`.
- [`../cli-reference.md`](../cli-reference.md#referee) — the command-line reference.
