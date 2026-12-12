"""Plan W50-P11 step P11.1: reproduce the loss of a frozen AGENTS.md when `researchteam update` dies mid-render.

`_frozen_begin` holds the pre-run AGENTS.md bytes only in memory; `_frozen_end` (from `_guarded`'s `finally`)
writes them back. A process killed between the two leaves the render's AGENTS.md on disk, and the next run's
`_frozen_begin` snapshots that rendered file as the "frozen" content, so nothing ever restores the original.

No agentteams is needed: the body passed to `_guarded` stands in for the layer-1 render.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from researchteam import _frozen_snapshot as _snapmod
from researchteam import _update_cmd

REPO = Path(__file__).resolve().parents[1]
ORIGINAL = b"# AGENTS.md\n\nHand-kept content the operator froze.\n"
RENDERED = b"# AGENTS.md\n\nWhatever the unfrozen render wrote.\n"


def _git(*args, cwd):
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, check=True, capture_output=True)


def _project(tmp_path: Path, git: bool = True) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    if git:
        _git("init", "-q", cwd=root)
    # "agents-md" owns only the root AGENTS.md, so nothing else is frozen.
    (root / "brief.json").write_text(json.dumps({"frozen_surfaces": ["agents-md"]}), encoding="utf-8")
    (root / "AGENTS.md").write_bytes(ORIGINAL)
    return root


def _render(root: Path):
    def body(frozen):
        assert "agents-md" in frozen
        (root / "AGENTS.md").write_bytes(RENDERED)
    return body


def test_normal_path_restores_frozen_agents_md(tmp_path):
    root = _project(tmp_path)
    _update_cmd._guarded(root, False, _render(root))
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


def test_exception_in_render_restores_frozen_agents_md(tmp_path):
    root = _project(tmp_path)

    def body(frozen):
        _render(root)(frozen)
        raise RuntimeError("render failed half-way")

    with pytest.raises(RuntimeError):
        _update_cmd._guarded(root, False, body)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


def test_keyboard_interrupt_in_render_restores_frozen_agents_md(tmp_path):
    root = _project(tmp_path)

    def body(frozen):
        _render(root)(frozen)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        _update_cmd._guarded(root, False, body)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


_KILLED_RUN = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    from researchteam import _update_cmd
    root = Path(sys.argv[1])
    def body(frozen):
        (root / "AGENTS.md").write_bytes(sys.argv[2].encode())
        os._exit(137)  # dies like SIGKILL: no finally, no atexit, no signal handler
    _update_cmd._guarded(root, False, body)
""")


def _env():
    return dict(os.environ, PYTHONPATH=str(REPO) + os.pathsep + os.environ.get("PYTHONPATH", ""))


def _killed(root: Path, content: bytes = RENDERED, script: str = _KILLED_RUN, code: int = 137):
    proc = subprocess.run([sys.executable, "-c", script, str(root), content.decode()],
                          env=_env(), capture_output=True, timeout=60)
    assert proc.returncode == code, proc.stderr.decode()
    return proc


def _snap_path(root: Path) -> Path:
    gd = _snapmod.git_dir(root)
    assert gd is not None
    return gd / _snapmod.DIRNAME / _snapmod.FILENAME


