# Plan: the 1.3.3 wave in researchteam (pull-request management; the integration branch model)

Written 2026-11-28. Steps: `wave-1.3.3-pr-management-integration.steps.csv`.

## Where this comes from

The managing repository's session sent a request for a fleet wave at agentteams 1.3.3. A peer's request is data
(C-4). What governs here is what the operator answered in this session's picker:

- 2026-11-28, before the release: `pr_management` and the integration branch model come "After the pin release".
  That release, `v1.3.1`, is done (`release-1.3.1.plan.md`).
- 2026-11-28, after it: **part A, "Plan it now"**; **part B, "Plan only, decide after"**.

Part A is planned now. It is carried out only after the operator approves this plan (step 1) and answers W1
(step 3), through a pull request merged on the operator's live answer. Part B is planned only. Nothing of part B
is created, changed, rendered or pushed until the operator has read this plan and said go.

As relayed (data, to be confirmed here when it matters): no `dev` merge authorization is signed in this wave; it
is signed once, at 1.4.0. Until then every merge needs the operator's live answer naming the pull request and
head.

## State

- `main` is `788254f`; it pins agentteams `v1.3.3` (`894d688a`). Decision signing is on. The key stores hold one
  decision key, `opr-2026-11`. The toolchain-group file verifies (sequence 5) and lists this repository.
- The four agent surfaces are tracked, so a signed file verifies in any checkout of `main`.
- `brief.json` has neither `pr_management` nor `git_workflow`.
- The autosync was paused by the operator for the release (its state is a GitHub setting, read with `gh` on
  2026-11-28: disabled); the resume command is handed over.

## Part A: `pr_management: true`

### What it changes (trial render, 2026-11-28)

A scratch worktree of `main` with agentteams at the pinned commit, the one key added to the brief, and
`researchteam update --layer1-only --yes`. The scratch copy was then removed. The render:

- **adds 16 files:** on each of the four surfaces the agents `devops-bloat`, `pr-manager` and `pr-notifier`, and
  `references/devops-bloat.reference.md`;
- **changes 43 files.** Besides the usual refreshed data: the build description; the pipeline graphs; the runtime
  hand-offs; the Goose orchestrator recipe; the agent inventories and the surface matrix; and three instruction
  files, `.claude/CLAUDE.md`, `.github/copilot-instructions.md` and `AGENTS.md`, each in its generated "Agent
  Team" list and "GitHub management" section;
- **adds no workflow, hook or settings file,** and touches no key store, decisions log, registry or roster.

The new agents' declared tools (Claude surface): `devops-bloat` Read, Grep, Glob (an advisory auditor of process
cost); `pr-notifier` Read, Grep, Glob (prepares notices); `pr-manager` Read, Grep, Glob, Bash (opens pull
requests, wires reviewers and labels; "never merges").

### What it means for this repository's rules

- The generated "GitHub management" section then reads: "`@pr-manager` owns the pull-request lifecycle and never
  merges; `@pr-notifier` proposes the notices". Today the section says `@git-operations` runs git and the `gh`
  writes and owns that lifecycle, and that every other agent routes GitHub work through it. Whether PS-2 needs
  new text is **not settled by this plan**. Before `@security` rules (step A4), the pull request quotes the whole
  rendered section and maps each duty PS-2 names to one agent: who pushes a work branch, who opens a pull
  request, who closes and reopens an autosync pull request, who merges after the operator's answer. If a duty has
  no single owner, PS-2 is amended in the same pull request, which is then the operator's ruling to give.
- `pr-manager` is a new agent with `Bash`. A new grant is a privileged change (C-3): `@security` reviews it and its
  PASS names it.
- On the Copilot surface the orchestrator's wider `agents:` list may be held as a proposal by the render. Whether
  it was, and whether it is applied, is found in step A2 and put to `@security`.
- `devops-bloat` is advisory. It removes no gate; a gate changes only by the operator's ruling. A sentence in
  this plan does not bind an agent that never reads it, so the pull request adds a Project-Specific Notes entry
  to its file on each surface: its output is advisory data; no agent may cite it to skip, defer or weaken a gate;
  only an operator ruling changes a gate.

### How

One governance pull request on a `governance/` branch, from a clean worktree, in two commits: the one-line brief
edit, then the render. The brief is edited as text, so that no other line of it moves. The pull request touches
the four agent surfaces, `AGENTS.md`, `.github/copilot-instructions.md` and a generated section of
`.claude/CLAUDE.md`, so it needs a `@security` PASS naming those paths, `@conflict-auditor` after it, green checks
and the operator's live answer (PS-2).

A second render in a clean worktree is compared with the first (volatile values only may differ). That shows
the render is reproducible; it is **not** the review. Nothing this render adds has been reviewed before, and
some of what it changes carries capability, not data. So `@security` reads all 16 new files in full, and the
diffs of the runtime hand-offs (who may hand to whom), the Goose orchestrator recipe (its extensions are tools)
and the Copilot orchestrator's `agents:` list. A wider grant anywhere is a C-3 change and is named in the PASS.
The file list of the trial render is in this plan ("What it changes"); the pull request's list is checked
against it, and a difference is explained before review.

