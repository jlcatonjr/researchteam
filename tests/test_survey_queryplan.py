"""Step G: the query-plan runner, ``survey-queryplan`` (design note docs/design/survey-query-plan-runner.design-note.md,
ruled 2026-12-12). Every repository is built in a temporary folder from the invented studies; the patterns below are
invented words in the shapes the note describes, written for these tests."""
import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from survey_support import (
    CLOCK_MODULES, NETWORK_MODULES, PLAN_STUDY_REL, SURVEY, clear, clear_plan_study,
    fake_verifier, imported_modules, make_plan_repo, make_repo, run, tree,
)

_saved = sys.dont_write_bytecode
sys.dont_write_bytecode = True
import survey_enumerate as en  # noqa: E402
import survey_plan as sp  # noqa: E402
import survey_plan_launch as launch  # noqa: E402
import survey_queryplan as qp  # noqa: E402
sys.dont_write_bytecode = _saved

ENUM = "ledger-store"
LOG = f"{PLAN_STUDY_REL}/rows/enumeration-log.csv"
PLAN = f"{PLAN_STUDY_REL}/plans/query_plan.json"
RECORD1 = f"{PLAN_STUDY_REL}/rows/enumeration-log.{ENUM}.r1.query-plan.json"


def _call(module_main, *args, **kw):
    o, e = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
        code = module_main(list(args), **kw)
    return code, o.getvalue(), e.getvalue()


def _qp(root, *args, verifier=None, **kw):
    return _call(qp.main, "--root", str(root), "lampwick", ENUM, *args, verifier=verifier, **kw)


def _en(root, *args, verifier=None):
    return _call(en.main, "--root", str(root), "lampwick", ENUM, *args, verifier=verifier)


def _run(root, verifier, date="2026-12-12", **kw):
    return _qp(root, "--date", date, verifier=verifier, **kw)


def _ready(tmp_path, mutate=None, edit=None):
    """The second study, with *edit(root)* applied to its files, then S0 cleared."""
    root = make_plan_repo(tmp_path, mutate)
    if edit is not None:
        edit(root)
    return root, clear_plan_study(root, "S0")


def _write_plan(root, doc):
    (root / PLAN).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _plan(*queries, candidate="locus"):
    return {"kind": "survey-query-plan", "version": "1", "candidate": candidate,
            "queries": [{"id": f"q{i}", "patterns": list(p)} for i, p in enumerate(queries)]}


# =========================================================================== the subset parser (P1 B)
ACCEPTED = [
    "εκατον", "лихва", "р[ѣе]зн", "звон[ъаы]?", "κωδων(?:ος|ι|α|ες)", "\\bbell(?:s|man|men)\\b",
    "(?<![α-ω])κωδων", "(?<!ܬ)ܙܓܐ", "звон[ъаы]?(?![а-яѣіъь])", "въ? звон", "\\bring(?:s|ed)\\b[^.]{0,40}\\bslack\\b",
    "a.b", "\\d{1,4}", "\\s", "[^.]", "a(?=b)", "(?<=a)b", "x\\.y", "[a\\-z]", "[\\w-]", "(?:a|)b",
]


@pytest.mark.parametrize("pattern", ACCEPTED)
def test_each_allowed_construct_is_accepted(pattern):
    assert sp.check_pattern(pattern).product <= sp.MAX_BRANCH_PRODUCT


REFUSED = [
    ("a*", "query-plan-pattern"), ("a+", "query-plan-pattern"), ("(?:ab)?", "query-plan-pattern"),
    ("(?:a|b){1,2}", "query-plan-pattern"), ("(?:a|(?:b|c))", "query-plan-pattern"), ("(a)", "query-plan-pattern"),
    ("(?P<x>a)", "query-plan-pattern"), ("(?i)a", "query-plan-pattern"), ("(a)\\1", "query-plan-pattern"),
    ("^a", "query-plan-pattern"), ("a$", "query-plan-pattern"), ("a??", "query-plan-pattern"),
    ("a{1,2}?", "query-plan-pattern"), ("a{1,2}+", "query-plan-pattern"), ("\\N{BELL}", "query-plan-pattern"),
    ("\\x41", "query-plan-pattern"), ("\\u0041", "query-plan-pattern"), ("a|b", "query-plan-pattern"),
    ("[[a]]", "query-plan-pattern"), ("[a&&b]", "query-plan-pattern"), ("(?<!ab)c", "query-plan-pattern"),
    ("(?=a)?", "query-plan-pattern"), ("A", "query-plan-pattern"), ("é", "query-plan-pattern"),
    ("á", "query-plan-pattern"), ("a{2}", "query-plan-pattern"), ("a{,2}", "query-plan-pattern"),
    ("(?(1)a)", "query-plan-pattern"), ("(?#c)a", "query-plan-pattern"), ("\\W", "query-plan-pattern"),
    ("\\B", "query-plan-pattern"), ("a\tb", "query-plan-pattern"), ("", "query-plan-pattern"),
    ("a{0,65}", "query-plan-cap"), ("a" * 257, "query-plan-cap"), ("\\b{1,2}", "query-plan-pattern"),
    ("[]", "query-plan-pattern"), ("[z-a]", "query-plan-pattern"), ("a]", "query-plan-pattern"),
]


@pytest.mark.parametrize("pattern,rule", REFUSED)
def test_each_refused_construct_is_refused_with_its_rule(pattern, rule):
    with pytest.raises(sp.PatternError) as exc:
        sp.check_pattern(pattern)
    assert exc.value.rule == rule


def test_the_branch_product_cap_is_4096_inclusive():
    assert sp.check_pattern("a{0,63}b{0,63}").product == 4096


def test_a_branch_product_of_4097_is_refused():
    # 4097 = 17 * 241: a group of 17 alternatives, then the 241 paths of four bounded atoms (61 * 4 = 244 is too
    # many, so the second factor is built from the sum rule): (?:...17...) then (?:a{0,60}|b{0,59}|...)
    group17 = "(?:" + "|".join("abcdefghijklmnopq") + ")"
    group241 = "(?:" + "a{0,63}|b{0,63}|c{0,63}|d{0,48}" + ")"  # 64 + 64 + 64 + 49 = 241
    assert sp.check_pattern(group241).product == 241
    with pytest.raises(sp.PatternError) as exc:
        sp.check_pattern(group17 + group241)
    assert exc.value.rule == "query-plan-cap" and "4097" in str(exc.value)


