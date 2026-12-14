"""Every agent surface carries the same roster of agents, apart from listed gaps (issue #61).

Issue #61 asked that the same agent slugs appear on every surface, apart from documented exclusions. Since PR #303
the surfaces are projected from the canonical hub (`.agentteams/canonical/agents/`). These tests read the committed
files and compare each surface's slug set with the hub's:

- the surfaces come from `.agentteams/pin.json` (`frameworks`); a surface added to the pin without a reader here
  fails, so it cannot go unchecked;
- the directory surfaces must equal the hub exactly;
- `AGENTS.md` and the unpinned `.agents/agents/` folder lack some agents today. Each gap is listed below, and the
  test asserts the gap is exactly that list: a new gap fails, and so does a closed one, so the list stays true.

Plan: plans/2026-W50/w50-p6-issue-61-roster-consistency.plan.md (P6.4). Skipped only when the pin is absent.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Callable

import pytest

REPO = Path(__file__).resolve().parents[1]
PIN = REPO / ".agentteams" / "pin.json"

pytestmark = pytest.mark.skipif(not (REPO / ".agentteams").is_dir(), reason="this repository has no canonical hub")

FIX = (
    "Re-render the surface so it matches the hub, or, when the difference is intended, edit the known-gap list "
    "(AGENTS_MD_KNOWN_GAP / DOT_AGENTS_AGENTS_KNOWN_GAP) in tests/test_roster_equality.py in the same pull request."
)

# Files in an agents folder that are not agents. Sub-folders (`references/`, `skills/`) are never read.
NON_AGENT_STEMS = frozenset({"setup-required", "recipe-check.report"})

# Directory surfaces, by the pin's framework name: (folder, file suffix that marks an agent file).
DIRECTORY_SURFACES: dict[str, tuple[str, str]] = {
    "claude": (".claude/agents", ".md"),
    "copilot-vscode": (".github/agents", ".agent.md"),
    "goose": (".goose/recipes", ".yaml"),
    "codex": (".codex/agents", ".toml"),
    "grok": (".grok/agents", ".md"),
}

# Gaps known on 2026-12-11 (plan P6, steps P6.1 and P6.3: a test only, no render, no roster change). When a gap is
# closed or a new one appears, the test fails; update the list in the same pull request that changes the roster.
#
# AGENTS.md (pin framework `agents-md`) lists its roster under "## Agent Team" (orchestrator, governance, domain
# and workstream-expert groups). These hub agents are absent from it. P6.1 found none of them documented as an
# exclusion; the cause lies in the generator and is not settled here (outcome P6.3: test only, no render).
AGENTS_MD_KNOWN_GAP = frozenset(
    {
        "content-enricher",  # in every directory surface, not in the AGENTS.md roster groups
        "interpretation-advisor",  # project agent de-bridged into the hub by PR #303 (CHANGELOG 1.4.1)
        "team-builder",  # the team-building agent; in every directory surface only
        "tool-pandoc",  # tool specialist; in every directory surface only
        "visual-designer",  # in every directory surface only
        "workstream-expert",  # parametric expert; AGENTS.md lists the four named experts instead
    }
)

# `.agents/agents/` is a tracked, generated folder (Google Antigravity interop) that the pin does not list. It was
# last rendered before these agents joined the hub. The sibling `.agents/*.md` files hold the full roster.
DOT_AGENTS_AGENTS_KNOWN_GAP = frozenset(
    {"interpretation-advisor", "team-builder", "tool-pandoc", "visual-designer", "workstream-expert"}
)

# Tracked folders outside the pin: (folder, suffix, known gap). Checked only when the folder exists.
UNPINNED_SURFACES: dict[str, tuple[str, str, frozenset[str]]] = {
    "agents-top (.agents/*.md)": (".agents", ".md", frozenset()),
    "agents-nested (.agents/agents/*.md)": (".agents/agents", ".md", DOT_AGENTS_AGENTS_KNOWN_GAP),
}

_ROSTER_HEADING = re.compile(r"^##\s+Agent Team\s*$", re.MULTILINE)
_NEXT_H2 = re.compile(r"^##\s", re.MULTILINE)
_ROSTER_ITEM = re.compile(r"^\s*[-*+]\s+`?@([A-Za-z0-9][A-Za-z0-9_.-]*?)`?(?:\s|$)", re.MULTILINE)


def normalise(name: str) -> str:
    """One spelling for a slug: lower case, underscores and spaces as hyphens (`tool_pandoc` is `tool-pandoc`)."""
    return re.sub(r"[_\s]+", "-", name.strip().lower())


def folder_slugs(root: Path, folder: str, suffix: str) -> set[str]:
    """Slugs of the agent files directly inside `folder`: the file name without `suffix`, non-agent files dropped."""
    path = root / folder
    if not path.is_dir():
        raise AssertionError(f"surface folder {folder} is missing")
    slugs = set()
    for entry in path.iterdir():
        if not entry.is_file() or not entry.name.endswith(suffix):
            continue
        stem = normalise(entry.name[: -len(suffix)])
        if stem and not stem.startswith((".", "_")) and stem not in NON_AGENT_STEMS:
            slugs.add(stem)
    return slugs


def agents_md_slugs(root: Path) -> set[str]:
    """Slugs of the list items under the `## Agent Team` heading of AGENTS.md, up to the next `##` heading."""
    text = (root / "AGENTS.md").read_text(encoding="utf-8")
    start = _ROSTER_HEADING.search(text)
    if start is None:
        raise AssertionError("AGENTS.md has no '## Agent Team' section to read the roster from")
    end = _NEXT_H2.search(text, start.end())
    section = text[start.end() : end.start() if end else len(text)]
    return {normalise(slug) for slug in _ROSTER_ITEM.findall(section)}


def _directory_reader(folder: str, suffix: str) -> Callable[[Path], set[str]]:
    return lambda root: folder_slugs(root, folder, suffix)


READERS: dict[str, Callable[[Path], set[str]]] = {
    **{name: _directory_reader(folder, suffix) for name, (folder, suffix) in DIRECTORY_SURFACES.items()},
    "agents-md": agents_md_slugs,
}
KNOWN_GAPS: dict[str, frozenset[str]] = {"agents-md": AGENTS_MD_KNOWN_GAP}


def pinned_frameworks(root: Path) -> list[str]:
    pin = json.loads((root / ".agentteams" / "pin.json").read_text(encoding="utf-8"))
    frameworks = pin.get("frameworks")
    if not isinstance(frameworks, list) or not frameworks:
        raise AssertionError(".agentteams/pin.json lists no frameworks")
    if not all(isinstance(name, str) for name in frameworks):
        raise AssertionError(".agentteams/pin.json: a framework name is not a string")
    return list(frameworks)


def canonical_slugs(root: Path) -> set[str]:
    pin = json.loads((root / ".agentteams" / "pin.json").read_text(encoding="utf-8"))
    canonical = pin.get("canonical_dir")
    if not isinstance(canonical, str) or not canonical:
        raise AssertionError(".agentteams/pin.json names no canonical folder")
    return folder_slugs(root, f"{canonical}/agents", ".md")


def pinned_directory_problems(root: Path) -> list[str]:
    """Compare agent FILES per surface for every directory surface listed in `.agentteams/pin.json`."""
    hub = canonical_slugs(root)
    problems: list[str] = []
    if not hub:
        problems.append("the canonical hub holds no agents")
    for name in pinned_frameworks(root):
        if name == "agents-md":
            continue
        reader = READERS.get(name)
        if reader is None:
            problems.append(f"pin lists surface {name!r}, which has no roster reader in this test: add one")
            continue
        problems.extend(_diff_surface(name, hub, reader(root), KNOWN_GAPS.get(name, frozenset())))
    return problems


def agents_md_roster_problems(root: Path) -> list[str]:
    """Compare the `## Agent Team` roster TEXT in root `AGENTS.md` with the hub (separate from file surfaces)."""
    if "agents-md" not in pinned_frameworks(root):
        return []
    hub = canonical_slugs(root)
    return _diff_surface("agents-md", hub, agents_md_slugs(root), AGENTS_MD_KNOWN_GAP)


def unpinned_surface_problems(root: Path) -> list[str]:
    """Track unpinned `.agents/` folders separately; `.agents/agents/` is not in the pin so nothing maintains it."""
    hub = canonical_slugs(root)
    problems: list[str] = []
    for name, (folder, suffix, gap) in UNPINNED_SURFACES.items():
        if (root / folder).is_dir():
            problems.extend(_diff_surface(name, hub, folder_slugs(root, folder, suffix), gap))
        elif gap:
            problems.append(f"{name}: the folder {folder} is gone but its known-gap list is not empty: remove the list")
    return problems


def _diff_surface(name: str, hub: set[str], slugs: set[str], known_gap: frozenset[str]) -> list[str]:
    problems: list[str] = []
    missing = hub - slugs
    extra = slugs - hub
    if extra:
        problems.append(f"{name}: agents not in the canonical hub: {sorted(extra)}")
    if missing - known_gap:
        problems.append(f"{name}: missing agents (a new gap): {sorted(missing - known_gap)}")
    if known_gap - missing:
        problems.append(
            f"{name}: listed gap now closed or no longer in the hub, remove from its known-gap list: "
            f"{sorted(known_gap - missing)}"
        )
    return problems


def roster_problems(root: Path) -> list[str]:
    """Every way the surfaces differ from the hub's roster beyond the listed gaps; empty when all agree."""
    return (
        pinned_directory_problems(root)
        + agents_md_roster_problems(root)
        + unpinned_surface_problems(root)
    )