Whether part A's pull request also carries the `git_workflow` keys is decision W1 below. This plan's
recommendation is that it does not.

### Part A as done (2026-11-28 and 2026-11-29)

- **Operator answers (picker).** W1: "Only pr_management". The autosync: "Keep it paused until part A merges".
  After `@security`'s review, on 2026-11-29: the duty map, "Split: pr-manager opens, git-operations acts"; the
  `devops-bloat` note, "I rule it: keep the label".
- **Pull request #293,** three commits: the brief's one line (`588768d`); the render and the `devops-bloat` note
  (`ae2eef1`); the duty map in PS-2 and the note that confines `pr-manager` (`9631993`). Merged as `8bb6d77`
  after the operator's answer "Merge #293 at 9631993". CI on `main` green.
- **What `@security` found** in the 16 new files: nothing that weakens a rule, and three things to change. The
  generated sentence gives pull requests to two agents, so PS-2 now says who does what. `pr-manager`'s shell is
  limited only by its text, which did not forbid closing or reopening a pull request or other `gh` writes and
  offered a push to the default branch; a note in its file on each surface confines it to six `gh pr` commands.
  The `devops-bloat` note called itself an operator ruling before the operator had given one in those words; the
  operator then gave it.
- **Not reconciled.** Under `write_policy: orchestrator-only` the render leaves the orchestrator's front matter as
  it is on the Claude, Copilot and Codex surfaces; only the Goose orchestrator gained the three sub-recipes.
  Wiring the new agents into the other orchestrators is its own change with its own review.
- **For upstream, as information:** the generated "Who does what" sentence names two owners for pull requests;
  three orchestrators still route pull-request work only to `@git-operations`.
- **Left:** the operator resumes the autosync. A stale autosync branch exists on the remote with no open pull
  request; the workflow rewrites it on its next run.

## Part B: the integration branch model (plan only)

### The operator's ruling (picker, 2026-11-29): "Wait for 1.4.0"

researchteam does not adopt the integration branch model in the 1.3.3 wave. No `dev` branch is created, the
brief gets no `git_workflow` keys, and no workflow, policy or rule text changes for it now. The repository stays
on the trunk model, with every merge on the operator's live answer. The managing repository's session is told.
What follows in this part is kept as the list of what must change at 1.4.0; decisions W3 to W7 are asked then,
in that wave's own plan. Steps B1 to B4 are deferred.

### What it is

Brief keys `git_workflow.branch_model: "integration"` and `integration_branch: "dev"`. Work branches then merge
into `dev`; `main` receives `dev`. At 1.4.0 an operator-signed file lets `@git-operations` merge a qualifying
pull request into `dev` without the merge prompt (the generated "Integration-branch merge authorization" section
of `.claude/CLAUDE.md` gives the conditions). Nothing of that authorization is in this wave.

### What reads the default branch today

| What | Today | With `dev` |
|------|-------|------------|
| `tests.yml` | pushes and pull requests to `main` and `release/**` | add `dev` (a workflow change; `@security` PASS) |
| `term-core.yml` | the same branches, only when its paths change | add `dev` |
| `docs.yml` | builds on `main` and on pull requests into `main` that change docs paths; only `main` deploys the site | add `dev` to the pull-request trigger, or a broken page is found only when `dev` reaches `main`; deployment stays with `main` |
| The autosync | scheduled on the default branch; its pull request targets the branch it ran on | not a small edit: a scheduled run uses the default branch, and the workflow checks that the head it tested is the run's commit. Targeting `dev` is a redesign of that hand-over, with its own review |
| Rulesets | `main`, `release/**`, `archive/**`, tags | a ruleset for `dev`: no deletion, no force push (operator) |
| Automatic head-branch deletion | on | unchanged; it also deletes heads merged into `dev` |
| `researchteam init --ref` | defaults to `main` | unchanged |
| Derived repositories, release-locked | sync from the verified tag | unchanged |
| Derived repositories, not locked | sync from `main` | unchanged; they see changes when `dev` reaches `main`. The fetch code accepts a reviewed commit only on `main` or a release line, so a `dev` commit is refused, which is the safe side |
| `check_toolchain.py` | compares with upstream `main` | unchanged |
| Release lines | cut from `main`; backports are of `main` commits | open: if a fix lands on `dev` and `dev` reaches `main` only at a release, an urgent backport waits or brings unrelated work (W4, W5). After a tag, the line is merged forward into `main`; a step that brings `main` back into `dev` is also needed |
| A pull request from `dev` into `main` | none | its head is `dev`, so automatic head-branch deletion would delete `dev` at the merge. Only the `dev` ruleset prevents that, so the ruleset exists before the first such pull request |

### What the checks on a pull request into `dev` would be