def test_the_two_exponential_shapes_are_refused_by_the_branch_product():
    with pytest.raises(sp.PatternError) as one:
        sp.check_pattern("a?" * 13 + "a" * 13)  # 2^13 = 8192
    with pytest.raises(sp.PatternError) as two:
        sp.check_pattern("(?:a|a)" * 36 + "b")  # 2^36
    assert one.value.rule == two.value.rule == "query-plan-cap"
    assert sp.check_pattern("a?" * 12 + "a" * 12).product == 4096


def test_the_star_patterns_are_refused_and_their_bounded_rewrites_accepted():
    star = "\\b(?:ti|tie|tae)n(?:us|oris|ori|ore|ora|orum|abulat\\w*|abulator\\w*|abular\\w*)\\b"
    bounded = star.replace("\\w*", "\\w{0,64}")
    with pytest.raises(sp.PatternError):
        sp.check_pattern(star)
    assert sp.check_pattern(bounded).product == 3 * (6 + 3 * 65)  # 603, as the note computes


def test_the_largest_shape_of_the_note_is_336():
    verbs = "|".join(f"v{c}" for c in "abcdefghijklmnop")  # 16 invented verbs
    assert sp.check_pattern(f"\\b(?:{verbs})\\b[^.]{{0,20}}\\bbell\\b").product == 16 * 21
    assert sp.check_pattern("въ? звон[ъаы]?").product == 4


# =========================================================================== the counting harness
def _ast(pattern):
    """A small parse of a subset pattern into elements, for the harness: ('atom', set|None|callable, lo, hi),
    ('group', [alternatives]), ('zero', test)."""
    import re as _re
    s = pattern

    def atom_at(i):
        if s[i] == "\\":
            c = s[i + 1]
            if c == "w":
                return (lambda ch: _re.match(r"\w", ch) is not None), i + 2
            return (lambda ch, c=c: ch == c), i + 2
        if s[i] == ".":
            return (lambda ch: ch != "\n"), i + 1
        if s[i] == "[":
            j = s.index("]", i)
            body = s[i + 1:j]
            rx = _re.compile(f"[{body}]")
            return (lambda ch, rx=rx: rx.fullmatch(ch) is not None), j + 1
        return (lambda ch, c=s[i]: ch == c), i + 1

    def seq(i, stop):
        items = []
        while i < len(s) and s[i] not in stop:
            if s.startswith("(?:", i):
                alts, i = [], i + 3
                while True:
                    sub, i = seq(i, "|)")
                    alts.append(sub)
                    if s[i] == ")":
                        i += 1
                        break
                    i += 1
                items.append(("group", alts))
                continue
            test, i = atom_at(i)
            lo = hi = 1
            if i < len(s) and s[i] == "?":
                lo, hi, i = 0, 1, i + 1
            elif i < len(s) and s[i] == "{":
                j = s.index("}", i)
                lo, hi = map(int, s[i + 1:j].split(","))
                i = j + 1
            items.append(("atom", test, lo, hi))
        return items, i

    out, _ = seq(0, "")
    return out


class Budget(Exception):
    pass


def harness(pattern, text, start, budget):
    """Steps (atom tests) a backtracking matcher takes from *start* exploring every path (a failed match explores
    them all). Raises Budget past *budget*."""
    steps = [0]

    def tick():
        steps[0] += 1
        if steps[0] > budget:
            raise Budget()

    def run(items, k, pos):
        if k == len(items):
            return False  # explore every path: never stop at a match (the worst case)
        item = items[k]
        if item[0] == "group":
            for alt in item[1]:
                if run(alt + items[k + 1:], 0, pos):
                    return True
            return False
        _kind, test, lo, hi = item
        n = 0
        while n < hi:  # greedy: consume as many as allowed
            tick()
            if pos + n >= len(text) or not test(text[pos + n]):
                break
            n += 1
        for count in range(n, lo - 1, -1):
            if run(items, k + 1, pos + count):
                return True
        return False

    run(_ast(pattern), 0, start)
    return steps[0]


def test_harness_an_accepted_pattern_stays_within_its_static_bound():
    pattern = "\\b(?:va|vb|vc|vd)\\b[^.]{0,20}\\bbell\\b".replace("\\b", "")  # the harness models atoms only
    shape = sp.check_pattern(pattern)
    text = ("va " + "x" * 30 + " ") * 60  # a crafted text with many near-misses
    bound = shape.product * (shape.width + 1)
    worst = max(harness(pattern, text, s, 10 ** 9) for s in range(0, len(text), 7))
    assert worst <= bound, (worst, bound)


def test_harness_the_refused_shapes_exceed_the_bound_a_capped_pattern_has():
    # The bound any accepted pattern of this width could have is 4096 * (width + 1) steps from one start.
    for pattern, text in (("a?" * 20 + "a" * 20, "a" * 20 + "b"), ("(?:a|a)" * 36 + "b", "a" * 36)):
        width = pattern.count("a") + pattern.count("b")
        bound = sp.MAX_BRANCH_PRODUCT * (width + 1)
        with pytest.raises(Budget):
            harness(pattern, text, 0, bound)


