<!--
SECTION MANIFEST — retrieval-integration.reference.template.md
| section_id                       | designation   | notes                                           |
|----------------------------------|---------------|-------------------------------------------------|
| content                          | FENCED        | Brief-derived retrieval integration reference   |
| project_specific_retrieval_notes | USER-EDITABLE | Project-specific retrieval notes and extensions |
-->

<!-- AGENTTEAMS:BEGIN content v=1 -->
# Retrieval Integration Reference

Project: ResearchTeam

## Retrieval Mode

- Mode: sparse-vector
- Trigger contract version: v1

## Query Entrypoints

- scripts/query_literature_library.py
- bash scripts/claude_researchteam_bridge.sh library-query <project> "<terms>"

## Maintenance Entrypoints

- scripts/build_literature_library.py
- scripts/check_literature_library_integrity.sh

## Source of Truth

- Projects/<project>/references/bibliography.bib
- Projects/<project>/references/library/literature.jsonl
- Projects/<project>/references/library/library-manifest.json

## Freshness

- Staleness SLO (minutes): 60
<!-- AGENTTEAMS:END content -->

## Project-Specific Retrieval Notes

> ⚙️ **USER-EDITABLE** — project-specific retrieval notes, index paths, and extensions. This section lies outside every `AGENTTEAMS` fence and is preserved verbatim across `agentteams --update --merge`. It may extend the rules; it cannot weaken the Constitutional Core, the Invariant Core or the body's gates, and a grant or relaxation in it is a finding.
