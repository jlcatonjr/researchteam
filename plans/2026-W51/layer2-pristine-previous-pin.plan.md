---
type: plan
date: 2026-12-16
week: 2026-W51
topic: Layer-2 pristine check compares with released versions when the locked commit does not match
state: closed
outcome: Merged in PR 379 (1c3a4db) after PR 375 (83b10f7) had merged early; released in v1.6.2.
supersedes:
---

Source: `agenticstats` bus message `20261216T144800Z-26a69725` (`researchteam v1.6.1: layer-2 'customised locally' false positive on unmodified v1.6.0 files`).

When a release-locked derived repo does a lock-first upgrade (`docs/release-policy.md` puts `update` first) — bump `toolchain.lock` to the new release tag/commit (e.g. `v1.6.1`, `d7d8ba5165f7`), reinstall `researchteam`, then run `researchteam update --ref v1.6.1 --yes` or `researchteam update --yes` — `_is_pristine_at_pin` reads the already-bumped working-tree `toolchain.lock` via `pinned_ref(root)` and compares local `v1.6.0` files against the new `v1.6.1` upstream. Every upstream-changed layer-2 file therefore fails the pristine check and is silently held back under `--yes` as `customised locally`.

## Change of approach (2026-12-16)

PR #375 was merged at its original head `8b272abc` on 2026-12-16 (merge commit `83b10f71`), with the operator's approval in another session, without the rework below, while two must-fix conditions of the `@security` review of that head were still open. The rework settles both and goes in as a new pull request.

The first version of this plan fell back to the previous `researchteam` pin in the git history of `toolchain.lock` (commit `8b272ab`). The operator replaced it with a comparison against researchteam's released versions, because the first version:

- missed the second reported case (`infrastructure-management`, six repositories): a lock at `v1.4.0` or `v1.4.2`, older than the installed `v1.6.0` files, with target `v1.6.1`, including files that do not exist at the locked commit;
- dropped the repository named in the old pin, so a file from a fork's commit could count as unmodified (security review);
- replaced a file deliberately held at the previous release without a backup (security review).

`previous_lock_pin`, its cache and `parse_lock_pin` are removed, and `_drift.py` is restored to its state before #375. The file names of this plan keep the old slug so that links stay valid.

## Design

1. **Locked commit first**, as before. A lock that names a repository other than upstream is not compared.
2. **Then the released versions** (`_is_pristine_at_pin`, `_finals_up_to` in `researchteam/_update_cmd.py`): the same path at each final release no later than the target, newest first, fetched from upstream by peeled commit (`remote_release_commits` in `researchteam/_release.py`).
   - *No later than the target*: the release's version is not higher than the target's. A tag, or a commit a tag peels to, has that release's version; `main` is above every release; any other ref has no version, so no release is compared and the file is kept as not verified.
   - *Release candidates* can place a target but are not compared: a repository on one normally has it as its locked commit. An unmodified candidate file is kept, reported as customised, when the lock already names the target. Leaving candidates out can only keep a file.
3. **Backups.** Every file the `overwrite` strategy replaces is backed up, not only release matches: a lock can name a fork's commit under the upstream repository name, or a version newer than the target, and both match at the locked commit. A release match is also printed. The C-3 check on widened grants in `above-notes` files still runs.
4. **Fail safe.** `FetchNotFound` (404) means the file did not exist in that release. Any other failure, or a tag list that cannot be read, gives "not verified" unless another release matches. Release fetches stop after three failures in a run.
5. **Network cost.** `_UpstreamCopies` lists the tags at most once per run, only when needed, and fetches no commit and path twice.
6. **`doctor --drift`** also compares at `pinned_ref`, but only for `SEEDED_FILES`, which is empty, so it gives no false report and is unchanged.

## Steps

See `plans/2026-W51/layer2-pristine-previous-pin.steps.csv`.

## Acceptance

- All existing and new unit tests pass (`pytest`), all offline.
- `@security`, `@code-hygiene` and `@conflict-auditor` report no blocking findings on the reworked head.
- A new pull request carries the rework; the operator approves its merge.