def test_a_pathological_text_finishes_under_re_for_the_largest_accepted_shape():
    pattern = "\\b(?:" + "|".join(f"v{c}" for c in "abcdefghijklmnop") + ")\\b[^.]{0,20}\\bbell\\b"
    sp.check_pattern(pattern)
    import re
    text = ("va " + "w" * 19 + " ") * (1024 * 1024 // 23)  # about 1 MB of near-misses
    assert re.compile(pattern).search(text) is None  # completes; the step bound is the harness's, above


# =========================================================================== the loader (F1, F2, P2)
def _load(doc):
    return sp.load_plan(json.dumps(doc).encode(), "plan")


def test_the_fixture_plan_loads():
    plan, errs = sp.load_plan((sp.Path(__file__).parent / "fixtures/survey/plan_example/plans/query_plan.json")
                              .read_bytes(), "plan")
    assert errs == [] and plan.candidate == "author" and plan.needs_works


@pytest.mark.parametrize("key", ["kind", "version", "candidate", "queries"])
def test_every_required_key(key):
    doc = _plan(["a"])
    del doc[key]
    assert {f.rule for f in _load(doc)[1]} == {"query-plan-shape"}


@pytest.mark.parametrize("where", ["top", "query"])
def test_an_unknown_key_at_each_level(where):
    doc = _plan(["a"])
    (doc if where == "top" else doc["queries"][0])["filters"] = []
    assert "query-plan-shape" in {f.rule for f in _load(doc)[1]}


@pytest.mark.parametrize("doc,rule", [
    ({"kind": "survey-query-plan", "version": "2", "candidate": "locus", "queries": [{"id": "a", "patterns": ["a"]}]},
     "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "unit", "queries": [{"id": "a", "patterns": ["a"]}]},
     "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus",
      "queries": [{"id": "a", "patterns": ["a"]}, {"id": "a", "patterns": ["b"]}]}, "query-plan-id-duplicate"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus", "queries": [{"id": "A b", "patterns": ["a"]}]},
     "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus",
      "queries": [{"id": "a", "language": "English", "patterns": ["a"]}]}, "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus", "queries": []}, "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus", "queries": [{"id": "a", "patterns": []}]},
     "query-plan-shape"),
    ({"kind": "survey-query-plan", "version": "1", "candidate": "locus", "queries": [{"id": "a", "patterns": ["B"]}]},
     "query-plan-pattern"),
])
def test_malformed_plans(doc, rule):
    plan, errs = _load(doc)
    assert plan is None and rule in {f.rule for f in errs}


def test_a_repeated_key_and_nan_are_refused():
    assert sp.load_plan(b'{"kind": "a", "kind": "b"}', "p")[0] is None
    assert sp.load_plan(b'{"kind": NaN}', "p")[0] is None


def test_the_caps_at_their_limit_and_one_over():
    assert _load(_plan(["a"] * 32))[1] == []
    assert {f.rule for f in _load(_plan(["a"] * 33))[1]} == {"query-plan-cap"}
    many = {"kind": "survey-query-plan", "version": "1", "candidate": "locus",
            "queries": [{"id": f"q{i}", "patterns": ["a"]} for i in range(128)]}
    assert _load(many)[1] == []
    many["queries"].append({"id": "q128", "patterns": ["a"]})
    assert {f.rule for f in _load(many)[1]} == {"query-plan-cap"}
    assert _load(_plan(["a" * 256]))[1] == []
    assert {f.rule for f in _load(_plan(["a" * 257]))[1]} == {"query-plan-cap"}
    assert _load(_plan(["a{0,64}"]))[1] == []
    assert {f.rule for f in _load(_plan(["a{0,65}"]))[1]} == {"query-plan-cap"}


# =========================================================================== a run of the fixture plan
def test_a_run_records_the_round_and_its_record(tmp_path):
    root, v = _ready(tmp_path)
    code, out, _ = _run(root, v)
    assert code == 0, out
    record = json.loads((root / RECORD1).read_text(encoding="utf-8"))
    assert record["candidates"] == ["warden-01", "warden-02", "warden-03", "warden-05"]
    assert record["skipped_works"] == {"count": 1, "works": ["quiet-ledger"]}
    assert record["counts"]["bell-eng"]["patterns"][1] == {"loci": 1, "wider_only": 1, "works": 1}  # the long s
    assert record["counts"]["bell-eng"]["loci"] == 2 and record["counts"]["bell-eng"]["wider_only"] == 1
    assert record["plan"]["path"] == PLAN and record["fold"]["readings"] == ["standard", "wider"]
    data = (root / RECORD1).read_bytes()
    assert b"Bell" not in data and b"note" not in data and b"rung" not in data  # no locus text, no note
    log = (root / LOG).read_text(encoding="utf-8").splitlines()
    cells = next(iter(__import__("csv").reader([log[1]])))
    m = sp.METHOD.fullmatch(cells[3])
    assert m and m.group(3) == sp.sha256_bytes(data) and m.group(1) == sp.sha256_bytes((root / PLAN).read_bytes())
    assert cells[4] == "4" and cells[5] == "4" and cells[8] == "warden-01;warden-02;warden-03;warden-05"
    assert "exhaustive-corpus: met by round 1" in out and "checked for consistency, not re-run" in out


def test_two_runs_give_byte_identical_records_and_rows(tmp_path):
    outs = []
    for name in ("one", "two"):
        root, v = _ready(tmp_path / name)
        assert _run(root, v)[0] == 0
        outs.append(((root / RECORD1).read_bytes(), (root / LOG).read_bytes()))
    assert outs[0] == outs[1]


def test_the_corpus_hash_does_not_depend_on_file_order():
    a = [["b", "2"], ["a", "1"]]
    assert sp.listing_sha256(a) == sp.listing_sha256(list(reversed(a)))


@pytest.mark.parametrize("candidate,expected", [
    ("locus", ["greek-ledger#p1", "mixed-ledger#p1", "north-ledger#p1", "north-ledger#p2", "south-ledger#p1"]),
    ("work", ["greek-ledger", "mixed-ledger", "north-ledger", "south-ledger"]),
])
def test_candidate_as_locus_and_work(tmp_path, candidate, expected):
    def edit(root):
        doc = json.loads((root / PLAN).read_text(encoding="utf-8"))
        doc["candidate"] = candidate
        _write_plan(root, doc)
    root, v = _ready(tmp_path, edit=edit)
    code, out, _ = _run(root, v)
    assert code == 0, out
    assert json.loads((root / RECORD1).read_text(encoding="utf-8"))["candidates"] == expected


def test_any_pattern_matches_and_a_query_with_no_language_runs_on_every_work(tmp_path):
    def edit(root):
        _write_plan(root, _plan(["zzz", "\\bbell\\b"], candidate="work"))
    root, v = _ready(tmp_path, edit=edit)
    assert _run(root, v)[0] == 0
    record = json.loads((root / RECORD1).read_text(encoding="utf-8"))
    assert record["candidates"] == ["mixed-ledger", "north-ledger", "quiet-ledger"]
    assert record["skipped_works"]["count"] == 0
    assert record["counts"]["q0"]["patterns"][0]["loci"] == 0


def test_mul_is_an_ordinary_code(tmp_path):
    def edit(root):
        doc = _plan(["taenoris", "tinabulat"], candidate="work")
        doc["queries"][0]["language"] = "lat"
        _write_plan(root, doc)
    root, v = _ready(tmp_path, edit=edit)
    assert _run(root, v)[0] == 0
    assert json.loads((root / RECORD1).read_text(encoding="utf-8"))["candidates"] == ["south-ledger"]


