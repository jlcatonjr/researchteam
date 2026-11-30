# Guides

The protocols and policies live in the repository's `docs/` folder, which `researchteam update` syncs into every
derived repo. They are linked here at `main` rather than copied, so there is one source for each.

## Research protocols

| Guide | Use it when |
|---|---|
| [2-Fold Citation & Claim Audit](https://github.com/jlcatonjr/researchteam/blob/main/docs/citation-claim-audit-protocol.md) | Before compiling any cited deliverable. Run `citation-audit` first (the mechanical layer), then the doubled semantic audit. Unresolved findings block compilation |
| [Historical Context](https://github.com/jlcatonjr/researchteam/blob/main/docs/historical-context-protocol.md) | Placing every load-bearing source in its own time: date, place, audience, text version, anachronism guarded both ways. Run `history-check` before compiling |
| [Term Register and Index](https://github.com/jlcatonjr/researchteam/blob/main/docs/term-index-protocol.md) | Defining a project's terms as coded definitions, indexing every occurrence, and keeping the index in sync. Run `term-check` before compiling |
| [Referee Simulation](https://github.com/jlcatonjr/researchteam/blob/main/docs/referee-simulation-protocol.md) | Simulating the peer review of an author's own manuscript against one journal's standards. Draft: the commands are not written yet. The output is a simulation and is never submitted as a referee's report |
| [Concept Map](https://github.com/jlcatonjr/researchteam/blob/main/docs/concept-map-protocol.md) | Drawing a map of a debate (who affirms or denies which claim), auditing it in two independent rounds, and publishing it. A clean build means well-formed, not true |
| [Literature Library](https://github.com/jlcatonjr/researchteam/blob/main/docs/literature-library-protocol.md) | Building and querying the per-project literature library, and its honest ceiling |
| [Retrieval Surfaces](https://github.com/jlcatonjr/researchteam/blob/main/docs/retrieval-surfaces.md) | Which navigation surfaces an agent may reach, and why none of them is evidence |
| [On-the-Fly Retrieval](https://github.com/jlcatonjr/researchteam/blob/main/docs/on-the-fly-retrieval-profile.md) | The optional web-grounded profile (not the corpus of record) |
| [News as Perspective](https://github.com/jlcatonjr/researchteam/blob/main/docs/news-perspective-protocol.md) | Using news as an interpretive overlay on on-the-fly retrieval |

## Framework and operations

| Guide | Covers |
|---|---|
| [Framework & CLI reference](https://github.com/jlcatonjr/researchteam/blob/main/docs/researchteam-framework.md) | The two-layer update model, `brief.json` fields, frozen surfaces, the drift report, derived-repo CI |
| [AgentTeams Update Policy](https://github.com/jlcatonjr/researchteam/blob/main/docs/agentteams-update-policy.md) | Update and merge safety rules |
| [Agent Infrastructure Authority Map](https://github.com/jlcatonjr/researchteam/blob/main/docs/agent-infrastructure-authority.md) | Which paths each layer owns; recovery |
| [Claude Interface Bridge](https://github.com/jlcatonjr/researchteam/blob/main/docs/claude-interface-bridge.md) | Working in a researchteam repo from Claude |
| [Release Policy](https://github.com/jlcatonjr/researchteam/blob/main/docs/release-policy.md) | Signed tags, release lines, pinning |
| [Contributing](https://github.com/jlcatonjr/researchteam/blob/main/docs/CONTRIBUTING.md) | Branches, releases and contributions; verified installs |
