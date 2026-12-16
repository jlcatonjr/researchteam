---
type: plan
date: 2026-12-15
week: 2026-W51
topic: Layer-2 sync preserves locally customised files and supports brief.json layer2_keep
state: open
outcome:
supersedes:
---

Source: `infrastructure-management` bus message `20261216T015520Z-e30b7321` (thread `2026-W51-agentteams-v1-6-0-release-prep`, Wave 2). During Wave 2 (`researchteam update --ref v1.6.0`), `scripts/sign_security_decision.py` in `baseAgent` was overwritten, dropping its 10-line OD10 frozen-key audit preflight. `infrastructure-management` requested for `v1.6.1` or later: (a) do not replace a synced file that diverges from the previous template without a keep or a refusal, or (b) offer a per-repo keep list.

## Design

Implement both (a) and (b) in `researchteam`:

1. **Per-repo keep list (`brief.json` `layer2_keep`):**
   - `brief.json` may declare `"layer2_keep": ["<repo-relative path>", ...]`.
   - Fail closed on malformed values (`Layer2KeepError` when `brief.json` is unreadable/invalid or `layer2_keep` is not a list of valid, unique, repo-relative POSIX paths without `..` or leading `/`).
   - Paths in `layer2_keep` are skipped before any fetch or write during `researchteam update` (including `BYTE_EXACT_PREFIXES` and `researchteam:notes` syncing for kept `above-notes` files), with a clear `[keep]` notice.
   - Unknown paths (not in `managed_files_for(profile)`) emit a warning rather than silently failing.
   - `researchteam doctor` reports `layer2_keep` status and fails on malformed `layer2_keep`.

2. **Divergence protection for default (`overwrite`) managed files:**
   - Extract one shared helper `_is_pristine_at_pin(root, rel_path, local, ref, remote, *, normalize=None)` from `_above_notes_pristine`.
   - When a default (`overwrite`) managed file exists locally and differs from `remote_content`, check whether `local_content` still matches upstream at `pinned_ref(root)` (or was explicitly accepted via `--accept-upstream <path>`).
   - If locally customised (or unverifiable because the pin is unsafe or cannot be fetched):
     - Under `--yes` or `--dry-run`, keep local unchanged, skip it, and print hints for `--accept-upstream <path>` and `brief.json` `layer2_keep`.
     - Interactively (`not yes` and `not dry_run`), warn that approving replaces local and prompt `Apply? [y/N]` (default No keeps local).
     - When replaced via `--accept-upstream` or interactive approval, save a backup under `tmp/researchteam-backups/` first.
   - Extend `--accept-upstream <path>` to cover default (`overwrite`) managed files in addition to `above-notes` files.

## Steps

See `plans/2026-W51/layer2-preserve-customised-and-keep-list.steps.csv`.

## Acceptance

- Existing tests and new unit tests covering both `layer2_keep` (valid, invalid/fail-closed, byte-exact, notes-skip, doctor) and divergence detection (pristine upgrade, customised kept under `--yes` / `--dry-run`, interactive default keep, unverifiable pin fail-safe, `--accept-upstream` with backup, `baseAgent`-style `sign_security_decision.py` scenario) pass.
- `scripts/claude_researchteam_bridge.sh validate` passes.
- Docs (`docs/researchteam-framework.md`) and `CHANGELOG.md` updated.
- PR opened on `main` (ready for review / optional backport to `release/1.6` for `v1.6.1` upon operator approval).
