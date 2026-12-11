# Plan P1: the uncommitted working tree and the missing December records

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** planned.

## What was found

- The main checkout is on `fix/pr-303-advisor-notes`, which merged as part of PR #303. It is 8 commits behind
  `origin/main` and 0 ahead.
- It holds 111 modified files that are not committed. They are generated agent files on four surfaces
  (`.github/agents`, `.claude/agents`, `.codex/agents`, `.goose/recipes`) plus `AGENTS.md`, `brief.json`,
  `.vscode/tasks.json` and `references/agent-surface-matrix.md`.
  - The build log in the working tree is dated 2026-12-09 17:49 UTC, after the last commit of PR #303.
  - The render adds a "Write Policy: Return Proposals, Never Write" section to the agents. `main` has
    `write_policy: "orchestrator-only"` in `brief.json` but no such section in its agent files.
  - It adds `@visual-designer` and `@interpretation-advisor` to `AGENTS.md`, and a `bridge-orchestrator` row
    to the surface matrix.
  - Its `toolchain.lock` still names agentteams `v1.4.0`; `main` names `v1.4.5`.
- Untracked: `plans/2026-W50/`, `references/cross-orchestrator-requests/` (two files), `references/bridges/`
  (dated June), `.goose/recipes/bridge-orchestrator.yaml`, `.mcp.json` and `.github/hooks/`. The last two carry
  a home-directory path (Rule S-8) and are not ignored.
- Records missing from tracked paths (Rule 10, PS-1):
  - no daily work summary after 2026-11-30, although PRs #302 to #305 merged and `v1.4.0`, `v1.4.1` and
    `v1.4.2` were tagged between 2026-12-06 and 2026-12-10;
  - no tracked plan for those three releases or for PR #303;
  - release notes exist for `v1.4.0` only.

## Not known yet

Whether the uncommitted render is work that still has to land, or a by-product of a run that was superseded by
PRs #304 and #305. Step 2 settles it by comparing against a fresh render, not by reading the diff.

## Approach

1. Preserve first. Push the working tree as it stands to `archive/w50-uncommitted-render-2026-12-09` (PS-1:
   superseded work goes to an archive branch, never to a stash). `.mcp.json` and `.github/hooks/` are left out
   of that commit because of their machine paths.
2. Compare. In a new worktree at `origin/main`, with the toolchain pinned in `toolchain.lock`, run
   `researchteam update --dry-run`. Three outcomes:
   - the dry run reports no change: `main` is consistent, and the archived render is superseded;
   - the dry run proposes the write-policy sections: `main` is behind its own brief, and a render PR is owed;
   - the dry run fails: report and stop.
3. If a render PR is owed, it is made from the fresh render on `main`, not from the archived files.
   `@security` PASS names `.github/agents/`; `@code-hygiene` and `@conflict-auditor` review; operator's live
   answer naming the PR and head.
4. Records PR: commit `plans/2026-W50/`, the two cross-orchestrator files unchanged (the reply's hash was
   relayed to its recipient), and work summaries for 2026-12-06, 12-08, 12-09, 12-10 and 12-11 written from
   git history and the PR texts. Where the evidence does not show who decided something, the summary says so.
5. Ignore rules: add `.mcp.json` and `.github/hooks/` to `.gitignore` if the fresh render also writes them with
   machine paths. If agentteams is meant to write them without such paths, report it upstream as information.
6. Leave `references/bridges/` and `bridge-orchestrator.yaml` for the operator's decision (keep, archive, or
   delete under S-4). The de-bridging of PR #303 suggests they are obsolete, but that is an inference.
7. Switch the main checkout to `main` only after step 1 is pushed and verified.

## Revision after the audits of 2026-12-11

Where this section and the approach above differ, this section and the steps CSV govern.

- **The archive commit holds the modified tracked files only.** The first draft committed "the working tree as
  it stands", which would have taken in the untracked plan files and request files and published them on a
  branch that can never be deleted. Untracked files now stay on disk, untouched, through the branch switch.
