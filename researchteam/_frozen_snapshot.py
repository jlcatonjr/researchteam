"""Durable snapshot of a frozen root ``AGENTS.md`` across a researchteam update/materialize run (plan W50-P11).

``_frozen_begin`` holds the frozen bytes in memory and ``_frozen_end`` writes them back. A killed process skips that
restore, so the frozen bytes are also written, before the render, to a snapshot under the worktree's own git
directory (``<git-dir>/researchteam/frozen-agents-md.json``, never the working tree). The next run reads it:

* file on disk == the snapshot's original bytes: nothing was lost; the snapshot is removed;
* file differs and matches what the killed render left (:func:`_left_by_render`): the original is restored;
* AGENTS.md no longer frozen and the file differs: the snapshot is marked ``stale`` and never applied again;
* anything else (a stale snapshot, a hand edit after the kill, a missing file, a corrupt or unsafe snapshot):
  REFUSE, fail closed.

While the render runs a daemon thread touches the snapshot every ``HEARTBEAT_S`` seconds (``os.utime``, which also
moves its inode change time), so the snapshot's ctime bounds when the killed run was last alive. Rule B compares
inode change times (``st_ctime_ns``), never modification times: any write or ``utime`` moves ctime and user tools
cannot set it back. The rendered bytes' hash is knowable only after the render, so it is
recorded in ``_frozen_end`` before the restore; it settles a kill that lands in between.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from subprocess import run as _run  # bound at import, as in _frozen: test fakes of subprocess.run never reach it

DIRNAME = "researchteam"
FILENAME = "frozen-agents-md.json"
HEARTBEAT_S = 1.0
HEARTBEAT_THREAD = "researchteam-frozen-heartbeat"
SLACK_NS = int(2 * HEARTBEAT_S * 1e9)  # a write at most this long after the last heartbeat counts as the render's
FORMAT = 1
MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024  # a snapshot larger than this is refused unread


class SnapshotRefusal(RuntimeError):
    """A leftover snapshot researchteam cannot safely resolve; the run must stop before the render."""


SHOWN = f"<git-dir>/{DIRNAME}/{FILENAME}"


def refusal_message(exc: SnapshotRefusal, dry_run: bool) -> str:
    """The one wording of every refusal: the reason, the two ways to resolve it, "Nothing was changed."."""
    return (("dry run: a real run would refuse. " if dry_run else "") + f"{exc}\n"
            f"  To keep AGENTS.md as it is: delete {SHOWN}.\n"
            f"  To restore the frozen content: decode its original_b64 field into AGENTS.md, then delete it.\n"
            f"  Nothing was changed.")


# Module-local indirections (tests patch these, never the globals they wrap).
def _now_ns() -> int:
    return time.time_ns()


def _is_windows() -> bool:
    return os.name == "nt"


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _euid() -> int | None:
    geteuid = getattr(os, "geteuid", None)
    return geteuid() if geteuid is not None else None


def _check_owner_mode(st: os.stat_result, what: str) -> None:
    """Refuse an object the current user does not own, or that the group or others may write."""
    uid = _euid()
    if uid is not None and st.st_uid != uid:
        raise SnapshotRefusal(f"{what} is not owned by the current user; not trusting it")
    if st.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise SnapshotRefusal(f"{what} is group- or other-writable; not trusting it")


def write_atomic(target: Path, data: bytes, mode: int | None = None) -> None:
    """Write ``data`` to ``target`` through a temp file in the same folder and ``os.replace``.

    ``mode`` None (the default, for ``AGENTS.md``) keeps the existing file's mode (0o644 for a new file), and a
    symlink at ``target`` is written through (as ``write_bytes`` would), not replaced. An explicit ``mode`` (the
    snapshot's 0o600) always replaces: the caller has refused a symlink there already.
    """
    try:
        st = os.lstat(target)
    except FileNotFoundError:
        st = None
    if mode is None:
        if st is not None and not stat.S_ISREG(st.st_mode):
            target.write_bytes(data)
            return
        mode = stat.S_IMODE(st.st_mode) if st is not None else 0o644
    fd, tmp = tempfile.mkstemp(prefix=f".{target.name}.", dir=target.parent)
    try:
        fchmod = getattr(os, "fchmod", None)
        if fchmod is not None:
            fchmod(fd, mode)
        else:  # no fchmod on this platform (Windows): chmod the temp file by name
            os.chmod(tmp, mode)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def git_dir(root: Path) -> Path | None:
    """The resolved git directory of ``root``'s worktree (a linked worktree's own one), or None outside git."""
    try:
        r = _run(["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", "rev-parse", "--git-dir"],
                 capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    out = r.stdout.strip()
    if r.returncode != 0 or not out:
        return None
    p = Path(out)
    if not p.is_absolute():
        p = root / p
    p = p.resolve()
    return p if p.is_dir() else None


class Snapshot:
    def __init__(self, gitdir: Path):
        self.gitdir = gitdir
        self.dir = gitdir / DIRNAME
        self.path = self.dir / FILENAME
        self.shown = SHOWN
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._began = False  # this run wrote the snapshot (abort removes only that, never a file it refused)

    # -- guards ---------------------------------------------------------------------------------------------------
    def _check_dir(self, create: bool) -> bool:
        """True when the snapshot folder exists and is safe; refuse a symlink or an escape from the git directory."""
        try:
            st = os.lstat(self.dir)
        except FileNotFoundError:
            if not create:
                return False
            os.mkdir(self.dir, 0o700)
            st = os.lstat(self.dir)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or self.dir.resolve().parent != self.gitdir:
            raise SnapshotRefusal(f"{self.shown}: its folder is not a plain directory inside the git directory")
        _check_owner_mode(st, f"{self.shown}: its folder")
        return True

    def _lstat(self) -> os.stat_result | None:
        try:
            st = os.lstat(self.path)
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise SnapshotRefusal(f"{self.shown} is not a regular file (a symlink or other object); not following it")
        _check_owner_mode(st, self.shown)
        return st

    # -- io -------------------------------------------------------------------------------------------------------
    def _write(self, data: dict) -> None:
        self._check_dir(create=True)
        self._lstat()  # refuses a symlink or other object at the snapshot path
        write_atomic(self.path, json.dumps(data).encode("utf-8"), mode=0o600)

    def _read(self) -> tuple[dict, os.stat_result] | None:
        if not self._check_dir(create=False):
            return None
        st = self._lstat()
        if st is None:
            return None
        if st.st_size > MAX_SNAPSHOT_BYTES:
            raise SnapshotRefusal(f"{self.shown} is larger than {MAX_SNAPSHOT_BYTES} bytes; not reading it")
        try:
            fd = os.open(self.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as fh:
                # Re-check what was actually opened (the lstat above could race a swap of the path).
                fst = os.fstat(fh.fileno())
                if not stat.S_ISREG(fst.st_mode):
                    raise SnapshotRefusal(f"{self.shown} is not a regular file; not reading it")
                _check_owner_mode(fst, self.shown)
                if fst.st_size > MAX_SNAPSHOT_BYTES:
                    raise SnapshotRefusal(f"{self.shown} is larger than {MAX_SNAPSHOT_BYTES} bytes; not reading it")
                raw = fh.read(MAX_SNAPSHOT_BYTES + 1)
            if len(raw) > MAX_SNAPSHOT_BYTES:
                raise SnapshotRefusal(f"{self.shown} is larger than {MAX_SNAPSHOT_BYTES} bytes; not reading it")
            data = json.loads(raw.decode("utf-8"))
            original = base64.b64decode(data["original_b64"], validate=True)
            if (data.get("format") != FORMAT or data.get("path") != "AGENTS.md"
                    or _sha(original) != data["original_sha256"] or not isinstance(data["started_ns"], int)
                    or not isinstance(data.get("rendered_sha256") or "", str)
                    or not isinstance(data.get("stale", False), bool)):
                raise ValueError("fields do not check out")
        except (OSError, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            # The class name only: an OSError's text carries an absolute path.
            raise SnapshotRefusal(f"{self.shown} is corrupt or unreadable ({type(exc).__name__})") from None
        data["_original"] = original
        return data, fst

    def _remove(self) -> None:
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass

    # -- protocol -------------------------------------------------------------------------------------------------
    def recover(self, root: Path, dry_run: bool = False, frozen: bool = True) -> str | None:
        """Resolve a snapshot left by an earlier run. Returns a stderr note, or None. Raises SnapshotRefusal.

        Under ``dry_run`` nothing is written: the note says what a real run would do, and a refusal still raises.
        ``frozen`` False (``AGENTS.md`` is no longer frozen): a snapshot that still matches is removed; otherwise the
        file is left alone and the snapshot is marked ``stale`` (kept for manual recovery only; failing to mark it
        refuses). A stale snapshot is never applied: with ``frozen`` True it is removed if the file holds its bytes,
        and otherwise refused (rules A and B are not consulted).
        """
        got = self._read()
        if got is None:
            return None
        data, st = got
        original = data["_original"]
        target = root / "AGENTS.md"
        try:
            tst = os.lstat(target)
            current = target.read_bytes() if stat.S_ISREG(tst.st_mode) else None
        except FileNotFoundError:
            tst, current = None, None
        except OSError as exc:
            # The class name only: an OSError's text carries an absolute path.
            raise SnapshotRefusal(f"AGENTS.md could not be read to compare it with the snapshot an interrupted run "
                                  f"left at {self.shown} ({type(exc).__name__})") from None
        if current == original:
            if dry_run:
                return (f"[researchteam] dry run: would remove the leftover snapshot {self.shown} "
                        f"(AGENTS.md already holds its content); nothing written.")
            self._remove()
            return None
        stale = data.get("stale") is True
        if not frozen:
            tail = (f"Its original_b64 field holds the content that was frozen; the snapshot is kept for manual "
                    f"recovery only and will never be applied automatically. Delete {self.shown} when you no longer "
                    f"need it.")
            if dry_run:
                return (f"[researchteam] dry run: AGENTS.md is no longer frozen, so the leftover snapshot {self.shown} "
                        f"from an interrupted run would not be applied and AGENTS.md would be left as it is; "
                        + ("" if stale else "a real run would mark the snapshot stale. ") + tail + " Nothing written.")
            if not stale:
                # Seen unfrozen with a differing file: never apply this snapshot automatically again (a later
                # re-freeze must not restore content from before the unfreeze). A failure here refuses the run.
                marked = {k: v for k, v in data.items() if k != "_original"}
                marked["stale"] = True
                try:
                    self._write(marked)
                except OSError as exc:
                    raise SnapshotRefusal(f"{self.shown} could not be marked stale ({type(exc).__name__})") from None
            return (f"[researchteam] AGENTS.md is no longer frozen, so the leftover snapshot {self.shown} from an "
                    f"interrupted run was not applied and AGENTS.md was left as it is; the snapshot is now marked "
                    f"stale. " + tail)
        if stale:
            raise SnapshotRefusal(
                f"AGENTS.md differs from the snapshot an interrupted run left at {self.shown}, and that snapshot "
                f"predates an unfreeze of AGENTS.md (it is marked stale), so researchteam will not restore it.")
        if current is not None and _left_by_render(_sha(current), tst.st_ctime_ns, data, st.st_ctime_ns):
            if dry_run:
                return (f"[researchteam] dry run: would restore the frozen AGENTS.md that an interrupted run left "
                        f"rendered (snapshot {self.shown}); nothing written.")
            write_atomic(target, original)
            self._remove()
            return (f"[researchteam] restored the frozen AGENTS.md that an interrupted run left rendered "
                    f"(snapshot {self.shown}).")
        if current is None and tst is not None:
            raise SnapshotRefusal(f"AGENTS.md is not a regular file, so the frozen snapshot an interrupted run left "
                                  f"at {self.shown} cannot be restored over it.")
        raise SnapshotRefusal(
            f"AGENTS.md differs from the frozen snapshot an interrupted run left at {self.shown}, and it may have "
            f"been edited since (or its change time lies outside the interrupted run's window), so researchteam "
            f"will not overwrite it.")

    def begin(self, original: bytes) -> None:
        """Write the snapshot and start the heartbeat; on any failure stop the heartbeat and remove the snapshot."""
        try:
            self._write({"format": FORMAT, "path": "AGENTS.md", "original_sha256": _sha(original),
                         "original_b64": base64.b64encode(original).decode("ascii"), "started_ns": _now_ns(),
                         "rendered_sha256": None})
            self._began = True
            self._thread = threading.Thread(target=self._beat, name=HEARTBEAT_THREAD, daemon=True)
            self._thread.start()
        except BaseException:
            self.abort()
            raise

    def abort(self) -> None:
        """Stop the heartbeat and remove the snapshot this run wrote, before anything was rendered."""
        self.stop()
        if self._began:
            self._remove()
            self._began = False

    def _beat(self) -> None:
        while not self._stop.wait(HEARTBEAT_S):
            try:
                if self._lstat() is not None:
                    os.utime(self.path)
            except (OSError, SnapshotRefusal):
                pass

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.ident is not None:  # never started: nothing to join
            self._thread.join(timeout=5)

    def note_rendered(self, rendered: bytes | None) -> None:
        """Record what the render left, before the restore, so a kill in between is recognised exactly."""
        got = self._read()
        if got is not None and rendered is not None:
            data = {k: v for k, v in got[0].items() if k != "_original"}
            data["rendered_sha256"] = _sha(rendered)
            self._write(data)

    def finish(self) -> None:
        self._remove()


def _left_by_render(current_sha: str, file_ctime_ns: int, data: dict, heartbeat_ctime_ns: int) -> bool:
    """Whether the file on disk is what the killed run's render left (restore) rather than a later edit (refuse).

    Exactly one of two rules, both conservative:
    A. the run recorded the rendered hash (it died inside ``_frozen_end``): restore iff the file's hash equals it;
    B. no rendered hash was recorded: restore iff the file's inode change time (``st_ctime_ns``) is not before the
       snapshot's start (less 1 s for coarse filesystems) and not after the snapshot's own ctime (its last
       heartbeat) plus ``SLACK_NS``. Rule B is refused outright where ctime is a creation time (Windows) and when
       the clock now reads earlier than the heartbeat (it went back, so the times cannot be compared).
    """
    rendered = data.get("rendered_sha256")
    if rendered:
        return current_sha == rendered
    if _is_windows() or _now_ns() < heartbeat_ctime_ns:
        return False
    return data["started_ns"] - 1_000_000_000 <= file_ctime_ns <= heartbeat_ctime_ns + SLACK_NS
