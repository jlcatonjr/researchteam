# Plan P6: issue #61, one agent roster on every surface

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** planned.

## What was found

- Issue #61 (2026-10-16): native surfaces were rendered with a repository scan and the Copilot surface from
  the descriptor alone, so rosters could differ. Acceptance: the same agent slugs on every surface, apart from
  documented exclusions.
- Since PR #303 the surfaces are projected from one canonical hub pinned to the Claude surface. That may have
  removed the cause, but nobody has checked the acceptance test since.
- `references/agent-surface-matrix.md` on `main` reports gaps for 5 of 36 agents. The work summary of
  2026-11-29 also notes that the orchestrators on three surfaces do not name the new agents.
- The uncommitted render of 2026-12-09 (plan P1) adds two agents to `AGENTS.md` and a sixth gap
  (`bridge-orchestrator`, Goose only).

## Approach

1. After P1, on clean `main`: compute the slug set per surface and compare. List each gap as documented
   exclusion, defect in this repository, or defect upstream.
2. Read `_run_agentteams` in the CLI: does the scan difference of issue #61 still exist in code, or did the
   hub make it unreachable?
3. Three outcomes:
   - rosters match and the code path is gone: close the issue with the evidence, and add a test that fails
     when the slug sets differ;
   - rosters differ because of this repository's brief or CLI: fix here. Either direction adds or removes
     agents and can delete files, so the render is reviewed and `@security` clears it first (issue #61 says
     so);
   - rosters differ because of the generator: report upstream as information and record the exclusion.
4. The orchestrator files that do not name new agents are generated. If the cause is upstream, it is
   reported, not hand-edited.

## Acceptance

- A test asserts equal slug sets across `.github/agents`, `.claude/agents`, `.goose/recipes` and
  `.codex/agents`, with an explicit exclusion list.
- Issue #61 is closed, or narrowed to what remains with an owner.

## Risks

- A fix that changes the scan rule changes derived repositories' rosters at their next update. It needs a
  release note and belongs in a minor release.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **Six surfaces, not four.** `.agentteams/pin.json` lists `claude`, `copilot-vscode`, `goose`, `codex`, `grok`
  and `agents-md`. The check and the test cover all six. The issue's acceptance names four because it predates
  the others; the plan's acceptance is widened to match.
- **Clearance comes before a render, not after it.** The first draft rendered in one step and had `@security`
  review it in the next. Now the test is its own step without a render (P6.4). A local fix that changes
  rosters is cleared first (P6.5), then rendered (P6.6), and only after the agentteams pin is merged, so that
  two renders are never open together.
- **The operator is asked** before any fix that adds or removes agents (P6.3).
- **The read-only checks read `origin/main`**, not the working tree, so they do not wait for P1.
- **Plan P2's step H adds agents later.** It updates this test's list in the same pull request.
- **Acceptance, corrected.** The test asserts equal slug sets on all six surfaces.
- **Second round.** A roster fix after the pin has its own audit and merge rows (P6.6a, P6.6b). If the 1.5 line
  is not opened, the pin step counts as satisfied and the fix may render.

## Progress, 2026-12-11

- **P6.1 and P6.2 done** (read-only, `@navigator`).
  - The five directory surfaces hold the same 36 agents. `AGENTS.md` lists 30: it lacks
    `interpretation-advisor`, `visual-designer`, `team-builder`, `tool-pandoc`, `workstream-expert` and
    `content-enricher`. `.agents/agents/` (antigravity, not in the pin file) holds 31 and lacks the first five.
    None of these is documented as an exclusion.
  - The asymmetry the issue describes is still in the update command. This repository avoids its effect only
    because its brief declares both fields the scan would infer.
  - The agent lists inside the surfaces' build logs (30 or 32 agents) do not match the 36 files. The cause was
    not determined.
- **Outcome the evidence supports (P6.3, not yet decided):** the issue cannot be closed. Add the roster test
  over the five directory surfaces, with `AGENTS.md` and antigravity checked against a named exclusion list;
  narrow the issue to the `AGENTS.md`, antigravity and build-log gaps; report those upstream as information.
  No roster fix in this repository is indicated, so no operator ruling on adding or removing agents is needed
  yet.
