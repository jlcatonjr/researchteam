# Plan P10: `researchteam update` against the canonical hub

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** in execution (R20 ruled, guard merged; see the last section); found by
plan P1's render.

## What was found

On 2026-12-11 the owed render of plan P1 was made locally, in a clean worktree at `origin/main` (`a55767b`), on
an unpushed branch, with the toolchain built from `toolchain.lock` (agentteams at `5c2d1ac`), under `@security`'s
CONDITIONAL PASS `render-local:w50-agentteams-1.4.5`. Command: `researchteam update --layer1-only --yes`.

- It changed 110 files and deleted none. 81 of them are outside the volatile generated files (2,906 lines
  added, 531 removed).
- It is close to the render archived on `archive/w50-uncommitted-render-2026-12-09`: on those 81 paths the two
  differ in 7 files. So the uncommitted files found that morning were, in substance, this render.
- **It hit two of the clearance's stop conditions, so nothing was committed:**
  1. *A wider sandbox.* `.goose/sandbox.sb` loses the write-deny entries for `/.agentteams` and
     `/.goose/recipes`. `.claude/settings.hooks.example.json` loses `Edit(/.agentteams/**)` and
     `Edit(/.claude/agents/**)` from its deny list and `.agentteams` from the sandbox's protected paths.
  2. *A widened grant.* `.goose/recipes/team-builder.yaml` loses the `available_tools` limit on its developer
     extension and its read-only file extension.
- It also adds a "Write Policy" section to 23 Codex agents (none on `main`), which matches the brief's
  `write_policy` scoped to Codex, and adds two agents to `AGENTS.md` and `.claude/CLAUDE.md`'s agent list.
- No home path or user name is added.

## What this means, and what is not known

- `main`'s generated files and the output of `researchteam update` under the locked toolchain disagree. The
  dry run's "render is owed" was right about the disagreement, but the render is not safe to land as it is.
- A likely cause, not yet confirmed in code: PR #303 introduced the canonical hub (`.agentteams/`, pinned to
  the Claude surface) and its protections, and the update command renders each surface from the descriptor
  without consulting the hub. `researchteam/_update_cmd.py` mentions the hub in 7 places; what those do has not
  been read.
- **The weekly AgentTeams Autosync runs the same update.** Its next scheduled run is Monday 2026-12-14. If it
  opens a pull request, that pull request may carry the same two regressions. It must not be merged without
  this check.
- Derived repositories update the same way, so the cascade of plan P3 depends on this.

## Approach

*Superseded in part by the third progress entry (2026-12-11): upstream's fixed hub will drop the protections
too, so "project from the hub" alone no longer meets the acceptance below; the fix waits for upstream's answer
to the decoupling request (R21).*

1. Read the update command's hub handling and the hub's own projection command. State which of the two is
   meant to be the generator for each surface after PR #303.
2. Classify each of the 81 changed files: wanted (for example the Codex write-policy sections), regression
   (the two above), or noise.
3. Decide with the operator: fix the update command so it projects from the hub and keeps the hub's
   protections; or keep both paths and make the update preserve those entries; or report upstream if the cause
   is in agentteams.
4. Fix, with tests that fail on the two regressions; `@security` and `@code-hygiene` review; pull request;
   operator's answer; merge. Then re-run the render and land it (plan P1, steps P1.5a and P1.5).
5. Before Monday's autosync: tell the operator what to look for, and check any autosync pull request against
   the stop conditions before it counts as mergeable.

## Acceptance

- A render of `main` with the locked toolchain changes nothing outside the volatile generated files, and
  removes no protection or tool limit.
- A test fails if an update would drop a hub protection or a tool limit.
- The autosync pull request of 2026-12-14, if any, is checked against the stop conditions. (R21: it stays
  unmerged until upstream decouples.)

## Progress, 2026-12-11: the cause (step P10.1, read-only)

- **Two generators read the same brief differently.**
  - PR #303 produced the committed files with agentteams' hub projection. That path turns on control-plane
    protection for every projected surface whenever `write_policy` is `orchestrator-only`. It does not look at
    `write_policy_frameworks`, which here lists only `codex`.
  - `researchteam update` renders each surface natively. That path applies the scoping, so claude and goose get
    no such protection, and the goose `team-builder` recipe loses the tool limits that depend on it.
- **So the "regressions" are protections that were added outside the brief's stated scope.** They are stricter
  than the brief asks for. Removing them is still a loss of protection for the hub and the agent files, and is
  not to happen silently.
- **The Codex change in the render is correct.** PR #303 removed the Write Policy section from 25 Codex agent
  files that the brief says should have it; `main` is missing it today.
