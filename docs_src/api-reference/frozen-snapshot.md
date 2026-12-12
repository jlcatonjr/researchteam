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
| `HEARTBEAT_S` | `1.0` | How often the running render touches the snapshot's mtime. |
| `SLACK_NS` | `2 * HEARTBEAT_S` in ns | How long after the last heartbeat a write still counts as the killed run's. |
| `FORMAT` | `1` | Snapshot format version. |

## `git_dir(root)`

The resolved git directory of `root`'s worktree, or `None` outside git, when git is missing or `rev-parse` fails
(then researchteam keeps the in-memory restore only, silently).

## `Snapshot(gitdir)`

`recover(root)` resolves a leftover snapshot: removes it when `AGENTS.md` equals the original; restores the
original (one stderr line) when the file is what the killed render left; otherwise raises `SnapshotRefusal`.
"What the render left" means either the rendered sha256 recorded in `_frozen_end` matches, or (no hash recorded)
the file's mtime lies between the snapshot's start (less 1 s) and its last heartbeat plus `SLACK_NS`.
`begin(original)` writes the snapshot and starts the heartbeat; `stop()` ends the heartbeat; `note_rendered(bytes)`
records the rendered hash before the restore; `finish()` removes the snapshot.

## `SnapshotRefusal`

A leftover snapshot that cannot be resolved safely: a hand edit after the kill, a missing `AGENTS.md`, a corrupt or
unreadable snapshot, a symlink at the snapshot path or folder, or a folder outside the git directory. The run exits
non-zero before the render and changes nothing.
