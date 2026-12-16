---
type: plan
date: 2026-12-16
week: 2026-W51
topic: Layer-2 pristine check falls back to previous toolchain.lock pin when lock is already bumped
state: open
outcome:
supersedes:
---

Source: `agenticstats` bus message `20261216T144800Z-26a69725` (`researchteam v1.6.1: layer-2 'customised locally' false positive on unmodified v1.6.0 files`).

When a release-locked derived repo follows the documented upgrade workflow — bump `toolchain.lock` to the new release tag/commit (e.g. `v1.6.1`, `d7d8ba5165f7`), reinstall `researchteam`, then run `researchteam update --ref v1.6.1 --yes` or `researchteam update --yes` — `_is_pristine_at_pin` reads the already-bumped working-tree `toolchain.lock` via `pinned_ref(root)` and compares local `v1.6.0` files against the new `v1.6.1` upstream. Every upstream-changed layer-2 file therefore fails the pristine check and is silently held back under `--yes` as `customised locally`.

## Design

1. **Previous lock pin lookup (`researchteam/_drift.py`):**
   - Add `parse_lock_pin_text(text: str, name: str) -> tuple[str, str, str | None] | None` (or reuse `researchteam/_release.py`'s line parser) and `previous_lock_pin(root: Path, current_pin: str) -> str | None`.
   - `previous_lock_pin(root, current_pin)` inspects `git show HEAD:toolchain.lock` first (catching an uncommitted `toolchain.lock` bump), then walks recent commits touching `toolchain.lock` (`git log -n 20 --format=%H -- toolchain.lock`) to return the most recent `researchteam=` commit SHA that differs from `current_pin`. Fails closed (`None`) outside git, on git error/timeout, or if no earlier differing pin exists.
2. **Pristine check fallback (`researchteam/_update_cmd.py`):**
   - In `_is_pristine_at_pin(root, rel_path, local, ref, remote, *, normalize=None)`:
     - Check `read_lock_pin(root, "researchteam")` so both `pin == ref` and `tag == ref` are recognized as "lock already points to target `ref`" without a redundant HTTP fetch.
     - If `local` does not match `pinned`, and the current lock pin already equals the target (`pin == ref`, `tag == ref`, or `compare(pinned, remote)`), look up `prev_pin = previous_lock_pin(root, pin)` (only when `how == "toolchain.lock pin"`).
     - When `prev_pin` is found and `is_safe_ref(prev_pin)`:
       - Fetch `rel_path` at `prev_pin`. On fetch failure, return `(None, f"could not fetch previous upstream @{prev_pin[:12]} ({clean(exc)})")` (fail safe).
       - If `compare(local, prev_content)`, return `(True, f"previous upstream @{prev_pin[:12]}")` so unmodified files upgrade cleanly under `--yes`.
       - Otherwise return `(False, f"upstream @{prev_pin[:12]} and @{pin[:12]}")` so genuinely customised files remain protected.
   - Cache `previous_lock_pin` per update run (keyed by `(root, current_pin)`) so a multi-file sync does not spawn `git` repeatedly.
3. **Tests (`tests/test_layer2_keep_and_preserve.py`):**
   - Reproduce `agenticStats` with both uncommitted and committed `toolchain.lock` bumps (`--ref v1.6.1 --yes` and release-locked `--yes` where `ref == NEW_PIN`).
   - Verify genuinely customised files are still kept unchanged when `toolchain.lock` is already bumped.
   - Verify `above-notes` files unmodified at the previous pin upgrade cleanly when `toolchain.lock` is already bumped.
   - Verify fetch errors on the previous pin fail safe.

## Steps

See `plans/2026-W51/layer2-pristine-previous-pin.steps.csv`.

## Acceptance

- All existing and new unit tests pass (`pytest`).
- `@code-hygiene` and `@conflict-auditor` report no blocking findings.
- PR opened on `jlcatonjr/researchteam` and `agenticstats` bus message `20261216T144800Z-26a69725` acknowledged with `resolved-pending-merge`.
