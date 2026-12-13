# Metaplan: all open and planned work, 2026-W50

**Date:** 2026-12-11. **Status:** revised after two audits; in execution since 2026-12-11 (see the dated sections at the end for rulings and progress; the last one governs). Steps done and
open are counted in the mechanical-check line.

**Basis.** `origin/main` at `a55767b` (researchteam `v1.4.2`, agentteams pin `v1.4.5`). Read on 2026-12-11:
the working tree, every steps file under `plans/`, `references/plans/` and `tmp/by-week/`, the open pull
requests and issues, the coordination inbox and its handled messages, the work summaries since 2026-11-26, and
the managing repository's week-50 plans (read only).

## The ten plans

| Plan | What | Size | Who must decide first |
|---|---|---|---|
| **P1** `w50-p1-working-tree-and-records` | 111 uncommitted generated files on a merged branch; missing December summaries, plans and release notes | medium | operator: go-ahead; review of the two request files before they are published |
| **P2** `orthodoxllm-survey-toolkit-completion` | Survey toolkit: shared adjudications file, steps G, E and H, explorer contract 1.2 (issue #243), step D part 2, contract points 2 and 5; a correction to the reply already sent | large | operator for the correction, the shared file, contract 1.2, step D part 2 and points 2 and 5 |
| **P3** `w50-p3-cascade-reply-and-agentteams-1.5-pin` | Answer the open cascade request; open the 1.5 line (agentteams 1.5.x); antigravity in the hub | medium | operator: how the 15 derived repositories are done; whether to open the 1.5 line; the signed line decision |
| **P4** `w50-p4-pr-135-briefing-records` | Pull request #135, open since 2026-10-31 and 655 commits behind | small | operator: update or close |
| **P5** `w50-p5-issue-236-citation-advisories` | False "uncited" advisories | small | nobody, except the merge answer |
| **P6** `w50-p6-issue-61-roster-consistency` | One agent roster on all six surfaces | small, unless a fix is needed | operator only if rosters change |
| **P7** `w50-p7-integration-branch-part-b` | The `dev` integration branch model, deferred "to 1.4.0", which shipped without it | medium | operator: now, later or drop; then W3 to W7 |
| **P8** `w50-p8-operator-held-items` | Ten items left with the operator (H4, the old key, and others) | register | operator |
| **P10** `w50-p10-update-against-canonical-hub` | `researchteam update` drops the canonical hub's protections; found by P1's render; the weekly autosync runs the same update | medium | operator: how to resolve it |
| **P9** `w50-p9-ledger-reconciliation-and-cleanup` | Stale plan rows; the post-1.3.0 close-out audit; where plans live; 206 local branches and 11 worktrees | medium | operator: plan folder; deletions |
| **P11** `w50-p11-frozen-agents-md-restore` | Restore a frozen `AGENTS.md` after a killed run; added 2026-12-11 from P9.2 (row M16) | small | operator: the design |

Not planned, because they are not this repository's work: the managing repository's own 1.5.0 fleet update
(it leaves this repository out), and the first project's migration and re-signing of its study (its own
session, with its operator package).

## Order

```mermaid
flowchart TD
  W0["Wave 0: this review<br/>rulings R1, R2, R5, R10"]
  RO["Read-only tracks, from wave 0 on<br/>P6 check, P9 verification and lists,<br/>P3 settings table and tag check, P2 contract 1.2 note"]
  P1["Wave 1: P1<br/>archive the modified files, dry run, switch to main, records"]
  subgraph W2["Wave 2: built in parallel, one worktree each"]
    S1["P2 S1 shared adjudications (ruled for contract version 2: built with S4e, wave 4)"]
    S2["P2 S2 step G"]
    S3["P2 S3 step E"]
    P4["P4 PR 135"]
    P5["P5 issue 236"]
    P6["P6 roster test"]
    P9["P9 records"]
    P3a["P3 cascade reply"]
  end
  MQ["Merge questions, one at a time"]
  P3c["Wave 3: P3 line decision, 1.5 pin, render"]
  subgraph W4["Wave 4"]
    S4c["P2 S4c contract 1.2 code"]
    S5["P2 S5 step H"]
    S67["P2 S6, S7 as ruled"]
  end
  REL["Release, if the operator asks"]
  P7["Wave 5: P7 integration branch, as ruled"]
  W0 --> RO
  W0 --> P1 --> W2 --> MQ --> P3c --> W4 --> REL
  RO --> W2
  W4 --> P7
```