def test_ligatures_and_the_long_s_are_found_only_in_the_wider_reading(tmp_path):
    def edit(root):
        (root / PLAN_STUDY_REL / "corpus/text/north-ledger.jsonl").write_text(
            '{"locus_id": "north-ledger#p1", "text": "The ﬁnal bell; ſlack; Cæsar."}\n', encoding="utf-8")
        _write_plan(root, _plan(["final", "slack", "caesar", "bell"], candidate="locus"))
    root, v = _ready(tmp_path, edit=edit)
    assert _run(root, v)[0] == 0
    counts = json.loads((root / RECORD1).read_text(encoding="utf-8"))["counts"]["q0"]
    assert [p["wider_only"] for p in counts["patterns"]] == [1, 1, 1, 0]
    assert counts["wider_only"] == 0  # the locus matched in the standard reading too (bell)


# =========================================================================== refusals write nothing
def _refused(root, v, rule, **kw):
    before = tree(root)
    code, out, _ = _run(root, v, **kw)
    assert code == 1 and f"[{rule}]" in out, out
    assert tree(root) == before
    return out


def test_a_zero_hit_run_is_refused_with_counts_printed_and_nothing_written(tmp_path):
    root, v = _ready(tmp_path, edit=lambda r: _write_plan(r, _plan(["zzzz"])))
    out = _refused(root, v, "query-plan-empty-round")
    assert "query q0: 0 loci" in out
    assert not (root / RECORD1).exists() and not (root / LOG).exists()


def test_the_markdown_plan_of_the_first_study_is_refused(tmp_path):
    root = make_repo(tmp_path)
    v = clear(root, "S0")
    before = tree(root)
    code, out, _ = _call(qp.main, "--root", str(root), "tidebell", "harbour-archive", "--date", "d", verifier=v)
    assert code == 1 and "[query-plan-format]" in out and tree(root) == before


def test_no_query_plan_declared_is_refused(tmp_path):
    root, v = _ready(tmp_path, mutate=lambda s: s["enumerations"][0].pop("query_plan"))
    _refused(root, v, "query-plan-undeclared")


@pytest.mark.parametrize("version", ["1", "2"])
def test_s0_not_covering_the_plan_is_refused_in_every_version(tmp_path, version):
    def mutate(s):
        s["schema_version"] = version
        s["signoffs"]["gates"]["S0"]["covers"].remove("plans/query_plan.json")
    root = make_plan_repo(tmp_path, mutate)
    # Version 1: the runner's own check. Version 2: the validator's 13.8 check refuses the study first.
    _refused(root, fake_verifier(), "query-plan-not-covered" if version == "1" else "not-covered-s0")


@pytest.mark.parametrize("enforce", ["blocking", "build-only"])
def test_s0_not_cleared_is_refused_whatever_its_enforce(tmp_path, enforce):
    def mutate(s):
        s["signoffs"]["gates"]["S0"]["enforce"] = enforce
    root = make_plan_repo(tmp_path, mutate)
    _refused(root, fake_verifier(), "query-plan-gate")


def test_an_uncleared_build_only_s0_is_refused_in_a_legacy_study(tmp_path):
    def mutate(s):
        s["status"] = "legacy"
        s["signoffs"]["gates"]["S0"]["enforce"] = "build-only"
    root = make_plan_repo(tmp_path, mutate)
    _refused(root, fake_verifier(), "query-plan-gate")


def test_s0_undeclared_is_refused(tmp_path, monkeypatch):
    """The study cannot validate without S0 (the files S0 must cover), so the runner's own check is tested on a
    loaded study whose S0 entry is removed after validation."""
    import survey_spec
    real = survey_spec.load_study

    def without_s0(project, root):
        study = real(project, root)
        del study.spec["signoffs"]["gates"]["S0"]
        study.spec["status"] = "legacy"
        return study
    monkeypatch.setattr(qp, "load_study", without_s0)
    root = make_plan_repo(tmp_path)
    _refused(root, fake_verifier(), "query-plan-gate")


def test_a_plan_changed_after_s0_cleared_is_refused(tmp_path):
    root, v = _ready(tmp_path)
    (root / PLAN).write_text((root / PLAN).read_text(encoding="utf-8").replace("bells?", "bell"), encoding="utf-8")
    _refused(root, v, "query-plan-gate")  # the manifest no longer matches: S0 is UNCLEARED


def test_the_parsed_plan_is_the_hashed_bytes(tmp_path, monkeypatch):
    """cleared_bytes is given the bytes read once; a plan whose bytes differ from S0's entry is refused."""
    root, v = _ready(tmp_path)
    real = sp.read_plan

    def swapped(study, index):
        rp, data, errs = real(study, index)
        return rp, data.replace(b"bells?", b"bell"), errs
    monkeypatch.setattr(qp, "read_plan", swapped)
    _refused(root, v, "gate-bytes")


def test_a_plan_with_a_language_needs_corpus_works(tmp_path):
    root, v = _ready(tmp_path, mutate=lambda s: s["corpus"].pop("works"))
    _refused(root, v, "query-plan-works-missing")


def test_a_non_slug_author_is_refused_before_any_write(tmp_path):
    def edit(root):
        (root / PLAN_STUDY_REL / "corpus/works/north-ledger.json").write_text(
            '{"author": "Warden One\\n", "stored_language": "eng"}\n', encoding="utf-8")
    root, v = _ready(tmp_path, edit=edit)
    _refused(root, v, "query-plan-candidate")


def test_a_run_killed_at_the_limit_writes_nothing(tmp_path):
    root, v = _ready(tmp_path)
    out = _refused(root, v, "query-plan-time-limit", time_limit=0.001)
    assert "killed" in out


def test_a_child_that_fails_writes_nothing(tmp_path):
    root, v = _ready(tmp_path)
    _refused(root, v, "query-plan-child", launcher=lambda payload, limit: (launch.FAILED, None, "exited with status 1"))


def test_a_forged_child_result_with_bad_ids_writes_nothing(tmp_path):
    root, v = _ready(tmp_path)
    forged = json.dumps({"findings": [], "files": [], "counts": {}, "skipped_works": [],
                         "candidates": ["../x"]}).encode()
    _refused(root, v, "query-plan-candidate", launcher=lambda payload, limit: (launch.FINISHED, forged, ""))


