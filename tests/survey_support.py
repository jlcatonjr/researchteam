"""Shared helpers for the survey toolkit's tests (tests/test_survey_*.py).

Every repository a test needs is built here in a temporary directory with ``git init``: the invented example study
(tests/fixtures/survey/example) is copied under ``Projects/tidebell/`` and its ledger folder is built with an
invented, non-functional public key. No helper reads this repository's own team folders.
"""
from __future__ import annotations

import ast
import contextlib
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SURVEY = ROOT / "scripts" / "survey"
FIXTURES = ROOT / "tests" / "fixtures" / "survey"
EXAMPLE = FIXTURES / "example"
PROJECT = "tidebell"
STUDY_REL = f"Projects/{PROJECT}"
LEDGER = f"{STUDY_REL}/ledger"
#: Where survey-manifest writes a gate's manifest: beside the log, in the ledger's references/ (6.2).
MANIFEST_DIR = f"{LEDGER}/references"

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True  # importing the survey modules leaves no __pycache__ in scripts/survey
if str(SURVEY) not in sys.path:
    sys.path.insert(0, str(SURVEY))
import survey_core  # noqa: E402,F401
import survey_gates  # noqa: E402,F401
import survey_ledger  # noqa: E402,F401
import survey_manifest  # noqa: E402,F401
import survey_schema  # noqa: E402,F401
import survey_spec  # noqa: E402,F401
import survey_status  # noqa: E402,F401
import survey_validate  # noqa: E402,F401
import survey_tables  # noqa: E402,F401
import survey_attribution  # noqa: E402,F401
import survey_evidence  # noqa: E402,F401
import survey_provenance  # noqa: E402,F401
import survey_identity  # noqa: E402,F401
import survey_registry  # noqa: E402,F401
import survey_codes  # noqa: E402,F401
import survey_agreement  # noqa: E402,F401
sys.dont_write_bytecode = _saved

#: An invented PEM-shaped block. It is not a key of anyone's and does not decode to a usable key.
FAKE_PEM = ("-----BEGIN PUBLIC KEY-----\n"
            "MCowBQYDK2VwAyEAaW52ZW50ZWQtdGVzdC1ibG9jay1ub3QtYS1rZXk=\n"
            "-----END PUBLIC KEY-----\n")
LOG_HEADER = ",".join(survey_ledger.LOG_HEADER) + "\n"  # exactly what agentteams 1.3.0 writes for a new log


def git_init(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)


def build_ledger(folder: Path, *, approvers: str = "operator\n", keys=None, privilege=None, log=LOG_HEADER) -> None:
    refs = folder / "references"
    (refs / "authorized-verify-keys").mkdir(parents=True, exist_ok=True)
    doc = privilege if privilege is not None else {}
    (refs / "agent-privilege.json").write_text(json.dumps(doc) + "\n", encoding="utf-8")
    (refs / "security-decisions.log.csv").write_text(log, encoding="utf-8")
    (refs / "security-approvers.txt").write_text(approvers, encoding="utf-8")
    for key_id, pem in (keys if keys is not None else {"op-test": FAKE_PEM}).items():
        (refs / "authorized-verify-keys" / f"{key_id}.pub.pem").write_text(pem, encoding="utf-8")


def make_repo(tmp_path: Path, mutate=None, *, ledger: bool = True) -> Path:
    """A git repository holding the invented study at Projects/tidebell, its ledger at Projects/tidebell/ledger."""
    root = tmp_path / "repo"
    git_init(root)
    shutil.copytree(EXAMPLE, root / STUDY_REL)
    if ledger:
        build_ledger(root / STUDY_REL / "ledger")
    if mutate is not None:
        edit_spec(root, mutate)
    return root


def spec_path(root: Path) -> Path:
    return root / STUDY_REL / "study.json"


def load_spec(root: Path) -> dict:
    return json.loads(spec_path(root).read_text(encoding="utf-8"))


def edit_spec(root: Path, mutate) -> None:
    spec = load_spec(root)
    mutate(spec)  # edits in place; its return value is ignored
    spec_path(root).write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")