- **Wave 0** is this review.
- **Read-only tracks** start after the review and may run during wave 1. They read `origin/main` and write no
  tracked file.
- **Wave 1 is serial and blocks every code branch.** Every other branch starts from `main`, and P1 decides
  whether `main`'s generated files agree with its brief.
- **Wave 2 is built in parallel**, each track in its own worktree and branch from `main`.
- **Wave 3, the pin, is alone.** It re-renders every agent file, so no other render is open while it runs.
  Open wave-2 branches merge `main` in afterwards.
- **Wave 4** holds the survey steps that depend on earlier ones, on rulings or on the pin's render. S4c is
  code only and may be built earlier, once step E and the contract rulings exist.
- **The release** comes after wave 4, so that a 1.5.0 can carry the survey steps.
- **Wave 5, the integration branch, is last**, because it changes the base branch of every open pull request.

## What limits the parallelism

- **Merges are serial.** Each merge into `main` needs the operator's live answer naming the pull request and
  its head (PS-2). Building is parallel; merge questions come one at a time.
- **Before each merge question** the session checks that no other session or worktree uses the head branch
  and that no open pull request is based on it, because GitHub deletes the head at the merge. The question
  says so.
- **No rebase.** Branches are pushed, and PS-2 forbids history rewrites. A branch is brought up to date by
  merging `main` into it.
- **Shared files.** `CHANGELOG.md`, `researchteam/_manifest.py`, the bridge script and `docs/survey-toolkit.md`
  are edited by P2's steps, P4 and P5.
- **Renders never overlap, each is cleared first, and none runs in the main checkout.** In order: P1.5 (if
  owed), P3.8, P6.6 (if ruled), P2 S5, P7.7. Each has its own `@security` clearance row before it and runs in a
  clean worktree, because the untracked `references/bridges/` folder in the main checkout changes what an
  update writes. `@security` clears a render before it runs (C-5), and its PASS names every PS-2 path touched.
- **Who runs what (C-3, PS-2).** A persona without a shell writes files or reviews outputs. The orchestrator
  runs tests, renders and checks and asks the operator. `@git-operations` commits, pushes work branches and
  runs the merge after the operator's answer. `@pr-manager` opens and edits pull requests. A row whose agent is
  the orchestrator and whose action includes a merge means exactly that split. In
  this host a parallel build track is a subagent with a shell in its own worktree, working under those limits:
  it returns a branch and a report, and never merges, pushes to `main`, signs or writes to another repository.
  Reviews are run by the orchestrator on the returned head, not by the builder on its own work.
- **Rule 9's gate.** After each step the remaining rows go through `@adversarial` and `@conflict-auditor`. In
  wave 2 that is done per track at its own step boundaries, and once across all tracks before the merges.

## Merge order proposed

1. P1 records, then the P1 render if owed.
2. P5. (P2 S1 moved to item 7: ruled for survey contract version 2 on 2026-12-11.)
3. P4 (or its closing).
4. P9 records; P6's test.
5. P2 S3, then P2 S2.
6. P3 pin (wave 3).
7. P2 S4c, S5, and S6 and S7 as ruled; then P2's version 2 rows (S4d, S4e with S1 and S7), explorer 1.3 (S4f, S4g)
   and the author-study frame (S7b, S7c); a P6 roster fix if ruled.
8. Release files, if asked.
9. P7, as ruled.

## Rulings needed from the operator

