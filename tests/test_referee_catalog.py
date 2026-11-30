"""The referee template catalog and run checks (researchteam/referee/catalog/CONTRACT.md).

Every journal, publisher, field and deny term here is invented. The date is passed in, so nothing depends on the
day the tests run. The command tests set HOME to a temporary folder: no test reads or writes a real user store.
"""
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from researchteam.referee import core, run

ROOT = Path(__file__).resolve().parents[1]
TODAY = dt.date(2030, 6, 1)
FRESH, OLD = "2030-05-01", "2029-12-01"          # 31 and 182 days before TODAY


# ---------------------------------------------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------------------------------------------

def record(layer, tid, **extra):
    base = {"schema": core.TEMPLATE_SCHEMA, "schema_version": "1.0", "layer": layer, "id": tid,
            "title": f"{layer} {tid}", "keys": {}}
    base.update(extra)
    return base


# Every ISSN in this file has a wrong check digit, so none can belong to a real journal.


def capture(date=FRESH):
    return [{"url": "https://journal.example/guide", "captured": date, "state": "live"}]


def source(tmp_path, rec, files=None, name=None):
    """A folder to hand to register."""
    folder = tmp_path / "src" / (name or f"{rec['layer']}-{rec['id']}-{len(list((tmp_path).glob('src/*')))}")
    folder.mkdir(parents=True)
    (folder / "template.json").write_text(json.dumps(rec), encoding="utf-8")
    for rel, text in (files or {"body.md": "A template body.\n"}).items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(text, encoding="utf-8")
    return folder


def user_store(tmp_path, name="store"):
    base = tmp_path / name
    return core.Store(base / "referee", "user", str(base))


def stores_with(tmp_path, *more):
    bundled = core.Store(tmp_path / "bundled", "bundled", "bundled")
    return [user_store(tmp_path), *more, bundled]


def put(tmp_path, store, rec, files=None):
    out = core.register(source(tmp_path, rec, files), store, today=TODAY)
    assert isinstance(out, core.Written), out
    return out


SEED = [
    record("L0", "core"),
    record("L1", "widgetry", keys={"field": "Widgetry"}),
    record("L2", "acme-press", keys={"publisher": "Acme Press"}, captures=capture()),
    record("L3", "widget-review", captures=capture(),
           keys={"journal": "The Widget Review", "issn": ["1234-5670"],
                 "siblings": [{"journal": "Widget Review Letters", "issn": ["2222-333X"]}]}),
    record("L4", "widgetry-referees", keys={"field": "Widgetry"}),
    record("L5", "reports"),
]
QUERY = {"journal": "The Widget Review", "issn": ["1234-5670"], "publisher": "Acme Press", "field": "widgetry"}


def seeded(tmp_path):
    store = user_store(tmp_path)
    for rec in SEED:
        put(tmp_path, store, rec)
    return stores_with(tmp_path)


def states(result):
    return {layer: info["state"] for layer, info in result["layers"].items()}


# ---------------------------------------------------------------------------------------------------------------
# The record
# ---------------------------------------------------------------------------------------------------------------

def test_a_well_formed_record_has_no_errors():
    rec = dict(SEED[3], files=[], version=1)
    assert core.validate_record(rec) == []


@pytest.mark.parametrize("change, fragment", [
    ({"layer": "L9"}, "layer must be"),
    ({"id": "Bad_Id"}, "id must match"),
    ({"title": " "}, "title is required"),
    ({"keys": {"journal": "J", "colour": "red"}}, "keys.colour"),
    ({"keys": {"journal": "J", "issn": ["12345679"]}}, "keys.issn"),
    ({"captures": []}, "needs at least one capture"),
    ({"captures": [{"url": "ftp://x", "captured": "2030-02-30", "state": "seen"}]}, "captured must be a date"),
    ({"captures": [{"url": "https://x.example", "captured": FRESH, "state": "archived"}]}, "archive_url"),
    ({"parents": ["acme"]}, "parents must be"),
    ({"keys": {}}, "needs keys.journal"),
])
def test_a_broken_record_is_refused(change, fragment):
    rec = dict(SEED[3], files=[], **change)
    assert any(fragment in error for error in core.validate_record(rec)), core.validate_record(rec)


# ---------------------------------------------------------------------------------------------------------------
# Lookup (contract section 4)
# ---------------------------------------------------------------------------------------------------------------

def test_a_seeded_journal_finds_every_layer_and_nothing_is_built(tmp_path):
    result = core.lookup(QUERY, seeded(tmp_path), TODAY, 90)
    assert set(states(result).values()) == {"found"}
    assert result["exit"] == 0


def test_an_unseeded_journal_reuses_l0_l2_l5_and_misses_only_its_own_layers(tmp_path):
    query = {"journal": "Annals of Gadgets", "issn": ["9999-0001"], "publisher": "Acme Press", "field": "Gadgetry"}
    result = core.lookup(query, seeded(tmp_path), TODAY, 90)
    assert states(result) == {"L0": "found", "L1": "missing", "L2": "found", "L3": "missing", "L4": "missing",
                              "L5": "found"}
    assert result["exit"] == 1


def test_another_journals_l3_is_never_substituted(tmp_path):
    # Same publisher and field, a similar name, a different ISSN: L3 is missing, not the other journal's.
    query = dict(QUERY, journal="The Widget Review", issn=["9999-0001"])
    result = core.lookup(query, seeded(tmp_path), TODAY, 90)
    assert result["layers"]["L3"] == {"state": "missing", "templates": []}


def test_a_sibling_venue_matches_its_parents_l3_by_issn_or_name(tmp_path):
    all_stores = seeded(tmp_path)
    by_issn = core.lookup({"issn": ["2222-333x"]}, all_stores, TODAY, 90)
    by_name = core.lookup({"journal": "widget review letters"}, all_stores, TODAY, 90)
    assert by_issn["layers"]["L3"]["state"] == by_name["layers"]["L3"]["state"] == "found"


def test_l2_and_l3_go_stale_after_the_window_and_other_layers_do_not(tmp_path):
    store = user_store(tmp_path)
    for rec in SEED:
        put(tmp_path, store, dict(rec, captures=capture(OLD)) if rec["layer"] in ("L2", "L3", "L5") else rec)
    result = core.lookup(QUERY, stores_with(tmp_path), TODAY, 90)
    assert states(result) == {"L0": "found", "L1": "found", "L2": "stale", "L3": "stale", "L4": "found",
                              "L5": "found"}
    assert result["exit"] == 1
    assert core.lookup(QUERY, stores_with(tmp_path), TODAY, 365)["exit"] == 0


