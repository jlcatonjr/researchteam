"""Durable snapshot of a frozen root ``AGENTS.md`` across a researchteam update/materialize run (plan W50-P11).

``_frozen_begin`` holds the frozen bytes in memory and ``_frozen_end`` writes them back. A killed process skips that
restore, so the frozen bytes are also written, before the render, to a snapshot under the worktree's own git
directory (``<git-dir>/researchteam/frozen-agents-md.json``, never the working tree). The next run reads it:

* file on disk == the snapshot's original bytes: nothing was lost; the snapshot is removed;
* file differs and matches what the killed render left (:func:`_left_by_render`): the original is restored;
* anything else (a hand edit after the kill, a missing file, a corrupt or unsafe snapshot): REFUSE, fail closed.

While the render runs a daemon thread touches the snapshot every ``HEARTBEAT_S`` seconds, so the snapshot's mtime
bounds when the killed run was last alive. The rendered bytes' hash is knowable only after the render, so it is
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
SLACK_NS = int(2 * HEARTBEAT_S * 1e9)  # a write at most this long after the last heartbeat counts as the render's
FORMAT = 1


class SnapshotRefusal(RuntimeError):
    """A leftover snapshot researchteam cannot safely resolve; the run must stop before the render."""


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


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
        self.shown = f"<git-dir>/{DIRNAME}/{FILENAME}"
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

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
        return True

    def _lstat(self) -> os.stat_result | None:
        try:
            st = os.lstat(self.path)
        except FileNotFoundError:
            return None
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise SnapshotRefusal(f"{self.shown} is not a regular file (a symlink or other object); not following it")
        return st

    # -- io -------------------------------------------------------------------------------------------------------
    def _write(self, data: dict) -> None:
        self._check_dir(create=True)
        self._lstat()  # refuses a symlink or other object at the snapshot path
        fd, tmp = tempfile.mkstemp(prefix=".frozen-agents-md.", dir=self.dir)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def _read(self) -> tuple[dict, os.stat_result] | None:
        if not self._check_dir(create=False):
            return None
        st = self._lstat()
        if st is None:
            return None
        try:
            fd = os.open(self.path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(fd, "rb") as fh:
                data = json.loads(fh.read().decode("utf-8"))
            original = base64.b64decode(data["original_b64"], validate=True)
            if (data.get("format") != FORMAT or data.get("path") != "AGENTS.md"
                    or _sha(original) != data["original_sha256"] or not isinstance(data["started_ns"], int)
                    or not isinstance(data.get("rendered_sha256") or "", str)):
                raise ValueError("fields do not check out")
        except (OSError, ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            raise SnapshotRefusal(f"{self.shown} is corrupt or unreadable ({type(exc).__name__}: {exc})") from None
        data["_original"] = original
        return data, st

    def _remove(self) -> None:
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass

    # -- protocol -------------------------------------------------------------------------------------------------
    def recover(self, root: Path) -> str | None:
        """Resolve a snapshot left by an earlier run. Returns a stderr note, or None. Raises SnapshotRefusal."""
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
        if current == original:
            self._remove()
            return None
        if current is not None and _left_by_render(_sha(current), tst.st_mtime_ns, data, st.st_mtime_ns):
            target.write_bytes(original)
            self._remove()
            return (f"[researchteam] restored the frozen AGENTS.md that an interrupted run left rendered "
                    f"(snapshot {self.shown}).")
        raise SnapshotRefusal(
            f"AGENTS.md differs from the frozen snapshot an interrupted run left at {self.shown}, and it may have "
            f"been edited since, so researchteam will not overwrite it.\n"
            f"  To keep AGENTS.md as it is: delete {self.shown}.\n"
            f"  To restore the frozen content: decode its original_b64 field into AGENTS.md, then delete it.\n"
            f"  Nothing was changed.")

    def begin(self, original: bytes) -> None:
        self._write({"format": FORMAT, "path": "AGENTS.md", "original_sha256": _sha(original),
                     "original_b64": base64.b64encode(original).decode("ascii"), "started_ns": time.time_ns(),
                     "pid": os.getpid(), "rendered_sha256": None})
        self._thread = threading.Thread(target=self._beat, name="researchteam-frozen-heartbeat", daemon=True)
        self._thread.start()

    def _beat(self) -> None:
        while not self._stop.wait(HEARTBEAT_S):
            try:
                if self._lstat() is not None:
                    os.utime(self.path)
            except (OSError, SnapshotRefusal):
                pass

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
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


def _left_by_render(current_sha: str, file_mtime_ns: int, data: dict, heartbeat_ns: int) -> bool:
    """Whether the file on disk is what the killed run's render left (restore) rather than a later edit (refuse).

    Exactly one of two rules, both conservative:
    1. the run recorded the rendered hash (it died inside ``_frozen_end``) and the file's hash equals it; or
    2. no rendered hash was recorded and the file was last written while the run was alive: its mtime is not before
       the snapshot's start (less 1 s for coarse filesystems) and not after the last heartbeat plus ``SLACK_NS``.
    """
    rendered = data.get("rendered_sha256")
    if rendered:
        return current_sha == rendered
    return data["started_ns"] - 1_000_000_000 <= file_mtime_ns <= heartbeat_ns + SLACK_NS