| # | Question | Asked at | Plans it changes | Recommended |
|---|---|---|---|---|
| R1 (ruled) | Go ahead with wave 1: archive the 111 modified files to an `archive/` branch (permanent), then settle `main`? | this review | all | yes |
| R2 (ruled) | Where do plans live: `plans/YYYY-Www/` or `references/plans/`? | this review | P1, P9 | `plans/YYYY-Www/`, and amend PS-1 |
| R5 (ruled) | Integration branch model: now, after the pin, or drop? | this review | P7 | after the pin |
| R10 (ruled) | The reply already sent accepted all seven survey items. Send a correction that four wait for rulings? And the shared adjudications file: allow it as a contract change, or ask the requester to split its file? | this review | P2 | send the correction; rule the shared file together with contract 1.2 |
| R3 (ruled) | How is the cascade to the 15 derived repositories done? | P3.3 | P3 | each repository's own session, with a checklist from here |
| R4 | Open the researchteam 1.5 line on agentteams 1.5.x? (A line move needs its own signed decision.) | P3.7, after the tag check | P3, P2 | yes; 1.5.0 carries the survey steps |
| R6 (ruled) | Step D part 2 (running post-steps): still deferred? | P2 S6a | P2 | stays deferred; verify-only noted |
| R7 (ruled) | PR #135: bring up to date and decide then, or close now? | P4.0 | P4 | bring up to date |
| R8 | H4, `init --adopt`, the security repository plan, referee follow-ups: any wanted now? | P8.1 | P8 | none now |
| R9 (ruled) | `references/bridges/` and `bridge-orchestrator.yaml`: keep, archive or delete? | P1.8 | P1 | keep untracked until the dry run shows whether a render still writes them |
| R11 (ruled) | Publish the two cross-orchestrator files as they are, scrubbed, or keep them local? | P1.6b | P1, P3 | scrubbed: they list local repository paths |
| R12 | Delete any merged branches or worktrees, and under which clearance? | P9.10 | P9 | decide from the list |
| R13 (ruled) | Four generated index files embed text of the untracked cascade request. Publish them in the archive, or leave them out? | P1.1a | P1 | leave them out; they are rebuildable |
| R14 (ruled) | Approve the exact text of the notice to the survey requester | P2 S0a | P2 | after reading it |
| R15 (ruled) | Contract 1.2's open design choices | P2 S4b | P2 | from the design note |
| R16 (ruled) | Contract points 2 and 5 | P2 S4b | P2 | from the check tables |
| R17 (ruled) | Round-2 scope from the requester and agenticStats: legacy-log and manifest-location relaxations; six display and assembly items | P2 S4b | P2 | decline the relaxations; decide the six from the table |
| R18 | A roster fix that adds or removes agents | P6.3 | P6 | only if the check finds one is needed |
| R19 | W3 to W7 for the integration branch | P7.1 | P7 | as the 1.3.3 plan recommends |
| R20 (ruled) | How to resolve the update command against the canonical hub | P10.3 | P10, P1, P3 | from the finding |
| R21 (ruled) | The hub's write protections on Claude and goose, after agentteams said the native reading is intended | P10.3 follow-up | P10, P1, P3 | keep them; ask upstream to decouple |

Each question is asked once, at the step where its evidence exists.

## Acceptance of the metaplan

- Every plan above has all rows `done`, or closed with a dated ruling.
- `main` is clean, green on both test jobs, and `researchteam update --dry-run` with the locked toolchain
  reports no change.
- The coordination inbox is empty, and the two open requests have recorded replies.
- Issues #61, #236 and #243 and pull request #135 are closed or have a dated owner.
- A daily summary exists for each day of work (Rule 10), and every plan and record is tracked (PS-1).

## Audits

**Round 1, 2026-12-11.** `@adversarial` (14 findings; cleared conditionally) and `@conflict-auditor` (2 high,
15 medium, 12 low). All were read against the files; the ones below changed the plans. Each target plan has a
"Revision after the audits" section with its own list.