@pytest.mark.parametrize("target", ["plan", "works", "text", "log", "manifest"])
def test_a_symbolic_link_in_a_read_path_is_refused(tmp_path, target):
    root, v = _ready(tmp_path)
    study = root / PLAN_STUDY_REL
    if target == "log":
        (study / "rows/real-log.csv").write_bytes(b"")
        os.symlink("real-log.csv", study / "rows/enumeration-log.csv")
    elif target == "manifest":
        refs = study / "ledger/references"
        name = "lampwick-survey.S0.manifest.json"
        os.rename(refs / name, refs / "real.json")
        os.symlink("real.json", refs / name)
    else:
        rel = {"plan": "plans/query_plan.json", "works": "corpus/works/north-ledger.json",
               "text": "corpus/text/north-ledger.jsonl"}[target]
        os.rename(study / rel, study / (rel + ".real"))
        os.symlink(os.path.basename(rel) + ".real", study / rel)
    before = tree(root)
    code, out, _ = _run(root, v)
    assert code == 1, out
    if target in ("log", "manifest"):
        # These two refusals carry no finding code: the stable signal is exit 1 and no run record or log row.
        assert not os.path.lexists(root / RECORD1), out
        assert "wrote:" not in out and "appended one entry" not in out, out
    else:
        assert {"plan": "[query-plan-read]", "works": "[query-plan-works]", "text": "[corpus-file]"}[target] in out, out
    assert tree(root) == before


def test_a_symbolic_link_folder_on_the_way_is_refused(tmp_path):
    root, v = _ready(tmp_path)
    study = root / PLAN_STUDY_REL
    os.rename(study / "corpus/works", study / "works-real")
    os.symlink("../works-real", study / "corpus/works")
    before = tree(root)
    assert _run(root, v)[0] == 1 and tree(root) == before


def test_an_oversized_locus_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "MAX_LOCUS_BYTES", 10)  # in this process; the child has its own, so check match()
    root = make_plan_repo(tmp_path)
    study = __import__("survey_spec").load_study("lampwick", root)
    plan, _ = sp.load_plan((root / PLAN).read_bytes(), "plan")
    assert "query-plan-cap" in {f[0] for f in sp.match(study, plan)["findings"]}


def test_the_total_corpus_cap_is_a_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "MAX_CORPUS_BYTES", 100)
    root = make_plan_repo(tmp_path)
    study = __import__("survey_spec").load_study("lampwick", root)
    plan, _ = sp.load_plan((root / PLAN).read_bytes(), "plan")
    assert "query-plan-cap" in {f[0] for f in sp.match(study, plan)["findings"]}


def test_survey_validate_notes_a_store_over_the_cap_and_still_passes(tmp_path, monkeypatch):
    validate = __import__("survey_validate")
    root = make_plan_repo(tmp_path)
    code, out, _ = run(validate, "--root", str(root), "lampwick")
    assert code == 0 and "query-plan-cap" not in out
    monkeypatch.setattr(sp, "MAX_CORPUS_BYTES", 100)
    code, out, _ = run(validate, "--root", str(root), "lampwick")
    assert code == 0 and "note: [query-plan-cap]" in out and "over the 100 one survey-queryplan run" in out


def test_the_size_note_counts_works_files_and_needs_a_json_plan(tmp_path, monkeypatch):
    study = __import__("survey_spec").load_study("lampwick", make_plan_repo(tmp_path))
    text = sum(p.stat().st_size for p in Path(study.paths[sp.TEXT_POINTER].real).glob("*.jsonl"))
    monkeypatch.setattr(sp, "MAX_CORPUS_BYTES", text)  # the text alone is not over it
    assert sp.corpus_size_note(study) is not None
    works = study.paths.pop(sp.WORKS_POINTER)
    assert sp.corpus_size_note(study) is None
    study.paths[sp.WORKS_POINTER] = works
    for entry in study.spec["enumerations"]:
        if "query_plan" in entry:
            entry["query_plan"] = "plan.md"
    assert sp.corpus_size_note(study) is None


def test_a_non_regular_text_file_is_refused(tmp_path):
    root = make_plan_repo(tmp_path)
    os.mkfifo(root / PLAN_STUDY_REL / "corpus/text/pipe-ledger.jsonl")
    study = __import__("survey_spec").load_study("lampwick", root)
    plan, _ = sp.load_plan((root / PLAN).read_bytes(), "plan")
    assert sp.match(study, plan)["findings"]


def test_the_record_write_does_not_follow_a_link(tmp_path):
    root, v = _ready(tmp_path)
    (root / "elsewhere.json").write_bytes(b"x")
    os.symlink(os.path.abspath(root / "elsewhere.json"), root / RECORD1)
    before = tree(root)
    code, out, _ = _run(root, v)
    assert code == 1 and tree(root) == before and (root / "elsewhere.json").read_bytes() == b"x"


def test_a_file_at_the_record_path_is_never_written_over(tmp_path):
    root, v = _ready(tmp_path)
    (root / RECORD1).write_bytes(b"{}\n")
    _refused(root, v, "query-plan-record")


# =========================================================================== the log (R2) and the stopping rule
def _ran(tmp_path, **kw):
    root, v = _ready(tmp_path, **kw)
    code, out, _ = _run(root, v)
    assert code == 0, out
    return root, v


def _rewrite_row(root, **cells):
    import csv
    text = (root / LOG).read_text(encoding="utf-8")
    rows = list(csv.reader(io.StringIO(text)))
    for k, val in cells.items():
        rows[1][en.COLUMNS.index(k)] = val
    (root / LOG).write_bytes(en.log_bytes([dict(zip(en.COLUMNS, r)) for r in rows[1:]]))


def test_survey_enumerate_accepts_the_runners_row_and_reports_the_rule_met(tmp_path):
    root, _v = _ran(tmp_path)
    code, out, _ = _en(root)
    assert code == 0 and "exhaustive-corpus: met by round 1" in out
    assert "checked for consistency, not re-run" in out


def _method(root):
    import csv
    return list(csv.reader(io.StringIO((root / LOG).read_text(encoding="utf-8"))))[1][3]


@pytest.mark.parametrize("change", ["upper", "short", "extra", "prefix-only"])
def test_a_method_not_matching_the_strict_pattern_is_refused(tmp_path, change):
    root, _v = _ran(tmp_path)
    m = _method(root)
    new = {"upper": m.upper().replace("QUERY-PLAN PLAN-SHA256", "query-plan plan-sha256").replace(
        "CORPUS-SHA256", "corpus-sha256").replace("RECORD-SHA256", "record-sha256"),
        "short": m[:-1], "extra": m + " ", "prefix-only": "query-plan"}[change]
    _rewrite_row(root, method=new)
    code, out, _ = _en(root)
    assert code == 1 and "[enumeration-log-row]" in out