def test_freshness_counts_from_the_day_an_archived_page_was_read(tmp_path):
    # The journal's own pages were reachable only as an old archive capture, read a month ago: not stale yet.
    archived = [{"url": "https://journal.example/guide", "captured": "2028-01-15", "state": "archived",
                 "archive_url": "https://archive.example/2028/guide", "retrieved": FRESH}]
    store = user_store(tmp_path)
    put(tmp_path, store, dict(SEED[3], captures=archived))
    entry = core.lookup(QUERY, stores_with(tmp_path), TODAY, 90)["layers"]["L3"]["templates"][0]
    assert (entry["state"], entry["newest_capture"], entry["last_checked"]) == ("found", "2028-01-15", FRESH)
    later = core.lookup(QUERY, stores_with(tmp_path), dt.date(2030, 9, 1), 90)["layers"]["L3"]
    assert later["state"] == "stale"
    assert "oldest_capture" not in entry
    put(tmp_path, user_store(tmp_path, "b"), dict(SEED[2], captures=capture("2031-01-01") + capture(OLD)))
    future = core.lookup(QUERY, [user_store(tmp_path, "b")] + stores_with(tmp_path), TODAY, 90)["layers"]["L2"]
    assert (future["state"], future["templates"][0]["note"]) == ("stale", "its last check is dated in the future")
    assert future["templates"][0]["oldest_capture"] == OLD
    bad = dict(SEED[3], files=[], captures=[dict(archived[0], retrieved="2027-01-01")])
    assert any("retrieved is earlier" in e for e in core.validate_record(bad))


def test_an_l4_addendum_alone_does_not_supply_the_fields_personas(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, record("L4", "widget-review-addendum",
                                keys={"field": "Widgetry", "journal": "The Widget Review", "issn": ["1234-5670"]}))
    result = core.lookup(QUERY, stores_with(tmp_path), TODAY, 90)
    assert result["layers"]["L4"]["state"] == "missing"
    assert [e["template"] for e in result["layers"]["L4"]["templates"]] == ["L4/widget-review-addendum"]


def test_a_subfield_profile_is_preferred_to_the_fields_general_one(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, record("L1", "widgetry", keys={"field": "Widgetry"}))
    put(tmp_path, store, record("L1", "widgetry-applied", keys={"field": "Widgetry", "subfield": "Applied"}))

    def found(**query):
        layer = core.lookup(dict(field="widgetry", **query), stores_with(tmp_path), TODAY, 90)["layers"]["L1"]
        return [e["template"] for e in layer["templates"]]
    assert found(subfield="applied") == ["L1/widgetry-applied"]
    assert found(subfield="theoretical") == ["L1/widgetry"]
    assert found() == ["L1/widgetry", "L1/widgetry-applied"]


def test_a_record_with_bad_keys_or_no_file_list_is_damaged_and_does_not_crash_lookup(tmp_path):
    all_stores = seeded(tmp_path)
    folder = all_stores[0].root / "L3" / "widget-review"
    rec = json.loads((folder / "template.json").read_text())
    rec["keys"]["issn"] = 12345670
    del rec["files"]
    (folder / "template.json").write_text(json.dumps(rec))
    result = core.lookup(QUERY, all_stores, TODAY, 90)
    assert result["layers"]["L3"]["state"] == "damaged" and result["exit"] == 2


def test_a_damaged_copy_blocks_the_layer_even_beside_a_usable_copy(tmp_path):
    first, second = user_store(tmp_path), user_store(tmp_path, "second")
    put(tmp_path, first, SEED[0])
    put(tmp_path, second, SEED[0])
    (second.root / "L0" / "core" / "body.md").write_text("edited by hand\n")
    layer = core.lookup({}, stores_with(tmp_path, second), TODAY, 90)["layers"]["L0"]
    assert layer["state"] == "damaged"
    assert [(e["store"], e["state"]) for e in layer["templates"]] == [(second.label, "damaged"),
                                                                     (first.label, "found")]


def test_an_article_type_layout_is_preferred_to_the_default(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, record("L5", "reports"))
    put(tmp_path, store, record("L5", "registered-report", keys={"article_type": "Registered Report"}))
    plain = core.lookup({}, stores_with(tmp_path), TODAY, 90)["layers"]["L5"]["templates"]
    typed = core.lookup({"article_type": "registered report"}, stores_with(tmp_path), TODAY, 90)
    assert [e["template"] for e in plain] == ["L5/reports"]
    assert [e["template"] for e in typed["layers"]["L5"]["templates"]] == ["L5/registered-report"]


def test_a_file_edited_in_the_store_makes_the_template_damaged(tmp_path):
    all_stores = seeded(tmp_path)
    (all_stores[0].root / "L3" / "widget-review" / "body.md").write_text("edited by hand\n", encoding="utf-8")
    result = core.lookup(QUERY, all_stores, TODAY, 90)
    assert result["layers"]["L3"]["state"] == "damaged"
    assert "changed file: body.md" in result["layers"]["L3"]["templates"][0]["problems"]
    assert result["exit"] == 2


def test_two_stores_with_different_content_collide_until_a_ruling_is_recorded(tmp_path):
    first, second = user_store(tmp_path), user_store(tmp_path, "second")
    put(tmp_path, first, SEED[0], {"body.md": "mine\n"})
    put(tmp_path, second, SEED[0], {"body.md": "theirs\n"})
    all_stores = stores_with(tmp_path, second)
    assert core.lookup({}, all_stores, TODAY, 90)["layers"]["L0"]["state"] == "collision"
    with pytest.raises(core.RefereeError):
        core.record_collision_ruling(all_stores, "L0/core", "nowhere", today=TODAY, from_terminal=False)
    core.record_collision_ruling(all_stores, "L0/core", second.label, today=TODAY, from_terminal=False)
    ruled = core.lookup({}, all_stores, TODAY, 90)["layers"]["L0"]
    assert ruled["state"] == "found" and ruled["templates"][0]["store"] == second.label
    # The ruling holds only while both copies are what they were.
    answered = core.register(source(tmp_path, SEED[0], {"body.md": "mine, revised\n"}), first, today=TODAY)
    core.register(source(tmp_path, SEED[0], {"body.md": "mine, revised\n"}), first, today=TODAY,
                  answer="replace", diff_sha256=answered.diff_sha256)
    assert core.lookup({}, all_stores, TODAY, 90)["layers"]["L0"]["state"] == "collision"


def test_identical_copies_in_two_stores_are_not_a_collision(tmp_path):
    first, second = user_store(tmp_path), user_store(tmp_path, "second")
    put(tmp_path, first, SEED[0])
    put(tmp_path, second, SEED[0])
    layer = core.lookup({}, stores_with(tmp_path, second), TODAY, 90)["layers"]["L0"]
    assert layer["state"] == "found" and layer["templates"][0]["store"] == first.label