| Finding | Change |
|---|---|
| The reply already sent to the requester accepts work the operator has deferred or not ruled | P2 S0: a correction notice, sent with the operator's approval (R10) |
| The shared adjudications file changes a rule the contract fixes at version 1 | P2 S1a: operator's ruling before any code |
| A move to agentteams 1.5 is a line move with its own signed decision; "1.4.3 on agentteams 1.5" is against the release policy | P3.7, P3.7a, P3.7b; the option is removed |
| The archive commit would have published untracked plan and request files on a permanent branch | P1.2: modified tracked files only |
| The dry run could have run under the user-level 1.5.0 tool | P1.3: the locked toolchain, built in the worktree |
| "Rebase on main" for pushed branches, against PS-2 | merge `main` in, everywhere |
| P6 rendered before `@security`'s clearance (C-5) | P6.4 is a test only; clearance P6.5 precedes the render P6.6 |
| Render order and merge order disagreed; step H and a roster fix could render before the pin | P2 S5a and P6.6 depend on P3.11 |
| Read-only tracks said to start early but depended on P1 | they now depend on M0 and read `origin/main` |
| The release step sat before the survey steps it should carry | P3.12 after wave 4 |
| The cascade reply was to ride a pull request merged before its ruling | P3.4 has its own pull request |
| The request file lists local repository paths; only `plans/` was scanned | P1.6b: operator's per-file review; the scan covers the whole commit |
| Release notes for 1.4.1 and 1.4.2 named as missing, with no step | P1.6a |
| Personas without a shell were given tests, renders and git checks (C-3) | "Who runs what" above; rows reassigned |
| Two plans closed the same older rows | P9 annotates; P2 and P7 close their own |
| Steps that may be skipped had dependants with no stated outcome | P1.9, P7.1a, P6.3, P9.10 |
| The head-branch deletion check was missing before merges | every merge step; stated above |
| P7 skipped W3 to W7 and changed the recorded order without saying so | P7.1 asks them; the reorder is stated |
| R2 and R4 asked twice; R7 and R9 never or too late | one step each; see the table |
| The roster test covered four surfaces of six | all six |
| P5's comparison had no input | a fixture project that trips the blocking checks |

Not changed: the count in the request ("seven" features, eight listed) is the requester's wording; the stale
`toolchain.lock` in the working tree is what P1 is about.

**Mechanical check after the revision:** 104 steps across the ten steps files; every `depends_on` id resolves;
no cycle; every file has the Rule 9 columns; no home-directory path or user name in any plan file.

## Rulings of 2026-12-11 (operator; in the session's picker unless a typed reply is named)

- **R1:** "Archive, then settle main". The 111 modified tracked files go to
  `archive/w50-uncommitted-render-2026-12-09` after `@security`'s review of the list; then the checkout is
  switched to `main` and the dry run is made.
- **R2:** "plans/YYYY-Www/". PS-1 is to be amended (plan P9; `@security` PASS naming `.claude/CLAUDE.md`).
- **R10:** "Send a correction, rule later". A correction notice is drafted and shown to the operator before it
  is sent. The four rulings (shared adjudications file, contract 1.2, step D part 2, points 2 and 5) are asked
  together when the contract 1.2 design note is ready. Step S1 does not start before then.
- **R5:** "After the 1.5 pin". Plan P7 runs last; W3 to W7 are asked then.
- **Later the same day:** R13 "Leave them out"; R9 "Archive, then remove"; R17 part B "Decline both"; and the
  operator's typed reply "Continue according to your recommendation", taken as R14 (send the notice), R11
  (publish scrubbed) and the go-ahead for the cleared local render. That reply was general: the operator was
  given the notice's path and a summary, not its exact text, and was not shown the request files. The per-file
  confirmation PS-1 asks for is put with the merge question of the records pull request.

## Progress, 2026-12-11

- **P1:** the archive branch holds the render (`d887586`) and the bridge files (`e945782`); the checkout is on
  `main`; summaries and release notes are written. The owed render was made locally and **stopped on two
  security stop conditions**. That is now plan P10, which also affects the weekly autosync and plan P3's
  cascade.
- **P2:** the correction notice is sent; part B is declined; part C and two new items wait for the contract 1.2
  round. (Superseded: ruled later the same day, see the last section.)
- **P6 and P10, read-only steps done:** five surfaces agree on 36 agents while `AGENTS.md` and antigravity fall
  short; the update and the hub are two generators that read the brief's write-policy scope differently (see
  plan P10's progress section for the cause and the three options).
- **`@security` clearances of the day** (`archive-push` twice, `delete-untracked`, `render-local`) were given in
  the session and are quoted in plan P1. They are **not in any decisions log**: this workspace enforces signed
  decision rows, so the rows are for the operator to sign. The same absence is what the backfilled summaries
  report for PRs #302 to #305.