def test_a_missing_record_is_refused(tmp_path):
    root, _v = _ran(tmp_path)
    (root / RECORD1).unlink()
    assert "[enumeration-log-row]" in _en(root)[1]


def test_a_record_whose_hash_differs_is_refused(tmp_path):
    root, _v = _ran(tmp_path)
    (root / RECORD1).write_bytes((root / RECORD1).read_bytes().replace(b"warden-05", b"warden-06"))
    assert "does not have the SHA-256" in _en(root)[1]


def _forge(root, edit):
    """Edit the record, then rewrite the row's method to name the forged record's hash: forged together."""
    doc = json.loads((root / RECORD1).read_text(encoding="utf-8"))
    edit(doc)
    data = sp.canonical_json(doc)
    (root / RECORD1).write_bytes(data)
    m = sp.METHOD.fullmatch(_method(root))
    _rewrite_row(root, method=sp.method_of(doc["plan"]["sha256"], doc["corpus"]["sha256"], sp.sha256_bytes(data)))
    return m


def test_a_record_whose_plan_path_is_not_the_enumerations_is_refused(tmp_path):
    root, _v = _ran(tmp_path)
    _forge(root, lambda d: d["plan"].update(path="Projects/lampwick/plans/other.json"))
    assert "is not the enumeration's query_plan" in _en(root)[1]


def test_a_count_mismatch_is_refused(tmp_path):
    root, _v = _ran(tmp_path)
    _forge(root, lambda d: d.update(candidates=d["candidates"][:3]))
    assert "do not agree with its run record" in _en(root)[1]


def test_a_hand_written_query_plan_row_is_still_refused(tmp_path):
    root, v = _ready(tmp_path)
    (root / PLAN_STUDY_REL / "c.txt").write_text("a\n", encoding="utf-8")
    before = tree(root)
    code, out, _ = _en(root, "--date", "d", "--candidates", "c.txt", "--method",
                       sp.method_of("0" * 64, "0" * 64, "0" * 64), verifier=v)
    assert code == 1 and "[enumeration-method-reserved]" in out and tree(root) == before


def test_verify_passes_on_an_honest_round_and_detects_a_forgery(tmp_path):
    root, v = _ran(tmp_path)
    before = tree(root)
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 0 and "round 1: re-run; the record matches\n" in out and "S0 not checked" not in out, out
    assert tree(root) == before
    # A record and row forged together pass the re-hash check, and --verify finds them.
    _forge(root, lambda d: d["counts"]["bell-eng"].update(loci=9))
    assert _en(root)[0] == 0
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 1 and "[query-plan-verify]" in out


def test_verify_detects_a_forgery_that_changes_only_s0(tmp_path):
    root, v = _ran(tmp_path)
    _forge(root, lambda d: d.update(s0="f" * 64))
    assert _en(root)[0] == 0  # consistent: the re-hash check alone passes it
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 1 and "s0 is not gate S0's current cleared manifest hash" in out, out


def test_verify_without_s0_status_says_s0_not_checked(tmp_path):
    root, _v = _ran(tmp_path)
    code, out, _ = _qp(root, "--verify", verifier=fake_verifier("uncleared"))
    assert code == 0 and "S0 not checked" in out and "the record matches (S0 not checked)" in out, out


@pytest.mark.parametrize("s0", ["F" * 64, "f" * 63, 7, None])
def test_a_record_whose_s0_is_not_64_lower_hex_is_refused(tmp_path, s0):
    root, v = _ran(tmp_path)
    _forge(root, lambda d: d.update(s0=s0))
    code, out, _ = _en(root)
    assert code == 1 and "s0 is not a SHA-256" in out


@pytest.mark.parametrize("edit", [
    lambda d: d.update(round=True), lambda d: d.update(fold=[]), lambda d: d.update(counts={"bell-eng": 1}),
    lambda d: d.update(skipped_works={"count": "1", "works": ["quiet-ledger"]}),
    lambda d: d["counts"]["bell-eng"].update(patterns=[{"loci": -1, "wider_only": 0, "works": 0}]),
])
def test_a_malformed_record_is_a_finding_never_a_crash(tmp_path, edit):
    root, v = _ran(tmp_path)
    _forge(root, edit)
    code, out, _ = _en(root)
    assert code == 1 and "[enumeration-log-row]" in out
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 1


def test_verify_refuses_cleanly_when_the_record_vanishes(tmp_path, monkeypatch):
    root, v = _ran(tmp_path)
    real = qp.run_child

    def and_remove(*a, **k):
        out = real(*a, **k)
        (root / RECORD1).unlink()
        return out
    monkeypatch.setattr(qp, "run_child", and_remove)
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 1 and "[query-plan-verify]" in out and "cannot be read again" in out