# --- the committed repository -------------------------------------------------------------------------------


def test_every_pinned_surface_has_a_reader():
    unread = [name for name in pinned_frameworks(REPO) if name not in READERS]
    assert not unread, f"surfaces in .agentteams/pin.json with no roster reader: {unread}"


def test_directory_surfaces_hold_the_same_agents():
    sets = {name: folder_slugs(REPO, folder, suffix) for name, (folder, suffix) in DIRECTORY_SURFACES.items()}
    union = set().union(*sets.values())
    gaps = {name: sorted(union - slugs) for name, slugs in sets.items() if union - slugs}
    assert not gaps, f"agents missing from directory surfaces: {gaps}. {FIX}"


def test_pinned_directory_surfaces_match_hub():
    problems = pinned_directory_problems(REPO)
    assert not problems, "pinned directory surfaces differ from the hub:\n" + "\n".join(problems) + "\n" + FIX


def test_agents_md_roster_text_matches_hub_apart_from_known_gaps():
    problems = agents_md_roster_problems(REPO)
    assert not problems, "AGENTS.md roster text differs from the hub:\n" + "\n".join(problems) + "\n" + FIX


def test_unpinned_dot_agents_folders_apart_from_known_gaps():
    problems = unpinned_surface_problems(REPO)
    assert not problems, "unpinned .agents folders differ from the hub:\n" + "\n".join(problems) + "\n" + FIX


