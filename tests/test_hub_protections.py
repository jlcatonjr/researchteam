"""The canonical hub's write protections stay in this repository's generated files.

PR #303 adopted agentteams' canonical hub (`.agentteams/`, pinned to the Claude surface). Its projection wrote
write protections for the hub and the agent files into the goose sandbox profile and the Claude hooks example, and
tool limits into the goose `team-builder` recipe. `researchteam update` renders each surface natively and, with the
brief's `write_policy_frameworks` naming only codex, drops all of them (plans/2026-W50/
w50-p10-update-against-canonical-hub.plan.md). The two generators disagree inside agentteams; until that is settled,
a render that removes a protection must fail here instead of landing unnoticed.

These tests read the committed files. They assert nothing when the repository has no hub.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PIN = REPO / ".agentteams" / "pin.json"

pytestmark = pytest.mark.skipif(not PIN.is_file(), reason="this repository has no canonical hub")


def _sandbox_subpaths() -> set[str]:
    text = (REPO / ".goose" / "sandbox.sb").read_text(encoding="utf-8")
    return set(re.findall(r'\(subpath \(string-append \(param "WORKSPACE_ROOT"\) "([^"]+)"\)\)', text))


def _hooks_example() -> dict:
    return json.loads((REPO / ".claude" / "settings.hooks.example.json").read_text(encoding="utf-8"))


def _strings(node) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [s for v in node.values() for s in _strings(v)]
    if isinstance(node, list):
        return [s for v in node for s in _strings(v)]
    return []


def test_the_hub_is_pinned_to_a_surface():
    pin = json.loads(PIN.read_text(encoding="utf-8"))
    assert pin.get("pinned_framework"), "pin.json names no pinned framework"
    assert (REPO / pin.get("canonical_dir", ".agentteams/canonical")).is_dir()


@pytest.mark.parametrize("path", ["/.agentteams", "/.goose/recipes"])
def test_goose_sandbox_keeps_the_hub_and_recipes_write_protected(path):
    assert path in _sandbox_subpaths(), (
        f".goose/sandbox.sb no longer lists {path} as a protected subpath: a render dropped a hub protection "
        "(plan P10). Do not land that render."
    )


@pytest.mark.parametrize("entry", ["Edit(/.agentteams/**)", "Edit(/.claude/agents/**)"])
def test_claude_hooks_example_keeps_the_edit_denials(entry):
    deny = _hooks_example().get("permissions", {}).get("deny", [])
    assert entry in deny, (
        f".claude/settings.hooks.example.json no longer denies {entry}: a render dropped a hub protection (plan P10)."
    )


def test_claude_sandbox_example_keeps_the_hub_in_its_protected_paths():
    sandbox = _hooks_example().get("sandbox", {})
    assert ".agentteams" in _strings(sandbox.get("filesystem", {})), (
        "the sandbox block of .claude/settings.hooks.example.json no longer protects .agentteams (plan P10)."
    )


def test_goose_team_builder_keeps_its_tool_limits():
    text = (REPO / ".goose" / "recipes" / "team-builder.yaml").read_text(encoding="utf-8")
    developer = re.search(r"name: developer\n(?:    .*\n)*?    available_tools: \[([^\]]*)\]", text)
    assert developer, "team-builder.yaml: the developer extension has no available_tools limit (plan P10)."
    assert {t.strip() for t in developer.group(1).split(",")} == {"write", "edit", "shell", "tree"}
    assert re.search(r"name: analyze\n    available_tools: \[__none__\]", text), (
        "team-builder.yaml: the analyze extension is no longer limited to no tools (plan P10)."
    )
    assert 'name: "agentteams_readfs"' in text, "team-builder.yaml: the read-only file extension is gone (plan P10)."
