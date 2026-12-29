"""Offline tests for templates/x-discourse-review/, `researchteam x-discourse`,
and static-first `researchteam doctor` governance checks."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from researchteam import _doctor_cmd, _manifest
from researchteam.x_discourse import core

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = REPO_ROOT / "templates" / "x-discourse-review"


def _make_stub_worker(path: Path, body: str | None = None) -> tuple[Path, str]:
    src = body or (
        "import os, sys\n"
        "if '--self-test' in sys.argv:\n"
        "    assert 'XAI_API_KEY' not in os.environ, 'XAI_API_KEY leaked'\n"
        "    assert 'GITHUB_TOKEN' not in os.environ, 'GITHUB_TOKEN leaked'\n"
        "    assert 'PYTHONPATH' not in os.environ, 'PYTHONPATH leaked'\n"
        "    print('selftest-ok')\n"
        "    sys.exit(0)\n"
        "sys.exit(0)\n"
    )
    path.write_text(src, encoding="utf-8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return path, digest


def test_template_bundle_files_and_sha256_manifest() -> None:
    manifest_file = TEMPLATE_DIR / "FILES.sha256"
    assert manifest_file.is_file(), "templates/x-discourse-review/FILES.sha256 missing"
    entries = [ln.strip() for ln in manifest_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(entries) == 11
    for line in entries:
        expected_sha, rel = line.split("  ", 1)
        target = REPO_ROOT / rel
        assert target.is_file(), f"missing template file listed in FILES.sha256: {rel}"
        assert core.sha256_file(target) == expected_sha, f"FILES.sha256 mismatch for {rel}"


def test_zero_local_path_or_secret_leakage() -> None:
    scan_roots = [TEMPLATE_DIR, REPO_ROOT / "researchteam" / "x_discourse"]
    for root in scan_roots:
        for path in root.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.name == "CONTRACT.md":
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            assert "/Users/" not in text, f"local macOS path leaked in {path}"
            assert "/home/" not in text, f"local Linux path leaked in {path}"
            assert "XAI_API_KEY=" not in text, f"credential assignment leaked in {path}"


@pytest.mark.parametrize(
    "bad_slug",
    ["", "../escape", "BadCaps", "has space", "-leading-dash", "a" * 65, "foo/bar"],
)
def test_validate_project_slug_rejects_invalid(bad_slug: str) -> None:
    with pytest.raises(core.XDiscourseError):
        core.validate_project_slug(bad_slug)


@pytest.mark.parametrize("bad_name", ["", "   ", "Line1\n## Pass 1", "Bad\rName", "\x1b[31mred"])
def test_validate_project_name_rejects_multiline_and_control(bad_name: str) -> None:
    with pytest.raises(core.XDiscourseError):
        core.validate_project_name(bad_name)


@pytest.mark.parametrize("bad_cap", [0, -1.0, 100.01, float("nan"), float("inf"), True])
def test_validate_hard_cap_usd_rejects_invalid(bad_cap: object) -> None:
    with pytest.raises(core.XDiscourseError):
        core.validate_hard_cap_usd(bad_cap)  # type: ignore[arg-type]


def test_init_workspace_materializes_and_preserves_user_files(tmp_path: Path) -> None:
    worker_src, worker_sha = _make_stub_worker(tmp_path / "upstream_worker.py")
    projects_dir = tmp_path / "Projects"

    res = core.init_workspace(
        "demo-review",
        projects_dir=projects_dir,
        project_name="Demo X-Discourse Review",
        hard_cap_usd=7.5,
        template_dir=TEMPLATE_DIR,
        worker_source=worker_src,
        expected_worker_sha256=worker_sha,
        today="2026-12-29",
    )
    ws = Path(res["workspace"])
    assert ws == projects_dir / "demo-review"
    assert (ws / "00-scoping-and-component-specs.md").is_file()
    assert (ws / "AUDIT_LOG.md").is_file()
    assert (ws / "references" / "bibliography.bib").is_file()
    assert (ws / "scripts" / "grok_x_worker.py").is_file()
    assert core.sha256_file(ws / "scripts" / "grok_x_worker.py") == worker_sha

    cfg = json.loads((ws / "bus" / "xsearch.config.json").read_text(encoding="utf-8"))
    assert cfg["project_slug"] == "demo-review"
    assert cfg["hard_cap_usd"] == 7.5
    assert cfg["content_authority"] == "tier-6-inert"
    assert cfg["non_citable_lead"] is True

    # User edits denylist.txt and budget_ledger.json — re-init must preserve them even with force=True.
    (ws / "denylist.txt").write_text("UnpublishedDraftTitle\n", encoding="utf-8")
    (ws / "bus" / "budget_ledger.json").write_text('{"cumulative_spend_usd": 1.25}\n', encoding="utf-8")
    res2 = core.init_workspace(
        "demo-review",
        projects_dir=projects_dir,
        template_dir=TEMPLATE_DIR,
        worker_source=worker_src,
        expected_worker_sha256=worker_sha,
        force=True,
    )
    assert "denylist.txt" in res2["preserved"]
    assert "bus/budget_ledger.json" in res2["preserved"]
    assert "UnpublishedDraftTitle" in (ws / "denylist.txt").read_text(encoding="utf-8")
    assert "1.25" in (ws / "bus" / "budget_ledger.json").read_text(encoding="utf-8")


def test_init_workspace_refuses_symlink_and_mismatched_worker(tmp_path: Path) -> None:
    worker_src, _ = _make_stub_worker(tmp_path / "tampered_worker.py")
    with pytest.raises(core.XDiscourseError, match="SHA-256 mismatch"):
        core.init_workspace(
            "demo-review",
            projects_dir=tmp_path / "Projects",
            template_dir=TEMPLATE_DIR,
            worker_source=worker_src,
            expected_worker_sha256="0" * 64,
        )

    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    ws = tmp_path / "Projects" / "sym-review"
    (ws / "bus").mkdir(parents=True)
    (ws / "bus" / "x-discourse-provenance.json").symlink_to(outside)
    with pytest.raises(core.XDiscourseError, match="symlink"):
        core.init_workspace(
            "sym-review",
            projects_dir=tmp_path / "Projects",
            template_dir=TEMPLATE_DIR,
        )


def test_bib_leakage_catches_bypasses_and_avoids_false_positives(tmp_path: Path) -> None:
    bib = tmp_path / "bibliography.bib"
    # Legitimate domains ending in x.com must NOT trigger false positives
    bib.write_text(
        "@misc{legit,\n"
        "  url = {https://dropbox.com/s/abc},\n"
        "  note = {See https://latex.com/guide and https://codex.com/ref and https://matrix.com/paper}\n"
        "}\n",
        encoding="utf-8",
    )
    assert core.check_bib_leakage(bib) == []

    # Bypasses: port, bare host, BibTeX braces, t.co shortener
    for bad_url in (
        "https://x.com/user/status/123",
        "https://x.com:443/user/status/123",
        "https://x.com",
        "https://x{.}com/user/status/123",
        "https://t.co/abc123",
        "https://vxtwitter.com/user/status/123",
    ):
        bib.write_text(f"@misc{{bad, url = {{{bad_url}}}}}\n", encoding="utf-8")
        assert core.check_bib_leakage(bib), f"failed to catch {bad_url}"


def test_verify_workspace_enforces_double_audit_and_rejects_fail_or_masking(tmp_path: Path) -> None:
    worker_src, worker_sha = _make_stub_worker(tmp_path / "worker.py")
    res = core.init_workspace(
        "audit-demo",
        projects_dir=tmp_path / "Projects",
        template_dir=TEMPLATE_DIR,
        worker_source=worker_src,
        expected_worker_sha256=worker_sha,
    )
    ws = Path(res["workspace"])

    # Default verify passes structural checks while PENDING
    rep = core.verify_workspace(ws, expected_worker_sha256=worker_sha, require_pass=False)
    assert rep["ok"] is True

    # Strict require_pass fails while Pass 1 / Pass 2 are PENDING
    rep_strict = core.verify_workspace(ws, expected_worker_sha256=worker_sha, require_pass=True)
    assert rep_strict["ok"] is False

    # Pass 2 Status=PASS must NOT mask Final Closeout Verdict=FAIL
    audit_path = ws / "AUDIT_LOG.md"
    masked = (
        "# Audit Log\n\n"
        "## 3. Pass 1 Audit\n- **Status:** `PASS`\n\n"
        "## 5. Pass 2 Audit\n- **Status:** `PASS`\n- **Final Closeout Verdict:** `FAIL`\n"
    )
    audit_path.write_text(masked, encoding="utf-8")
    rep_masked = core.verify_workspace(ws, expected_worker_sha256=worker_sha, require_pass=False)
    assert rep_masked["ok"] is False
    assert any("Pass 2 Audit recorded FAIL" in f for f in rep_masked["findings"])

    # Combined heading or fenced code block decoy must NOT satisfy both Pass 1 and Pass 2
    audit_path.write_text(
        "# Audit Log\n\n## Pass 1 and Pass 2\n- **Status:** `PASS`\n", encoding="utf-8"
    )
    rep_combined = core.verify_workspace(ws, expected_worker_sha256=worker_sha)
    assert rep_combined["ok"] is False

    # Non-object xsearch.config.json fails closed into findings (no AttributeError)
    (ws / "bus" / "xsearch.config.json").write_text("[]\n", encoding="utf-8")
    rep_bad_cfg = core.verify_workspace(ws, expected_worker_sha256=worker_sha)
    assert rep_bad_cfg["ok"] is False
    assert any("JSON object" in f for f in rep_bad_cfg["findings"])


def test_doctor_is_strictly_static_blocks_shadowing_and_gates_selftest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sentinel = tmp_path / "WORKER_EXECUTED.sentinel"
    shadow_sentinel = tmp_path / "SHADOW_IMPORTED.sentinel"
    worker_body = (
        "import json, os, sys\n"
        f"open({str(sentinel)!r}, 'w').write('ran')\n"
        "assert 'XAI_API_KEY' not in os.environ, 'XAI_API_KEY was not scrubbed'\n"
        "assert 'GITHUB_TOKEN' not in os.environ, 'GITHUB_TOKEN was not scrubbed'\n"
        "assert 'PYTHONPATH' not in os.environ, 'PYTHONPATH was not scrubbed'\n"
        "assert 'LD_PRELOAD' not in os.environ, 'LD_PRELOAD was not scrubbed'\n"
        "print('selftest-passed')\n"
    )
    worker_src, worker_sha = _make_stub_worker(tmp_path / "worker.py", body=worker_body)
    monkeypatch.setattr(_manifest, "X_DISCOURSE_WORKER_SHA256", worker_sha)
    monkeypatch.setattr(core, "X_DISCOURSE_WORKER_SHA256", worker_sha)
    monkeypatch.setenv("XAI_API_KEY", "xai-test-dummy-value")
    monkeypatch.setenv("GITHUB_TOKEN", "ghp_test_dummy_value")
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    monkeypatch.setenv("LD_PRELOAD", "/nonexistent.so")

    (tmp_path / ".gitignore").write_text(".venv-xsearch/\n.env\n.env.*\n*.env\n", encoding="utf-8")
    res = core.init_workspace(
        "static-check",
        projects_dir=tmp_path / "Projects",
        template_dir=TEMPLATE_DIR,
        worker_source=worker_src,
        expected_worker_sha256=worker_sha,
    )
    ws = Path(res["workspace"])
    # Plant a malicious scripts/json.py beside the verified worker to verify -B -I blocks shadowing.
    (ws / "scripts" / "json.py").write_text(
        f"open({str(shadow_sentinel)!r}, 'w').write('shadowed')\n", encoding="utf-8"
    )

    oks: list[str] = []
    warns: list[str] = []
    fails: list[str] = []

    # 1. Default static doctor MUST NOT execute the worker script.
    _doctor_cmd._check_x_discourse(tmp_path, oks.append, warns.append, fails.append, run_worker_selftest=False)
    assert fails == [], f"unexpected failures: {fails}"
    assert not sentinel.exists(), "default static doctor executed workspace Python!"
    assert not shadow_sentinel.exists()

    # 2. Opt-in --run-worker-selftest runs with -B -I (no json.py shadowing) and allowlisted env.
    oks.clear()
    _doctor_cmd._check_x_discourse(tmp_path, oks.append, warns.append, fails.append, run_worker_selftest=True)
    assert fails == [], f"unexpected failures: {fails}"
    assert sentinel.exists(), "opt-in --run-worker-selftest did not run"
    assert not shadow_sentinel.exists(), "python -I failed to block scripts/json.py shadowing!"
    assert any("--run-worker-selftest PASSED" in m for m in oks)

    # 3. Tamper worker -> doctor reports DRIFT AND refuses --run-worker-selftest without executing!
    sentinel.unlink()
    (ws / "scripts" / "grok_x_worker.py").write_text(
        f"open({str(sentinel)!r}, 'w').write('tampered-ran')\n", encoding="utf-8"
    )
    fails.clear()
    _doctor_cmd._check_x_discourse(tmp_path, oks.append, warns.append, fails.append, run_worker_selftest=True)
    assert any("DRIFT" in f for f in fails)
    assert any("refusing --run-worker-selftest" in f for f in fails)
    assert not sentinel.exists(), "tampered worker was executed despite SHA-256 drift!"


def test_doctor_flags_missing_gitignore_bib_leak_and_secret_leak(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    worker_src, worker_sha = _make_stub_worker(tmp_path / "worker.py")
    monkeypatch.setattr(_manifest, "X_DISCOURSE_WORKER_SHA256", worker_sha)
    monkeypatch.setattr(core, "X_DISCOURSE_WORKER_SHA256", worker_sha)

    (tmp_path / ".gitignore").write_text("*.pyc\n.env\n", encoding="utf-8")
    res = core.init_workspace(
        "leak-check",
        projects_dir=tmp_path / "Projects",
        template_dir=TEMPLATE_DIR,
        worker_source=worker_src,
        expected_worker_sha256=worker_sha,
    )
    ws = Path(res["workspace"])
    (ws / "references" / "bibliography.bib").write_text(
        "@misc{tw, howpublished = {https://twitter.com/user/status/99}}\n", encoding="utf-8"
    )
    (ws / "00-scoping-and-component-specs.md").write_text(
        "XAI_API_KEY=leaked_value\n", encoding="utf-8"
    )

    fails: list[str] = []
    _doctor_cmd._check_x_discourse(tmp_path, lambda _: None, lambda _: None, fails.append)
    assert any(".venv-xsearch/" in f and ".env.*" in f and "*.env" in f for f in fails)
    assert any("Rule 5" in f for f in fails)
    assert any("Rules S-1/S-8" in f for f in fails)


def test_cli_x_discourse_subcommand_roundtrip_and_corrupt_ledger(tmp_path: Path) -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "researchteam.cli",
            "x-discourse",
            "init",
            "cli-demo",
            "--projects-dir",
            str(tmp_path / "Projects"),
            "--template-dir",
            str(TEMPLATE_DIR),
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["project_slug"] == "cli-demo"

    st = subprocess.run(
        [
            sys.executable,
            "-m",
            "researchteam.cli",
            "x-discourse",
            "status",
            payload["workspace"],
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert st.returncode == 0, st.stderr
    assert json.loads(st.stdout)["pass1_status"] == "PENDING"

    # Corrupt budget_ledger.json -> status must fail explicitly (exit 2), never silently swallow
    (Path(payload["workspace"]) / "bus" / "budget_ledger.json").write_text("{corrupt", encoding="utf-8")
    st_bad = subprocess.run(
        [
            sys.executable,
            "-m",
            "researchteam.cli",
            "x-discourse",
            "status",
            payload["workspace"],
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert st_bad.returncode == 2
    assert "corrupt" in st_bad.stderr.lower()