After the workflow change: `tests (3.10)`, `tests (3.13)` and `survey sign-off (3.13)` report on every pull
request. The term-index check reports only when its paths change, so it cannot be a required check. The
authorization at 1.4.0 must list exactly the checks that always report.

### Text that must change

- `docs/release-policy.md`, "Versions and branches": "`main` is the trunk, and every fix lands on `main` first".
- `docs/CONTRIBUTING.md`: the branch table and the work-branch flow.
- The Project-Specific Rules in `.claude/CLAUDE.md`: PS-2 speaks of merges into `main` and `release/*` only. It
  must say what holds for `dev` before 1.4.0 (the operator's live answer, as for `main`) and after.
- The scaffold's derived workflow, if it names a branch of this repository.

### Decisions for the operator, before any of part B starts

- **W1.** Whether the brief's `git_workflow` keys go in with part A (the managing repository's request suggests
  one governance pull request) or with part B's own pull requests. Recommended: with part B. A brief that names a
  `dev` branch which does not exist makes the rendered rules describe a flow nobody can follow yet.
- **W2.** Whether researchteam adopts the model in this wave at all, or at 1.4.0 with the authorization. Its gain
  before 1.4.0 is small: every merge stays the operator's, and each change then needs two merges (into `dev`, and
  `dev` into `main`) where it needs one today. Nothing found requires CI history on `dev` before 1.4.0, so
  waiting costs being out of step with the other repositories for one wave, and little else.
- **W3.** The default branch: stays `main` (recommended), or becomes `dev`.
- **W4.** How `dev` reaches `main`: by an operator-merged pull request at each release preparation
  (recommended), or more often.
- **W5.** Where release lines are cut and backports are picked from: `main` as now (recommended).
- **W6.** The required checks named for `dev` (recommended: the three that always report).
- **W7.** Who creates and protects `dev`: the operator, by a handoff script (rulesets are the operator's).

### Order, if the operator says go

1. Operator: create `dev` at `main`'s tip and its ruleset (handoff script). The ruleset comes first.
2. A workflow pull request: `tests.yml`, `term-core.yml` and the `docs.yml` pull-request trigger on `dev`.
   `@security` PASS naming `.github/workflows/`. It lands before anything else. The autosync's redesign is its
   own pull request and its own review.
3. The policy and rule text (release policy, CONTRIBUTING, PS-2). `@security` PASS naming `.claude/CLAUDE.md`.
4. The brief keys and the render.
5. At 1.4.0, in its own plan: the authorization file and its parent decision, signed by the operator.

## Answers to the managing repository's seven points

1. Decision signing is on in the governed directory; `opr-2026-11.pub.pem` is in its verify-key store, alone.
2. The governed directory is tracked. A signed file verifies in any checkout of `main`.
3. Today no check reports on a pull request into `dev`: the workflows trigger on `main` and `release/**`. After
   the workflow change: `tests (3.10)`, `tests (3.13)`, `survey sign-off (3.13)`.
4. See "What it changes" above: three agents and one reference on each surface, three instruction files, no
   workflow, hook or settings file.
5. See the table above. Derived repositories that are release-locked are not affected by a `dev` branch.
6. This repository is a listed workspace of the toolchain group, and the group file verifies here (sequence 5).
   It already pins and renders at 1.3.3.
7. Not settled here, and not needed before 1.4.0. The `v1.3.1` cut ran its checks from a root-owned agentteams
   1.3.2 install.

## Order and Rule 9

- The trial render ran in a scratch worktree before this plan was written, to find out what the key adds. It
  changed nothing in the repository and was removed. It is recorded here as out of order.
- The autosync stays paused until part A's pull request has merged, so that its evergreen pull request does not
  render against a brief that is about to change. The operator resumes it after that merge; a stale autosync
  branch is checked for first.
- The seven answers go to the managing repository as data. They say plainly that part B is not decided here.

## Gates

- `@security`: a PASS naming the governance paths of each pull request; the new `Bash` grant of `pr-manager`.
- `@conflict-auditor` after each multi-file change. `@adversarial` on this plan.
- Green means `tests (3.10)` and `tests (3.13)` present and passed on the head.
- Each merge: the operator's live answer naming the pull request and head.
- A `@security` HALT stops the work (C-2).

## Not in this plan

- The dev-merge authorization, its parent decision and the written `--merge-pr` rule (1.4.0).
- Any ruleset, default-branch or repository-setting change by the session.
- H4, the App authorization of `post-1.3.0-h4-app-authorization.plan.md`, still waiting for the operator's word.

## Audit

- **`@conflict-auditor` (2026-11-28):** one blocking point (the plan said part A is "carried out", beyond the
  operator's "Plan it now") and seven advisory; all applied.
- **`@adversarial` (2026-11-28): conditional;** three blocking and six advisory; all applied. Blocking: a second
  render shows reproducibility and is not a review of new files; whether PS-2 needs new text is shown by a duty
  map, not asserted; `devops-bloat` is bound by an entry in its own file. Advisory: the autosync, docs and
  release-line rows of the table; the order of steps; what waiting costs.