# ---------------------------------------------------------------------------------------------------------------
# Stores (contract section 5)
# ---------------------------------------------------------------------------------------------------------------

def test_stores_are_read_in_the_contracts_order(tmp_path):
    home = tmp_path / "home"
    (home / ".researchteam").mkdir(parents=True)
    (home / ".researchteam" / "config.json").write_text(json.dumps({"template_path": [str(tmp_path / "cfg")]}))
    env = {core.ENV_PATH: os.pathsep.join([str(tmp_path / "env1"), str(tmp_path / "env2")])}
    found = core.stores(env, home)
    assert [s.root for s in found[:4]] == [(tmp_path / n).resolve() / "referee" for n in ("env1", "env2", "cfg")] + [
        (home / ".researchteam" / "templates").resolve() / "referee"]
    assert found[-1].kind == "bundled" and found[-1].root == core.bundled_root()
    # No label is an absolute path: a lookup result is copied into a tracked plan.
    labels = [s.label for s in found]
    assert labels[3:] == ["~/.researchteam/templates", "bundled"]
    assert all(re.fullmatch(r"store-[0-9a-f]{8}", label) for label in labels[:3]) and len(set(labels)) == 5
    assert str(tmp_path) not in json.dumps(core.lookup({}, found, TODAY, 90))


def test_a_bad_freshness_window_is_refused():
    with pytest.raises(core.RefereeError):
        core.freshness_days({"freshness_days": 0})
    assert core.freshness_days({}) == 90


