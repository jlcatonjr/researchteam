"""Step G: survey-enumerate, the enumeration log and its stopping rules (contract 4.4, lines 451-465; 6.1, line 797),
and the query-plan runner over the local text store (5.4, lines 770-772). Every repository is built from the invented
study in a temporary folder."""
import ast
import json
import sys

import pytest

from survey_support import (
    STUDY_REL, SURVEY, clear, edit_spec, fake_verifier, make_repo, run, survey_validate, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_enumerate as en  # noqa: E402
import survey_gates as gates  # noqa: E402
import survey_queryplan as qp  # noqa: E402
import survey_spec as sp  # noqa: E402
sys.dont_write_bytecode = _saved

LOG = f"{STUDY_REL}/rows/enumeration-log.csv"
ENUM = "harbour-archive"
HEADER = ('"enumeration","round","date","method","queries","candidates","new","new_share","new_ids","note"\n')


def _cands(root, *ids, name="cands.txt"):
    (root / STUDY_REL / name).write_text("".join(f"{i}\n" for i in ids), encoding="utf-8")
    return name


def _enum(root, *args, verifier=None):
    out = [0, "", ""]
    import contextlib
    import io
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        out[0] = en.main(["--root", str(root), "tidebell", ENUM, *args], verifier=verifier)
    return out[0], o.getvalue(), e.getvalue()


def _round(root, verifier, *ids, date="2026-12-01", method="archive search", extra=()):
    name = _cands(root, *ids)
    return _enum(root, "--date", date, "--candidates", name, "--method", method, *extra, verifier=verifier)


# --------------------------------------------------------------------------- reporting and the gate
def test_reporting_with_no_log_writes_nothing_and_reads_no_gate(tmp_path):
    root = make_repo(tmp_path)
    before = tree(root)
    code, out, _ = _enum(root)
    assert code == 0
    assert "0 round(s)" in out and "saturation: not met" in out
    assert tree(root) == before


def test_a_round_refuses_without_a_cleared_s0_and_writes_nothing(tmp_path):
    root = make_repo(tmp_path)
    _cands(root, "a")
    before = tree(root)
    code, out, _ = _enum(root, "--date", "2026-12-01", "--candidates", "cands.txt", "--method", "m",
                         verifier=fake_verifier())
    assert code == 1 and "[enumeration-gate]" in out and "UNCLEARED" in out
    assert tree(root) == before


# --------------------------------------------------------------------------- the log (lines 451-458)
def test_rounds_are_logged_quoted_with_new_ids_computed_and_the_date_given(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    assert _round(root, v, "w-2", "w-1")[0] == 0
    code, out, _ = _round(root, v, "w-3", "w-1", "w-2", date="2026-12-02", extra=("--queries", "q1", "--note", "n"))
    assert code == 0, out
    assert (root / LOG).read_text(encoding="utf-8") == (
        HEADER
        + '"harbour-archive","1","2026-12-01","archive search","","2","2","1.0000","w-1;w-2",""\n'
        + '"harbour-archive","2","2026-12-02","archive search","q1","3","1","0.3333","w-3","n"\n')
    assert "round 2: 3 candidate(s), 1 new, new_share 0.3333; gate S0 CLEARED" in out


def test_the_same_rounds_give_the_same_bytes(tmp_path):
    logs = []
    for name in ("one", "two"):
        root = make_repo(tmp_path / name)
        v = clear(root, "S0")
        _round(root, v, "b", "a")
        _round(root, v, "c", "a")
        logs.append((root / LOG).read_bytes())
    assert logs[0] == logs[1]


def test_new_share_is_rounded_half_up_to_four_decimals():
    assert en.share(1, 3) == "0.3333" and en.share(2, 3) == "0.6667" and en.share(1, 20000) == "0.0001"
    assert en.share(1, 1) == "1.0000" and en.share(0, 7) == "0.0000"


def test_a_round_with_no_candidates_is_refused_and_not_logged(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    (root / STUDY_REL / "cands.txt").write_text("\n\n", encoding="utf-8")
    before = tree(root)
    code, out, _ = _enum(root, "--date", "d", "--candidates", "cands.txt", "--method", "m", verifier=v)
    assert code == 1 and "[enumeration-empty-round]" in out
    assert tree(root) == before


@pytest.mark.parametrize("ids, rule", [(("a", "a"), "enumeration-candidate-duplicate"),
                                       (("a;b",), "enumeration-candidate-id"),
                                       ((" a",), "enumeration-candidate-id")])
def test_a_bad_candidates_file_is_refused(tmp_path, ids, rule):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    before = tree(root) | {f"{STUDY_REL}/cands.txt": None}
    code, out, _ = _round(root, v, *ids)
    assert code == 1 and f"[{rule}]" in out
    assert not (root / LOG).exists() and set(tree(root)) == set(before)


@pytest.mark.parametrize("flag, value", [("--date", ""), ("--method", ""), ("--note", "a\nb")])
def test_the_authors_facts_are_checked(tmp_path, flag, value):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    _cands(root, "a")
    args = {"--date": "d", "--method": "m"}
    args[flag] = value
    flat = [x for k, val in args.items() for x in (k, val)]
    code, out, _ = _enum(root, *flat, "--candidates", "cands.txt", verifier=v)
    assert code == 1 and "[enumeration-fact]" in out and not (root / LOG).exists()


@pytest.mark.parametrize("method", ["closed-list", "query-plan plan-sha256:x corpus-sha256:y"])
def test_a_reserved_method_cannot_be_given_by_hand(tmp_path, method):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    code, out, _ = _round(root, v, "a", method=method)
    assert code == 1 and "[enumeration-method-reserved]" in out and not (root / LOG).exists()


@pytest.mark.parametrize("text, rule", [
    ('"enumeration","round"\n', "enumeration-log-columns"),
    ('enumeration,round,date,method,queries,candidates,new,new_share,new_ids,note\n', "enumeration-log-form"),
    (HEADER + '"harbour-archive","2","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","1","1","0.5000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","0","0","0.0000","",""\n', "enumeration-log-row"),
    (HEADER + '"other","1","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","1","1","1.0000","a",""\n'
     '"harbour-archive","2","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
])
def test_a_malformed_log_is_refused_before_anything_is_written(tmp_path, text, rule):
    root = make_repo(tmp_path)
    (root / LOG).write_text(text, encoding="utf-8")
    before = tree(root)
    code, out, _ = _enum(root)
    assert code == 1 and f"[{rule}]" in out
    assert tree(root) == before


# --------------------------------------------------------------------------- the stopping rules (lines 460-465)
def test_saturation_is_met_only_by_the_last_rounds_shares(tmp_path):
    root = make_repo(tmp_path)  # rounds_without_new 2, min_new_share 0.05
    v = clear(root, "S0")
    _round(root, v, "a", "b")
    code, out, _ = _round(root, v, "a", "b")
    assert "saturation: not met" in out
    code, out, _ = _round(root, v, "a", "b")
    assert code == 0 and "saturation: met" in out and "0.0000, 0.0000" in out
    code, out, _ = _round(root, v, "a", "c")  # 0.5000 > 0.05
    assert "saturation: not met" in out


def test_closed_list_rounds_go_through_exactly_the_seeds(tmp_path):
    def mutate(s):
        s["enumerations"][0]["stopping_rule"] = {"kind": "closed-list"}
        s["enumerations"][0]["seeds"] = ["warden-02", "warden-01"]
    root = make_repo(tmp_path, mutate)
    v = clear(root, "S0")
    _cands(root, "warden-01")
    code, out, _ = _enum(root, "--date", "d", "--candidates", "cands.txt", "--closed-list", verifier=v)
    assert code == 1 and "[enumeration-closed-list]" in out and not (root / LOG).exists()
    _cands(root, "warden-01", "warden-02")
    code, out, _ = _enum(root, "--date", "d", "--candidates", "cands.txt", "--closed-list", verifier=v)
    assert code == 0 and '"closed-list"' in (root / LOG).read_text() and "closed-list: met by round 1" in out


def test_a_hand_round_never_meets_closed_list(tmp_path):
    def mutate(s):
        s["enumerations"][0]["stopping_rule"] = {"kind": "closed-list"}
    root = make_repo(tmp_path, mutate)
    v = clear(root, "S0")
    code, out, _ = _round(root, v, "a")
    assert code == 0 and "closed-list: not met" in out


def test_legacy_unrecorded_is_always_met_and_takes_no_round(tmp_path):
    def mutate(s):
        s["status"] = "legacy"
        s["enumerations"][0]["stopping_rule"] = {"kind": "legacy-unrecorded"}
    root = make_repo(tmp_path, mutate)
    assert "legacy-unrecorded: met" in _enum(root)[1]
    code, out, _ = _round(root, clear(root, "S0"), "a")
    assert code == 1 and "[enumeration-legacy-unrecorded]" in out


# --------------------------------------------------------------------------- the query-plan runner (5.4)
PLAN = {"kind": "survey-query-plan", "version": "1", "unit": "locus",
        "queries": [{"id": "slack", "terms": ["Slack"]}, {"id": "lamp-bell", "terms": ["lamp", "BELL"]}]}
TEXTS = {
    "logbook-01": [("logbook-01#p1", "Fair wind."), ("logbook-01#p3", "We rang the bell at slack water.")],
    "minutes-01": [("minutes-01#p2", "The guild resolved to keep the lamp and the bell.")],
    "register-02": [("register-02#p4", "He kept the light on the north quay.")],
}


def _corpus(root, plan=PLAN, texts=TEXTS, kind="exhaustive-corpus", works=None):
    base = root / STUDY_REL / "corpus"
    (base / "text").mkdir(parents=True, exist_ok=True)
    (base / "works").mkdir(parents=True, exist_ok=True)
    for slug, lines in texts.items():
        (base / "text" / f"{slug}.jsonl").write_text(
            "".join(json.dumps({"locus_id": loc, "text": t}) + "\n" for loc, t in lines), encoding="utf-8")
    for slug, author in (works or {}).items():
        (base / "works" / f"{slug}.json").write_text(json.dumps({"author": author}), encoding="utf-8")
    (root / STUDY_REL / "plans" / "query_plan.json").write_text(json.dumps(plan), encoding="utf-8")

    def mutate(s):
        s["corpus"] = {"text": "corpus/text", "works": "corpus/works"}
        s["enumerations"][0]["query_plan"] = "plans/query_plan.json"
        s["enumerations"][0]["stopping_rule"] = {"kind": kind}
        s["signoffs"]["gates"]["S0"]["covers"].append("plans/query_plan.json")
    edit_spec(root, mutate)


def test_the_runner_records_the_whole_plan_over_the_local_corpus(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    v = clear(root, "S0")
    code, out, _ = _enum(root, "--date", "2026-12-03", "--run-plan", verifier=v)
    assert code == 0, out
    row = (root / LOG).read_text(encoding="utf-8").splitlines()[1]
    assert '"slack;lamp-bell","2","2","1.0000","logbook-01#p3;minutes-01#p2"' in row
    assert '"query-plan plan-sha256:' in row and " corpus-sha256:" in row
    assert "exhaustive-corpus: met by round 1" in out
    # The corpus changes: the round no longer ran the plan over the corpus as it is now.
    (root / STUDY_REL / "corpus" / "text" / "new-01.jsonl").write_text(
        json.dumps({"locus_id": "new-01#p1", "text": "slack"}) + "\n", encoding="utf-8")
    assert "exhaustive-corpus: not met" in _enum(root)[1]


@pytest.mark.parametrize("unit, expected", [("work", "logbook-01;minutes-01"), ("author", "guild-01;warden-01")])
def test_the_plan_yields_works_or_authors(tmp_path, unit, expected):
    root = make_repo(tmp_path)
    _corpus(root, dict(PLAN, unit=unit), works={"logbook-01": "warden-01", "minutes-01": "guild-01",
                                                 "register-02": "warden-02"})
    code, out, _ = _enum(root, "--date", "d", "--run-plan", verifier=clear(root, "S0"))
    assert code == 0, out
    assert f'"{expected}"' in (root / LOG).read_text(encoding="utf-8")


def test_a_plan_s0_does_not_cover_is_not_run_and_the_validator_says_so(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    edit_spec(root, lambda s: s["signoffs"]["gates"]["S0"]["covers"].remove("plans/query_plan.json"))
    study = sp.load_study("tidebell", root)
    assert [f.where.split("#")[1] for f in study.findings if f.rule == "not-covered-s0"] == [
        "/enumerations/0/query_plan"]


def test_the_invented_study_still_validates_with_the_query_plan_in_s0s_set(tmp_path):
    root = make_repo(tmp_path)
    assert run(survey_validate, "--root", str(root), "tidebell")[0] == 0
    assert any(p.match("/enumerations/0/query_plan") for p in sp.MUST_BE_S0)


def test_a_markdown_plan_is_not_run(tmp_path):
    root = make_repo(tmp_path)  # the invented study's plan is plans/query_plan.md, a document for people
    edit_spec(root, lambda s: s.update(corpus={"text": "rows"}))
    code, out, _ = _enum(root, "--date", "d", "--run-plan", verifier=clear(root, "S0"))
    assert code == 1 and "[query-plan-format]" in out and not (root / LOG).exists()


@pytest.mark.parametrize("text, rule", [
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "queries": [], "extra": 1}', "query-plan-shape"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "unit": "work", "queries": []}',
     "query-plan-shape"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "queries": [{"id": "a", "terms": [NaN]}]}',
     "query-plan-shape"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "sentence", "queries": [{"id": "a", "terms": ["x"]}]}',
     "query-plan-shape"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "queries": [{"id": "a", "terms": ["x"]},'
     ' {"id": "a", "terms": ["y"]}]}', "query-plan-id-duplicate"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "queries": [{"id": "a", "terms": [" - "]}]}',
     "query-plan-term"),
    ('{"kind": "survey-query-plan", "version": "1", "unit": "locus", "queries": [{"id": "a", "terms": ["x"],'
     ' "run": "rm -rf /"}]}', "query-plan-shape"),
])
def test_the_strict_loader_refuses_anything_but_the_declared_shape(text, rule):
    plan, findings = qp.load_plan(text.encode("utf-8"), "plan.json")
    assert plan is None and rule in {f.rule for f in findings}


@pytest.mark.parametrize("line, rule", [("not json", "corpus-line"), ('{"locus_id": "other-01#p1", "text": "x"}',
                                                                      "corpus-locus"),
                                        ('{"locus_id": "logbook-01#p1"}', "corpus-line")])
def test_a_malformed_text_store_refuses_the_run(tmp_path, line, rule):
    root = make_repo(tmp_path)
    _corpus(root)
    (root / STUDY_REL / "corpus" / "text" / "logbook-01.jsonl").write_text(line + "\n", encoding="utf-8")
    v = clear(root, "S0")
    before = tree(root)
    code, out, _ = _enum(root, "--date", "d", "--run-plan", verifier=v)
    assert code == 1 and f"[{rule}]" in out and tree(root) == before


def test_the_runner_refuses_without_a_declared_corpus(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    edit_spec(root, lambda s: s.pop("corpus"))
    code, out, _ = _enum(root, "--date", "d", "--run-plan", verifier=clear(root, "S0"))
    assert code == 1 and "[corpus-undeclared]" in out


def test_the_plan_run_is_exactly_the_cleared_bytes(tmp_path):
    root = make_repo(tmp_path)
    _corpus(root)
    v = clear(root, "S0")
    study = sp.load_study("tidebell", root)
    decision, _rec, status = gates.require_gate(study, "S0", verifier=v)
    assert decision == "runs" and status.state == "CLEARED"
    rel = f"{STUDY_REL}/plans/query_plan.json"
    data = (root / rel).read_bytes()
    assert gates.cleared_bytes(study, "S0", status, [(rel, data)]) == []
    assert [f.rule for f in gates.cleared_bytes(study, "S0", status, [(rel, data + b" ")])] == ["gate-bytes"]
    (root / rel).write_bytes(data + b" ")  # swapped after the check
    assert [f.rule for f in gates.cleared_bytes(study, "S0", status, [(rel, data)])] == ["gate-bytes"]


# --------------------------------------------------------------------------- the command line and the modules
@pytest.mark.parametrize("args", [["--date", "d"], ["--date", "d", "--run-plan", "--method", "m"],
                                  ["--candidates", "c", "--method", "m"], ["--run-plan", "--closed-list", "--date", "d"],
                                  ["--date", "d", "--candidates", "c"]])
def test_usage_errors_exit_2(tmp_path, args):
    root = make_repo(tmp_path)
    assert _enum(root, *args)[0] == 2


def test_an_unknown_enumeration_is_refused(tmp_path):
    root = make_repo(tmp_path)
    code, out, _ = run(en, "--root", str(root), "tidebell", "nope")
    assert code == 1 and "[enumeration-unknown]" in out


NETWORK = {"urllib", "http", "socket", "ssl", "ftplib", "smtplib", "asyncio", "requests", "httpx"}
CLOCK = {"time", "datetime"}


def imported(path) -> set:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


@pytest.mark.parametrize("module", ["survey_enumerate", "survey_queryplan", "survey_corpus"])
def test_the_step_g_modules_import_no_network_and_no_clock_module(module):
    names = imported(SURVEY / f"{module}.py")
    assert not names & NETWORK and not names & CLOCK, names
