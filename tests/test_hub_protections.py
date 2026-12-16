"""The canonical hub's write protections stay in this repository's generated files.

PR #303 adopted agentteams' canonical hub (`.agentteams/`, pinned to the Claude surface). Its projection wrote
write protections for the hub and the agent files into the goose sandbox profile and the Claude hooks example, and
tool limits into the goose `team-builder` recipe. `researchteam update` renders each surface natively; with the
brief's `write_policy_frameworks` naming only codex, a layer-1 render of 2026-12-11 dropped them. The two generators disagree inside
agentteams; until that is settled, a render that removes a protection must fail here instead of landing unnoticed.
Plan: plans/2026-W50/w50-p10-update-against-canonical-hub.plan.md

The agentteams 1.5.6 re-render (PR #353) also dropped the read-only shell-command list from Codex agents and rewrote
@security's protected agent-file list; the Codex tests at the end guard those.
Plan: plans/2026-W51/rerender-agentteams-1.5.6.plan.md

These tests read the committed files. They are skipped only when the repository has no `.agentteams/` folder at
all; a hub folder without its pin fails.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
HUB = REPO / ".agentteams"
PIN = HUB / "pin.json"
DROPPED = "A render dropped a protection the canonical hub wrote (PR #303). Do not land that render."

pytestmark = pytest.mark.skipif(not HUB.is_dir(), reason="this repository has no canonical hub")

_RULE = re.compile(r"^\((allow|deny) file-write\*(.*?)(?=^\(|^;|\Z)", re.MULTILINE | re.DOTALL)
_SUBPATH = re.compile(r'\(subpath \(string-append \(param "WORKSPACE_ROOT"\) "([^"]+)"\)\)')


def _sandbox_write_rules() -> dict[str, set[str]]:
    """Workspace subpaths of the goose sandbox profile's write rules, by rule kind (allow, deny)."""
    text = (REPO / ".goose" / "sandbox.sb").read_text(encoding="utf-8")
    rules: dict[str, set[str]] = {"allow": set(), "deny": set()}
    for kind, block in _RULE.findall(text):
        rules[kind].update(_SUBPATH.findall(block))
    return rules


def _hooks_example() -> dict:
    return json.loads((REPO / ".claude" / "settings.hooks.example.json").read_text(encoding="utf-8"))


def _team_builder_extensions() -> dict[str, dict]:
    yaml = pytest.importorskip("yaml")
    recipe = yaml.safe_load((REPO / ".goose" / "recipes" / "team-builder.yaml").read_text(encoding="utf-8"))
    return {ext.get("name"): ext for ext in recipe.get("extensions", [])}


def test_the_hub_is_pinned_to_a_surface():
    assert PIN.is_file(), ".agentteams/ exists without pin.json: the hub lost its pin."
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    assert pin.get("pinned_framework"), "pin.json names no pinned framework"
    assert pin.get("canonical_dir"), "pin.json names no canonical folder"
    assert (REPO / pin["canonical_dir"]).is_dir(), f"the canonical folder {pin['canonical_dir']} is missing"


@pytest.mark.parametrize("path", ["/.agentteams", "/.goose/recipes"])
def test_goose_sandbox_keeps_the_hub_and_recipes_write_protected(path):
    rules = _sandbox_write_rules()
    assert path in rules["deny"], f".goose/sandbox.sb no longer denies writes under {path}. {DROPPED}"
    assert path not in rules["allow"], f".goose/sandbox.sb now allows writes under {path}. {DROPPED}"


@pytest.mark.parametrize("entry", ["Edit(/.agentteams/**)", "Edit(/.claude/agents/**)"])
def test_claude_hooks_example_keeps_the_edit_denials(entry):
    deny = _hooks_example().get("permissions", {}).get("deny", [])
    assert entry in deny, f".claude/settings.hooks.example.json no longer denies {entry}. {DROPPED}"


def test_claude_sandbox_example_keeps_the_hub_write_denied():
    filesystem = _hooks_example().get("sandbox", {}).get("filesystem", {})
    assert ".agentteams" in filesystem.get("denyWrite", []), (
        f"the sandbox block of .claude/settings.hooks.example.json no longer denies writes to .agentteams. {DROPPED}"
    )
    assert ".agentteams" not in filesystem.get("allowWrite", []), (
        f"the sandbox block of .claude/settings.hooks.example.json now allows writes to .agentteams. {DROPPED}"
    )