def test_a_store_inside_a_git_worktree_is_refused(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    store = core.Store(repo / "templates" / "referee", "user", "in-repo")
    with pytest.raises(core.RefereeError, match="inside the git worktree"):
        core.register(source(tmp_path, SEED[0]), store, today=TODAY)
    assert not (repo / "templates").exists()


def test_register_never_writes_to_the_bundled_catalog(tmp_path):
    bundled = core.Store(tmp_path / "bundled", "bundled", "bundled")
    with pytest.raises(core.RefereeError, match="bundled"):
        core.register(source(tmp_path, SEED[0]), bundled, today=TODAY)


# ---------------------------------------------------------------------------------------------------------------
# Writing and the overwrite question (contract section 6)
# ---------------------------------------------------------------------------------------------------------------

def test_register_writes_version_and_file_hashes(tmp_path):
    store = user_store(tmp_path)
    out = put(tmp_path, store, dict(SEED[0], files=[{"path": "ghost.md", "sha256": "0" * 64}], version=7),
              {"body.md": "x\n", "sub/more.md": "y\n"})
    saved = json.loads((out.folder / "template.json").read_text())
    assert out.action == "created" and saved["version"] == 1
    assert [f["path"] for f in saved["files"]] == ["body.md", "sub/more.md"]
    assert core.load_template(store, out.folder).problems == []


def test_the_same_content_again_is_a_no_op(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, SEED[0])
    assert put(tmp_path, store, SEED[0]).action == "unchanged"
    assert not (store.base / core.RULINGS).exists()


def changed(tmp_path, store):
    put(tmp_path, store, SEED[0], {"body.md": "first\n"})
    offered = source(tmp_path, SEED[0], {"body.md": "second\n"})
    pending = core.register(offered, store, today=TODAY)
    return offered, pending


def test_different_content_stops_and_writes_nothing(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    assert isinstance(pending, core.Pending)
    assert "-first" in pending.diff and "+second" in pending.diff
    assert (store.root / "L0" / "core" / "body.md").read_text() == "first\n"
    assert not (store.base / core.RULINGS).exists()


@pytest.mark.parametrize("answer, sha", [("replace", None), ("replace", "0" * 64), ("overwrite", "use-real")])
def test_an_answer_without_the_exact_diff_hash_is_refused(tmp_path, answer, sha):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    with pytest.raises(core.RefereeError):
        core.register(offered, store, today=TODAY, answer=answer,
                      diff_sha256=pending.diff_sha256 if sha == "use-real" else sha)
    assert (store.root / "L0" / "core" / "body.md").read_text() == "first\n"


def test_an_answer_goes_stale_when_the_offered_template_changes(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    (offered / "body.md").write_text("third\n", encoding="utf-8")
    with pytest.raises(core.RefereeError, match="does not match the differences"):
        core.register(offered, store, today=TODAY, answer="replace", diff_sha256=pending.diff_sha256)


def test_keep_leaves_the_stored_template_and_records_the_answer(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    out = core.register(offered, store, today=TODAY, answer="keep", diff_sha256=pending.diff_sha256)
    assert out.action == "kept" and (out.folder / "body.md").read_text() == "first\n"
    assert core.read_rulings(store)[-1]["choice"] == "keep"


def test_replace_keeps_every_earlier_version_in_history(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    out = core.register(offered, store, today=TODAY, answer="replace", diff_sha256=pending.diff_sha256,
                        from_terminal=True)
    assert (out.action, out.version) == ("replaced", 2)
    assert (out.folder / "body.md").read_text() == "second\n"
    assert (out.folder / ".history" / "v1" / "body.md").read_text() == "first\n"
    assert json.loads((out.folder / ".history" / "v1" / "template.json").read_text())["version"] == 1
    third = source(tmp_path, SEED[0], {"body.md": "third\n"})
    again = core.register(third, store, today=TODAY)
    out = core.register(third, store, today=TODAY, answer="replace", diff_sha256=again.diff_sha256)
    assert out.version == 3
    assert (out.folder / ".history" / "v1" / "body.md").read_text() == "first\n"
    assert (out.folder / ".history" / "v2" / "body.md").read_text() == "second\n"
    assert core.load_template(store, out.folder).problems == []
    rulings = core.read_rulings(store)
    assert [r["terminal"] for r in rulings] == [True, False] and rulings[-1]["kept_as"] == ".history/v2"


def test_save_as_a_version_leaves_the_stored_template_alone(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    with pytest.raises(core.RefereeError, match="new id"):
        core.register(offered, store, today=TODAY, answer="version", diff_sha256=pending.diff_sha256)
    with pytest.raises(core.RefereeError, match="already exists"):
        core.register(offered, store, today=TODAY, answer="version", diff_sha256=pending.diff_sha256,
                      new_id="core")
    out = core.register(offered, store, today=TODAY, answer="version", diff_sha256=pending.diff_sha256,
                        new_id="core-b")
    assert out.template == "L0/core-b" and (out.folder / "body.md").read_text() == "second\n"
    assert (store.root / "L0" / "core" / "body.md").read_text() == "first\n"
    assert core.load_template(store, out.folder).record["id"] == "core-b"


def test_an_answer_is_bound_to_the_content_of_an_added_file(tmp_path):
    # The differences show an added file by name only. Its content is still part of what the answer covers.
    store = user_store(tmp_path)
    put(tmp_path, store, SEED[0], {"body.md": "same\n"})
    offered = source(tmp_path, SEED[0], {"body.md": "same\n", "notes.md": "what the user was shown\n"})
    pending = core.register(offered, store, today=TODAY)
    assert "added file: notes.md" in pending.diff
    (offered / "notes.md").write_text("swapped after the answer\n", encoding="utf-8")
    with pytest.raises(core.RefereeError, match="does not match the differences"):
        core.register(offered, store, today=TODAY, answer="replace", diff_sha256=pending.diff_sha256)
    assert not (store.root / "L0" / "core" / "notes.md").exists()


def test_an_answer_goes_stale_when_the_stored_template_changes(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    third = source(tmp_path, SEED[0], {"body.md": "another session's version\n"})
    other = core.register(third, store, today=TODAY)
    core.register(third, store, today=TODAY, answer="replace", diff_sha256=other.diff_sha256)
    with pytest.raises(core.RefereeError, match="does not match the differences"):
        core.register(offered, store, today=TODAY, answer="replace", diff_sha256=pending.diff_sha256)


def test_symbolic_links_are_refused_in_a_source_and_in_a_store(tmp_path):
    secret = tmp_path / "secret.md"
    secret.write_text("not part of any template\n")
    src = source(tmp_path, SEED[0])
    (src / "linked.md").symlink_to(secret)
    store = user_store(tmp_path)
    with pytest.raises(core.RefereeError, match="Symbolic links: linked.md"):
        core.register(src, store, today=TODAY)
    # A layer folder linked to somewhere else (here, a repository) does not carry the write there.
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "L3").mkdir()
    store.root.mkdir(parents=True)
    (store.root / "L3").symlink_to(repo / "L3")
    with pytest.raises(core.RefereeError, match="symbolic link"):
        core.register(source(tmp_path, SEED[3]), store, today=TODAY)
    assert list((repo / "L3").iterdir()) == []


def test_a_damaged_templates_problem_text_holds_no_absolute_path(tmp_path):
    all_stores = seeded(tmp_path)
    (all_stores[0].root / "L0" / "core" / "template.json").unlink()
    result = core.lookup({}, all_stores, TODAY, 90)
    problems = result["layers"]["L0"]["templates"][0]["problems"]      # (this test's store label is its path)
    assert result["layers"]["L0"]["state"] == "damaged" and problems and "/" not in " ".join(problems)


def test_a_dot_file_in_a_stored_template_does_not_damage_it(tmp_path):
    store = user_store(tmp_path)
    out = put(tmp_path, store, SEED[0])
    (out.folder / ".DS_Store").write_bytes(b"\x00\x01")
    assert core.load_template(store, out.folder).problems == []
    src = source(tmp_path, SEED[5])
    (src / ".DS_Store").write_bytes(b"\x00")
    assert not (put_folder(core.register(src, store, today=TODAY)) / ".DS_Store").exists()


def put_folder(written):
    assert isinstance(written, core.Written)
    return written.folder


def test_an_interrupted_replace_is_reported_and_nothing_is_written_over_it(tmp_path):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    layer = store.root / "L0"
    (layer / ".core.staging").mkdir()                    # interrupted while the new version was being written
    for answer in (None, "replace"):
        with pytest.raises(core.RefereeError, match="was interrupted"):
            core.register(offered, store, today=TODAY, answer=answer, diff_sha256=pending.diff_sha256)
    assert (layer / "core" / "body.md").read_text() == "first\n"
    (layer / ".core.staging").rmdir()
    (layer / "core").rename(layer / ".core.old")         # interrupted between the two renames
    with pytest.raises(core.RefereeError, match="Do not delete .core.old"):
        core.register(offered, store, today=TODAY)
    assert not (layer / "core").exists() and (layer / ".core.old" / "body.md").read_text() == "first\n"
    assert core.lookup({}, stores_with(tmp_path), TODAY, 90)["layers"]["L0"]["state"] == "missing"


@pytest.mark.parametrize("bad", ["x\n", "X", "a/b", "../up", ".hidden", ""])
def test_a_new_id_must_be_a_plain_id(tmp_path, bad):
    store = user_store(tmp_path)
    offered, pending = changed(tmp_path, store)
    with pytest.raises(core.RefereeError):
        core.register(offered, store, today=TODAY, answer="version", diff_sha256=pending.diff_sha256, new_id=bad)
    assert sorted(p.name for p in (store.root / "L0").iterdir()) == ["core"]
    assert any("id must match" in e for e in core.validate_record(dict(SEED[0], id="core\n", files=[])))


def test_an_unchanged_template_keeps_the_local_provenance_it_has(tmp_path):
    store = user_store(tmp_path)
    src = source(tmp_path, SEED[0])
    (src / core.LOCAL_PROVENANCE).write_text('{"note": "first"}')
    out = core.register(src, store, today=TODAY)
    (src / core.LOCAL_PROVENANCE).write_text('{"note": "second"}')
    assert core.register(src, store, today=TODAY).action == "unchanged"
    assert (out.folder / core.LOCAL_PROVENANCE).read_text() == '{"note": "first"}'


@pytest.mark.parametrize("layer, name, refused", [
    ("L0", "manuscript.md", True), ("L4", "claims-register.md", True), ("L1", "pre-briefing-notes.md", True),
    ("L3", "referee-report.md", True), ("L5", "referee-report.md", False), ("L5", "decision-letter.md", False),
    ("L5", "attestation.json", True), ("L0", "manuscripts-guide.md", False),
])
def test_instance_files_are_never_registered(tmp_path, layer, name, refused):
    rec = {"L0": SEED[0], "L1": SEED[1], "L3": SEED[3], "L4": SEED[4], "L5": SEED[5]}[layer]
    src = source(tmp_path, rec, {name: "text\n"})
    if refused:
        with pytest.raises(core.RefereeError, match="never a template"):
            core.register(src, user_store(tmp_path), today=TODAY)
    else:
        assert core.register(src, user_store(tmp_path), today=TODAY).action == "created"


def test_local_provenance_is_kept_in_the_store_and_is_not_content(tmp_path):
    store = user_store(tmp_path)
    src = source(tmp_path, SEED[0])
    (src / core.LOCAL_PROVENANCE).write_text('{"built_from": "somewhere local"}', encoding="utf-8")
    out = core.register(src, store, today=TODAY)
    assert (out.folder / core.LOCAL_PROVENANCE).is_file()
    assert core.LOCAL_PROVENANCE not in [f["path"] for f in json.loads((out.folder / "template.json").read_text())["files"]]
    assert core.load_template(store, out.folder).problems == []


# ---------------------------------------------------------------------------------------------------------------
# The standing check (contract section 7)
# ---------------------------------------------------------------------------------------------------------------

def run_dir(tmp_path):
    folder = tmp_path / "run"
    (folder / "submissionDocs").mkdir(parents=True)
    (folder / "submissionDocs" / "paper.md").write_text("An invented manuscript.\n", encoding="utf-8")
    (folder / "inputs").mkdir()
    (folder / "inputs" / "run-prompts.md").write_text(
        "# Prompts\n\npreamble\n\n## R0-desk\nScreen the paper.\n\n## R1-passA\n  Read only the manuscript.\n\nNo more.\n",
        encoding="utf-8")
    return folder


def test_a_run_without_an_attestation_may_not_start(tmp_path):
    assert "no attestation.json" in run.check_attestation(run_dir(tmp_path))[0]


@pytest.mark.parametrize("status, allowed", [
    ("own-work", True), ("authors-permission", True), ("preprint-or-published", True),
    ("under-reviewer-duty", False), ("unknown", False),
])
def test_the_declared_status_decides_whether_a_run_may_start(tmp_path, status, allowed):
    folder = run_dir(tmp_path)
    run.attest(folder, "submissionDocs/paper.md", status, "I wrote it.", TODAY)
    reasons = run.check_attestation(folder)
    assert (reasons == []) is allowed, reasons


def test_an_attestation_needs_a_statement_a_known_status_and_a_manuscript_in_the_run(tmp_path):
    folder = run_dir(tmp_path)
    outside = tmp_path / "elsewhere.md"
    outside.write_text("x")
    for manuscript, status, statement in [("submissionDocs/paper.md", "mine", "s"),
                                          ("submissionDocs/paper.md", "own-work", "  "),
                                          (str(outside), "own-work", "s"), ("../elsewhere.md", "own-work", "s"),
                                          ("submissionDocs/none.md", "own-work", "s")]:
        with pytest.raises(core.RefereeError):
            run.attest(folder, manuscript, status, statement, TODAY)
    assert not (folder / "attestation.json").exists()


def test_an_attestation_is_written_once_and_binds_the_manuscript(tmp_path):
    folder = run_dir(tmp_path)
    run.attest(folder, "submissionDocs/paper.md", "own-work", "I wrote it.", TODAY)
    with pytest.raises(core.RefereeError, match="already exists"):
        run.attest(folder, "submissionDocs/paper.md", "own-work", "Again.", TODAY)
    (folder / "submissionDocs" / "paper.md").write_text("A different manuscript.\n", encoding="utf-8")
    assert run.check_attestation(folder) == ["the manuscript has changed since it was attested"]


def test_a_run_folder_tracked_by_a_repository_is_refused(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    folder = repo / "run"
    folder.mkdir()
    with pytest.raises(core.RefereeError, match="not ignored"):
        run.refuse_tracked_run_folder(folder, lambda worktree, path: False)
    run.refuse_tracked_run_folder(folder, lambda worktree, path: True)
    run.refuse_tracked_run_folder(tmp_path, lambda worktree, path: False)


# ---------------------------------------------------------------------------------------------------------------
# Run integrity: hashing (F5) and generated prompts (F3)
# ---------------------------------------------------------------------------------------------------------------

def ready_run(tmp_path):
    folder = run_dir(tmp_path)
    run.attest(folder, "submissionDocs/paper.md", "own-work", "I wrote it.", TODAY)
    run.write_hashes(folder)
    return folder


def test_hashes_cover_the_inputs_and_not_the_outputs(tmp_path):
    folder = ready_run(tmp_path)
    listed = (folder / "inputs" / "hashes.txt").read_text().split("\n")
    assert [line.split("  ")[1] for line in listed if line] == [
        "attestation.json", "inputs/run-prompts.md", "submissionDocs/paper.md"]
    (folder / "reports").mkdir()
    (folder / "reports" / "R1.md").write_text("a report")
    (folder / "inputs" / "run-deviations.md").write_text("a deviation")
    (folder / "consolidated-report.md").write_text("the output")
    assert run.verify_hashes(folder) == []


def test_verify_reports_changed_removed_and_added_inputs(tmp_path):
    folder = ready_run(tmp_path)
    (folder / "inputs" / "run-prompts.md").write_text("edited")
    (folder / "submissionDocs" / "paper.md").unlink()
    (folder / "standards").mkdir()
    (folder / "standards" / "late.md").write_text("added after hashing")
    assert run.verify_hashes(folder) == ["changed: inputs/run-prompts.md", "removed: submissionDocs/paper.md",
                                         "added: standards/late.md"]


def test_hashes_are_written_once(tmp_path):
    folder = ready_run(tmp_path)
    before = (folder / "inputs" / "hashes.txt").read_bytes()
    with pytest.raises(core.RefereeError, match="already exists"):
        run.write_hashes(folder)
    assert (folder / "inputs" / "hashes.txt").read_bytes() == before


def test_a_launch_prompt_is_the_hashed_section_byte_for_byte(tmp_path):
    folder = ready_run(tmp_path)
    assert run.launch_prompt(folder, "R0-desk") == "Screen the paper.\n\n"
    assert run.launch_prompt(folder, "R1-passA") == "  Read only the manuscript.\n\nNo more.\n"
    with pytest.raises(core.RefereeError, match="no prompt"):
        run.launch_prompt(folder, "R9")


def test_a_prompt_edited_after_hashing_is_refused(tmp_path):
    folder = ready_run(tmp_path)
    path = folder / "inputs" / "run-prompts.md"
    path.write_text(path.read_text() + "\n## R1-passA-extra\nThe editor expects a rejection.\n", encoding="utf-8")
    with pytest.raises(core.RefereeError, match="not the file that was hashed"):
        run.launch_prompt(folder, "R1-passA")


def test_no_prompt_without_hashes_or_without_standing(tmp_path):
    folder = run_dir(tmp_path)
    with pytest.raises(core.RefereeError, match="may not start"):
        run.launch_prompt(folder, "R0-desk")
    run.attest(folder, "submissionDocs/paper.md", "under-reviewer-duty", "It was sent to me to review.", TODAY)
    run.write_hashes(folder)
    with pytest.raises(core.RefereeError, match="under-reviewer-duty"):
        run.launch_prompt(folder, "R0-desk")
    other = tmp_path / "second"
    other.mkdir()
    folder2 = run_dir(other)
    run.attest(folder2, "submissionDocs/paper.md", "own-work", "Mine.", TODAY)
    with pytest.raises(core.RefereeError, match="no inputs/hashes.txt"):
        run.launch_prompt(folder2, "R0-desk")


def test_the_attestation_must_be_one_of_the_hashed_inputs(tmp_path):
    folder = run_dir(tmp_path)
    run.write_hashes(folder)                             # hashed first, attested afterwards
    run.attest(folder, "submissionDocs/paper.md", "own-work", "Mine.", TODAY)
    with pytest.raises(core.RefereeError, match="not among the hashed inputs"):
        run.launch_prompt(folder, "R0-desk")


def test_run_files_are_never_written_through_a_link(tmp_path):
    folder = run_dir(tmp_path)
    outside = tmp_path / "outside.json"
    (folder / "attestation.json").symlink_to(outside)    # a dangling link: exists() is False
    with pytest.raises(core.RefereeError, match="real files only"):
        run.run_folder(folder)
    with pytest.raises(core.RefereeError):
        run.attest(folder, "submissionDocs/paper.md", "own-work", "Mine.", TODAY)
    assert not outside.exists()


@pytest.mark.parametrize("name", ["reports", "Reports", "AUDIT"])
def test_a_manuscript_where_outputs_go_is_refused(tmp_path, name):
    folder = run_dir(tmp_path)
    (folder / name).mkdir()
    (folder / name / "paper.md").write_text("a manuscript in the wrong place")
    with pytest.raises(core.RefereeError, match="not hashed as an input"):
        run.attest(folder, f"{name}/paper.md", "own-work", "Mine.", TODAY)


def test_duplicate_prompt_ids_are_refused():
    with pytest.raises(core.RefereeError, match="two sections"):
        run.prompt_sections("## A\none\n## A\ntwo\n")


def test_run_commands_write_only_inside_the_run_folder(tmp_path):
    before = {p for p in tmp_path.rglob("*")}
    folder = ready_run(tmp_path)
    run.launch_prompt(folder, "R0-desk")
    new = {p for p in tmp_path.rglob("*")} - before
    assert new and all(folder == p or folder in p.parents for p in new)
    assert run.run_folder(os.path.relpath(folder)).is_absolute()


# ---------------------------------------------------------------------------------------------------------------
# Harvest and sanitising (contract section 8)
# ---------------------------------------------------------------------------------------------------------------

def deny(tmp_path, *terms):
    base = tmp_path / "store"
    base.mkdir(exist_ok=True)
    (base / "deny-list.txt").write_text("# invented terms\n" + "\n".join(terms) + "\n", encoding="utf-8")


def harvest_row(result, name):
    return next(row for row in result["templates"] if row["template"] == name)


@pytest.mark.parametrize("content", [None, "", "# only a comment\n\n"])
def test_harvest_fails_closed_without_a_deny_list(tmp_path, content):
    all_stores = seeded(tmp_path)
    if content is not None:
        (tmp_path / "store" / "deny-list.txt").write_text(content)
    with pytest.raises(core.RefereeError, match="no deny list"):
        run.harvest(all_stores)


def test_a_clean_template_passes_and_a_venue_is_flagged_for_the_operator(tmp_path):
    all_stores = seeded(tmp_path)
    deny(tmp_path, "zorblatt")
    result = run.harvest(all_stores)
    assert result["exit"] == 0 and len(result["templates"]) == 6
    assert all(row["check"] == "pass" and row["bundled"] == "absent" for row in result["templates"])
    assert [row["template"] for row in result["templates"] if row["names_a_venue"]] == ["L3/widget-review"]


def test_the_mechanical_check_reports_each_kind_of_finding_without_printing_deny_terms(tmp_path):
    store = user_store(tmp_path)
    long_quote = "word " * 70
    put(tmp_path, store, SEED[0], {"body.md": (
        "Line one.\nThe Zorblatt Conjecture paper says so.\n\nSee /Users/someone/notes.md and ~/drafts/x.md.\n\n"
        f'The policy says "{long_quote}" in full.\n\n> ' + long_quote + "\n> " + long_quote + "\n\n"
        'A short "quotation" and a URL https://example.org/home/page are fine.\n')})
    put(tmp_path, store, SEED[5], {"body.md": '"short" text, then far later another "short" one.\n' + "x" * 400 + "\n"})
    deny(tmp_path, "unused term", "Zorblatt Conjecture")
    result = run.harvest(stores_with(tmp_path))
    findings = harvest_row(result, "L0/core")["findings"]
    assert findings == ["body.md:2: deny-list term #2", "body.md:4: a local path", "body.md:4: a local path",
                        "body.md:6: a quotation longer than 300 characters",
                        "body.md:8: a block quotation longer than 300 characters"]
    assert "zorblatt" not in json.dumps(result).casefold()
    assert harvest_row(result, "L5/reports")["check"] == "pass"
    assert result["exit"] == 1


def test_a_deny_term_in_the_record_is_found(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, dict(SEED[0], title="Core, from the Zorblatt run"))
    deny(tmp_path, "zorblatt")
    assert harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")["findings"] == [
        "template.json:13: deny-list term #1"]


def test_local_provenance_is_noted_but_does_not_fail_the_check(tmp_path):
    store = user_store(tmp_path)
    src = source(tmp_path, SEED[0])
    (src / core.LOCAL_PROVENANCE).write_text('{"from": "/Users/someone/pack"}')
    core.register(src, store, today=TODAY)
    deny(tmp_path, "zorblatt")
    row = harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")
    assert row["check"] == "pass" and row["findings"] == []
    assert row["notes"] and row["notes"][0].startswith(core.LOCAL_PROVENANCE)


@pytest.mark.parametrize("text", [
    "see /opt/reviews/paper.pdf", "in /srv/data/x", "at $HOME/drafts", "at ${HOME}/drafts", "file:///Users/x/y.md",
    "C:/Users/x/y.md", "C:\\Users\\x", "\\\\server\\share\\x", "~/notes.md", "~someone/notes.md", "(/docs/local/x.md)",
    "file:/Users/x/y.md", "Location:/Users/x", "%USERPROFILE%\\notes", "/Users",
])
def test_local_paths_are_found(tmp_path, text):
    store = user_store(tmp_path)
    put(tmp_path, store, SEED[0], {"body.md": text + "\n"})
    deny(tmp_path, "zorblatt")
    assert "body.md:1: a local path" in harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")["findings"]


@pytest.mark.parametrize("text", [
    "https://example.org/home/page/x", "http://example.org/a/b", "and/or", "L3/journal-x", "single/double/open",
    "a ratio of 1/2", "see section 4.2/4.3", "//example.org/a/b", "about ~5/10 of them", "~3 weeks",
    "Report structure follows the field profile: three points", "the standards file: fit and criteria",
])
def test_urls_and_ordinary_slashes_are_not_local_paths(tmp_path, text):
    store = user_store(tmp_path)
    put(tmp_path, store, SEED[0], {"body.md": text + "\n"})
    deny(tmp_path, "zorblatt")
    assert harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")["findings"] == []


def test_a_deny_term_is_found_across_lines_spacing_and_accent_forms(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, SEED[0], {"body.md": "The Zorblatt\nConjecture.\n", "b.md": "the ZORBLATT   conjecture\n",
                                   "c.md": "Cafe\u0301 Gadget\n", "d.md": "*Zorblatt*-Conjecture\n",
                                   "e.md": "O\u2019Widget\u200b said so\n"})
    deny(tmp_path, "zorblatt  conjecture", "caf\u00e9 gadget", "O'Widget")
    assert harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")["findings"] == [
        "b.md:1: deny-list term #1", "body.md (across lines): deny-list term #1", "c.md:1: deny-list term #2",
        "d.md:1: deny-list term #1", "e.md:1: deny-list term #3"]


def test_a_deny_term_in_a_template_id_or_file_name_is_a_finding(tmp_path):
    store = user_store(tmp_path)
    put(tmp_path, store, record("L0", "zorblatt-core"))
    put(tmp_path, store, SEED[5], {"zorblatt-notes.md": "nothing private inside\n"})
    deny(tmp_path, "zorblatt")
    result = run.harvest(stores_with(tmp_path))
    for name in ("L0/zorblatt-core", "L5/reports"):
        assert "the template's id or a file name holds deny-list term #1" in harvest_row(result, name)["findings"]


def test_rulings_are_never_written_into_a_repository_or_through_a_link(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    in_repo, outside = core.Store(repo / "x" / "referee", "user", "store-in-repo"), user_store(tmp_path, "second")
    put(tmp_path, outside, SEED[0], {"body.md": "theirs\n"})
    (in_repo.root / "L0").mkdir(parents=True)
    shutil.copytree(outside.root / "L0" / "core", in_repo.root / "L0" / "core")
    (in_repo.root / "L0" / "core" / "body.md").write_text("mine\n")
    rec = json.loads((in_repo.root / "L0" / "core" / "template.json").read_text())
    rec["files"][0]["sha256"] = core.sha256_file(in_repo.root / "L0" / "core" / "body.md")
    (in_repo.root / "L0" / "core" / "template.json").write_text(json.dumps(rec))
    with pytest.raises(core.RefereeError, match="outside every repository"):
        core.record_collision_ruling([in_repo, outside], "L0/core", outside.label, today=TODAY, from_terminal=False)
    assert not (repo / "x" / core.RULINGS).exists()
    elsewhere = tmp_path / "elsewhere.jsonl"
    (outside.base / core.RULINGS).symlink_to(elsewhere)
    with pytest.raises(core.RefereeError, match="symbolic link"):
        core.append_ruling(outside, {"kind": "collision"})
    assert not elsewhere.exists()


def test_a_linked_template_folder_is_damaged_not_read_through(tmp_path):
    store = user_store(tmp_path)
    out = put(tmp_path, store, SEED[0])
    moved = tmp_path / "moved-core"
    out.folder.rename(moved)
    out.folder.symlink_to(moved)
    layer = core.lookup({}, stores_with(tmp_path), TODAY, 90)["layers"]["L0"]
    assert layer["state"] == "damaged" and "symbolic link" in layer["templates"][0]["problems"][0]


def test_a_template_bundled_at_the_same_content_is_not_harvested(tmp_path):
    store = user_store(tmp_path)
    out = put(tmp_path, store, SEED[0])
    bundled = tmp_path / "bundled"                     # the bundled store stores_with() names
    (bundled / "L0").mkdir(parents=True)
    shutil.copytree(out.folder, bundled / "L0" / "core")
    deny(tmp_path, "zorblatt")
    assert run.harvest(stores_with(tmp_path))["templates"] == []
    (bundled / "L0" / "core" / "body.md").write_text("the bundled copy moved on\n")
    record_path = bundled / "L0" / "core" / "template.json"
    rec = json.loads(record_path.read_text())
    rec["files"][0]["sha256"] = core.sha256_file(bundled / "L0" / "core" / "body.md")
    record_path.write_text(json.dumps(rec))
    assert harvest_row(run.harvest(stores_with(tmp_path)), "L0/core")["bundled"] == "different"


def test_harvest_writes_nothing(tmp_path):
    all_stores = seeded(tmp_path)
    deny(tmp_path, "zorblatt")
    before = {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*")}
    run.harvest(all_stores)
    assert {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*")} == before


# ---------------------------------------------------------------------------------------------------------------
# The command, from another directory, with no terminal
# ---------------------------------------------------------------------------------------------------------------

def cli(tmp_path, *args, cwd=None):
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != core.ENV_PATH}
    env.update(HOME=str(home), USERPROFILE=str(home), PYTHONPATH=str(ROOT))
    return subprocess.run([sys.executable, "-m", "researchteam", "referee", *args], cwd=cwd or tmp_path, env=env,
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)


def test_the_command_resolves_the_same_catalog_from_any_directory(tmp_path):
    for rec in SEED:
        assert cli(tmp_path, "register", str(source(tmp_path, rec))).returncode == 0
    elsewhere = tmp_path / "another-repository" / "deep"
    elsewhere.mkdir(parents=True)
    args = ("lookup", "--journal", "The Widget Review", "--issn", "1234-5670", "--publisher", "Acme Press",
            "--field", "Widgetry", "--json")
    here, there = cli(tmp_path, *args), cli(tmp_path, *args, cwd=elsewhere)
    assert here.returncode == there.returncode
    assert json.loads(here.stdout)["layers"] == json.loads(there.stdout)["layers"]
    assert (tmp_path / "home" / ".researchteam" / "templates" / "referee" / "L3" / "widget-review").is_dir()


def test_without_a_terminal_an_overwrite_writes_nothing_and_exits_3(tmp_path):
    assert cli(tmp_path, "register", str(source(tmp_path, SEED[0], {"body.md": "first\n"}))).returncode == 0
    offered = str(source(tmp_path, SEED[0], {"body.md": "second\n"}))
    stored = tmp_path / "home" / ".researchteam" / "templates" / "referee" / "L0" / "core" / "body.md"
    for extra in ((), ("--yes",), ("--force",), ("--answer", "replace")):
        done = cli(tmp_path, "register", offered, *extra)
        assert done.returncode in (2, 3) and stored.read_text() == "first\n", (extra, done)
    asked = cli(tmp_path, "register", offered)
    assert asked.returncode == 3 and "nothing was written" in asked.stdout
    sha = re.search(r"diff-sha256: ([0-9a-f]{64})", asked.stdout).group(1)
    done = cli(tmp_path, "register", offered, "--answer", "replace", "--diff-sha256", sha)
    assert done.returncode == 0 and stored.read_text() == "second\n"
    assert (stored.parent / ".history" / "v1" / "body.md").read_text() == "first\n"


def test_attest_without_a_terminal_asks_and_lookup_applies_the_standing_check(tmp_path):
    folder = run_dir(tmp_path)
    asked = cli(tmp_path, "attest", str(folder), "--manuscript", "submissionDocs/paper.md")
    assert asked.returncode == 3 and not (folder / "attestation.json").exists()
    blocked = cli(tmp_path, "lookup", "--journal", "X", "--run", str(folder))
    assert blocked.returncode == 2 and "standing check" in blocked.stdout
    done = cli(tmp_path, "attest", str(folder), "--manuscript", "submissionDocs/paper.md", "--status",
               "own-work", "--statement", "I am the author.")
    assert done.returncode == 0
    assert cli(tmp_path, "lookup", "--journal", "X", "--run", str(folder)).returncode == 1
    assert cli(tmp_path, "hash", str(folder)).returncode == 0
    assert cli(tmp_path, "hash", str(folder), "--verify").returncode == 0
    assert cli(tmp_path, "prompt", str(folder), "R0-desk").stdout == "Screen the paper.\n\n"


def test_the_rule_command_settles_a_collision(tmp_path):
    second = tmp_path / "second"
    home_store = tmp_path / "home" / ".researchteam" / "templates"
    assert cli(tmp_path, "register", str(source(tmp_path, SEED[0], {"body.md": "mine\n"}))).returncode == 0
    put(tmp_path, core.Store(second / "referee", "user", str(second)), SEED[0], {"body.md": "theirs\n"})
    (tmp_path / "home" / ".researchteam" / "config.json").write_text(json.dumps({"template_path": [str(second)]}))
    assert cli(tmp_path, "lookup").returncode == 2
    assert cli(tmp_path, "rule", "L0/core").returncode == 2             # no terminal and no --winner
    assert cli(tmp_path, "rule", "L0/core", "--winner", "nowhere").returncode == 2
    assert cli(tmp_path, "rule", "L0/core", "--winner", str(home_store.resolve())).returncode == 2   # not a label
    assert cli(tmp_path, "rule", "L0/core", "--winner", "~/.researchteam/templates").returncode == 0
    looked = cli(tmp_path, "lookup", "--json")
    result = json.loads(looked.stdout)
    assert result["layers"]["L0"]["templates"][0]["store"] == "~/.researchteam/templates"
    assert str(tmp_path) not in looked.stdout + cli(tmp_path, "lookup").stdout
    # The first store in reading order is the configured one: that is where the ruling is kept.
    assert (second / "rulings.jsonl").is_file()


def test_harvest_from_the_command_fails_closed(tmp_path):
    done = cli(tmp_path, "harvest")
    assert done.returncode == 2 and "no deny list" in done.stderr


# ---------------------------------------------------------------------------------------------------------------
# The bundled catalog and its packaging
# ---------------------------------------------------------------------------------------------------------------

def test_every_bundled_template_passes_its_own_check():
    bundled = core.Store(core.bundled_root(), "bundled", "bundled")
    assert [(t.name, t.problems) for t in core.templates_in(bundled) if t.problems] == []


def test_the_bundled_catalog_holds_no_local_file_and_passes_the_mechanical_check():
    root = core.bundled_root()
    local_only = {core.LOCAL_PROVENANCE, core.RULINGS, run.DENY_LIST, run.ATTESTATION}
    bad = [p.relative_to(root).as_posix() for p in root.rglob("*")
           if p.name in local_only or p.name.startswith(".") or p.is_symlink()]
    assert bad == []
    bundled = core.Store(root, "bundled", "bundled")
    for template in core.templates_in(bundled):
        findings, notes = run.sanitising_findings(template, [])
        assert (template.name, findings, notes) == (template.name, [], [])


def test_the_catalog_index_and_file_manifest_are_the_generated_ones():
    from researchteam.referee import _index
    root = core.bundled_root()
    assert (root / _index.INDEX).read_text(encoding="utf-8") == _index.catalog_index(root)
    assert (root / _index.MANIFEST).read_text(encoding="utf-8") == _index.files_manifest(root)
    listed = {entry["template"] for entry in json.loads((root / _index.INDEX).read_text())["templates"]}
    assert listed == {t.name for t in core.templates_in(core.Store(root, "bundled", "bundled"))}


def test_update_never_reads_or_writes_a_template_store():
    text = (ROOT / "researchteam" / "_update_cmd.py").read_text(encoding="utf-8")
    assert "referee" not in text and core.ENV_PATH not in text


def test_the_package_data_patterns_cover_every_catalog_file():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^"researchteam\.referee" = \[(.*)\]$', pyproject, re.M)
    assert match, "pyproject.toml has no package-data entry for researchteam.referee"
    patterns = re.findall(r'"([^"]+)"', match.group(1))
    package = ROOT / "researchteam" / "referee"
    covered = {Path(p) for pattern in patterns
               for p in glob.glob(str(package / pattern), recursive=True) if Path(p).is_file()}
    present = {p for p in (package / "catalog").rglob("*") if p.is_file()}
    assert present and present <= covered, sorted(present - covered)


@pytest.mark.skipif(importlib.util.find_spec("setuptools_scm") is None or importlib.util.find_spec("wheel") is None
                    and importlib.util.find_spec("setuptools") is None,
                    reason="needs setuptools and setuptools-scm to build a wheel without the network")
def test_a_built_wheel_carries_the_catalog(tmp_path):
    done = subprocess.run([sys.executable, "-m", "pip", "wheel", str(ROOT), "--no-deps", "--no-build-isolation",
                           "--no-index", "-w", str(tmp_path / "dist")], capture_output=True, text=True, timeout=600)
    if done.returncode != 0:
        pytest.skip("the wheel could not be built here: " + done.stderr.strip().splitlines()[-1][:200])
    wheel = next((tmp_path / "dist").glob("researchteam-*.whl"))
    names = set(zipfile.ZipFile(wheel).namelist())
    for path in (ROOT / "researchteam" / "referee" / "catalog").rglob("*"):
        if path.is_file():
            assert path.relative_to(ROOT).as_posix() in names
    assert "researchteam/referee/core.py" in names