def test_verify_with_no_rounds_and_with_an_earlier_plan_or_corpus(tmp_path):
    root, v = _ready(tmp_path)
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 0 and "no query-plan round to verify" in out
    assert _run(root, v)[0] == 0
    with open(root / PLAN_STUDY_REL / "corpus/text/north-ledger.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"locus_id": "north-ledger#p4", "text": "More."}\n')
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 0 and "ran an earlier corpus; not re-run" in out
    (root / PLAN).write_text((root / PLAN).read_text(encoding="utf-8").replace("bells?", "bell"), encoding="utf-8")
    code, out, _ = _qp(root, "--verify", verifier=v)
    assert code == 0 and "ran an earlier plan; not re-run" in out


def test_strict_verify_passes_an_honest_round_with_s0_checked(tmp_path):
    root, v = _ran(tmp_path)
    code, out, _ = _qp(root, "--verify", "--strict", verifier=v)
    assert code == 0 and "the record matches" in out and "S0 not checked" not in out, out


def test_strict_verify_fails_when_s0_is_not_checked(tmp_path):
    root, _v = _ran(tmp_path)
    code, out, _ = _qp(root, "--verify", "--strict", verifier=fake_verifier("uncleared"))
    assert code == 1 and "S0 not checked" in out and "REFUSED: --strict" in out, out


def test_strict_verify_fails_on_a_forged_record(tmp_path):
    root, v = _ran(tmp_path)
    _forge(root, lambda d: d.update(s0="f" * 64))
    code, out, _ = _qp(root, "--verify", "--strict", verifier=v)
    assert code == 1 and "[query-plan-verify]" in out, out


def test_strict_verify_fails_on_a_round_not_re_run_and_passes_with_no_rounds(tmp_path):
    root, v = _ready(tmp_path)
    code, out, _ = _qp(root, "--verify", "--strict", verifier=v)
    assert code == 0 and "no query-plan round to verify" in out
    assert _run(root, v)[0] == 0
    with open(root / PLAN_STUDY_REL / "corpus/text/north-ledger.jsonl", "a", encoding="utf-8") as fh:
        fh.write('{"locus_id": "north-ledger#p4", "text": "More."}\n')
    code, out, _ = _qp(root, "--verify", "--strict", verifier=v)
    assert code == 1 and "ran an earlier corpus; not re-run" in out and "REFUSED: --strict" in out, out
    (root / PLAN).write_text((root / PLAN).read_text(encoding="utf-8").replace("bells?", "bell"), encoding="utf-8")
    code, out, _ = _qp(root, "--verify", "--strict", verifier=v)
    assert code == 1 and "ran an earlier plan; not re-run" in out, out


def test_a_word_boundary_inside_a_group_is_accepted():
    assert sp.check_pattern("(?:\\ba|b)").product == 2


def test_the_row_is_checked_against_the_record_before_any_write(tmp_path, monkeypatch):
    root, v = _ready(tmp_path)
    monkeypatch.setattr(qp, "plan_checker", lambda *a, **k: (lambda row, n, before: ["forced"]))
    _refused(root, v, "enumeration-log-row")


@pytest.mark.parametrize("what", ["plan", "text", "works", "added"])
def test_the_rule_is_not_met_after_the_plan_or_corpus_changes(tmp_path, what):
    root, _v = _ran(tmp_path)
    study = root / PLAN_STUDY_REL
    if what == "plan":
        (study / "plans/query_plan.json").write_text(
            (study / "plans/query_plan.json").read_text(encoding="utf-8").replace("bells?", "bell"), encoding="utf-8")
    elif what == "text":
        with open(study / "corpus/text/north-ledger.jsonl", "a", encoding="utf-8") as fh:
            fh.write('{"locus_id": "north-ledger#p4", "text": "More."}\n')
    elif what == "works":
        (study / "corpus/works/greek-ledger.json").write_text(
            '{"author": "warden-05", "stored_language": "grc"}\n', encoding="utf-8")
    else:
        (study / "corpus/text/new-ledger.jsonl").write_text('{"locus_id": "new-ledger#p1", "text": "x"}\n',
                                                            encoding="utf-8")
        (study / "corpus/works/new-ledger.json").write_text('{"author": "warden-09"}\n', encoding="utf-8")
    code, out, _ = _en(root)
    assert code == 0 and "exhaustive-corpus: not met; round(s) 1 ran an earlier plan or corpus" in out


def test_a_second_round_is_numbered_and_new_ids_are_computed(tmp_path):
    root, v = _ran(tmp_path)
    (root / PLAN_STUDY_REL / "corpus/text/new-ledger.jsonl").write_text(
        '{"locus_id": "new-ledger#p1", "text": "A bell."}\n', encoding="utf-8")
    (root / PLAN_STUDY_REL / "corpus/works/new-ledger.json").write_text(
        '{"author": "warden-09", "stored_language": "eng"}\n', encoding="utf-8")
    code, out, _ = _run(root, v, date="2026-12-13")
    assert code == 0, out
    assert "round 2: 5 candidate(s), 1 new, new_share 0.2000" in out
    assert (root / f"{PLAN_STUDY_REL}/rows/enumeration-log.{ENUM}.r2.query-plan.json").exists()
    assert _en(root)[0] == 0


# =========================================================================== the modules
@pytest.mark.parametrize("module", ["survey_plan", "survey_queryplan", "survey_enumerate", "survey_plan_launch"])
def test_no_network_module(module):
    assert not imported_modules(SURVEY / f"{module}.py") & NETWORK_MODULES


@pytest.mark.parametrize("module", ["survey_plan", "survey_queryplan"])
def test_the_matching_and_command_modules_read_no_clock(module):
    assert not imported_modules(SURVEY / f"{module}.py") & CLOCK_MODULES


def test_usage_errors_exit_2(tmp_path):
    root = make_plan_repo(tmp_path)
    for args in (["--date"], ["--verify", "--date", "d"], ["--verify", "--note", "n"], [],
                 ["--strict"], ["--date", "d", "--strict"], ["--verify", "--strict", "--strict"],
                 ["--date", "d", "--time-limit", "0"]):
        code, out, err = _qp(root, *args)
        assert code == 2 and out == "", (args, out)
        if "--time-limit" in args:
            assert "--time-limit is a whole number of seconds from 1 to" in err, err
        else:
            assert err.startswith(f"error: usage: {qp.PROG} [--root DIR] <project> <enumeration id>"), (args, err)


# --------------------------------------------------------------------------- survey_core.split_flags
def test_split_flags_takes_values_and_switches():
    from survey_core import split_flags
    rest, found = split_flags(["a", "--x", "1", "--s", "b"], ("--x", "--y"), ("--s", "--t"), "U")
    assert rest == ["a", "b"] and found == {"--x": "1", "--s": True}


@pytest.mark.parametrize("argv", [["--x", "1", "--x", "2"], ["a", "--x"], ["--s", "--s"]])
def test_split_flags_refuses_a_repeat_or_a_missing_value(argv):
    from survey_core import SurveyUsageError, split_flags
    with pytest.raises(SurveyUsageError) as exc:
        split_flags(argv, ("--x",), ("--s",), "U")
    assert str(exc.value) == "U"


def test_split_flags_leaves_an_unknown_flag_in_rest():
    from survey_core import split_flags
    rest, found = split_flags(["--z", "v", "a"], ("--x",), ("--s",), "U")
    assert rest == ["--z", "v", "a"] and found == {}


def test_an_unknown_flag_is_a_usage_error(tmp_path):
    root = make_plan_repo(tmp_path)
    code, _out, err = _qp(root, "--date", "d", "--bogus")
    assert code == 2 and err.startswith("error:"), err


# --------------------------------------------------------------------------- locating the enumeration
def test_an_unknown_enumeration_is_refused(tmp_path):
    root, v = _ready(tmp_path)
    before = tree(root)
    code, out, _ = _call(qp.main, "--root", str(root), "lampwick", "no-such-enum", "--date", "d", verifier=v)
    assert code == 1 and "[enumeration-unknown]" in out and "REFUSED: no such enumeration; nothing was written" in out
    assert tree(root) == before


def test_a_malformed_specification_is_refused(tmp_path):
    root = make_plan_repo(tmp_path, lambda s: s.pop("enumerations"))
    before = tree(root)
    for args in (["--date", "d"], ["--verify"]):
        code, out, _ = _qp(root, *args)
        assert code == 1 and "[required]" in out and "is malformed; nothing was written" in out, out
    assert tree(root) == before


def test_a_symbolic_link_in_the_log_path_is_refused_by_run_and_verify(tmp_path):
    root, v = _ready(tmp_path)
    rows = root / PLAN_STUDY_REL / "rows"
    os.rename(rows, root / PLAN_STUDY_REL / "rows-real")
    os.symlink("rows-real", rows)
    before = tree(root)
    for args in (["--date", "d"], ["--verify"]):
        code, out, _ = _qp(root, *args, verifier=v)
        assert code == 1 and f"REFUSED: a component of {LOG!r}" in out and "is a symbolic link" in out, out
    assert tree(root) == before


def test_the_launcher_kills_at_the_limit_and_reports_it():
    status, out, why = launch.launch(b"{}", 0.001)
    assert status == launch.KILLED and out is None and "killed" in why
    assert launch.DEFAULT_LIMIT == 3600 and launch.CHILD.name == "survey_plan.py"


def test_the_launcher_stops_the_child_when_the_parent_fails(monkeypatch):
    started = []

    class Interrupted(launch.subprocess.Popen):
        def communicate(self, *_args, **_kwargs):
            started.append(self)
            raise KeyboardInterrupt

    monkeypatch.setattr(launch.subprocess, "Popen", Interrupted)
    with pytest.raises(KeyboardInterrupt):
        launch.launch(b"{}", 120)
    (child,) = started
    assert child.returncode is not None and child.stdin.closed and child.stdout.closed


def test_the_child_refuses_when_the_specification_changed(tmp_path):
    root = make_plan_repo(tmp_path)
    plan = (root / PLAN).read_bytes()
    payload = sp.canonical_json({"root": str(root), "project": "lampwick", "spec_sha256": "0" * 64,
                                 "plan": plan.decode("utf-8"), "plan_sha256": sp.sha256_bytes(plan)})
    status, out, _ = launch.launch(payload, 120)
    assert status == launch.FINISHED and json.loads(out)["findings"][0][0] == "query-plan-child"


@pytest.mark.parametrize("value", ["0", "604801", "1.5", "x", "-1"])
def test_time_limit_bounds(tmp_path, value):
    root = make_plan_repo(tmp_path)
    assert _qp(root, "--date", "d", "--time-limit", value)[0] == 2


@pytest.mark.parametrize("version", ["1", "2"])
def test_s0_not_cleared_is_refused_in_version_1_and_2(tmp_path, version):
    root = make_plan_repo(tmp_path, lambda s: s.update(schema_version=version))
    _refused(root, fake_verifier("uncleared"), "query-plan-gate")


def test_a_missing_works_file_is_refused(tmp_path):
    root, v = _ready(tmp_path, edit=lambda r: (r / PLAN_STUDY_REL / "corpus/works/north-ledger.json").unlink())
    _refused(root, v, "query-plan-works")


def test_a_non_slug_jsonl_is_refused(tmp_path):
    root, v = _ready(tmp_path, edit=lambda r: (r / PLAN_STUDY_REL / "corpus/text/Bad Name.jsonl").write_text(
        "", encoding="utf-8"))
    _refused(root, v, "query-plan-corpus")


def test_an_interrupted_run_is_written_again_with_the_same_record(tmp_path):
    root, v = _ran(tmp_path)
    record = (root / RECORD1).read_bytes()
    (root / LOG).unlink()  # as if the run stopped after the record and before the row
    code, out, _ = _run(root, v)
    assert code == 0, out
    assert (root / RECORD1).read_bytes() == record


def test_an_oversized_works_file_is_refused(tmp_path, monkeypatch):
    root = make_plan_repo(tmp_path)
    study = __import__("survey_spec").load_study("lampwick", root)
    plan, _ = sp.load_plan((root / PLAN).read_bytes(), "plan")
    monkeypatch.setattr(sp, "MAX_JSON_BYTES", 50)  # the child reads the module's own value; checked in-process
    assert "query-plan-works" in {f[0] for f in sp.match(study, plan)["findings"]}


def test_an_oversized_works_file_is_refused_by_the_real_cli(tmp_path):
    """The cap as the child process applies it, not a patched module value: the real CLI, run as a subprocess,
    re-runs a recorded round (--verify needs no S0 signature) over a works file one byte over the cap."""
    root, v = _ready(tmp_path)
    assert _run(root, v)[0] == 0
    works = root / PLAN_STUDY_REL / "corpus/works/north-ledger.json"
    data = works.read_bytes()
    works.write_bytes(data + b" " * (sp.MAX_JSON_BYTES + 1 - len(data)))
    before = tree(root)
    env = {k: val for k, val in os.environ.items() if not k.startswith("PYTHON")}
    proc = subprocess.run([sys.executable, str(SURVEY / "survey_queryplan.py"), "--root", str(root), "lampwick", ENUM,
                           "--verify"], capture_output=True, text=True, env=env, timeout=300)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "[query-plan-works]" in proc.stdout and "REFUSED:" in proc.stdout, proc.stdout
    assert tree(root) == before


@pytest.mark.parametrize("target", ["plan", "log", "manifest"])
def test_an_oversized_input_is_refused(tmp_path, monkeypatch, target):
    root, v = _ready(tmp_path)
    caps = {"plan": (sp, "MAX_JSON_BYTES"), "log": (qp, "MAX_INPUT_BYTES"),
            "manifest": (__import__("survey_gates"), "MAX_JSON_BYTES")}
    if target == "log":
        assert _run(root, v)[0] == 0
    module, name = caps[target]
    monkeypatch.setattr(module, name, 50)
    before = tree(root)
    code, out, _ = _run(root, v)
    assert code == 1 and tree(root) == before, out