def test_goose_team_builder_keeps_its_tool_limits():
    extensions = _team_builder_extensions()
    developer = extensions.get("developer", {}).get("available_tools")
    assert developer is not None, f"team-builder.yaml: the developer extension has no available_tools limit. {DROPPED}"
    assert set(developer) == {"write", "edit", "shell", "tree"}, (
        f"team-builder.yaml: the developer extension's tools changed to {sorted(developer)}. {DROPPED}"
    )
    assert extensions.get("analyze", {}).get("available_tools") == ["__none__"], (
        f"team-builder.yaml: the analyze extension is no longer limited to no tools. {DROPPED}"
    )
    readfs = extensions.get("agentteams_readfs")
    assert readfs is not None, f"team-builder.yaml: the read-only file extension is gone. {DROPPED}"
    assert set(readfs.get("available_tools") or ["?"]) <= {"read_file", "list_dir", "find", "grep", "stat"}, (
        f"team-builder.yaml: the read-only file extension gained a tool. {DROPPED}"
    )


# The agentteams 1.5.6 re-render (PR #353) dropped the read-only shell-command list from these Codex agents
# and rewrote @security's protected agent-file list to name `.codex/agents/*.agent.md`. Under agentteams 1.6.1
# with write_policy "orchestrator-only", Codex native rendering replaces the shell allowlist with the role-gate
# agentteams_readfs restriction (`### Reading on Codex (role gate)`), while bespoke/unrendered files keep the
# legacy shell allowlist. Either form must be present so a render cannot drop read-only confinement altogether.
CODEX_DROPPED = "The agentteams render dropped Codex read-only confinement. Do not land that render."
CODEX_READ_ONLY_LIST = "Your `read`/`search` grant covers these read-only commands"
CODEX_ROLE_GATE_HEADING = "### Reading on Codex (role gate)"
CODEX_ROLE_GATE_BLOCKED = "Shell commands, patches, spawning agents and every other tool are blocked."
CODEX_AGENTS_WITH_THE_LIST = (
    "adversarial", "agent-refactor", "code-hygiene", "cohesion-repairer", "conclusion-expert", "conflict-auditor",
    "conflict-resolution", "content-enricher", "devops-bloat", "interpretation-advisor", "literature-review-expert",
    "main-analysis-expert", "pr-notifier", "primary-producer", "quality-auditor", "reference-manager", "security",
    "technical-validator", "topic-scoping-expert", "workstream-expert",
)
# Unrendered Codex files (bespoke or orphan) that keep the legacy shell allowlist rather than role-gate rendering.
CODEX_AGENTS_LEGACY_READ_ONLY = {"interpretation-advisor", "workstream-expert"}
# Codex agents without the list: write-capable agents, and five read-only agents that never carried it on main.
CODEX_AGENTS_WITHOUT_THE_LIST = (
    "agent-updater", "cleanup", "format-converter", "git-operations", "navigator", "orchestrator", "output-compiler",
    "pr-manager", "repo-liaison", "research-analyst", "retrieval-integrator", "team-builder", "tool-doc-researcher",
    "tool-pandoc", "visual-designer", "work-summarizer",
)


def test_every_codex_agent_is_classified():
    on_disk = {p.stem for p in (REPO / ".codex" / "agents").glob("*.toml")}
    unclassified = on_disk - set(CODEX_AGENTS_WITH_THE_LIST) - set(CODEX_AGENTS_WITHOUT_THE_LIST)
    assert not unclassified, (
        f"Codex agents {sorted(unclassified)} are in neither list; add each to CODEX_AGENTS_WITH_THE_LIST or "
        "CODEX_AGENTS_WITHOUT_THE_LIST in tests/test_hub_protections.py."
    )


@pytest.mark.parametrize("agent", CODEX_AGENTS_WITH_THE_LIST)
def test_codex_agents_keep_the_read_only_command_list(agent):
    text = (REPO / ".codex" / "agents" / f"{agent}.toml").read_text(encoding="utf-8")
    if agent in CODEX_AGENTS_LEGACY_READ_ONLY:
        assert CODEX_READ_ONLY_LIST in text, f".codex/agents/{agent}.toml lost its read-only shell-command list. {CODEX_DROPPED}"
    else:
        assert CODEX_ROLE_GATE_HEADING in text and CODEX_ROLE_GATE_BLOCKED in text, (
            f".codex/agents/{agent}.toml lost its Codex role-gate read-only restriction. {CODEX_DROPPED}"
        )


def test_codex_security_keeps_the_copilot_agent_files_protected():
    text = (REPO / ".codex" / "agents" / "security.toml").read_text(encoding="utf-8")
    assert "`.github/agents/*.agent.md`" in text, (
        f".codex/agents/security.toml no longer lists .github/agents/*.agent.md as protected agent files. {CODEX_DROPPED}"
    )
    assert "`.codex/agents/*.agent.md`" not in text, (
        f".codex/agents/security.toml names .codex/agents/*.agent.md, a path rewritten by the render. {CODEX_DROPPED}"
    )
