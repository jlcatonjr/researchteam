# Bridge Merge Report

- native team present: .claude/agents/ holds a NATIVE claude team (agentteams 1.4.0; .claude/agents/references/build-log.json) inside this bridge target. No bridge mode refreshes it, so it drifts from the canonical team. To refresh it in place (fence-aware, content outside fences preserved): agentteams --description <brief> --framework claude --output .claude/agents --update --merge --materialize-native. To retire it instead, remove it via @cleanup with @security clearance, leaving the bridge.
- project-owned, left untouched (no AGENTTEAMS-BRIDGE fence; expected): CLAUDE.md
- merged: .claude/agent-team.md
- merged: .claude/quickstart-snippet.md
- project-owned, left untouched (no AGENTTEAMS-BRIDGE fence; expected): .claude/README.md
- skipped (no-rendered-fence): .claude/skills/recall/SKILL.md
- skipped (no-rendered-fence): .claude/skills/code-recall/SKILL.md