- **Whose defect.** The root is in agentteams: its two paths disagree (read in the pinned 1.4.5 source;
  which of the two is intended is inferred from the scoping function's own text, not confirmed upstream). In
  this repository, the update command does not read `.agentteams/pin.json` or the hub at all, and
  `docs/agentteams-update-policy.md` still says the hub is "not adopted".
- **The weekly autosync** stops early under a release-locked toolchain unless a newer verified release exists on
  the pinned line or the run is forced. When it does run, it uses the same update. (The mode switch in the gate
  script was read but not traced end to end.)

**Options for the operator (R20):**

1. *Upstream.* Report the disagreement to agentteams so the hub path applies the scoping; decide here whether
   claude belongs in `write_policy_frameworks`. Needs a release and a pin move. Until then nothing is rendered
   here.
2. *Make the update honour the hub.* When the pin file exists, `researchteam update` runs the hub's projection
   instead of native per-surface merges; fix the stale policy text. A larger change, and it inherits the loss
   of the Codex sections unless option 1 also lands.
3. *Stopgap in the brief.* Add `claude` to `write_policy_frameworks`, so a native render keeps the Claude-side
   protections. It turns on the orchestrator-only pilot for Claude, which changes how agents here work; goose
   stays unprotected because the switch is refused there.

In every case: a test that fails when a render drops the `.agentteams` write protections or a recipe's tool
limit, and the report upstream as information.

## Progress, 2026-12-11, later

- **R20 ruled: "Report upstream, guard here".** P10.3 is done.
- **Report sent** to infrastructureManagement for agentteams (`20261211T173252Z-96564ac3`), as information.
- **Guard merged** (PR #307, `10cdfb7`): `tests/test_hub_protections.py` fails if the goose sandbox profile, the
  Claude hooks example or the goose `team-builder` recipe loses a protection, or if `.agentteams/` loses its
  pin. Seven tests pass on `main`; six fail against the stopped render. `docs/agentteams-update-policy.md` no
  longer says the hub is not adopted; its reviewer-gate item 6 carries the rule.
- **Owed here:** P10.2 (classify the 81 files); the fix itself, which waits for agentteams' answer on which
  reading is intended; widening reviewer-gate item 1; the parser and coverage follow-ups named in the metaplan.
- **R3 depends on this plan:** derived repositories were advised to wait for the fix before adopting the hub.

## Progress, 2026-12-11, third entry: upstream's answer, the classification and ruling R21

- **agentteams answered** (bus `20261211T183316Z-39a09b18`, triage at its v1.5.1): the native render's reading is
  the intended one; the hub projection ignoring `write_policy_frameworks` is a confirmed defect, still present
  in 1.5.1; it plans a fix in the projection and a parity test, and asks that the guard stay until then. So
  option 1 of this plan ("upstream fixes the projection") will REMOVE the protections on Claude and goose for
  this brief, not keep them.
- **Ruling R21 (operator, picker): "Keep them; ask upstream to decouple".** The request went to agentteams
  (`20261211T184940Z-4b5fe4c2`): let a project keep control-plane write protection of the hub and agent folders
  without turning the orchestrator-only pilot on for those surfaces. Until that exists no render that drops
  them lands, the guard stays, and autosync pull requests stay unmerged.
- **P10.2, classification of the stopped render** (110 modified files; 28 volatile; 82 others, one more than
  first counted):

  | Class | Where | What |
  |---|---|---|
  | Wanted | `.github/agents` (32 files), its graphs (3) | `handoffs:` restored in the front matter; graphs redrawn |
  | Wanted | `.codex/agents` (32) | real handoff lists replace "declares no handoffs" |
  | Wanted | `.claude/CLAUDE.md`, `AGENTS.md`, `runtime-handoffs.json` | two agents added to the roster; their handoffs |
  | Wanted | three coord-hook examples, `_build-description.json` | `--dir` argument; `team_id` |
  | Wanted | `.codex`, `.goose` (about 8) | reference paths point to the surface's own folder |
  | Policy | `.codex/agents` (33; 23 with a new section) | role gate (tools narrowed to read and search) and the Write Policy section: correct under the native reading; `main` lacks them since PR #303 |
  | Policy | `.goose/sandbox.sb`, `.claude/settings.hooks.example.json`, `.goose/recipes/team-builder.yaml` | the protections of ruling R21: do not land |
  | Defect | `.goose/recipes/orchestrator.yaml` | the `tool_pandoc` sub-recipe is dropped though its recipe exists |
  | Defect | `.codex/agents/security.toml` | a list of guarded agent-file globs is rewritten to a `.codex` path that does not exist |

  Not determined: whether every removed hunk in four goose recipes lies inside a generator fence; why the goose
  navigator text points to a `project-map.md` that does not exist. Both defects were reported upstream in the
  same message.
- **What follows for the steps:** P10.4 onward (the fix here) cannot be "make the update command project from
  the hub" alone, because the fixed hub will drop the protections too. The fix waits for upstream's answer to
  the decoupling request. A partial landing of the wanted groups by hand is not planned: generated files are
  not hand-edited. P1.5 and the pin (P3.8a) stay blocked on this.

## Progress, 2026-12-11, fourth entry: upstream accepted the decoupling

agentteams answered the request (bus `20261211T191457Z-40187123`, at its v1.5.1): it will decouple control-plane
write protection from `write_policy_frameworks`, through an explicit brief setting or a default when a hub is
pinned, so that both the hub projection and the native render keep the protections of `.agentteams`,
`.goose/recipes`, `.claude/agents` and the goose `team-builder` recipe without the pilot. It confirmed both
render defects in 1.5.1 and gave their causes (goose sub-recipes built only from the roster; a blanket path
replacement in the Codex generator). All three are tracked there for one change; it asks that the guard stay
until they land. No release or date was named. The fix here (P10.4) stays blocked until that release exists.
Since the triage was at 1.5.1, the fix may ship only on the 1.5 line: the order question between P10.7 and the
pin (P3.8a) and ruling R4 then go to the operator together.
