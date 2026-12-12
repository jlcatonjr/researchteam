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

from researchteam import _update_cmd

REPO = Path(__file__).resolve().parents[1]
ORIGINAL = b"# AGENTS.md\n\nHand-kept content the operator froze.\n"
RENDERED = b"# AGENTS.md\n\nWhatever the unfrozen render wrote.\n"


def _project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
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


@pytest.mark.xfail(strict=True, reason="plan W50-P11: frozen AGENTS.md bytes live only in memory between "
                                       "_frozen_begin and _frozen_end; a killed run loses them and the next "
                                       "run does not restore (flips when P11 fix lands)")
def test_killed_run_then_next_run_restores_frozen_agents_md(tmp_path):
    root = _project(tmp_path)
    env = dict(os.environ, PYTHONPATH=str(REPO) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    proc = subprocess.run([sys.executable, "-c", _KILLED_RUN, str(root), RENDERED.decode()],
                          env=env, capture_output=True, timeout=60)
    assert proc.returncode == 137, proc.stderr.decode()
    # The defect itself: the killed run left the render's bytes on disk.
    assert (root / "AGENTS.md").read_bytes() == RENDERED

    # Next run: a render that leaves AGENTS.md alone.
    _update_cmd._guarded(root, False, lambda frozen: None)
    assert (root / "AGENTS.md").read_bytes() == ORIGINAL