- **Order, changed:** P10 joins wave 2 and must merge before wave 3 (the pin) and before any render: a pin's
  render would hit the same defect.

**Round 2, 2026-12-11**, on the revised files. `@adversarial`: 14 findings. `@conflict-auditor`: no high, 11
medium, 9 low; none blocking P1.1 to P1.4. `@security` reviewed the archive list: CONDITIONAL PASS.

| Finding | Change |
|---|---|
| Wave 2 waited on rulings the operator deferred, including the notice that announces them | build rows no longer depend on the rulings row; S0 depends on the review only |
| The untracked `references/bridges/` folder is input to every update run in the main checkout | dry run made without and with it; R9 asked with that evidence; renders only in clean worktrees |
| The update rewrites some generated files on every run, so "no change" could never be reported | "no change" defined as no difference outside the volatile generated files |
| No outcome if the operator keeps the 1.4 line | P3.7: the pin steps close as not run and count as satisfied for their dependants |
| S1a could be asked before the design note; S0's text had no approval step | S1a after S4a; S0a |
| P2's first section still stated the superseded answers | marked superseded; the notice is drafted from the revisions |
| The archive commit's mechanics were not spelled out | P1.2 |
| Four index files embed the untracked request's text | R13, step P1.1a |
| P1's merge question was listed twice | it belongs to wave 1 only |
| The reply's pull request, the roster fix and the survey steps had no merge rows | P3.4m; P6.6a, P6.6b; S1m to S7m |
| Render clearances sat inside orchestrator rows | own rows: P1.5a, P3.8a, P7.7a |
| Who opens and merges pull requests differed from PS-2 | stated above; rows reworded |
| P7.1 re-asked a ruled question | it asks only W3 to W7, after the pin |
| The tag check named a command that reads the lock | `git verify-tag` before the ruling; the lock check in the pin branch |
| Older prose not overridden; handoffs without "one complete command"; rulings without numbers | governs clauses; PS-3 wording; R13 to R19 |

**Two messages arrived during round 2** (the survey requester's second round, and agenticStats' boundary note).
They are data. Plan P2's third revision takes them in: one factual answer (the sign-off log header on `main`
has 24 columns since v1.4.1) and a scope table for the operator.

**Mechanical check after round 2:** see the last line of this section, written by the check itself.


Mechanical check, end of 2026-12-11 (rerun last; superseded: rows were added on 2026-12-12, so these counts are out of date; to be re-run at the next close): 142 steps in 11 steps files (2 blocked, 45 done, 95 pending); every dependency id resolves; no cycle; Rule 9 columns in every file; files with a home path or user name: 0.

## Rulings and progress, 2026-12-11, later in the day

