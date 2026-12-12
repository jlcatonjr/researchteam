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
| `FORMAT` | `1` | Snapshot format version. |

## `git_dir(root)`

The resolved git directory of `root`'s worktree, or `None` outside git, when git is missing or `rev-parse` fails
(then researchteam keeps the in-memory restore only, silently).

## `Snapshot(gitdir)`

`recover(root, dry_run=False)` resolves a leftover snapshot: removes it when `AGENTS.md` equals the original;
restores the original (through a temp file and `os.replace`, keeping the file mode; one stderr line) when the file
is what the killed render left; otherwise raises `SnapshotRefusal`. "What the render left" is exactly one rule:
(A) a rendered sha256 was recorded in `_frozen_end` and the file's hash equals it; or (B) none was recorded and the
file's `st_ctime_ns` lies between the snapshot's start (less 1 s) and the snapshot's own `st_ctime_ns` (its last
heartbeat) plus `SLACK_NS`. Rule B is never used where `os.name == "nt"` (ctime is a creation time there) or when
`time.time_ns()` is earlier than the heartbeat (the clock went back). Under `dry_run` it writes nothing and returns a
"would remove" or "would restore" note; a refusal still raises. Remaining risk: an edit saved within `SLACK_NS` of a
hard kill can be overwritten.
`begin(original)` writes the snapshot and starts the heartbeat (a dry run never calls it); `stop()` ends the
heartbeat; `note_rendered(bytes)` records the rendered hash before the restore; `finish()` removes the snapshot.

## `write_atomic(target, data)`

Writes `data` through a temp file in `target`'s folder and `os.replace`, keeping the existing mode (0644 for a new
file). A symlink at `target` is written through, not replaced. Used by the recovery and by `_frozen_end`.

## `SnapshotRefusal`

A leftover snapshot that cannot be resolved safely: a change to `AGENTS.md` outside the rule above, a missing
`AGENTS.md`, a corrupt, unreadable or oversized snapshot (the message names only the error class and the
`<git-dir>/...` path), a symlink at the snapshot path or folder, a folder outside the git directory, or a snapshot
or folder not owned by the current user or writable by group or others. Resolve it by deleting the snapshot, or by
writing its `original_b64` field back into `AGENTS.md` and then deleting it. The run exits
non-zero before the render and changes nothing.