def test_rosters_match_the_hub_apart_from_listed_gaps():
    problems = roster_problems(REPO)
    assert not problems, "agent rosters differ:\n" + "\n".join(problems) + "\n" + FIX


def test_agents_md_roster_is_read():
    # Guards the parser: an empty or tiny roster would make every gap look like a gap of the list.
    assert len(agents_md_slugs(REPO)) >= 10


# --- the check itself, on a copy -----------------------------------------------------------------------------


@pytest.fixture
def copy_root(tmp_path: Path) -> Path:
    """A copy of the pin, the hub's agent files and every surface's roster files (agent files as empty files)."""
    shutil.copy2(PIN, _mkparent(tmp_path / ".agentteams" / "pin.json"))
    shutil.copy2(REPO / "AGENTS.md", tmp_path / "AGENTS.md")
    folders = [(".agentteams/canonical/agents", ".md")] + list(DIRECTORY_SURFACES.values())
    folders += [(folder, suffix) for folder, suffix, _ in UNPINNED_SURFACES.values()]
    for folder, suffix in folders:
        source = REPO / folder
        if not source.is_dir():
            continue
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        for entry in source.iterdir():
            if entry.is_file():
                (tmp_path / folder / entry.name).touch()
    return tmp_path


def _mkparent(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def test_copy_passes(copy_root: Path):
    assert roster_problems(copy_root) == []


def test_fails_when_one_surface_loses_an_agent(copy_root: Path):
    (copy_root / ".codex" / "agents" / "navigator.toml").unlink()
    problems = roster_problems(copy_root)
    assert any(p.startswith("codex:") and "'navigator'" in p and "new gap" in p for p in problems), problems
    with pytest.raises(AssertionError, match="navigator"):
        sets = {n: folder_slugs(copy_root, f, s) for n, (f, s) in DIRECTORY_SURFACES.items()}
        union = set().union(*sets.values())
        assert all(union == s for s in sets.values()), {n: sorted(union - s) for n, s in sets.items()}


def test_fails_when_a_listed_gap_is_closed(copy_root: Path):
    agents_md = copy_root / "AGENTS.md"
    text = agents_md.read_text(encoding="utf-8")
    text = text.replace("### Workstream Experts\n", "### Workstream Experts\n- `@team-builder` — builder\n", 1)
    agents_md.write_text(text, encoding="utf-8")
    problems = roster_problems(copy_root)
    assert any(p.startswith("agents-md:") and "now closed" in p and "'team-builder'" in p for p in problems), problems


def test_fails_when_the_unpinned_folder_gap_is_closed(copy_root: Path):
    (copy_root / ".agents" / "agents" / "tool-pandoc.md").touch()
    problems = roster_problems(copy_root)
    assert any("agents-nested" in p and "'tool-pandoc'" in p for p in problems), problems


def test_fails_when_the_pin_names_a_surface_without_a_reader(copy_root: Path):
    pin_path = copy_root / ".agentteams" / "pin.json"
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    pin["frameworks"].append("new-surface")
    pin_path.write_text(json.dumps(pin), encoding="utf-8")
    assert any("'new-surface'" in p for p in roster_problems(copy_root))


def test_file_name_spellings_are_normalised(copy_root: Path):
    grok = copy_root / ".grok" / "agents"
    (grok / "tool-pandoc.md").rename(grok / "tool_pandoc.md")
    (grok / "SETUP-REQUIRED.md").touch()
    assert "tool-pandoc" in folder_slugs(copy_root, ".grok/agents", ".md")
    assert roster_problems(copy_root) == []
