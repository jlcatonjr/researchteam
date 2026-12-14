"""Plan row S2qb: the append-only archive of S0 manifests and the earlier-S0 rule of ``survey-queryplan --verify``
(contract 13.12; design note docs/design/survey-s0-manifest-archive.design-note.md, ruled 2026-12-13). Every
repository is built in a temporary folder from the invented second study; the verifier is the fake one, so these
tests prove the wiring, never a signature (the signature path is ``survey_gates.verify_signoff``, tested on its own)."""
import contextlib
import io
import json
import os
import subprocess
import sys

import pytest

from survey_support import (
    PLAN_MANIFEST_DIR, PLAN_PROJECT, PLAN_STUDY_REL, SURVEY, append_pass, clear_plan_study, fake_verifier,
    make_plan_repo, request_gate, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import check_manifest_archive as cma  # noqa: E402
import survey_gates as sg  # noqa: E402
import survey_manifest as sm  # noqa: E402
import survey_queryplan as qp  # noqa: E402
sys.dont_write_bytecode = _saved

ENUM = "ledger-store"
LEDGER = f"{PLAN_STUDY_REL}/ledger"
LOG = f"{PLAN_MANIFEST_DIR}/security-decisions.log.csv"
SPEC = f"{PLAN_STUDY_REL}/study.json"


def _call(main, *args, **kw):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = main(list(args), **kw)
    return code, o.getvalue(), e.getvalue()


def _manifest(root):
    return _call(sm.main, "--root", str(root), PLAN_PROJECT, "S0")


def _verify(root, verifier, *extra):
    return _call(qp.main, "--root", str(root), PLAN_PROJECT, ENUM, "--verify", *extra, verifier=verifier)


def _sha(action):
    return action.rsplit("sha256-", 1)[1]


def _archive(root, sha):
    return root / LEDGER / "manifests" / "S0" / f"sha256-{sha}.json"


def _retitle(root, title="Bell-ringing, re-signed"):
    path = root / SPEC
    spec = json.loads(path.read_text(encoding="utf-8"))
    spec["title"] = title
    path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _earlier(tmp_path):
    """A round run under S0 manifest M1; then study.json edited and S0 re-signed as M2. Returns (root, M1)."""
    root = make_plan_repo(tmp_path)
    m1 = _sha(request_gate(root, "S0", PLAN_PROJECT))
    append_pass(root, sg.action("S0", "lampwick-survey", m1), PLAN_MANIFEST_DIR)
    v = fake_verifier()
    code, out, _ = _call(qp.main, "--root", str(root), PLAN_PROJECT, ENUM, "--date", "2026-12-13", verifier=v)
    assert code == 0, out
    _retitle(root)
    clear_plan_study(root, "S0")
    return root, m1


# =========================================================================== writing the archive
def test_survey_manifest_s0_writes_the_archive_copy(tmp_path):
    root = make_plan_repo(tmp_path)
    code, out, _ = _manifest(root)
    assert code == 0, out
    data = (root / PLAN_MANIFEST_DIR / "lampwick-survey.S0.manifest.json").read_bytes()
    arc = _archive(root, sg.sha256_bytes(data))
    assert arc.read_bytes() == data and "archive wrote:" in out
    code, out, _ = _manifest(root)
    assert code == 0 and "archive unchanged:" in out and arc.read_bytes() == data


def test_an_archive_file_with_other_bytes_refuses_and_nothing_is_written(tmp_path):
    root = make_plan_repo(tmp_path)
    assert _manifest(root)[0] == 0
    data = (root / PLAN_MANIFEST_DIR / "lampwick-survey.S0.manifest.json").read_bytes()
    _retitle(root)
    _manifest(root)  # writes M2 and its archive
    _retitle(root, "Bell-ringing in the invented lamp-wardens' ledgers")
    json_m1 = _archive(root, sg.sha256_bytes(data))
    json_m1.write_bytes(data + b" ")
    before = tree(root)
    code, out, _ = _manifest(root)
    assert code == 1 and "exists with other bytes" in out and tree(root) == before, out


def test_an_archive_write_failure_leaves_the_old_request_intact(tmp_path, monkeypatch):
    root = make_plan_repo(tmp_path)
    assert _manifest(root)[0] == 0
    req = root / PLAN_MANIFEST_DIR / "lampwick-survey.S0.manifest.json"
    old = req.read_bytes()
    _retitle(root)

    def fail(*a, **k):
        raise sm.ArchiveRefused("forced")
    monkeypatch.setattr(sm, "write_archive", fail)
    code, out, _ = _manifest(root)
    assert code == 1 and "forced" in out and "the request is unchanged" in out, out
    assert req.read_bytes() == old


def test_an_archive_folder_that_is_a_link_is_refused(tmp_path):
    root = make_plan_repo(tmp_path)
    (root / "elsewhere").mkdir()
    os.symlink(root / "elsewhere", root / LEDGER / "manifests")
    before = tree(root)
    code, out, _ = _manifest(root)
    assert code == 1 and "symbolic link" in out and tree(root) == before, out
    assert not list((root / "elsewhere").iterdir())


def test_an_archive_file_that_is_a_link_is_never_followed(tmp_path):
    root = make_plan_repo(tmp_path)
    assert _manifest(root)[0] == 0
    data = (root / PLAN_MANIFEST_DIR / "lampwick-survey.S0.manifest.json").read_bytes()
    arc = _archive(root, sg.sha256_bytes(data))
    arc.unlink()
    (root / "target.json").write_bytes(data)
    os.symlink(root / "target.json", arc)
    code, out, _ = _manifest(root)
    assert code == 1 and "REFUSED" in out, out


def test_other_gates_are_not_archived(tmp_path):
    root = make_plan_repo(tmp_path)
    if "S5" not in json.loads((root / SPEC).read_text(encoding="utf-8"))["signoffs"]["gates"]:
        pytest.skip("the invented study does not declare S5")
    assert _call(sm.main, "--root", str(root), PLAN_PROJECT, "S5")[0] == 0
    assert not (root / LEDGER / "manifests" / "S5").exists()


@pytest.mark.parametrize("bad", ["../../x", "F" * 64, "f" * 63, "f" * 64 + "/..", "", None, 7])
def test_the_archive_path_refuses_anything_but_a_lower_hex_sha256(bad):
    with pytest.raises(ValueError):
        sg.archive_rel("L", "S0", bad)
    assert sg.archive_rel("L", "S0", "a" * 64) == f"L/manifests/S0/sha256-{'a' * 64}.json"


# =========================================================================== --verify under an earlier S0
def test_a_round_under_an_earlier_signed_s0_verifies_with_its_label(tmp_path):
    root, m1 = _earlier(tmp_path)
    label = f"round 1: re-run; the record matches (verified under earlier S0 sha256-{m1})"
    before = tree(root)
    code, out, _ = _verify(root, fake_verifier())
    assert code == 0 and label in out, out
    code, out, _ = _verify(root, fake_verifier(), "--strict")
    assert code == 0 and label in out and "REFUSED" not in out, out
    assert tree(root) == before


def test_without_the_archive_the_earlier_round_fails_as_before(tmp_path):
    root, m1 = _earlier(tmp_path)
    _archive(root, m1).unlink()
    code, out, _ = _verify(root, fake_verifier())
    assert code == 1 and "not gate S0's current cleared manifest hash" in out and "does not exist" in out, out


def test_a_tampered_archive_file_fails(tmp_path):
    root, m1 = _earlier(tmp_path)
    arc = _archive(root, m1)
    arc.write_bytes(arc.read_bytes().replace(b'"mode"', b'"mode" '))
    code, out, _ = _verify(root, fake_verifier(), "--strict")
    assert code == 1 and "does not hash to its name" in out, out


def test_an_archive_file_reached_through_a_link_fails(tmp_path):
    root, m1 = _earlier(tmp_path)
    arc = _archive(root, m1)
    os.rename(arc, root / "moved.json")
    os.symlink(root / "moved.json", arc)
    code, out, _ = _verify(root, fake_verifier())
    assert code == 1 and "symbolic link" in out, out


def _set_key(root, sha, key_id):
    path = root / LOG
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    lines = [ln.replace(",op-test,", f",{key_id},") if sha in ln else ln for ln in lines]
    path.write_text("".join(lines), encoding="utf-8")


def test_a_retired_or_unrecognised_key_fails(tmp_path):
    root, m1 = _earlier(tmp_path)
    _set_key(root, m1, "retired-key")
    code, out, _ = _verify(root, fake_verifier(), "--strict")
    assert code == 1 and "retired-key" in out and "not a key file" in out, out


def _halt(root, act):
    import csv
    import survey_ledger
    row = {c: "" for c in survey_ledger.LOG_HEADER}
    row.update(timestamp="2026-12-13", date="2026-12-13", verdict="HALT", author="operator", key_id="op-test",
               sig_scheme="ed25519", signature="00", action_reviewed=act)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow([row[c] for c in survey_ledger.LOG_HEADER])
    with open(root / LOG, "a", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())


@pytest.mark.parametrize("halted", ["scope", "scope-action", "action", "family"])
def test_a_halt_on_the_scope_the_action_or_the_gate_family_fails(tmp_path, halted):
    root, m1 = _earlier(tmp_path)
    act = {"scope": "survey-signoff/S0/lampwick-survey", "action": sg.action("S0", "lampwick-survey", m1),
           "scope-action": "survey-signoff/S0/lampwick-survey:sha256-" + "0" * 64,
           "family": "survey-signoff/S0"}[halted]
    _halt(root, act)
    code, out, _ = _verify(root, fake_verifier(), "--strict")
    assert code == 1 and "verified under earlier S0" not in out, out
    if halted != "family":  # a family HALT leaves the current S0 UNAVAILABLE: "S0 not checked"
        assert "HALT" in out, out


def test_a_halt_on_a_longer_study_id_does_not_bind_this_study():
    class L:
        rows = [{"verdict": "HALT", "action_reviewed": "survey-signoff/S0/lampwick-survey-2", "_line": 2}]
    assert sg.scope_halts(L, "S0", "lampwick-survey", "a" * 64) == []
    L.rows[0]["action_reviewed"] = "survey-signoff/S0/lampwick-survey"
    assert sg.scope_halts(L, "S0", "lampwick-survey", "a" * 64)


def test_an_archived_manifest_that_does_not_list_the_plan_fails(tmp_path, monkeypatch):
    root, m1 = _earlier(tmp_path)
    real = sg.verify_archived

    def other_bytes(study, gate, sha, ledger, verifier, items):
        return real(study, gate, sha, ledger, verifier, [(rel, data + b"\n") for rel, data in items])
    monkeypatch.setattr(qp, "verify_archived", other_bytes)
    code, out, _ = _verify(root, fake_verifier())
    assert code == 1 and "does not list" in out, out


def test_an_uncleared_current_s0_is_s0_not_checked_never_earlier_verified(tmp_path):
    root, m1 = _earlier(tmp_path)
    code, out, _ = _verify(root, fake_verifier("uncleared"), "--strict")
    assert code == 1 and "S0 not checked" in out and "verified under earlier S0" not in out, out


def test_an_unavailable_check_of_the_archived_sign_off_is_s0_not_checked(tmp_path, monkeypatch):
    root, m1 = _earlier(tmp_path)
    monkeypatch.setattr(qp, "verify_archived", lambda *a, **k: (sg.UNAVAILABLE, "agentteams is absent"))
    code, out, _ = _verify(root, fake_verifier())
    assert code == 0 and f"S0 not checked for earlier S0 sha256-{m1}" in out
    assert "the record matches" not in out, out
    code, out, _ = _verify(root, fake_verifier(), "--strict")
    assert code == 1 and "REFUSED: --strict" in out, out


def test_the_archived_request_is_what_the_verifier_is_asked_about(tmp_path):
    root, m1 = _earlier(tmp_path)
    seen = []
    v = fake_verifier()
    real = v.check

    def spy(repo_root, team_dir, scope, manifest, action):
        seen.append((str(manifest), action))
        return real(repo_root, team_dir, scope, manifest, action)
    v.check = spy
    assert _verify(root, v)[0] == 0
    assert (str(os.path.realpath(_archive(root, m1))), sg.action("S0", "lampwick-survey", m1)) in seen


# =========================================================================== the CI append-only check
def _git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def _repo(tmp_path):
    root = tmp_path / "g"
    root.mkdir()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "t")
    _git(root, "config", "commit.gpgsign", "false")
    arc = root / "L" / "manifests" / "S0"
    arc.mkdir(parents=True)
    data = b'{"a":1}\n'
    (arc / f"sha256-{sg.sha256_bytes(data)}.json").write_bytes(data)
    (root / "other.txt").write_text("x\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return root, arc / f"sha256-{sg.sha256_bytes(data)}.json"


def _check(root):
    cwd = os.getcwd()
    os.chdir(root)
    try:
        return _call(cma.main, "--base", "HEAD^1")
    finally:
        os.chdir(cwd)


@pytest.mark.parametrize("change", ["modify", "delete", "rename", "add-bad-name", "add-bad-bytes"])
def test_the_ci_check_refuses_any_change_but_a_true_addition(tmp_path, change):
    root, arc = _repo(tmp_path)
    if change == "modify":
        arc.write_bytes(b'{"a":2}\n')
    elif change == "delete":
        arc.unlink()
    elif change == "rename":
        arc.rename(arc.with_name("sha256-" + "0" * 64 + ".json"))
    elif change == "add-bad-name":
        (arc.parent / "notes.json").write_bytes(b"{}\n")
    else:
        (arc.parent / ("sha256-" + "0" * 64 + ".json")).write_bytes(b"{}\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", change)
    code, out, _ = _check(root)
    assert code == 1 and "[manifest-archive]" in out, out


def test_the_ci_check_passes_an_addition_and_other_changes(tmp_path):
    root, arc = _repo(tmp_path)
    data = b'{"b":1}\n'
    (arc.parent / f"sha256-{sg.sha256_bytes(data)}.json").write_bytes(data)
    (root / "other.txt").write_text("y\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "add")
    assert _check(root)[0] == 0


def test_the_ci_check_is_wired_into_the_signoff_job():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    job = text[text.index("  survey-signoff:"):]
    assert "scripts/survey/check_manifest_archive.py --base HEAD^1" in job and "fetch-depth: 2" in job
    assert (SURVEY / "check_manifest_archive.py").is_file()