- **The modified set is wider than first listed.** It also includes `.claude/CLAUDE.md`,
  `.claude/settings.hooks.example.json`, `.github/copilot-instructions.md` and `.goose/sandbox.sb`. A render
  pull request's `@security` PASS names every PS-2 path the fresh render touches, not only `.github/agents/`.
- **The dry run uses the locked toolchain, built in the worktree.** The user-level tool install is 1.5.0; a dry
  run under it would report changes that the 1.4.5 pin does not owe. The report records which version ran.
- **`brief.json` is not a hidden cause.** The working tree's brief differs from `main`'s only in where
  `team_id` sits in the file.
- **The request and reply files get the operator's review before they are published** (PS-1). The request
  lists 16 local repository paths and names private repositories. The S-8 scan covers every file in the
  records commit, not only `plans/`.
- **The reply file's bytes stay as they are**, but its content over-commits (see plan P2). The correction is a
  new notice, planned in P2 (step S0).
- **Release notes for `v1.4.1` and `v1.4.2`** are written (step P1.6a). The first draft named the gap and had
  no step for it.
- **The records pull request waits for ruling R2** (where plans live), so that the files are committed once, in
  the right folder.
- **`references/bridges/` and `bridge-orchestrator.yaml`** stay untracked until the operator rules (P1.8). The
  first draft's recommendation to archive them "with the render" came after the archive commit and could not
  have been carried out.
- **Before each merge question** the session checks that no other session or worktree uses the head branch,
  because GitHub deletes it at the merge (PS-2).

## Acceptance

- `git status` on the main checkout is clean and on `main`.
- The archive branch holds every modified file, verified by tree comparison before the checkout is switched.
- `researchteam update --dry-run` on `main` reports no change, or a render PR is merged.
- Work summaries exist for each day with merges since 2026-11-30.

## Risks

- A render PR touches `.github/agents/` on every surface: PS-2 needs a `@security` PASS naming the paths.
- The archive push is a new branch under `archive/**`, which the ruleset protects from deletion. That is
  intended, but it is permanent.
- Retroactive summaries can overstate. They cite commits and PR text only.

## Second revision, 2026-12-11 (security review, second audit round, ruling R1)

This section and the steps CSV govern over everything above.

- **Ruling R1 (operator, picker): "Archive, then settle main".**
- **`@security` on the archive list: CONDITIONAL PASS** (`archive-push:w50-uncommitted-render-2026-12-09`). No
  secrets and no machine paths beyond generic install prefixes. Two conditions:
  - four `memory-index.json` files (one per surface) embed text of the untracked cascade request, which names
    local repository paths. The operator reviews that text, or the four files are left out (ruling R13, step
    P1.1a). Index text from tracked sources is already on `main`; only this request's text is new.
  - the staged set must equal the cleared list.
- **How the archive commit is made** (P1.2): confirm the status holds only modified and untracked entries;
  create the branch at the current head; stage only the cleared paths; compare the staged list with the cleared
  list; commit; push without force; compare the pushed tree with the files. Nothing is committed on the
  current branch.
- **`references/bridges/` is input, not a leftover.** The update command refreshes a bridge for each folder
  under it, so an update run in the main checkout rewrites agent files and `AGENTS.md`. That is the likely
  cause of the 111-file render; it is not proven. So:
  - the dry run is made twice in a clean worktree, without and with a copy of that folder (P1.3);
  - ruling R9 is asked with that evidence (P1.8), before any render;
  - no update or render is run in the main checkout while the folder is there. Renders use clean worktrees.
- **What "no change" means.** The update rewrites some generated files on every run (the build log, the
  delivery receipt, the memory index, the vulnerability and framework watch, runtime handoffs). A render is
  owed only if the dry run changes something else.
- **Acceptance, corrected.** The main checkout is on `main` with no modified tracked file. The untracked paths
  that remain are those the operator ruled to keep, and `.mcp.json` and `.github/hooks/`, which are ignored or
  local.
