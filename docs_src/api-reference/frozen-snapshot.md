# `_frozen_snapshot` — ResearchTeam

The durable snapshot of a frozen root `AGENTS.md` during `update` and `materialize` (plan W50-P11). Before the
render, researchteam writes the frozen bytes to `<git-dir>/researchteam/frozen-agents-md.json` (the worktree's own
git directory from `git rev-parse --git-dir`, so a linked worktree has its own; never the working tree), mode
`0o600`, atomically (temp file and `os.replace`). A successful or interrupted-but-alive run restores `AGENTS.md`
and removes it. A killed run leaves it, and the next run resolves it before rendering.

> *Source: `researchteam/_frozen_snapshot.py`*

> **Stability.** This module is underscore-prefixed. The supported interface is the `researchteam` CLI ([CLI reference](../cli-reference.md)); the names below are documented for contributors and may change between releases.

---

## Constants

| Name | Value | Meaning |
|------|-------|---------|
| `DIRNAME` | `"researchteam"` | Folder under the git directory. |
| `FILENAME` | `"frozen-agents-md.json"` | The snapshot file. |
| `HEARTBEAT_S` | `1.0` | How often the running render touches the snapshot (`os.utime`, which moves its ctime). |
| `SLACK_NS` | `2 * HEARTBEAT_S` in ns | How long after the last heartbeat a write still counts as the killed run's. |
| `MAX_SNAPSHOT_BYTES` | 64 MiB | A larger snapshot is refused unread. |
| `FORMAT` | `1` | Snapshot format version (an older snapshot's unused `pid` field is ignored). |
| `HEARTBEAT_THREAD` | `"researchteam-frozen-heartbeat"` | The heartbeat thread's name. |
| `SHOWN` | `"<git-dir>/researchteam/frozen-agents-md.json"` | The snapshot path as messages show it (never absolute). |

## `refusal_message(exc, dry_run)`

The one wording of every refusal: `exc`'s reason, then the two ways to resolve it (delete the snapshot, or decode
its `original_b64` field into `AGENTS.md` and delete it) and "Nothing was changed."; prefixed "dry run: a real run
would refuse." under `dry_run`.

## `git_dir(root)`

The resolved git directory of `root`'s worktree, or `None` outside git, when git is missing or `rev-parse` fails
(then researchteam keeps the in-memory restore only, silently).

## `Snapshot(gitdir)`

`recover(root, dry_run=False, frozen=True)` resolves a leftover snapshot: removes it when `AGENTS.md` equals the original;
restores the original (through a temp file and `os.replace`, keeping the file mode; one stderr line) when the file
is what the killed render left; otherwise raises `SnapshotRefusal`. "What the render left" is exactly one rule:
(A) a rendered sha256 was recorded in `_frozen_end` and the file's hash equals it; or (B) none was recorded and the
file's `st_ctime_ns` lies between the snapshot's start (less 1 s) and the snapshot's own `st_ctime_ns` (its last
heartbeat) plus `SLACK_NS`. Rule B is never used where Windows (`_is_windows()`; ctime is a creation time there) or when
`_now_ns()` is earlier than the heartbeat (the clock went back). Under `dry_run` it writes nothing and returns a
"would remove" or "would restore" note; a refusal still raises. Remaining risk: an edit saved within `SLACK_NS` of a
hard kill can be overwritten. With `frozen=False` (`AGENTS.md` no longer frozen) a matching snapshot is still
removed; otherwise the file is not touched, the snapshot is rewritten (through `_write`, mode 0600) with
`"stale": true` and its `original_b64` kept for manual recovery, and the returned note names the snapshot to delete.
A failure to mark it raises `SnapshotRefusal`; under `dry_run` nothing is written and the note says a real run would
mark it stale. A stale snapshot is never applied: with `frozen=True` it is removed when the file equals the original
and otherwise refused ("predates an unfreeze"), without consulting rules A or B. A failure to read `AGENTS.md` is
refused with the exception's class name only. The snapshot is opened with `O_NOFOLLOW` after an `lstat` pre-check, and ownership, mode, type and size are
checked again with `os.fstat` on the opened descriptor.
`begin(original)` writes the snapshot and starts the heartbeat (a dry run never calls it); if either fails it calls
`abort()`. `abort()` stops the heartbeat and removes the snapshot only if this run wrote it. `stop()` ends the
heartbeat; `note_rendered(bytes)` records the rendered hash before the restore (the caller treats a failure here as
best effort and restores anyway); `finish()` removes the snapshot.

## `write_atomic(target, data, mode=None)`

Writes `data` through a temp file in `target`'s folder and `os.replace`. With `mode=None` it keeps the existing
mode (0644 for a new file) and writes through a symlink at `target` rather than replacing it; used by the recovery
and by `_frozen_end`. With an explicit `mode` it always replaces; the snapshot is written this way with `0o600`.
Where the platform has no `os.fchmod`, the temp file is chmod-ed by name.

## `SnapshotRefusal`

A leftover snapshot that cannot be resolved safely: a change to `AGENTS.md` outside the rule above (including a
file change time before the window), a missing `AGENTS.md`, an `AGENTS.md` that is not a regular file, a corrupt, unreadable or oversized snapshot (the message names only the error class and the
`<git-dir>/...` path), a symlink at the snapshot path or folder, a folder outside the git directory, or a snapshot
or folder not owned by the current user or writable by group or others. Resolve it by deleting the snapshot, or by
writing its `original_b64` field back into `AGENTS.md` and then deleting it. The run exits
non-zero before the render and changes nothing; the message comes from `refusal_message`.
