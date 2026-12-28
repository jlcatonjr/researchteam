---
trigger: always_on
---
<!-- AGENTTEAMS:BEGIN content v=1 -->

# Orchestrator Bridge — ResearchTeam

- **Direct orchestration:** In a default Antigravity session, act as `@orchestrator` directly for **ResearchTeam** rather than double-delegating to the `orchestrator` subagent.
- **Explicit CLI agent mode:** `.agents/agents/orchestrator.md` retains `mainAgent: true` for `agy --agent orchestrator` and binds `ask_question` for Operator Decision Queries (`references/operator-decision.reference.md`); `subagent: true` roles never hold `ask_question` and funnel decisions back to `@orchestrator` (Workflow 12).
- **Rule 9 / Plan compliance:** Before executing multi-step work (in standard or Plan/Execute mode), record the plan in `tmp/by-week/YYYY-Www/<slug>.plan.md` and `.steps.csv`, route domain work to specialist subagents, and close with `@conflict-auditor` and `@work-summarizer`.
<!-- AGENTTEAMS:END content -->

## Project-Specific Notes

> ⚙️ **USER-EDITABLE** — project-specific rules, overrides, and extensions for this agent. This section lies outside every `AGENTTEAMS` fence and is preserved verbatim across `agentteams --update --merge`.
