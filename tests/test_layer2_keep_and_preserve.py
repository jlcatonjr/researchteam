"""Tests for layer-2 divergence protection and per-repo `brief.json` `layer2_keep`."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from researchteam import _doctor_cmd, _fetch, _manifest, _release, _update_cmd
from researchteam._release import remote_release_commits  # the real one: conftest stubs the module attribute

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
    # replaced, so saved; the output says where and shows no diff
    assert _backups(root) == {"sign_security_decision.py": PINNED_SIGN}
    assert f"[layer-2] {SIGN_SCRIPT}: local copy replaced; previous file saved to tmp/researchteam-backups/" in out
    assert "+# upstream v1.6.0" not in out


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
    assert _backups(root) == {"check_toolchain.py": PINNED_TOOL}  # only the replaced file
    out = capsys.readouterr().out
    assert (f"[layer-2] {SIGN_SCRIPT}: customised locally (differs from upstream @{PIN[:12]} "
            "and every final release up to v1.6.0); kept local unchanged") in out
    assert f"--accept-upstream {SIGN_SCRIPT}" in out
    assert '"layer2_keep"' in out
    assert "1 updated, 1 skipped, 0 errors." in out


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

    plain = "scripts/bibtex_chicago.py"
    (root / "brief.json").write_text(json.dumps({"layer2_keep": [SIGN_SCRIPT, plain, "nonexistent/file.py"]}))
    oks, warns, fails = run_check(root)
    assert len(oks) == 1 and plain in oks[0] and SIGN_SCRIPT not in oks[0] and not fails
    assert len(warns) == 2
    assert SIGN_SCRIPT in warns[0] and "security-relevant" in warns[0] and plain not in warns[0]
    assert "whole directory" not in warns[0]
    assert "nonexistent/file.py" in warns[1]

    (root / "brief.json").write_text(json.dumps({"layer2_keep": "not-a-list"}))
    oks, warns, fails = run_check(root)
    assert not oks and not warns and len(fails) == 1 and "refuses to run" in fails[0]


# Managed files that may be kept without a warning. Every other managed file must be security-relevant.
NOT_SECURITY_RELEVANT = {
    "docs/claude-interface-bridge.md",
    "docs/agentteams-update-policy.md",
    "docs/agent-infrastructure-authority.md",
    "docs/researchteam-framework.md",
    "docs/retrieval-surfaces.md",
    "docs/on-the-fly-retrieval-profile.md",
    ".claude/README.md",
    ".claude/checklists/research-task-preflight.md",
    ".claude/prompts/research-report.prompt.md",
    "docs/citation-claim-audit-protocol.md",
    "docs/literature-library-protocol.md",
    "docs/news-perspective-protocol.md",
    "docs/historical-context-protocol.md",
    "docs/concept-map-protocol.md",
    "docs/referee-simulation-protocol.md",
    "scripts/build_literature_library.py",
    "scripts/query_literature_library.py",
    "scripts/briefing_library.py",
    "docs/term-index-protocol.md",
    "scripts/build_term_index.py",
    "scripts/query_term_index.py",
    "docs/survey-toolkit.md",
    "scripts/survey/survey_schema.py",
    "scripts/survey/study.schema.json",
    "scripts/survey/survey_validate.py",
    "scripts/survey/survey_status.py",
    "scripts/survey/survey_tables.py",
    "scripts/survey/survey_attribution.py",
    "scripts/survey/survey_evidence.py",
    "scripts/survey/survey_identity.py",
    "scripts/survey/survey_registry.py",
    "scripts/survey/survey_rows.py",
    "scripts/survey/survey_codes.py",
    "scripts/survey/survey_agreement.py",
    "scripts/survey/survey_final.py",
    "scripts/survey/survey_finalize.py",
    "scripts/survey/survey_rollup.py",
    "scripts/survey/survey_cells.py",
    "scripts/survey/survey_changelog.py",
    "scripts/survey/survey_frame.py",
    "scripts/survey/survey_passage_registry.py",
    "scripts/survey/survey_explorer.py",
    "scripts/survey/survey_corpus.py",
    "scripts/survey/survey_enumerate.py",
    "scripts/survey/survey_packets.py",
    "scripts/survey/survey_quotecheck.py",
    "scripts/survey/survey_basis.py",
    "scripts/bibtex_chicago.py",
    "scripts/survey/survey_sweep.py",
    "scripts/survey/survey_new.py",
}


def test_every_managed_file_is_classified():
    """A new managed file fails here until someone decides whether keeping it needs the warning."""
    managed = set(_manifest.MANAGED_FILES)
    risky = {p for p in managed if _manifest.is_security_relevant(p)}
    assert managed - risky == NOT_SECURITY_RELEVANT
    assert _manifest.SECURITY_RELEVANT_FILES <= managed  # no stale name


@pytest.mark.parametrize("bad", ["x\x1b[1A\x1b[2K\r  [ok]", "a\nb", "a\u202eb", "a\x9bb"])
def test_layer2_keep_refuses_non_printable_entries(tmp_path, bad):
    root = _setup_repo(tmp_path, brief={"layer2_keep": [SIGN_SCRIPT, bad]})
    fails: list[str] = []
    _doctor_cmd._check_layer2_keep(root, pytest.fail, pytest.fail, fails.append)
    assert len(fails) == 1 and "non-printable" in fails[0] and fails[0].isprintable()


@pytest.mark.parametrize(
    "rel, effective, risky",
    [
        (SIGN_SCRIPT, True, True),
        ("scripts/term-index-core/LICENSE", True, True),
        (ADVISOR, True, True),
        (".claude/agents/interpretation-advisor.md", True, True),
        (".goose/recipes/interpretation-advisor.yaml", True, True),
        ("scripts/bibtex_chicago.py", True, False),
        (".claude/agents/topic-scoping-expert.md", False, False),  # its component is not in the brief
        (".claude/agents/security.md", False, False),  # agentteams' file: the entry does nothing, so no alarm
    ],
)
def test_classify_keep(tmp_path, rel, effective, risky):
    root = _setup_repo(tmp_path, brief={"components": []})
    got = _update_cmd._classify_keep(root, None, frozenset({rel}), _manifest.MANAGED_FILES)
    assert got == ([] if effective else [rel], [rel] if risky else [])


def test_classify_keep_ignores_scholarly_files_in_the_generic_profile(tmp_path):
    root = _setup_repo(tmp_path, brief={"components": []})
    kept = frozenset({"scripts/check_term_core.py", ".claude/agents/interpretation-advisor.md", SIGN_SCRIPT})
    ignored, risky = _update_cmd._classify_keep(root, "generic", kept, _manifest.managed_files_for("generic"))
    assert ignored == sorted(kept - {SIGN_SCRIPT}) and risky == [SIGN_SCRIPT]


def test_update_reports_security_relevant_and_ignored_entries(tmp_path, monkeypatch, capsys):
    core = "scripts/term-index-core/_term_text.py"
    root = _setup_repo(tmp_path, brief={"components": [], "layer2_keep": [core, "nonexistent/file.py"]})
    _mock_layer2(monkeypatch, managed=[core], remote_map={}, pinned_map={})

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True,
                           accept_upstream=["other/file.py"])

    out = capsys.readouterr().out
    [warning] = [ln for ln in out.splitlines() if "[keep] WARNING" in ln]
    assert core in warning and "holds that whole directory" in warning and "nonexistent" not in warning
    assert "'nonexistent/file.py' is not a managed file for this profile; ignored." in out
    assert "--accept-upstream other/file.py: not an overridable managed file; ignored." in out


def test_update_does_not_warn_for_an_ordinary_kept_file(tmp_path, monkeypatch, capsys):
    plain = "scripts/bibtex_chicago.py"
    root = _setup_repo(tmp_path, brief={"components": [], "layer2_keep": [plain]})
    _mock_layer2(monkeypatch, managed=[plain], remote_map={}, pinned_map={})
    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True)
    assert "WARNING" not in capsys.readouterr().out


def test_notes_sync_leaves_a_kept_surface_copy_alone(tmp_path, monkeypatch, capsys):
    from researchteam import _notes

    claude = ".claude/agents/interpretation-advisor.md"
    root = _setup_repo(tmp_path, brief={"components": [], "layer2_keep": [claude]})
    body = "# Advisor\n\n## Project-Specific Notes\n"
    _write_local(root, ADVISOR, body)
    _write_local(root, claude, body)
    monkeypatch.setattr(_notes, "agents_for", lambda _root: ("interpretation-advisor",))
    monkeypatch.setattr(_notes, "extract_block", lambda _text: "upstream note\n")
    monkeypatch.setattr(_update_cmd, "fetch_raw", lambda *a: body)
    monkeypatch.setattr(_update_cmd, "_notes_customised", lambda *a: None)

    _update_cmd._sync_notes(root, "v1.6.0", yes=True, dry_run=False)

    assert (root / claude).read_text(encoding="utf-8") == body
    assert "upstream note" in (root / ADVISOR).read_text(encoding="utf-8")
    assert f"[notes] {claude}: listed in brief.json layer2_keep" in capsys.readouterr().out


def test_notes_sync_writes_nothing_when_layer2_keep_is_malformed(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, brief={"components": [], "layer2_keep": "not-a-list"})
    monkeypatch.setattr(_update_cmd, "fetch_raw", lambda *a: pytest.fail("must not fetch"))
    _update_cmd._sync_notes(root, "v1.6.0", yes=True, dry_run=False)
    assert "must be a JSON array, not str; upstream Notes blocks not synced" in capsys.readouterr().out


# --- (c) Files compared with released versions, not only the locked commit ---------------------------------
# Case 1 (agenticstats): the lock already names the target. Case 2 (infrastructure-management): the lock is older
# than the installed files.

REL = {"v1.4.0": "4" * 40, "v1.5.0": "5" * 40, "v1.6.0": "6" * 40, "v1.6.1": "7" * 40,
       "v1.7.0-rc.1": "8" * 40, "v1.7.0": "9" * 40}
GONE = _fetch.FetchNotFound("HTTP 404")
DOWN = RuntimeError("HTTP 503")


class Upstream:
    """Fake upstream: one file per release commit, the calls made, and how often the tags were listed."""

    def __init__(self, monkeypatch, files: dict[str, dict[str, str | Exception]], *, target: str = "v1.6.1",
                 tags: dict[str, str] | Exception = REL, other: dict[str, dict[str, str]] | None = None):
        self.fetched: list[tuple[str, str]] = []
        self.listed = 0
        by_ref = {REL[t]: copies for t, copies in files.items()} | (other or {})
        # `update` reads the target by the ref it was given; every other read must be by commit.
        by_ref[target] = by_ref.get(REL.get(target, target)) or by_ref[REL["v1.6.1"]]

        def fetch(repo, ref, path):
            assert repo == _manifest.UPSTREAM_REPO
            self.fetched.append((ref, path))
            val = by_ref.get(ref, {}).get(path, GONE)
            if isinstance(val, Exception):
                raise val
            return val

        def listing(repo):
            assert repo == _manifest.UPSTREAM_REPO
            self.listed += 1
            if isinstance(tags, Exception):
                raise tags
            return tags

        monkeypatch.setattr(_update_cmd, "fetch_raw", fetch)
        monkeypatch.setattr(_release, "remote_release_commits", listing)
        monkeypatch.setattr("builtins.input", lambda _prompt="": pytest.fail("must not prompt under --yes"))


def _lock(root: Path, tag: str, *, repo: str = _manifest.UPSTREAM_REPO, sha: str | None = None) -> None:
    (root / "toolchain.lock").write_text(
        f"researchteam={repo}@{sha or REL[tag]}\nresearchteam.tag={tag}\n", encoding="utf-8")


def _update(root: Path, monkeypatch, capsys, managed: list[str], target: str = "v1.6.1", **kw) -> str:
    monkeypatch.setattr(_update_cmd, "managed_files_for", lambda profile: list(managed))
    if not kw.pop("notes", False):
        monkeypatch.setattr(_update_cmd, "_sync_notes", lambda *a, **k: None)
    _update_cmd.run_update(root, ref=target, layer2_only=True, **({"yes": True, "dry_run": False} | kw))
    return capsys.readouterr().out


def _backups(root: Path) -> dict[str, str]:
    """{file name: content} of every backup."""
    return {p.name: p.read_text(encoding="utf-8")
            for p in (root / "tmp" / "researchteam-backups").rglob("*") if p.is_file()}


def _versions(rel: str, first: str = "v1.4.0") -> dict[str, dict[str, str]]:
    """A distinct copy of ``rel`` at every release from ``first`` on."""
    return {t: {rel: f"# {t}\n"} for t in REL if _release.tag_key(t) >= _release.tag_key(first)}


@pytest.mark.parametrize("target", ["v1.6.1", REL["v1.6.1"], REL["v1.6.1"][:10], "main"])
@pytest.mark.parametrize("locked, first", [
    ("v1.6.1", "v1.4.0"),  # case 1
    ("v1.4.0", "v1.4.0"),  # case 2
    ("v1.4.0", "v1.5.0"),  # case 2, and the file does not exist at the locked commit
])
def test_unmodified_released_file_is_updated_and_an_edited_one_kept(
        tmp_path, monkeypatch, capsys, locked, first, target):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, locked)
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    _write_local(root, SIGN_SCRIPT, "# v1.6.0\n# local hardening\n")
    tool, sign = _versions(TOOL_SCRIPT, first), _versions(SIGN_SCRIPT, first)
    up = Upstream(monkeypatch, {t: tool[t] | sign[t] for t in tool}, target=target)

    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT, SIGN_SCRIPT], target)

    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert f"[layer-2] {TOOL_SCRIPT}: not customised; it matches release v1.6.0 @{'6' * 12}" in out
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == "# v1.6.0\n# local hardening\n"
    assert f"[layer-2] {SIGN_SCRIPT}: customised locally (differs from " in out
    assert f"every final release up to {'v1.7.0' if target == 'main' else 'v1.6.1'})" in out
    assert _backups(root) == {"check_toolchain.py": "# v1.6.0\n"}
    assert up.listed == 1
    assert len(up.fetched) == len(set(up.fetched))
    assert not any(ref in REL for ref, _ in up.fetched if ref != target)  # by commit, never by tag name


def test_match_at_the_locked_commit_needs_no_release(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.4.0")
    _write_local(root, TOOL_SCRIPT, "# v1.4.0\n")
    up = Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert up.listed == 0 and _backups(root) == {"check_toolchain.py": "# v1.4.0\n"}


def test_fork_commit_under_the_upstream_name_is_replaced_with_a_backup(tmp_path, monkeypatch, capsys):
    """The lock names upstream, but the commit exists only in a fork: it matches, so the copy must survive."""
    fork = "f" * 40
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.0", sha=fork)
    _write_local(root, TOOL_SCRIPT, "# fork\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT), other={fork: {TOOL_SCRIPT: "# fork\n"}})
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert _backups(root) == {"check_toolchain.py": "# fork\n"} and "previous file saved to" in out


def test_downgrade_from_a_newer_lock_is_backed_up(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.7.0")
    _write_local(root, TOOL_SCRIPT, "# v1.7.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert _backups(root) == {"check_toolchain.py": "# v1.7.0\n"} and "previous file saved to" in out


def test_file_held_at_an_older_release_is_replaced_backed_up_and_reported(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.0")
    _write_local(root, TOOL_SCRIPT, "# v1.4.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert "matches release v1.4.0" in out and "previous file saved to" in out
    assert "+# v1.6.1" not in out  # a released copy holds no local edit, so no diff under --yes
    assert _backups(root) == {"check_toolchain.py": "# v1.4.0\n"}


def test_release_match_under_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT], yes=False, dry_run=True)
    assert "matches release v1.6.0" in out and f"[dry-run] Would update: {TOOL_SCRIPT}" in out
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.0\n" and not (root / "tmp").exists()


@pytest.mark.parametrize("answer, after, backups", [
    ("", "# v1.6.0\n", {}),
    ("y", "# v1.6.1\n", {"check_toolchain.py": "# v1.6.0\n"}),
])
def test_release_match_at_the_prompt(tmp_path, monkeypatch, capsys, answer, after, backups):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    monkeypatch.setattr("builtins.input", lambda _prompt="": answer)
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT], yes=False)
    assert "matches release v1.6.0" in out and out.count("+# v1.6.1") == 1  # the prompt's diff, shown once
    assert "approving below REPLACES it" not in out
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == after and _backups(root) == backups


@pytest.mark.parametrize("local", ["# v1.7.0\n", "# v1.7.0-rc.1\n"])
def test_file_from_a_release_newer_than_the_target_is_kept(tmp_path, monkeypatch, capsys, local):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.0")
    _write_local(root, TOOL_SCRIPT, local)
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == local and not _backups(root)
    assert "every final release up to v1.6.1); kept local unchanged" in out


def test_release_candidate_target_is_placed_but_candidates_are_not_compared(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.4.0")
    _write_local(root, TOOL_SCRIPT, "# v1.6.1\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT), target="v1.7.0-rc.1")
    _update(root, monkeypatch, capsys, [TOOL_SCRIPT], "v1.7.0-rc.1")
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.7.0-rc.1\n"
    assert _update_cmd._finals_up_to("v1.7.0-rc.1", REL)[0] == ["v1.6.1", "v1.6.0", "v1.5.0", "v1.4.0"]


def test_finals_up_to_places_only_main_releases_and_their_commits():
    finals = ["v1.7.0", "v1.6.1", "v1.6.0", "v1.5.0", "v1.4.0"]
    place = _update_cmd._finals_up_to
    assert place("main", REL) == (finals, None)
    assert place("v1.6.0", REL) == place("6" * 40, REL) == place("6" * 7, REL) == (finals[2:], "6" * 40)
    for ref in ("d" * 40, "v9.9.9", "release/1.6", "feat/x"):
        assert place(ref, REL) is None
    assert place("abcdef1", {"v1.0.0": "abcdef1" + "0" * 33, "v1.1.0": "abcdef1" + "1" * 33}) is None
    # a candidate and its final on one commit: the final's version counts
    assert place("e" * 40, {"v1.1.0-rc.1": "e" * 40, "v1.1.0": "e" * 40}) == (["v1.1.0"], "e" * 40)


@pytest.mark.parametrize("target", ["d" * 40, "feat/x"])
def test_target_that_is_not_a_release_keeps_the_file_unverified(tmp_path, monkeypatch, capsys, target):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.4.0")
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT), target=target)
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT], target)
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.0\n"
    assert "not verified as un-customised: the target" in out and "is neither main nor a release" in out


def test_file_matching_only_a_fork_commit_is_kept(tmp_path, monkeypatch, capsys):
    """GitHub serves a fork's commit under the upstream URL, so the lock's repository has to be checked."""
    fork = "f" * 40
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.0", repo="someone/researchteam", sha=fork)
    _write_local(root, TOOL_SCRIPT, "# fork\n")
    _write_local(root, SIGN_SCRIPT, "# v1.6.0\n")
    tool, sign = _versions(TOOL_SCRIPT), _versions(SIGN_SCRIPT)
    up = Upstream(monkeypatch, {t: tool[t] | sign[t] for t in tool}, other={fork: {TOOL_SCRIPT: "# fork\n"}})
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT, SIGN_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# fork\n"
    assert "not verified as un-customised: toolchain.lock pins researchteam to 'someone/researchteam'" in out
    assert all(ref != fork for ref, _ in up.fetched)
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"  # a released file still updates


def test_tags_that_cannot_be_listed_keep_files_unverified(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    for rel in (TOOL_SCRIPT, SIGN_SCRIPT):
        _write_local(root, rel, "# v1.6.0\n")
    tool, sign = _versions(TOOL_SCRIPT), _versions(SIGN_SCRIPT)
    up = Upstream(monkeypatch, {t: tool[t] | sign[t] for t in tool}, tags=_release.ReleaseError("no network"))
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT, SIGN_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.0\n"
    assert out.count("not verified as un-customised: could not list researchteam's releases (no network)") == 2
    assert up.listed == 1  # a failed listing is not repeated either


@pytest.mark.parametrize("failing", ["v1.5.0", "v1.4.0"])  # a release, or the locked commit
def test_failed_fetch_is_unverified_unless_another_release_matches(tmp_path, monkeypatch, capsys, failing):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.4.0")
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    _write_local(root, SIGN_SCRIPT, "# edited\n")
    tool, sign = _versions(TOOL_SCRIPT), _versions(SIGN_SCRIPT)
    files = {t: tool[t] | sign[t] for t in tool}
    files[failing] = {TOOL_SCRIPT: DOWN, SIGN_SCRIPT: DOWN}
    up = Upstream(monkeypatch, files)
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT, SIGN_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"
    assert (root / SIGN_SCRIPT).read_text(encoding="utf-8") == "# edited\n"
    assert f"{SIGN_SCRIPT}: not verified as un-customised: could not fetch" in out and "HTTP 503" in out
    assert "customised locally" not in out
    assert len(up.fetched) == len(set(up.fetched))


def test_release_fetches_stop_after_repeated_failures(tmp_path, monkeypatch, capsys):
    tags = {f"v1.0.{n}": f"{n:040x}" for n in range(30)} | {"v1.6.1": REL["v1.6.1"]}
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    _write_local(root, TOOL_SCRIPT, "# old\n")
    up = Upstream(monkeypatch, {"v1.6.1": {TOOL_SCRIPT: "# v1.6.1\n"}}, tags=tags,
                  other={c: {TOOL_SCRIPT: DOWN} for t, c in tags.items() if t != "v1.6.1"})
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# old\n" and "not verified" in out
    assert len(up.fetched) == 1 + _update_cmd._MAX_RELEASE_FETCH_FAILURES


def test_file_in_no_release_is_unverified(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.4.0")
    _write_local(root, TOOL_SCRIPT, "# from main\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))  # its releases; below, only `main` carries the file
    monkeypatch.setattr(_update_cmd, "fetch_raw", _only_main)
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT], "main")
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# from main\n"
    assert "not verified as un-customised: upstream has no copy to compare with" in out


def _only_main(repo, ref, path):
    if ref == "main":
        return "# main\n"
    raise GONE


def test_lock_whose_tag_line_names_the_target_but_whose_commit_does_not(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1", sha=REL["v1.6.0"])
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.1\n"


def _advisor(body: str, notes: str = "> placeholder\n", tools: str = "['read']") -> str:
    return f"---\nname: advisor\ntools: {tools}\n---\n{body}\n\n## Project-Specific Notes\n\n{notes}"


@pytest.mark.parametrize("locked", ["v1.6.1", "v1.4.0"])
def test_above_notes_file_from_a_release_upgrades_and_keeps_its_notes(tmp_path, monkeypatch, capsys, locked):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, locked)
    local = _advisor("v1.6.0", "Local note.\n")
    _write_local(root, ADVISOR, local)
    Upstream(monkeypatch, {t: {ADVISOR: _advisor(t)} for t in REL})
    out = _update(root, monkeypatch, capsys, [ADVISOR])
    assert (root / ADVISOR).read_text(encoding="utf-8") == _advisor("v1.6.1", "Local note.\n")
    assert f"[above-notes] {ADVISOR}: not customised; it matches release v1.6.0" in out
    assert _backups(root) == {Path(ADVISOR).name: local}


def test_above_notes_release_match_still_refuses_a_widened_grant(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    local = _advisor("v1.6.0", "Local note.\n")
    _write_local(root, ADVISOR, local)
    files = {t: {ADVISOR: _advisor(t)} for t in REL}
    files["v1.6.1"] = {ADVISOR: _advisor("v1.6.1", tools="['read', 'execute']")}
    Upstream(monkeypatch, files)
    out = _update(root, monkeypatch, capsys, [ADVISOR])
    assert (root / ADVISOR).read_text(encoding="utf-8") == local
    assert "matches release v1.6.0" in out and "WIDENS capability grants (tools: +execute)" in out


SKILL = ".claude/skills/referee-lookup/SKILL.md"


@pytest.mark.parametrize("accept", [[], [SKILL]])
def test_overwrite_file_that_widens_a_grant_is_kept_under_yes(tmp_path, monkeypatch, capsys, accept):
    old, new = "---\nname: s\n---\nv1\n", "---\nname: s\nallowed-tools:\n  - Bash\n---\nv2\n"
    root = _setup_repo(tmp_path)
    _write_local(root, SKILL, old)
    _mock_layer2(monkeypatch, managed=[SKILL], remote_map={SKILL: new}, pinned_map={SKILL: old}, answer="y")

    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=False, layer2_only=True, accept_upstream=accept)
    assert (root / SKILL).read_text(encoding="utf-8") == old and _backups(root) == {}
    out = capsys.readouterr().out
    _update_cmd.run_update(root, ref="v1.6.0", yes=True, dry_run=True, layer2_only=True, accept_upstream=accept)
    preview = capsys.readouterr().out  # says what the real run does
    assert f"[dry-run] Would keep: {SKILL}" in preview and "Would update" not in preview
    assert f"[layer-2] {SKILL}: upstream WIDENS capability grants (allowed-tools: +Bash)" in out
    assert "0 updated, 1 skipped" in out

    _update_cmd.run_update(root, ref="v1.6.0", yes=False, dry_run=False, layer2_only=True)  # approved at the prompt
    assert (root / SKILL).read_text(encoding="utf-8") == new


@pytest.mark.parametrize("pin_served", [True, False])
def test_a_locked_commit_upstream_does_not_have_is_not_called_customised(tmp_path, monkeypatch, capsys, pin_served):
    """A 404 at the locked commit: the file is absent there, or the whole commit is."""
    root = _setup_repo(tmp_path)  # locked to PIN, which is no release
    _write_local(root, TOOL_SCRIPT, "# mine\n")
    up = Upstream(monkeypatch, {t: {TOOL_SCRIPT: f"# {t}\n"} for t in REL},
                  other={PIN: {"README.md": "# researchteam\n"}} if pin_served else None)
    out = _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# mine\n"
    assert ("customised locally" in out) is pin_served
    assert (f"could not read upstream @{PIN[:12]} (toolchain.lock pin); the commit could not be found there" in out
            ) is not pin_served
    assert up.fetched.count((PIN, "README.md")) == 1


def test_a_release_commit_is_known_without_asking_for_a_file(monkeypatch):
    up = Upstream(monkeypatch, {t: {} for t in REL})
    monkeypatch.setattr(_update_cmd, "_UPSTREAM_COPIES", _update_cmd._UpstreamCopies())
    assert _update_cmd._upstream_has(REL["v1.6.0"]) and up.fetched == []
    assert not _update_cmd._upstream_has("b" * 40) and not _update_cmd._upstream_has("b" * 40)
    assert up.fetched == [("b" * 40, "README.md")]  # once per run


def test_notes_sync_accepts_a_release_match_and_keeps_the_original_backup(tmp_path, monkeypatch, capsys):
    """The layer-2 pass and the Notes sync both change the advisor: the backup stays the file before the run."""
    from researchteam import _notes
    root = _setup_repo(tmp_path, pin=None)
    _lock(root, "v1.6.1")
    local = _advisor("v1.6.0", "Local note.\n")
    _write_local(root, ADVISOR, local)
    files = {t: {ADVISOR: _notes.apply_block(_advisor(t), "\nUpstream rule.\n")[0]} for t in REL}
    up = Upstream(monkeypatch, files)
    monkeypatch.setattr(_notes, "agents_for", lambda root: ("interpretation-advisor",))

    # the pristine test on its own: the advisor is still at v1.6.0
    assert _update_cmd._notes_customised(root, ADVISOR, "v1.6.1", files["v1.6.1"][ADVISOR]) is None
    assert f"[notes] {ADVISOR}: not customised; it matches release v1.6.0" in capsys.readouterr().out
    assert "customised locally" in _update_cmd._notes_customised(
        root, ADVISOR, "v1.4.0", files["v1.4.0"][ADVISOR])  # v1.6.0 is newer than that target
    assert up.listed == 1

    _update(root, monkeypatch, capsys, [ADVISOR], notes=True)
    written = (root / ADVISOR).read_text(encoding="utf-8")
    assert "v1.6.1" in written and "Upstream rule." in written and "Local note." in written
    assert _backups(root) == {Path(ADVISOR).name: local}


def test_layer2_keep_wins_over_a_release_match(tmp_path, monkeypatch, capsys):
    root = _setup_repo(tmp_path, pin=None, brief={"layer2_keep": [TOOL_SCRIPT]})
    _lock(root, "v1.6.1")
    _write_local(root, TOOL_SCRIPT, "# v1.6.0\n")
    up = Upstream(monkeypatch, _versions(TOOL_SCRIPT))
    _update(root, monkeypatch, capsys, [TOOL_SCRIPT])
    assert (root / TOOL_SCRIPT).read_text(encoding="utf-8") == "# v1.6.0\n"
    assert up.fetched == [] and up.listed == 0


def test_release_commits_are_peeled_and_lightweight_tags_left_out(monkeypatch):
    listing = (f"{'1' * 40}\trefs/tags/v1.0.0\n{'2' * 40}\trefs/tags/v1.0.0^{{}}\n"
               f"{'3' * 40}\trefs/tags/v1.0.1\n{'4' * 40}\trefs/tags/vnext\n{'5' * 40}\trefs/tags/vnext^{{}}\n")
    monkeypatch.setattr(_release, "_git",
                        lambda args: type("R", (), {"returncode": 0, "stdout": listing, "stderr": ""})())
    assert remote_release_commits("o/r") == {"v1.0.0": "2" * 40}
    assert _release.remote_tags("o/r") == {"v1.0.0": "1" * 40, "v1.0.1": "3" * 40}


@pytest.mark.parametrize("code, kind", [(404, _fetch.FetchNotFound), (503, RuntimeError)])
def test_fetch_tells_a_404_from_every_other_failure(monkeypatch, code, kind):
    import urllib.error

    def refuse(url, timeout):
        raise urllib.error.HTTPError(url, code, "x", {}, None)

    monkeypatch.setattr(_fetch, "_read_url", refuse)
    with pytest.raises(RuntimeError, match=f"HTTP {code}") as caught:
        _fetch.fetch_raw("o/r", "main", "x.md")
    assert type(caught.value) is kind