- **After the switch** the session checks whether the checkout's `.venv` matches the lock, and reports it.
- **The records pull request is not held for wave 2.** Until it merges, the untracked `plans/2026-W50/` folder
  is the only copy of these plans.

## Progress, 2026-12-11

- **P1.1a, ruling R13 (operator, picker): "Leave them out".**
- **P1.2 done.** Commit `d887586` on `archive/w50-uncommitted-render-2026-12-09`: 107 files. The staged set
  equalled the cleared list, none of the 107 names the request, and the pushed tree equals the local one. The
  four index files were then restored to their committed version.
- **P1.4 done.** The main checkout is on `main` at `a55767b` with no modified tracked file; every untracked
  file is still there. The local `main` ref was an old copy (11 commits behind, none of its own) that still
  tracked the bridge files, so it was fast-forwarded before the switch.
- **P1.3 done: a render is owed, and the bridges folder is live input.** In a clean worktree with the locked
  toolchain, the dry run reports "manifest values changed since the last build" and would re-render 53, 44, 49
  and 41 files on the four surfaces, remove the legacy `tool-pandoc` agent file and write six skill files. With
  a copy of `references/bridges/` present it would also refresh the claude and goose bridges. Both runs wrote
  nothing.
  - What this does not show: how many of those files differ in content. A dry run lists what it would
    re-render, not the size of each change. That needs the render itself, in the clean worktree, after
    `@security`'s clearance (P1.5a).
  - A likely cause, not proven: the pin moved twice (PRs #304 and #305) and `team_id` was added to the brief
    after the last committed render.
  - The bridge folder was tracked on `main` until PR #303 removed it. Of the 14 untracked files there now, 6
    equal the last tracked version, 4 differ from it (the two manifests and the two agent inventories) and 4 are
    new (merge and check reports). `bridge-orchestrator.yaml` equals its last tracked version. So history holds
    most of it, but not the 8 changed or new files.
- **Next:** ruling R9 on the bridges folder (P1.8), then the clearance and the render (P1.5a, P1.5), and the
  records pull request (P1.6 to P1.7), which makes these plans tracked.
- **P1.8 done, ruling R9 (operator, picker): "Archive, then remove".** `@security` passed both actions. Commit
  `e945782` on the archive branch holds the 15 bridge files. Four of them (the bridge check and merge reports)
  are ignored by `.gitignore` and were added explicitly, as the ruling and the clearance named all 15. Every
  remote blob matched its local file before the local copies were deleted by explicit path. The main checkout
  no longer holds a bridges folder, so an update there no longer refreshes bridges.
- **A draft correction notice to the survey requester** is at
  `references/cross-orchestrator-requests/2026-W50-survey-pipeline-correction-to-orthodoxllm.md` (plan P2, step
  S0). Not sent; the operator approves its text first (R14).
- **Still open in P1:** P1.5a and P1.5 (clearance, then the owed render in the clean worktree), P1.6 to P1.7
  (summaries, release notes, the operator's review of the request files, the records pull request), P1.9 and
  P1.10.
- **P1.5a done; P1.5 stopped.** `@security` cleared a local, unpushed render with stop conditions. The render
  changed 110 files and hit two of them: it drops the write protections of the canonical hub from the goose
  sandbox and the hooks example, and drops a tool limit from one goose recipe. Nothing was committed. The
  render is now blocked on plan P10 (`w50-p10-update-against-canonical-hub`), and the records pull request no
  longer waits for it.
- **P1.6 and P1.6a done.** Summaries for 2026-12-06, 08, 09 and 10 and release notes for v1.4.1 and v1.4.2 are
  written from the evidence. The summaries list the records that evidence does not show (see the 2026-12-11
  summary).
- **P1.6b, ruling R11:** publish scrubbed (the operator's reply to continue as recommended). In the cascade
  request, 17 local checkout paths were replaced by repository names and a note says so. The reply and the
  correction notice had none.