Rulings (operator, in the session's picker):

- **Merge of PR #306:** "Merge #306 at 645a1af". Merged as `221536d`; the tree equals the head; Tests green on
  `main`. This closes P1.10.
- **R20:** "Report upstream, guard here". The report went to infrastructureManagement for agentteams on the bus
  (`20261211T173252Z-96564ac3`). The guard is `tests/test_hub_protections.py`.
- **Merge of PR #307:** "Merge #307 at 86e8f8c". Merged as `10cdfb7`; the tree equals the head. Reviews on the
  way: `@security` conditional pass on `a2f8c21`, PASS on `3adad97` and on `86e8f8c`; `@code-hygiene` pass with
  changes (applied); conflict audit with two medium findings, one applied (the policy file is synced to derived
  repositories, so its new reviewer-gate item 6 is stated as a condition) and one left: reviewer-gate item 1
  names only `.github/**`, `brief.json` and docs as the approved scope of a sync pull request, which was already
  out of date. It goes to plan P10's fix.
- **Round-2 scope (asked early, because the operator said to handle the bus items; plan P2 step S9a):**
  - items 1 and 4, "Accept both, in S4" (timing later changed by ruling C6: the two views come with explorer 1.3): passage browser, codebook display and emitting a passage-registry
    contract go into the contract 1.2 design note;
  - items 2, 3 and 8, "Assign 2, decline 3 and 8": coverage view to agenticStats; site assembly and the
    author-card hook stay with the requester;
  - items 7, 11 and 12, "Accept all, after current items": three new toolkit commands, after S1 to S7, no date.
- **R3:** "Own sessions, after the hub fix". Reply sent (`20261211T180511Z-e6412df5`).

Bus: the inbox is empty. Four messages were acknowledged (three as in progress, one closed). Sent today:
`20261211T171458Z-5eff5cd9`, `20261211T174345Z-6af9da4f` and `20261211T174457Z-f83c8451` to the survey requester;
`20261211T174351Z-75499fd0` to agenticStats; `20261211T173252Z-96564ac3`, `20261211T180511Z-e6412df5` and `20261211T180814Z-2b82aea9` to
infrastructureManagement. The last answers its message `20261211T174837Z-671a5069` (acknowledged, closed): it
relayed the finding to agentteams and asked whether a derived repository should hold off v1.4.2; the answer was
that the file sync is not affected and only a layer-1 render in a repository with the hub is.

Follow-up kept from the `@security` review of PR #307, for plan P10: the sandbox-profile parser of the guard
test does not see an allow rule that is indented, uses `file-write-data` or a similar operation, or is written
as `literal`, `regex` or `prefix`; and the guard covers three files, not the other control-plane entries or the
other 35 goose recipes.

Still open with the operator: R4 (the 1.5 line), R7 (PR #135), R8 (plan P8's items), R12, the contract round
(R6, R15, R16: S1a, S4a design note first), the signing of the day's `@security` rows (now seven: the four of
plan P1 and three on PR #307), and what to do about the records missing for PRs #302 to #305. (Superseded: see the
last entry of the day.)

## Rulings and progress, 2026-12-11, evening

- **PR #308 merged** as `63a4d9e` on the operator's answer naming it and `c4db10f`; Tests green on `main`.
- **agentteams confirmed the hub defect and said the native reading is intended** (plan P10, third entry).
- **Ruling R21 (operator, picker): "Keep them; ask upstream to decouple"**, on the hub's write protections.
  Sent to agentteams as `20261211T184940Z-4b5fe4c2`. Consequence for the order: P10's fix, the render (P1.5)
  and the pin (P3.8a) now wait for upstream's answer, and autosync pull requests stay unmerged meanwhile.
- **Done without a ruling:** P10.2 (classification), P3.1 (settings table and checklist), S4a (design note),
  and plan rows S10a to S10m for the three accepted toolkit commands.
- **Next with the operator:** the contract round S4b (C1 to C8, the survey contract version question, S1a, S6a,
  S7a).

## Rulings and progress, 2026-12-11, night

- **PR #309 merged** as `0013d75` on the operator's answer naming it and `8a5b249`; Tests green on `main`.
- **Contract round held (plan P2, S4b):** C1 to C8 ruled as the design note recommended; a shared adjudications
  file accepted in survey contract version 2, guarded (step S1a); open point 5 into version 2 and open point 2 by
  design note (R16); the registry opens survey contract version 2. R15 is thereby ruled. Twelve rows were added
  to plan P2 across the day (S10a to S10m, S4d to S4g, S7b, S7c).
- **Not ruled: step D part 2 (S6a).** The operator asked for an investigation; its result and a question to the
  requester are recorded in plan P2. The deferral of 2026-11-26 stands meanwhile.
- **agentteams accepted the decoupling request (R21)** and confirmed both render defects; no release yet.
- **Bus:** sent `20261211T191317Z-eb9e36ae`, `20261211T191323Z-ab3ac9bf`, `20261211T191842Z-b4c2ed52`;
  acknowledged the two answers from agentteams (`20261211T183316Z-39a09b18`, `20261211T191457Z-40187123`).
- **Still with the operator (superseded: see the last entry of the day):** R4, R7, R8 (plan P8), R12, S6a after the requester's answer, the signing of the
  day's `@security` rows, and the records missing for PRs #302 to #305.

## Rulings and progress, 2026-12-11, last entry of the day

- **PR #310 merged** as `8338e3a` (contract-round records) on the operator's answer naming it and `0c86c54`.
- **R7 ruled: "Salvage, then close".** Plan P4 is done: PR #311 (briefing records on current `main`) merged as
  `7863736` on the operator's answer naming it and `63f5a65`; #135 closed as superseded.
- **R6 ruled: "Stay deferred; note verify-only"** (step D part 2), after the requester's answer. Plan P2's rows
  S6a, S6b, S6 and S6m are closed.
- **Bus:** the inbox is empty. Sent `20261211T193638Z-8cb1d168`; acknowledged
  the requester's two answers (`20261211T193130Z-72a2005d`, `20261211T193834Z-3263278c`).
- **Open pull requests:** none of this session's.
- **Still with the operator:** R4 (the 1.5 line; the hub fix may ship only there), R8 (plan P8), R12, the signing
  of the day's `@security` rows (eleven by the end of 2026-12-11: four of plan P1, three on PR #307, two on PR #311, two on PR #316), the records
  missing for PRs #302 to #305.
- **Next for the session, no ruling needed:** step G (S2a, S2) and step E (S3); the version 2 text (S4d); plans
  P5, P6, P7 (after the pin) and P9.

## Rulings and progress, 2026-12-12

- **Merged today**, each on the operator's answer naming the pull request and its head: #319 (`341d51a`), #321
  (`d995e34`), #322 (`54cd400`), #323 (`0cfbd8f`), #324 (`ecaabe1`) and #325 (`0dc1297`). `main` is at `0dc1297`;
  Tests is green there.
- **Open pull requests:** none. The records pull request for today is to be opened.
- **Plan P11 added and complete.** The fix merged as PR #323 (row M16).
- **R8 and R12 were ruled on 2026-12-11**; the last entry of that day still listed them as open. R8 (plan P8):
  item 1 (H4) "Still waiting"; items 8 and 9 closed as already done; item 10 on demand. R12: "Not now"; nothing
  is deleted (row M13).
- **Step G:** the offline parts merged (PR #325). The query-plan runner (row S2q) and fetch receipts (row S2f)
  are held for design notes.
- **Next:** the owed design notes (fetch receipts; the query-plan format and runner; the identity source for
  vantage-module studies; explorer 1.3; the author-study frame; the three toolkit commands), the low follow-up
  rows, and the items blocked on an agentteams release.
- **Clearances not signed:** eleven `@security` clearances of 2026-12-11 and eleven of 2026-12-12.

## Progress, later on 2026-12-12

- **Merged**, each on the operator's live answer naming the pull request and head: #326 records (`a4b3425`), #327
  fetch design note (`f4c01c4`), #328 query-plan design note (`eb8f71a`), #330 `survey-queryplan` (`8e6adaa`),
  #329 `survey-fetch` (`1ad01fe`). The holds on S2f and S2q in the entry above are lifted; both are done.
- **Open pull request:** #331, the agentteams v1.5.3 pin (row P3.14), waiting on operator conditions.
- **Clearances not signed:** eleven of 2026-12-11 and twenty-one of 2026-12-12.

## Progress, 2026-12-13

- **Merged**, each on the operator's picker answer naming the pull request and head: #333 the signed 1.5 line
  decision (`381159c`), #331 the agentteams v1.5.3 pin (`f39c26e`; C1 passed on 2026-12-13), #334 the 1.5.0
  release prep (`e19607b`) and #335 records (`3c37b8c`).
- **Released:** the operator's tag script created `release/1.5` at `e19607b` and signed `v1.5.0` (tag object
  `c8172d9d7f9c2be314890faace5a72a0cb79daeb`, peeled `e19607ba177e2fec6e9f7d68eca6bb6dd95f79e2`). The GitHub release is
  published and marked Latest (D4 answered in the picker: "Create it now"). Rows M9 and M11 are done. M11 now
  depends on M9, not M10, because ruling D2 moved the remaining survey steps to 1.5.1.
- **Still pending in plan P3:** the render and antigravity rows P3.8a, P3.8 and P3.5, which the pin PR did not do,
  and P3.13.
- **Closing conflict audit:** 12 findings, fixed in records 9.