def run(module, *args) -> tuple:
    """Run a command's ``main`` in-process; return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(list(args))
    return code, out.getvalue(), err.getvalue()


def rules(findings) -> set:
    return {f.rule for f in findings}


def tree(root: Path) -> dict:
    """Every file under *root* (outside .git) with its bytes: to prove a run wrote nothing."""
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts}


CODES_HEADER = b"unit_id,person_id,outcome,code,pass,coder,basis,reporter,evidence_ids,level,note\n"


def uncode(root: Path) -> None:
    """As before any coding: the codes file holds its header only, and there is no adjudications file."""
    rows = root / STUDY_REL / "rows"
    (rows / "codes-slack_bell.csv").write_bytes(CODES_HEADER)
    adj = rows / "adjudications-slack_bell.csv"
    if adj.exists():
        adj.unlink()


# --------------------------------------------------------------------------- a cleared gate, for the gated stages
def request_gate(root: Path, gate: str, project: str = PROJECT) -> str:
    """Run survey-manifest for *gate*; return the action it prints (what the operator would sign)."""
    code, out, _ = run(survey_manifest, "--root", str(root), project, gate)
    assert code == 0, out
    return next(line.split(": ", 1)[1] for line in out.splitlines() if line.startswith("action: "))


def append_pass(root: Path, action: str, manifest_dir: str = MANIFEST_DIR) -> None:
    """Append an unsigned, invented PASS row for *action* to the ledger log. Only a fake verifier accepts it."""
    import csv
    row = {c: "" for c in survey_ledger.LOG_HEADER}
    row.update({"timestamp": "2026-11-25", "date": "2026-11-25", "verdict": "PASS", "author": "operator",
                "key_id": "op-test", "sig_scheme": "ed25519", "signature": "00", "action_reviewed": action})
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow([row[c] for c in survey_ledger.LOG_HEADER])
    with open(root / manifest_dir / "security-decisions.log.csv", "a", encoding="utf-8", newline="") as fh:
        fh.write(buf.getvalue())


def fake_verifier(outcome: str = "cleared"):
    """A verifier that answers as told without agentteams: it proves the wiring of a gated stage, never a signature."""
    import survey_verify

    class Fake(survey_verify.Verifier):
        def probe(self):
            return ""

        def check(self, repo_root, team_dir, scope, manifest, action):
            info = {"version": "1.3.0", "file": "/x/site-packages/agentteams/__init__.py", "purelib": "/x/site-packages",
                    "prefix": sys.prefix, "cleared": outcome == "cleared", "action": action}
            return survey_verify.ChildResult(outcome, "" if outcome == "cleared" else "fake: not cleared", info)

    return Fake()


def clear(root: Path, *gates: str):
    """Write each gate's request and an invented PASS for it; return a fake verifier that clears them. Any later edit
    to a covered file (or to study.json) un-clears the gate, as 6.1 says."""
    for gate in gates:
        append_pass(root, request_gate(root, gate))
    return fake_verifier()


# --------------------------------------------------------------------------- the second invented study (a corpus)
#: The second invented study (design note on the query-plan runner, ruling Q10 A): the first with a text store, a
#: JSON query plan that S0 covers and an exhaustive-corpus enumeration.
PLAN_EXAMPLE = FIXTURES / "plan_example"
PLAN_PROJECT = "lampwick"
PLAN_STUDY_REL = f"Projects/{PLAN_PROJECT}"
PLAN_MANIFEST_DIR = f"{PLAN_STUDY_REL}/ledger/references"


def make_plan_repo(tmp_path: Path, mutate=None) -> Path:
    """A git repository holding the second invented study at Projects/lampwick, its ledger inside it."""
    root = tmp_path / "repo"
    git_init(root)
    shutil.copytree(PLAN_EXAMPLE, root / PLAN_STUDY_REL)
    build_ledger(root / PLAN_STUDY_REL / "ledger")
    if mutate is not None:
        path = root / PLAN_STUDY_REL / "study.json"
        spec = json.loads(path.read_text(encoding="utf-8"))
        mutate(spec)
        path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return root


def clear_plan_study(root: Path, *gates: str):
    """As :func:`clear`, for the second invented study."""
    for gate in gates:
        append_pass(root, request_gate(root, gate, PLAN_PROJECT), PLAN_MANIFEST_DIR)
    return fake_verifier()


#: Modules that open a network connection, and modules that read the clock (rule 1.5).
NETWORK_MODULES = {"urllib", "http", "socket", "ssl", "ftplib", "smtplib", "asyncio", "requests", "httpx"}
CLOCK_MODULES = {"time", "datetime"}
#: The named exemptions (operator rulings, 2026-12-12). Network (SN-1): survey_fetch alone. Clock (rule 1.5):
#: survey_fetch, for a receipt's fetch time and its deadlines, and the query-plan runner's launcher, which holds a
#: run's wall-clock limit (its timer decides only whether a run is killed, never what is recorded).
NETWORK_EXEMPT = frozenset({"survey_fetch"})
CLOCK_EXEMPT = frozenset({"survey_fetch", "survey_plan_launch"})


def imported_modules(path: Path) -> set:
    """The top-level names of every module a source file imports, read statically (no import is run)."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names
