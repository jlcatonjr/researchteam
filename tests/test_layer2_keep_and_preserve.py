"""Tests for layer-2 divergence protection and per-repo `brief.json` `layer2_keep`."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from researchteam import _doctor_cmd, _manifest, _update_cmd

PIN = "a" * 40
SIGN_SCRIPT = "scripts/sign_security_decision.py"
TOOL_SCRIPT = "scripts/check_toolchain.py"
ADVISOR = ".github/agents/interpretation-advisor.agent.md"

PINNED_SIGN = "# upstream v1.4.2\ndef main():\n    return 0\n"
REMOTE_SIGN = "# upstream v1.6.0\ndef main():\n    return 0\n"
LOCAL_HARDENED_SIGN = (
    "# upstream v1.4.2\nimport subprocess\n"
    "def main():\n    # OD10 frozen-key audit\n    return 0\n"
)
PINNED_TOOL = "# toolchain v1.4.2\n"
REMOTE_TOOL = "# toolchain v1.6.0\n"


def _setup_repo(tmp_path: Path, *, pin: str | None = PIN, brief: dict | None = None) -> Path:
    (tmp_path / ".researchteam").write_text("[researchteam]\nref = main\n", encoding="utf-8")
    if pin is not None:
        (tmp_path / "toolchain.lock").write_text(
            f"researchteam=jlcatonjr/researchteam@{pin}\n", encoding="utf-8"
        )
    if brief is not None:
        (tmp_path / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
    return tmp_path


def _write_local(root: Path, rel: str, content: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def _mock_layer2(
    monkeypatch,
    *,
    managed: list[str],
    remote_map: dict[str, str],
    pinned_map: dict[str, str | Exception],
    answer: str = "n",
) -> list[tuple[str, str]]:
    fetched: list[tuple[str, str]] = []
    monkeypatch.setattr(_update_cmd, "managed_files_for", lambda profile: list(managed))
    monkeypatch.setattr(_update_cmd, "_sync_notes", lambda *a, **k: None)

    def fake_fetch(repo: str, ref: str, path: str) -> str:
        fetched.append((ref, path))
        if ref == PIN:
            val = pinned_map[path]
            if isinstance(val, Exception):
                raise val
            return val
        return remote_map[path]

    monkeypatch.setattr(_update_cmd, "fetch_raw", fake_fetch)
    monkeypatch.setattr("builtins.input", lambda _prompt="": answer)
    return fetched


# --- (a) Divergence guard for default ("overwrite") managed files ----------------------------


def test_pristine_default_file_upgrades_cleanly_under_yes(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, PINNED_SIGN)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={SIGN_SCRIPT: PINNED_SIGN},
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == REMOTE_SIGN
    out = capsys.readouterr().out
    assert f"Updated {SIGN_SCRIPT}" in out
    assert not (root / "tmp" / "researchteam-backups").exists()


def test_customised_default_file_is_kept_under_yes_while_pristine_updates(tmp_path, monkeypatch, capsys):
    """Reproduces the Wave 2 baseAgent defect: OD10 hardening survives `update --ref v1.6.0 --yes`."""
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _write_local(root, TOOL_SCRIPT, PINNED_TOOL)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT, TOOL_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN, TOOL_SCRIPT: REMOTE_TOOL},
        pinned_map={SIGN_SCRIPT: PINNED_SIGN, TOOL_SCRIPT: PINNED_TOOL},
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == REMOTE_TOOL
    out = capsys.readouterr().out
    assert f"[layer-2] {SIGN_SCRIPT}: customised locally (differs from upstream @{PIN[:12]}); kept local unchanged" in out
    assert f"--accept-upstream {SIGN_SCRIPT}" in out
    assert '"layer2_keep"' in out
    assert "1 updated, 1 skipped, 0 errors." in out
    assert not (root / "tmp" / "researchteam-backups").exists()


def test_customised_default_file_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={SIGN_SCRIPT: PINNED_SIGN},
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=False, dry_run=True, layer2_only=True)

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    out = capsys.readouterr().out
    assert f"[dry-run] Would keep: {SIGN_SCRIPT}" in out
    assert not (root / "tmp").exists()


def test_customised_default_file_interactive_default_keeps_and_yes_backs_up(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={SIGN_SCRIPT: PINNED_SIGN},
        answer="",
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=False, dry_run=False, layer2_only=True)
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    out = capsys.readouterr().out
    assert "approving below REPLACES it" in out and "+# upstream v1.6.0" in out

    monkeypatch.setattr("builtins.input", lambda _prompt="": "y")
    _update_cmd.run_update(root, ref="v1.6.0", yes=False, dry_run=False, layer2_only=True)
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == REMOTE_SIGN
    backups = list((root / "tmp" / "researchteam-backups").rglob("sign_security_decision.py"))
    assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN


def test_unverifiable_pin_keeps_customised_file_under_yes(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={SIGN_SCRIPT: RuntimeError("HTTP 404")},
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    assert "not verified as un-customised: could not fetch upstream" in capsys.readouterr().out


def test_unsafe_pinned_ref_keeps_local_without_fetching_pin(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    (root / ".researchteam").write_text("ref = ../evil\n", encoding="utf-8")
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    fetched = _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={},
    )

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    assert fetched == [("v1.6.0", SIGN_SCRIPT)]
    assert "not verified as un-customised: the pinned ref" in capsys.readouterr().out


def test_accept_upstream_replaces_customised_default_file_with_backup(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT],
        remote_map={SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={SIGN_SCRIPT: PINNED_SIGN},
    )

    _update_cmd.run_update(
        root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True, accept_upstream=[f"./{SIGN_SCRIPT}"]
    )

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == REMOTE_SIGN
    backups = list((root / "tmp" / "researchteam-backups").rglob("sign_security_decision.py"))
    assert len(backups) == 1 and backups[0].read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    out = capsys.readouterr().out
    assert "local copy replaced; previous file saved to" in out


# --- (b) Per-repo keep list (brief.json layer2_keep) -----------------------------------------


def test_layer2_keep_skips_fetch_and_preserves_file_even_under_accept_upstream(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, brief={"project_name": "baseAgent", "layer2_keep": [f"./{SIGN_SCRIPT}"]})
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    _write_local(root, TOOL_SCRIPT, PINNED_TOOL)
    fetched = _mock_layer2(
        monkeypatch,
        managed=[SIGN_SCRIPT, TOOL_SCRIPT],
        remote_map={TOOL_SCRIPT: REMOTE_TOOL},
        pinned_map={TOOL_SCRIPT: PINNED_TOOL},
    )

    _update_cmd.run_update(
        root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True, accept_upstream=[SIGN_SCRIPT]
    )

    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == REMOTE_TOOL
    assert all(path != SIGN_SCRIPT for _, path in fetched)
    out = capsys.readouterr().out
    assert f"[keep] {SIGN_SCRIPT}: listed in brief.json layer2_keep; not synced (left unchanged)" in out
    assert f"[keep] --accept-upstream {SIGN_SCRIPT}: listed in brief.json layer2_keep" in out


def test_layer2_keep_skips_byte_exact_set_and_notes_sync(tmp_path, monkeypatch, capsys):
    core = "scripts/term-index-core/_term_text.py"
    root = _setup_repo(
        tmp_path, brief={"project_name": "demo", "components": [], "layer2_keep": [core, ADVISOR]}
    )
    _write_local(root, core, "local core\n")
    _write_local(root, ADVISOR, "local advisor\n")
    monkeypatch.setattr(_update_cmd, "managed_files_for", lambda profile: [core, ADVISOR])
    monkeypatch.setattr(_update_cmd, "fetch_raw", lambda *a: pytest.fail("must not fetch kept file"))
    monkeypatch.setattr(_update_cmd, "fetch_raw_bytes", lambda *a: pytest.fail("must not fetch kept byte-exact set"))

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / core).read_text(encoding="utf-8") == "local core\n"
    assert (root / ADVISOR).read_text(encoding="utf-8") == "local advisor\n"
    out = capsys.readouterr().out
    assert "the byte-exact set is not synced" in out
    assert f"[notes] interpretation-advisor: {ADVISOR} is listed in brief.json layer2_keep" in out


@pytest.mark.parametrize(
    "bad_brief",
    [
        "{not json",
        json.dumps({"layer2_keep": "scripts/sign_security_decision.py"}),
        json.dumps({"layer2_keep": [123]}),
        json.dumps({"layer2_keep": [""]}),
        json.dumps({"layer2_keep": ["/abs/path.py"]}),
        json.dumps({"layer2_keep": ["../escape.py"]}),
        json.dumps({"layer2_keep": ["scripts\\win.py"]}),
        json.dumps({"layer2_keep": ["scripts/"]}),
        json.dumps({"layer2_keep": ["scripts/a.py", "./scripts/a.py"]}),
    ],
)
def test_malformed_layer2_keep_fails_closed(tmp_path, monkeypatch, bad_brief):
    root = _setup_repo(tmp_path)
    (root / "brief.json").write_text(bad_brief, encoding="utf-8")
    _write_local(root, TOOL_SCRIPT, PINNED_TOOL)
    monkeypatch.setattr(_update_cmd, "fetch_raw", lambda *a: pytest.fail("must fail closed before fetching"))

    with pytest.raises(SystemExit):
        _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)

    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == PINNED_TOOL


def test_doctor_reports_layer2_keep_ok_unknown_and_fail(tmp_path):
    def run_check(root: Path):
        oks, warns, fails = [], [], []
        _doctor_cmd._check_layer2_keep(root, oks.append, warns.append, fails.append)
        return oks, warns, fails

    root = _setup_repo(tmp_path)
    assert run_check(root) == (["layer2_keep: none."], [], [])

    (root / "brief.json").write_text(json.dumps({"layer2_keep": [SIGN_SCRIPT, "nonexistent/file.py"]}))
    oks, warns, fails = run_check(root)
    assert any(SIGN_SCRIPT in m for m in oks) and not fails
    assert any("nonexistent/file.py" in w for w in warns)

    (root / "brief.json").write_text(json.dumps({"layer2_keep": "not-a-list"}))
    oks, warns, fails = run_check(root)
    assert not oks and not warns and len(fails) == 1 and "refuses to run" in fails[0]


# --- (c) Already-bumped toolchain.lock falls back to previous pin (agenticStats v1.6.1 bug) ---

NEW_PIN = "b" * 40


def _init_git_repo_with_bumped_lock(tmp_path: Path, *, commit_bump: bool) -> Path:
    root = _setup_repo(tmp_path, pin=None)
    (root / "toolchain.lock").write_text(
        f"researchteam=jlcatonjr/researchteam@{PIN}\nresearchteam.tag=v1.6.0\n",
        encoding="utf-8",
    )
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(root), "add", ".researchteam", "toolchain.lock"], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "pin v1.6.0"], check=True, env=env)
    (root / "toolchain.lock").write_text(
        f"researchteam=jlcatonjr/researchteam@{NEW_PIN}\nresearchteam.tag=v1.6.1\n",
        encoding="utf-8",
    )
    if commit_bump:
        subprocess.run(["git", "-C", str(root), "add", "toolchain.lock"], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "bump to v1.6.1"], check=True, env=env)
    return root


@pytest.mark.parametrize("commit_bump", [False, True])
@pytest.mark.parametrize("target_ref", ["v1.6.1", NEW_PIN])
def test_bumped_lock_upgrades_pristine_and_keeps_customised(tmp_path, monkeypatch, capsys, commit_bump, target_ref):
    """Reproduces agenticStats v1.6.1: bumping toolchain.lock before `update --yes` must not
    falsely flag unmodified v1.6.0 files as customised, while still protecting real local edits."""
    root = _init_git_repo_with_bumped_lock(tmp_path, commit_bump=commit_bump)
    _write_local(root, TOOL_SCRIPT, PINNED_TOOL)
    _write_local(root, SIGN_SCRIPT, LOCAL_HARDENED_SIGN)
    fetched = _mock_layer2(
        monkeypatch,
        managed=[TOOL_SCRIPT, SIGN_SCRIPT],
        remote_map={TOOL_SCRIPT: REMOTE_TOOL, SIGN_SCRIPT: REMOTE_SIGN},
        pinned_map={TOOL_SCRIPT: PINNED_TOOL, SIGN_SCRIPT: PINNED_SIGN},
    )

    _update_cmd.run_update(root, ref=target_ref, yes=True, dry_run=False, layer2_only=True)

    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == REMOTE_TOOL
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == LOCAL_HARDENED_SIGN
    out = capsys.readouterr().out
    assert f"Updated {TOOL_SCRIPT}" in out
    assert f"[layer-2] {SIGN_SCRIPT}: customised locally (differs from upstream @{PIN[:12]} and @{NEW_PIN[:12]}); kept local unchanged" in out
    # No redundant fetch at NEW_PIN when lock already matches target_ref
    assert all(r != NEW_PIN or target_ref == NEW_PIN for r, _ in fetched)


def test_bumped_lock_above_notes_pristine_upgrades_cleanly(tmp_path, monkeypatch, capsys):
    root = _init_git_repo_with_bumped_lock(tmp_path, commit_bump=True)
    old_advisor = "---\nname: advisor\n---\nOld upstream body\n\n## Project-Specific Notes\nLocal note.\n"
    new_advisor = "---\nname: advisor\n---\nNew upstream body\n\n## Project-Specific Notes\nUpstream placeholder.\n"
    _write_local(root, ADVISOR, old_advisor)
    _mock_layer2(
        monkeypatch,
        managed=[ADVISOR],
        remote_map={ADVISOR: new_advisor},
        pinned_map={ADVISOR: old_advisor},
    )

    _update_cmd.run_update(root, ref="v1.6.1", yes=True, dry_run=False, layer2_only=True)

    written = (root / ADVISOR).read_text(encoding="utf-8")
    assert "New upstream body" in written
    assert "Local note." in written
    assert f"Updated {ADVISOR}" in capsys.readouterr().out


def test_bumped_lock_prev_pin_fetch_error_fails_safe(tmp_path, monkeypatch, capsys):
    root = _init_git_repo_with_bumped_lock(tmp_path, commit_bump=False)
    _write_local(root, TOOL_SCRIPT, PINNED_TOOL)
    _mock_layer2(
        monkeypatch,
        managed=[TOOL_SCRIPT],
        remote_map={TOOL_SCRIPT: REMOTE_TOOL},
        pinned_map={TOOL_SCRIPT: RuntimeError("HTTP 404")},
    )

    _update_cmd.run_update(root, ref="v1.6.1", yes=True, dry_run=False, layer2_only=True)

    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == PINNED_TOOL
    out = capsys.readouterr().out
    assert f"could not fetch previous upstream @{PIN[:12]}" in out
    assert "kept local unchanged" in out