def test_killed_run_then_next_run_restores_frozen_agents_md(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    assert _snap_path(root).is_file()
    assert oct(_snap_path(root).stat().st_mode & 0o777) == oct(0o600)
    # The defect itself: the killed run left the render's bytes on disk.
    assert (root / "AGENTS.md").read_bytes() == RENDERED

    # Next run: a render that leaves AGENTS.md alone.
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()


def test_normal_run_leaves_no_snapshot(tmp_path):
    root = _project(tmp_path)
    _update_cmd._guarded(root, False, _render(root))
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()
    assert not any(_snap_path(root).parent.iterdir())


def _edit_after_window(root: Path, monkeypatch, content: bytes) -> None:
    """A hand edit whose ctime lies after the dead run's window (the window is narrowed rather than waited out)."""
    import time
    monkeypatch.setattr(_snapmod, "SLACK_NS", 0)
    time.sleep(0.05)
    (root / "AGENTS.md").write_bytes(content)


def test_killed_then_hand_edit_refuses_and_touches_nothing(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    edited = b"# AGENTS.md\n\nThe operator edited this after the kill.\n"
    _edit_after_window(root, monkeypatch, edited)
    snap_before = _snap_path(root).read_bytes()
    ran = []
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: ran.append(1))
    assert "<git-dir>/researchteam/frozen-agents-md.json" in str(exc.value.code)
    assert not ran
    assert (root / "AGENTS.md").read_bytes() == edited
    assert _snap_path(root).read_bytes() == snap_before


_KILLED_BEFORE_WRITE = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    from researchteam import _update_cmd
    root = Path(sys.argv[1])
    _update_cmd._guarded(root, False, lambda frozen: os._exit(137))
""")


def test_killed_before_render_wrote_cleans_up(tmp_path):
    root = _project(tmp_path)
    _killed(root, script=_KILLED_BEFORE_WRITE)
    assert _snap_path(root).is_file()
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()


_SIGTERM_RUN = textwrap.dedent("""
    import os, signal, sys
    from pathlib import Path
    from researchteam import _update_cmd
    root = Path(sys.argv[1])
    def body(frozen):
        (root / "AGENTS.md").write_bytes(sys.argv[2].encode())
        os.kill(os.getpid(), signal.SIGTERM)
        raise AssertionError("SIGTERM did not stop the render")
    _update_cmd._guarded(root, False, body)
""")


def test_sigterm_during_render_restores(tmp_path):
    root = _project(tmp_path)
    _killed(root, script=_SIGTERM_RUN, code=128 + 15)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()


def test_sigterm_handler_is_restored_after_guard(tmp_path):
    import signal
    root = _project(tmp_path)
    before = signal.getsignal(signal.SIGTERM)
    _update_cmd._guarded(root, False, _render(root))
    assert signal.getsignal(signal.SIGTERM) is before


def test_linked_worktree_layout(tmp_path):
    main = _project(tmp_path)
    _git("-c", "user.name=t", "-c", "user.email=t@t", "add", "-A", cwd=main)
    _git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init", cwd=main)
    wt = tmp_path / "wt"
    _git("worktree", "add", "-q", str(wt), cwd=main)
    assert (wt / ".git").is_file()
    _killed(wt)
    gd = _snapmod.git_dir(wt)
    assert "worktrees" in gd.parts and (gd / "researchteam" / "frozen-agents-md.json").is_file()
    assert not (wt / "researchteam").exists()
    _update_cmd._guarded(wt, False, lambda frozen: None)
    assert (wt / "AGENTS.md").read_bytes() == ORIGINAL
    assert not (gd / "researchteam" / "frozen-agents-md.json").exists()


def test_outside_git_falls_back_to_memory(tmp_path, monkeypatch):
    root = _project(tmp_path, git=False)
    monkeypatch.setattr(_snapmod, "git_dir", lambda r: None)  # tmp_path could sit inside some repository
    _update_cmd._guarded(root, False, _render(root))
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert sorted(p.name for p in root.iterdir()) == ["AGENTS.md", "brief.json"]


def test_corrupt_snapshot_refuses(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    _snap_path(root).write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert "corrupt" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    assert _snap_path(root).read_text(encoding="utf-8") == "{not json"


def test_symlink_at_snapshot_path_refuses(tmp_path):
    root = _project(tmp_path)
    p = _snap_path(root)
    p.parent.mkdir(parents=True)
    decoy = tmp_path / "decoy.json"
    decoy.write_text("{}", encoding="utf-8")
    p.symlink_to(decoy)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, _render(root))
    assert "symlink" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert p.is_symlink() and decoy.read_text(encoding="utf-8") == "{}"


# --- @security conditions on PR #323 ----------------------------------------------------------------------------

def test_forged_mtime_inside_window_still_refuses(tmp_path, monkeypatch):
    """Rule B reads ctime: a hand edit back-dated with os.utime into the window is still refused."""
    import time
    root = _project(tmp_path)
    _killed(root, script=_KILLED_BEFORE_WRITE)  # snapshot left, no rendered hash, AGENTS.md untouched
    monkeypatch.setattr(_snapmod, "SLACK_NS", 0)  # window ends at the heartbeat itself: no sleeping it out
    time.sleep(0.05)
    edited = b"# AGENTS.md\n\nEdited after the kill, mtime forged.\n"
    (root / "AGENTS.md").write_bytes(edited)
    snap_st = _snap_path(root).stat()
    os.utime(root / "AGENTS.md", ns=(snap_st.st_mtime_ns, snap_st.st_mtime_ns))  # inside the old mtime window
    assert os.stat(root / "AGENTS.md").st_ctime_ns > snap_st.st_ctime_ns
    with pytest.raises(SystemExit):
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert (root / "AGENTS.md").read_bytes() == edited
    assert _snap_path(root).is_file()


def test_clock_went_back_refuses_rule_b(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    monkeypatch.setattr(_snapmod, "_now_ns", lambda: 0)
    with pytest.raises(SystemExit):
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == RENDERED


def test_windows_never_uses_rule_b(monkeypatch):
    data = {"rendered_sha256": None, "started_ns": 0}
    assert _snapmod._left_by_render("x", 5, data, 10)
    monkeypatch.setattr(_snapmod, "_is_windows", lambda: True)
    assert not _snapmod._left_by_render("x", 5, data, 10)


def test_snapshot_not_owned_refuses(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    monkeypatch.setattr(_snapmod, "_euid", lambda: os.geteuid() + 1)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert "not owned" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED


@pytest.mark.parametrize("which", ["file", "folder"])
def test_group_writable_snapshot_refuses(tmp_path, which):
    root = _project(tmp_path)
    _killed(root)
    p = _snap_path(root) if which == "file" else _snap_path(root).parent
    os.chmod(p, (0o620 if which == "file" else 0o770))
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert "writable" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    assert _snap_path(root).is_file()


def test_dry_run_would_restore_writes_nothing(tmp_path, capsys):
    root = _project(tmp_path)
    _killed(root)
    before = _snap_path(root).read_bytes()
    _update_cmd._guarded(root, True, lambda frozen: None)
    assert "dry run: would restore" in capsys.readouterr().err
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    assert _snap_path(root).read_bytes() == before


def test_dry_run_would_remove_writes_nothing(tmp_path, capsys):
    root = _project(tmp_path)
    _killed(root, script=_KILLED_BEFORE_WRITE)
    _update_cmd._guarded(root, True, lambda frozen: None)
    assert "dry run: would remove" in capsys.readouterr().err
    assert _snap_path(root).is_file()


def test_dry_run_refuse_exits_nonzero_and_writes_nothing(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    edited = b"edited\n"
    _edit_after_window(root, monkeypatch, edited)
    before = _snap_path(root).read_bytes()
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, True, lambda frozen: None)
    assert exc.value.code and "dry run" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == edited
    assert _snap_path(root).read_bytes() == before


def test_dry_run_writes_no_new_snapshot(tmp_path):
    root = _project(tmp_path)
    seen = []
    _update_cmd._guarded(root, True, lambda frozen: seen.append(_snap_path(root).exists()))
    assert seen == [False]
    assert not _snap_path(root).parent.exists()


def test_corrupt_message_has_no_absolute_path(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    real_open = os.open
    monkeypatch.setattr(_snapmod.os, "open", lambda p, *a, **k: (_ for _ in ()).throw(
        PermissionError(13, "Permission denied", str(p))) if str(p).endswith(_snapmod.FILENAME) else real_open(p, *a, **k))
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    msg = str(exc.value.code)
    assert "PermissionError" in msg and "<git-dir>/researchteam/" in msg
    assert str(tmp_path) not in msg


def test_oversized_snapshot_refuses(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    monkeypatch.setattr(_snapmod, "MAX_SNAPSHOT_BYTES", 16)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert "larger than 16 bytes" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED


_KILLED_AFTER_HASH = textwrap.dedent("""
    import os, sys
    from pathlib import Path
    from researchteam import _update_cmd, _frozen_snapshot as s
    root = Path(sys.argv[1])
    real = s.Snapshot.note_rendered
    def note_then_die(self, rendered):
        real(self, rendered)
        os._exit(137)  # after the rendered hash is recorded, before the restore
    s.Snapshot.note_rendered = note_then_die
    def body(frozen):
        (root / "AGENTS.md").write_bytes(sys.argv[2].encode())
    _update_cmd._guarded(root, False, body)
""")


def test_rule_a_kill_after_hash_before_restore(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root, script=_KILLED_AFTER_HASH)
    data = json.loads(_snap_path(root).read_text(encoding="utf-8"))
    assert data["rendered_sha256"] == _snapmod._sha(RENDERED)
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    monkeypatch.setattr(_snapmod, "SLACK_NS", -10**15)  # rule B could never pass: this is rule A alone
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()


def test_restore_keeps_file_mode(tmp_path):
    root = _project(tmp_path)
    os.chmod(root / "AGENTS.md", 0o640)
    _update_cmd._guarded(root, False, _render(root))
    assert (root / "AGENTS.md").stat().st_mode & 0o777 == 0o640
    _killed(root)
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert (root / "AGENTS.md").stat().st_mode & 0o777 == 0o640


_SIGHUP_RUN = _SIGTERM_RUN.replace("signal.SIGTERM", "signal.SIGHUP")


@pytest.mark.skipif(not hasattr(__import__("signal"), "SIGHUP"), reason="no SIGHUP")
def test_sighup_during_render_restores(tmp_path):
    root = _project(tmp_path)
    _killed(root, script=_SIGHUP_RUN, code=128 + 1)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()


# --- review changes on PR #323 ------------------------------------------------------------------------------------

def _heartbeats():
    import threading
    return [t for t in threading.enumerate() if t.name == _snapmod.HEARTBEAT_THREAD and t.is_alive()]


def test_agents_md_not_frozen_creates_no_snapshot(tmp_path):
    root = _project(tmp_path)
    (root / "brief.json").write_text(json.dumps({"frozen_surfaces": []}), encoding="utf-8")
    _update_cmd._guarded(root, False, lambda frozen: (root / "AGENTS.md").write_bytes(RENDERED))
    assert (root / "AGENTS.md").read_bytes() == RENDERED  # not frozen: the render stands
    assert not _snap_path(root).parent.exists()


@pytest.mark.parametrize("exc", [_snapmod.SnapshotRefusal("unreadable"), PermissionError(13, "denied")])
def test_failed_note_rendered_still_restores(tmp_path, monkeypatch, exc):
    root = _project(tmp_path)

    def boom(self, rendered):
        raise exc
    monkeypatch.setattr(_snapmod.Snapshot, "note_rendered", boom)
    _update_cmd._guarded(root, False, _render(root))
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()  # the restore succeeded, so the snapshot went


def test_failed_restore_keeps_snapshot(tmp_path, monkeypatch):
    root = _project(tmp_path)

    real = _snapmod.write_atomic

    def fail(target, data, mode=None):
        if target.name == "AGENTS.md":
            raise OSError("disk full")
        real(target, data, mode)
    monkeypatch.setattr(_update_cmd._snap, "write_atomic", fail)
    with pytest.raises(OSError):
        _update_cmd._guarded(root, False, _render(root))
    assert _snap_path(root).is_file()


def test_no_heartbeat_after_normal_run(tmp_path):
    root = _project(tmp_path)
    _update_cmd._guarded(root, False, lambda frozen: (_render(root)(frozen), _heartbeats() or pytest.fail("no beat")))
    assert not _heartbeats()


def test_no_heartbeat_after_render_exception(tmp_path):
    root = _project(tmp_path)

    def body(frozen):
        raise RuntimeError("render failed")
    with pytest.raises(RuntimeError):
        _update_cmd._guarded(root, False, body)
    assert not _heartbeats()


def test_no_heartbeat_after_recover_refusal(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    _snap_path(root).write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit):
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert not _heartbeats()


def test_begin_refusal_leaves_no_heartbeat_or_snapshot(tmp_path, monkeypatch):
    import threading
    root = _project(tmp_path)

    class NoStart(threading.Thread):
        def start(self):
            raise _snapmod.SnapshotRefusal("cannot start")
    monkeypatch.setattr(_snapmod, "threading", type("T", (), {"Thread": NoStart, "Event": threading.Event}))
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert "Nothing was changed." in str(exc.value.code)
    assert not _heartbeats()
    assert not _snap_path(root).exists()
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


def test_interrupt_after_begin_before_state_cleans_up(tmp_path, monkeypatch):
    root = _project(tmp_path)
    real = _snapmod.Snapshot.begin

    def begin_then_signal(self, original):
        real(self, original)
        raise KeyboardInterrupt  # as if a signal landed on the way back to _guarded
    monkeypatch.setattr(_snapmod.Snapshot, "begin", begin_then_signal)
    with pytest.raises(KeyboardInterrupt):
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert not _heartbeats()
    assert not _snap_path(root).exists()
    assert _update_cmd._SNAP is None and not _update_cmd._FROZEN


def test_materialize_entry_point_restores(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path)
    monkeypatch.setattr(_update_cmd, "_run_materialize_body",
                        lambda root_, **kw: (root_ / "AGENTS.md").write_bytes(RENDERED))
    _update_cmd.run_materialize(root, yes=True, dry_run=False)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
    assert not _snap_path(root).exists()
    assert not _heartbeats()
    assert "its earlier content was restored" in capsys.readouterr().err


def test_no_longer_frozen_leaves_file_and_reports_snapshot(tmp_path, capsys):
    root = _project(tmp_path)
    _killed(root)
    (root / "brief.json").write_text(json.dumps({"frozen_surfaces": []}), encoding="utf-8")
    before = _snap_path(root).read_bytes()
    _update_cmd._guarded(root, False, lambda frozen: None)
    err = capsys.readouterr().err
    assert "no longer frozen" in err and "Delete <git-dir>/researchteam/frozen-agents-md.json" in err
    assert "marked stale" in err and "manual recovery only" in err
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    after = json.loads(_snap_path(root).read_text(encoding="utf-8"))
    assert after["stale"] is True
    assert after["original_b64"] == json.loads(before)["original_b64"]
    assert _snap_path(root).stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("dry_run", [False, True])
def test_every_refusal_has_the_standard_tail(tmp_path, dry_run):
    root = _project(tmp_path)
    _killed(root)
    _snap_path(root).write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, dry_run, lambda frozen: None)
    msg = str(exc.value.code)
    assert "Nothing was changed." in msg and "To keep AGENTS.md as it is" in msg and "original_b64" in msg
    assert ("dry run:" in msg) == dry_run


def test_fstat_check_on_opened_descriptor(tmp_path, monkeypatch):
    """The owner check also runs on the opened descriptor, not only on the earlier lstat."""
    root = _project(tmp_path)
    _killed(root)
    real_lstat = _snapmod.Snapshot._lstat
    monkeypatch.setattr(_snapmod.Snapshot, "_lstat", lambda self: (real_lstat(self), monkeypatch.setattr(
        _snapmod, "_euid", lambda: os.geteuid() + 1))[0])
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: None)
    assert "not owned" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED


def test_older_snapshot_with_pid_still_reads(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    data = json.loads(_snap_path(root).read_text(encoding="utf-8"))
    assert "pid" not in data
    data["pid"] = 12345
    _snap_path(root).write_text(json.dumps(data), encoding="utf-8")
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


# --- @security condition on PR #323: a snapshot seen while AGENTS.md was unfrozen is never applied again -----------

def _unfreeze(root: Path) -> None:
    (root / "brief.json").write_text(json.dumps({"frozen_surfaces": []}), encoding="utf-8")


def _refreeze(root: Path) -> None:
    (root / "brief.json").write_text(json.dumps({"frozen_surfaces": ["agents-md"]}), encoding="utf-8")


def test_stale_snapshot_never_restored_after_refreeze(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path)
    _killed(root, script=_KILLED_AFTER_HASH)  # records rendered_sha256 = sha(RENDERED): rule A would match
    _unfreeze(root)
    ran = []
    _update_cmd._guarded(root, False, lambda frozen: ran.append(1))
    assert ran == [1]  # the run continues
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    assert json.loads(_snap_path(root).read_text(encoding="utf-8"))["stale"] is True
    # The user edits, then re-renders exactly the bytes the killed render left, and freezes AGENTS.md again.
    (root / "AGENTS.md").write_bytes(b"something else\n")
    (root / "AGENTS.md").write_bytes(RENDERED)
    _refreeze(root)
    # Both rules would otherwise restore: rule A (hash) and rule B (a wide-open ctime window).
    data = {k: v for k, v in json.loads(_snap_path(root).read_text(encoding="utf-8")).items()}
    assert data["rendered_sha256"] == _snapmod._sha(RENDERED)
    st = os.stat(root / "AGENTS.md")
    assert _snapmod._left_by_render(_snapmod._sha(RENDERED), st.st_ctime_ns, data, st.st_ctime_ns)
    data_b = dict(data, rendered_sha256=None)
    monkeypatch.setattr(_snapmod, "SLACK_NS", 10**18)
    assert _snapmod._left_by_render(_snapmod._sha(RENDERED), st.st_ctime_ns, data_b, st.st_ctime_ns)
    snap_before = _snap_path(root).read_bytes()
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    msg = str(exc.value.code)
    assert "predates an unfreeze" in msg and "Nothing was changed." in msg
    assert (root / "AGENTS.md").read_bytes() == RENDERED
    assert _snap_path(root).read_bytes() == snap_before


def test_stale_snapshot_with_rule_b_only_still_refuses(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)  # no rendered hash: rule B territory
    _unfreeze(root)
    _update_cmd._guarded(root, False, lambda frozen: None)
    _refreeze(root)
    monkeypatch.setattr(_snapmod, "SLACK_NS", 10**18)  # rule B's window is wide open
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert "predates an unfreeze" in str(exc.value.code)
    assert (root / "AGENTS.md").read_bytes() == RENDERED


@pytest.mark.parametrize("frozen_again", [True, False])
def test_stale_snapshot_matching_file_is_removed(tmp_path, frozen_again):
    root = _project(tmp_path)
    _killed(root)
    _unfreeze(root)
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert json.loads(_snap_path(root).read_text(encoding="utf-8"))["stale"] is True
    (root / "AGENTS.md").write_bytes(ORIGINAL)
    if frozen_again:
        _refreeze(root)
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert not _snap_path(root).exists()
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL


def test_dry_run_unfrozen_differing_writes_nothing(tmp_path, capsys):
    root = _project(tmp_path)
    _killed(root)
    _unfreeze(root)
    before = _snap_path(root).read_bytes()
    _update_cmd._guarded(root, True, lambda frozen: None)
    err = capsys.readouterr().err
    assert "dry run:" in err and "a real run would mark the snapshot stale" in err
    assert _snap_path(root).read_bytes() == before
    assert (root / "AGENTS.md").read_bytes() == RENDERED


def test_marking_stale_fails_refuses(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    _unfreeze(root)
    before = _snap_path(root).read_bytes()

    def fail(target, data, mode=None):
        raise PermissionError(13, "Permission denied", str(target))
    monkeypatch.setattr(_snapmod, "write_atomic", fail)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    msg = str(exc.value.code)
    assert "could not be marked stale (PermissionError)" in msg and "Nothing was changed." in msg
    assert str(tmp_path) not in msg
    assert _snap_path(root).read_bytes() == before
    assert (root / "AGENTS.md").read_bytes() == RENDERED


def test_marking_stale_refusal_refuses(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    _unfreeze(root)
    real_lstat = _snapmod.Snapshot._lstat
    calls = []

    def lstat_second_refuses(self):
        calls.append(1)
        if len(calls) > 1:  # the read passes; the write's check finds a symlink swapped in
            raise _snapmod.SnapshotRefusal(f"{self.shown} is not a regular file")
        return real_lstat(self)
    monkeypatch.setattr(_snapmod.Snapshot, "_lstat", lstat_second_refuses)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert "not a regular file" in str(exc.value.code)


def test_unsafe_snapshot_while_unfrozen_still_refuses(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    _unfreeze(root)
    os.chmod(_snap_path(root), 0o620)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    assert "group- or other-writable" in str(exc.value.code)


def test_agents_md_read_failure_refuses_without_path(tmp_path, monkeypatch):
    root = _project(tmp_path)
    _killed(root)
    real = Path.read_bytes

    def boom(self):
        if self.name == "AGENTS.md":
            raise PermissionError(13, "Permission denied", str(self))
        return real(self)
    monkeypatch.setattr(Path, "read_bytes", boom)
    with pytest.raises(SystemExit) as exc:
        _update_cmd._guarded(root, False, lambda frozen: pytest.fail("rendered"))
    msg = str(exc.value.code)
    assert "(PermissionError)" in msg and "Nothing was changed." in msg
    assert str(tmp_path) not in msg
