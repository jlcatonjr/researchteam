"""Step G: survey-enumerate, the enumeration log and its stopping rules (contract 4.4, lines 451-465; 6.1, line 797),
and gate S0's coverage of a query plan in version 2 only (operator ruling, 2026-12-12). Every repository is built from
the invented study in a temporary folder."""
import sys

import pytest

from survey_support import (
    STUDY_REL, clear, edit_spec, fake_verifier, make_repo, run, survey_validate, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_enumerate as en  # noqa: E402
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
    before = tree(root)
    args = {"--date": "d", "--method": "m"}
    args[flag] = value
    flat = [x for k, val in args.items() for x in (k, val)]
    code, out, _ = _enum(root, *flat, "--candidates", "cands.txt", verifier=v)
    assert code == 1 and "[enumeration-fact]" in out and tree(root) == before


@pytest.mark.parametrize("method", ["closed-list", "query-plan anything"])
def test_a_reserved_method_cannot_be_given_by_hand(tmp_path, method):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    _cands(root, "a")
    before = tree(root)
    code, out, _ = _round(root, v, "a", method=method)
    assert code == 1 and "[enumeration-method-reserved]" in out and tree(root) == before


@pytest.mark.parametrize("text, rule", [
    ('"enumeration","round"\n', "enumeration-log-columns"),
    ('enumeration,round,date,method,queries,candidates,new,new_share,new_ids,note\n', "enumeration-log-form"),
    (HEADER + '"harbour-archive","2","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","1","1","0.5000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","0","0","0.0000","",""\n', "enumeration-log-row"),
    (HEADER + '"other","1","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","m","","1","1","1.0000","a",""\n'
     '"harbour-archive","2","d","m","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","query-plan anything","","1","1","1.0000","a",""\n', "enumeration-log-row"),
    (HEADER + '"harbour-archive","1","d","closed-list","","1","1","1.0000","a",""\n', "enumeration-log-row"),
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
    before = tree(root)
    code, out, _ = _enum(root, "--date", "d", "--candidates", "cands.txt", "--closed-list", verifier=v)
    assert code == 1 and "[enumeration-closed-list]" in out and tree(root) == before
    _cands(root, "warden-01", "warden-02")
    code, out, _ = _enum(root, "--date", "d", "--candidates", "cands.txt", "--closed-list", verifier=v)
    assert code == 0 and '"closed-list"' in (root / LOG).read_text() and "closed-list: met by round 1" in out


@pytest.mark.parametrize("seeds, row", [
    (None, '"1","1","1.0000","warden-01"'),  # no seeds declared
    (["warden-01", "warden-02"], '"1","1","1.0000","warden-01"'),  # candidates is not the number of seeds
    (["warden-01", "warden-02"], '"2","2","1.0000","warden-01;x"'),  # a new id that is not a seed
])
def test_a_hand_written_closed_list_row_is_refused(tmp_path, seeds, row):
    def mutate(s):
        s["enumerations"][0]["stopping_rule"] = {"kind": "closed-list"}
        if seeds is None:
            s["enumerations"][0].pop("seeds", None)
        else:
            s["enumerations"][0]["seeds"] = seeds
    root = make_repo(tmp_path, mutate)
    (root / LOG).write_text(HEADER + f'"harbour-archive","1","d","closed-list","",{row},""\n', encoding="utf-8")
    before = tree(root)
    code, out, _ = _enum(root)
    assert code == 1 and "[enumeration-log-row]" in out and "closed-list: met" not in out
    assert tree(root) == before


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


# --------------------------------------------------------------------------- exhaustive-corpus: only a runner's round
def test_exhaustive_corpus_is_not_met_by_a_hand_round(tmp_path):
    def mutate(s):
        s["enumerations"][0]["stopping_rule"] = {"kind": "exhaustive-corpus"}
    root = make_repo(tmp_path, mutate)
    code, out, _ = _round(root, clear(root, "S0"), "a", "b")
    assert code == 0, out
    text = "exhaustive-corpus: not met; no round recorded by the query-plan runner (survey-queryplan)"
    assert text in out and text in _enum(root)[1]


@pytest.mark.parametrize("method", ["query-plan", "query-plan anything"])
def test_a_query_plan_method_cannot_be_given_by_hand(tmp_path, method):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    name = _cands(root, "a")
    before = tree(root)
    code, out, _ = _enum(root, "--date", "d", "--candidates", name, "--method", method, verifier=v)
    assert code == 1 and "[enumeration-method-reserved]" in out and tree(root) == before


# --------------------------------------------------------------------------- R-A: S0 covers a query plan in v2 only
def _uncovered_plan(root, version):
    def mutate(s):
        s["schema_version"] = version
        s["signoffs"]["gates"]["S0"]["covers"].remove("plans/query_plan.md")
    edit_spec(root, mutate)
    return sp.load_study("tidebell", root).findings


def _main_findings(root, version):
    """The findings main's validator gives: the same study checked with main's MUST_BE_S0 and no version 2 addition."""
    saved = sp.MUST_BE_S0_V2
    sp.MUST_BE_S0_V2 = ()
    try:
        return _uncovered_plan(root, version)
    finally:
        sp.MUST_BE_S0_V2 = saved


def _key(findings):
    return [(f.rule, f.where, f.message) for f in findings]


@pytest.mark.parametrize("version", ["0", "1"])
def test_a_version_0_or_1_query_plan_s0_does_not_cover_validates_as_on_main(tmp_path, version):
    root = make_repo(tmp_path)
    found = _uncovered_plan(root, version)
    assert _key(found) == _key(_main_findings(make_repo(tmp_path / "main"), version))
    assert found == [], _key(found)  # main's validator: the fixture with the plan out of S0's covers is clean
    assert run(survey_validate, "--root", str(root), "tidebell")[0] == 0


def test_the_same_spec_at_version_2_reports_not_covered_s0(tmp_path):
    root = make_repo(tmp_path)
    found = _uncovered_plan(root, "2")
    assert _main_findings(make_repo(tmp_path / "main"), "2") == []
    assert [(f.rule, f.where.split("#")[1]) for f in found] == [("not-covered-s0", "/enumerations/0/query_plan")]
    assert "operator ruling, 2026-12-12" in found[0].message


def test_the_invented_study_still_validates(tmp_path):
    root = make_repo(tmp_path)
    assert run(survey_validate, "--root", str(root), "tidebell")[0] == 0
    assert not any(p.match("/enumerations/0/query_plan") for p in sp.MUST_BE_S0)


# --------------------------------------------------------------------------- the command line and the modules
@pytest.mark.parametrize("args", [["--date", "d"], ["--date", "d", "--some-unknown-flag"],
                                  ["--candidates", "c", "--method", "m"], ["--closed-list", "--date", "d"],
                                  ["--date", "d", "--candidates", "c"]])
def test_usage_errors_exit_2(tmp_path, args):
    root = make_repo(tmp_path)
    assert _enum(root, *args)[0] == 2


def test_an_unknown_enumeration_is_refused(tmp_path):
    root = make_repo(tmp_path)
    code, out, _ = run(en, "--root", str(root), "tidebell", "nope")
    assert code == 1 and "[enumeration-unknown]" in out


def test_empty_seeds_list_is_accepted_in_log_and_cli(tmp_path):
    """S2l: an enumeration declaring an empty seeds list records rounds cleanly."""
    root = make_repo(tmp_path, lambda s: s["enumerations"][0].__setitem__("seeds", []))
    code, out, _ = _round(root, clear(root, "S0"), "a", "b")
    assert code == 0, out


def test_duplicate_seeds_are_accepted_without_double_counting(tmp_path):
    """S2l: duplicate seed ids in the spec do not crash or mis-evaluate seed recovery."""
    root = make_repo(tmp_path, lambda s: s["enumerations"][0].__setitem__("seeds", ["a", "a"]))
    code, out, _ = _round(root, clear(root, "S0"), "a", "b")
    assert code == 0, out


def test_valid_row_followed_by_bad_closed_list_row_is_refused(tmp_path):
    """S2l: a valid round followed by a malformed closed-list row in the log is refused."""
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    assert _round(root, v, "a", "b")[0] == 0
    log = root / LOG
    log.write_text(
        log.read_text(encoding="utf-8") + f'"{ENUM}","2","2026-12-14","closed-list","","2","2","1.0000","c;d",""\n',
        encoding="utf-8",
    )
    code, out, _ = _enum(root)
    assert code == 1 and "REFUSED:" in out


def test_double_dash_flag_value_is_refused(tmp_path):
    """S2ql deferred: passing a ``--`` flag as the value of another flag exits 2."""
    root = make_repo(tmp_path)
    assert _enum(root, "--date", "--closed-list")[0] == 2

