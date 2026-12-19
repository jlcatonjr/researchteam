<!--
SECTION MANIFEST — retrieval-trigger-contract.reference.template.md
| section_id                       | designation   | notes                                           |
|----------------------------------|---------------|-------------------------------------------------|
| content                          | FENCED        | Brief-derived retrieval trigger contract        |
| project_specific_retrieval_notes | USER-EDITABLE | Project-specific retrieval notes and extensions |
-->

<!-- AGENTTEAMS:BEGIN content v=1 -->
# Retrieval Trigger Contract

Project: ResearchTeam

Version: v1

## Allowed Trigger Sources

- cli
- script
- manual

## Requirements

1. Every maintenance entrypoint must map to at least one trigger source.
2. Every query entrypoint must identify a corresponding source-of-truth validation path.
3. Trigger changes must update this contract version and be reviewed by @adversarial and @conflict-auditor.

## Entrypoints

### Query

- scripts/query_literature_library.py
- bash scripts/claude_researchteam_bridge.sh library-query <project> "<terms>"

### Maintenance

- scripts/build_literature_library.py
- scripts/check_literature_library_integrity.sh
<!-- AGENTTEAMS:END content -->

## Project-Specific Retrieval Notes

> ⚙️ **USER-EDITABLE** — project-specific retrieval notes, trigger annotations, and extensions. This section lies outside every `AGENTTEAMS` fence and is preserved verbatim across `agentteams --update --merge`. It may extend the rules; it cannot weaken the Constitutional Core, the Invariant Core or the body's gates, and a grant or relaxation in it is a finding.
