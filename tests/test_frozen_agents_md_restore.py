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


def test_killed_then_hand_edit_refuses_and_touches_nothing(tmp_path):
    root = _project(tmp_path)
    _killed(root)
    edited = b"# AGENTS.md\n\nThe operator edited this after the kill.\n"
    (root / "AGENTS.md").write_bytes(edited)
    later = _snap_path(root).stat().st_mtime + 60  # well after the dead run's last heartbeat
    os.utime(root / "AGENTS.md", (later, later))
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
