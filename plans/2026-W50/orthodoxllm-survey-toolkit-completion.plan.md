# Plan: Complete Survey Toolkit (Steps G, E, H) & v0 Migration Path for OrthodoxLLM

**Date:** 2026-12-11  
**Week:** 2026-W50  
**Trigger:** Cross-repo handoff `2026-W50-survey-pipeline-to-researchteam` (`20261211T140145Z-7f6b1fc4`) from `orthodoxllm`  
**Status:** in execution; rulings and progress are in the dated sections at the end, and the latest governs.

## Design

OrthodoxLLM ran a read-only trial of `researchteam` v1.4.0's `scripts/survey/` tools against its signed `schema_version: "0"` `usury` study and `pseudo-dionysius` study, and requested a v0 migration path plus completion of the remaining survey toolkit steps (G, E, explorer contract 1.2 / #243, H, D part 2, and contract open points 2 & 5).

### Answer to Item 1 (v0 Study Migration Path)

> **Superseded in part (2026-12-11).** Points 2, 3 and 4 below were written before the audits. Point 2 is not
> decided: it needs the operator's ruling (S1a). Points 3 and 4 are expectations, not findings. Point 1's
> column count is right for `main` since v1.4.1 (24 columns, with `expires_at`); v1.4.0 required 23. See the
> second and third revisions below. A notice is drafted from those revisions, not from this section.

1. **Gates sign-off log header (`prev_digest`) — Project must migrate & re-sign:** `scripts/survey/survey_ledger.py` enforces the 2026-11-25 operator decision requiring the exact 24-column agentteams 1.3.0+ header (including `prev_digest`, `sig_scheme="ed25519"`). ResearchTeam will not weaken `LOG_HEADER`. OrthodoxLLM should migrate the gates log to the 24-column header and include it in the operator's single re-sign package.
2. **Adjudication file layout (`adjudications.csv`) — Tools will accept shared file:** `scripts/survey/survey_codes.py` currently assumes one file per outcome and raises `adjudication-outcome` when multiple outcomes share `adjudications.csv`. Because `adjudications.csv` already carries an `outcome` column, ResearchTeam will update `survey_codes.py` to accept a shared adjudications file when multiple outcomes reference the same path (filtering by `r["outcome"] == o["key"]` while still validating every row's `outcome` against declared outcomes). Usury does not need to split its signed file.
3. **`schema_version` (`"0"` vs `"1"`) — Tools already accept `"0"`:** `scripts/survey/survey_spec.py` (`enum=("1", "0")`), `survey_provenance.py`, `survey_gates.py`, and `survey_status.py` already accept `"0"`. Usury does not need to bump `schema_version` to `"1"` or re-sign `study.json` for schema version alone.
4. **191 `locator-missing` errors (web fetch receipts):** No project change required; these resolve once Step G (fetch receipts) is merged upstream.

### Net-Benefit Prioritization

| Item | Severity | Breadth | Cost | Expected Net Benefit | Rationale |
| :--- | :---: | :---: | :---: | :---: | :--- |
| 1. v0 migration path + shared `adjudications.csv` support | High (4) | High (4) | Low (1) | **Highest** | Immediately unblocks `usury` validation & operator re-sign package with minimal code change. |
| 2. Step G (enumeration log, coding packets, quote re-finding w/ long-s/ligature folding & column-splice handling, fetch receipts, query-plan runner) | High (4) | High (4) | High (4) | **High** | Resolves 191 `locator-missing` errors and moves S3–S5 off OrthodoxLLM's reference copy. |
| 3. Step E (explorer projection from survey rows) | Medium (3) | High (4) | Medium (3) | **High** | Replaces `usury`'s project-local `build_people.py` stand-in with upstream projection. |
| 4. Explorer contract 1.2 (#243) | Medium (3) | Medium (3) | Medium (3) | **Medium** | Adds passage-list reader, `attribution`, multi-code/person-outcome, `mixed`, and uncounted rows. |
| 5. Step H (agents, bridge commands, CI gate, new-study template) | Medium (3) | High (4) | Medium (3) | **Medium** | Provides the entry point required for a second topic to start without copying `survey/`. |
| 6. Step D part 2 (post-steps runner) | Low (2) | Medium (3) | Low (2) | **Medium-Low** | Completes deferred post-step execution from 2026-11-26. |
| 7. Contract open points 2 & 5 (author-study frame for `pseudo-dionysius` + checkable engine pin) | Low (2) | Medium (2) | Medium (3) | **Low** | Unblocks legacy `pseudo-dionysius` migration and adds engine-pin verification. |

## Steps

1. **S1 — Shared `adjudications.csv` support (`survey_codes.py`):** Allow multiple outcomes to share a single `adjudications.csv` filtered by `outcome` column, with unit tests.
2. **S2 — Step G (S3–S5 tooling):** Implement enumeration log, coding packets, quote re-finding (including `ſ`/`œ`/`æ` folding and OCR column-splice handling), fetch receipts (resolving the 191 `locator-missing` errors), and query-plan runner.
3. **S3 — Step E (Explorer projection):** Implement upstream projection from survey rows to explorer input tables, informed by `usury`'s `build_people.py`.
4. **S4 — Explorer contract 1.2 (#243):** Implement passage-list reader, `attribution`, multi-code per person/outcome, `mixed` code, and shown-not-counted rows. (The passage browser and codebook display are explorer 1.3: fourth progress entry.)
5. **S5 — Step H (Agents, bridge, CI gate, new-study template):** Add agent definitions, bridge commands, CI gate, and new-study scaffolding.
6. **S6 — Step D part 2:** Implement deferred post-steps execution.
7. **S7 — Contract open points 2 & 5:** Add author-study frame (`pseudo-dionysius` period-bucketer/frame) and checkable engine pin. (Split on 2026-12-11: point 5 into contract version 2, point 2 by design note; fourth progress entry.)
8. **S8 — Cross-repo X1 verification & closeout:** Coordinate with `orthodoxllm` to run each merged step against `usury` and `pseudo-dionysius` regression fixtures, run `@conflict-auditor` and `@work-summarizer`.

## Revision of 2026-12-11 (plan P2 of `w50-open-work.metaplan.plan.md`)

The step list above is kept as the order promised to the requester. The steps CSV is revised as follows.

- **Gates added.** Three steps cannot start on this session's authority:
  - S4 (explorer contract 1.2): issue #243 says any explorer design choice goes to the operator. S4 is split
    into a design note with the open choices (S4a), the operator's rulings (S4b) and the code (S4c).
  - S6 (running post-steps): the operator ruled "Defer; keep refusing" on 2026-11-26, to be decided with the
    plug-in questions and the next contract version. S6 waits for a new ruling (S6a).
  - S7 (contract open points 2 and 5): contract proposals are decided with the operator (post-1.3.0 metaplan,
    P8). S7 waits for that ruling (S7a).
- **Security reviews named.** S2's fetch receipts read from the network, and S5 adds agents, a CI gate and
  bridge commands. Both need `@security` before code is merged; S5's PASS names `.github/agents/` and
  `.github/workflows/` (PS-2).
- **Dependencies corrected.** The first version chained S1 → S2 → S3 → S4 → S5. Only these are real:
  - S3 (projection) reads the frame and the finalised rows, which have shipped. It does not need S2.
  - S4c extends the projection, so it follows S3 and S4b.
  - S5 wraps the commands of S2 and S3 in bridge commands and agents, so it follows both.
  - S1, S2 and S3 can be built in parallel in separate worktrees.
- **Shared files.** Every step edits `CHANGELOG.md`, `docs/survey-toolkit.md`, the bridge script and often
  `researchteam/_manifest.py`. Parallel branches will conflict there. `main` is merged into each branch
  just before its merge question (never a rebase), and merges are asked one at a time.
- **S3's target.** The 2026-11-23 plan aimed step E at contract 1.1 tables. S3 keeps that target; S4c adds the
  1.2 fields. If the operator prefers one projection built straight to 1.2, S3 waits for S4b.
- **Release.** The steps are features. Which release carries them is decided in plan P3 (step P3.7).
- **Record to reconcile.** `references/plans/survey-tools-2026-11-23.steps.csv` still shows steps A to H as
  pending, although A to D part 1 and F have shipped. Plan P9 corrects the shipped rows and annotates E, G and
  H as moved here; this plan closes E, G and H (step S8).
- **X1.** Parity runs happen in the requester's repository, by its own session. This plan only sends the notice
  after each merge and records the answer.

## Second revision, after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **The reply already sent promises more than this session can promise.** It says all seven items are accepted
  in the requester's order. Four of them wait for the operator: S1 (below), S4 (design choices), S6 (a standing
  deferral) and S7 (contract proposals). Step S0 drafts a correction notice. The reply file is not edited,
  because its hash was relayed. The notice is sent only after the operator approves its text.
- **S1 is a contract change, not a small fix.** `survey_codes.py` refuses an adjudication row whose outcome is
  not the outcome whose file it is, and cites contract 4.2, line 391. The contract says that from version 1 a
  change to a rule is a new version, not an edit. S1 therefore waits for the operator's ruling (S1a), which
  also says which contract version carries it. If the ruling is no, the requester splits its file, and the
  correction notice says so.
- **Two statements above are expectations, not findings.** "Tools already accept `0`": the value is checked
  in `survey_spec.py` and the schema; the other tools carry or compare it, and no version 0 study has been run
  through them here. "The 191 errors resolve once step G merges": not tested. Both are confirmed only by the
  requester's X1 run.
- **No rebase.** The first revision said each pull request is rebased on `main`. PS-2 forbids history rewrites
  on pushed branches. `main` is merged into the branch instead.
- **S5 renders agents**, so it waits for the pin (P3.11) and for `@security`'s clearance before the render,
  not after. S4c is code only and does not wait for the pin.
  2026-12-16: by ruling Q1 the files are shipped by researchteam, not rendered from the brief; S5 is split into S5d,
  S5t, S5v, S5u, S5w, S5, S5x and S5y (`docs/design/survey-agents-and-template.design-note.md`).
- **S6 gets its own security design review** (S6b), because the runner executes a project's code.
- **Owners.** S4a is the orchestrator's (it reads the issue). S8 is `@repo-liaison`'s for the notices, with
  `@conflict-auditor` and `@work-summarizer` at the close. A persona without a shell writes or reviews; the
  orchestrator runs tests and renders, and `@git-operations` opens pull requests.

## Third revision, 2026-12-11: second audit round, the operator's ruling and two new messages

This section and the steps CSV govern over everything above.

- **Ruling R10 (operator, picker):** "Send a correction, rule later". The notice is drafted (S0), its exact
  text is shown to the operator, and it is sent only after that answer (S0a). The four rulings are asked in one
  round when the contract 1.2 design note is ready (S4b). S1a now waits for that note; in the first revision it
  could have been asked at any time.
- **Two messages arrived on 2026-12-11 after the first audit.** Both are data and carry no authority.
  - *The requester, round 2.* (A) Which sign-off log header: 23 or 24 columns? Checked here: `main` requires 24
    columns, with `expires_at`, since PR #303 (released in v1.4.1); v1.4.0, which the requester synced,
    required 23. That answer goes into the notice. (B) Would the tool read a gate's manifest from the
    project's own sign-off folder, and treat a log without `prev_digest` as legacy? Both relax checks that the
    contract and the operator's decision of 2026-11-25 fix, so they go to the operator with a recommendation
    to decline. (C) Six parts of the requester's last stage that no accepted item covers. (D) Baseline
    numbers: 1,458 errors on its study, of which 1,266 come from the adjudication rule of S1 and 191 from
    missing locators; the bridge has no enumerate, packets or quote-check command (now named in S2); a draft
    spec fails six structural rules a template would prevent (now named in S5).
  - *agenticStats.* It declines the passage browser and codebook display and asks whether researchteam takes
    them; it will consume a passage-registry contract if researchteam emits it.
  - Step S9a puts parts B and C and that boundary in one table. The operator rules on it in the same round as
    contract 1.2 (S4b), and S9b sends the answers. (Superseded: ruled and answered on 2026-12-11, see the last
    section.)
- **One merge row per pull request** (S1m to S7m) replaces the single row SM, which had no dependencies and
  made the close-out wait for steps that may never be ruled. Notices to the requester go out per merge (S8n).
  The close-out (S8) waits for the steps that are certain (S2, S3, S4c, S5) and takes the others as merged or
  closed by ruling.
- **If the 1.5 line is not opened** (plan P3, ruling R4), step P3.11 is closed as not run and counts as
  satisfied for S5a.
- **S5a's PASS also names `.claude/CLAUDE.md`**, whose managed block gains the bridge commands.
- **Renders run in a clean worktree**, never in the main checkout (plan P1, second revision).
- **Who opens and merges.** `@pr-manager` opens pull requests; `@git-operations` commits, pushes work branches
  and runs the merge after the operator's answer (PS-2).

## Acceptance

- The correction notice is sent with the operator's approval, and the requester has the gated scope.
- Each of S1 to S7 lands via its own audited PR with passing unit tests and `@code-hygiene` /
  `@conflict-auditor` sign-off, or is closed with the operator's dated ruling against it.
- OrthodoxLLM confirms X1 parity on `usury` (and `pseudo-dionysius` after S7) so the local reference copy `survey/` can be retired.

## Progress, 2026-12-11

- **A third message from the requester (17:04 UTC)** made part B its main request, because its operator chose to
  ask upstream before changing its trust root, and added two items: a review page (11) and a blind re-read
  sweep tool (12). It also reported that the sign-off log is shared by every study there.
- **Ruling R17, part B (operator, picker): "Decline both".** The tool keeps the manifest location of contract
  6.2 and the exact header of the 2026-11-25 decision. Part C and items 11 and 12 stay for the contract 1.2
  round (S9a, S4b). (Superseded: ruled later the same day, see the last section.)
- **S0 and S0a done.** The notice was sent on the bus (`20261211T171458Z-5eff5cd9`) after the operator's reply
  to continue as recommended. It corrects the first reply, answers part A (24 columns, any order, since v1.4.1)
  and gives the part B ruling.
- **A defect found while checking:** the refusal message in `scripts/survey/survey_ledger.py` still names
  "agentteams 1.3.0's sign-off log columns", which no longer matches the 24-column header. It is a one-line fix
  for step S2 or its own small pull request.

## Progress, 2026-12-11, later

- **Scope rulings on round 2 (operator, picker; step S9a, asked before the contract round because the operator
  said to handle the bus items):** items 1 and 4 accepted into S4 (the design note S4a now also covers the
  passage browser, the codebook display and the passage-registry contract that agenticStats will consume);
  item 2 assigned to agenticStats; items 3 and 8 declined; items 7, 11 and 12 accepted as new commands after S1
  to S7. The three new commands have no steps yet: they need their own plan rows before any work.
- **Replies sent:** `20261211T174345Z-6af9da4f` to the requester, `20261211T174351Z-75499fd0` to agenticStats.
- **The requester's operator chose to migrate** its sign-off log to the 24-column header after syncing to
  v1.4.2 (its message `20261211T174330Z-d0a19304`); its scratch run cleared the four gates. It asked how
  `expires_at` enters the signed payload. Answer sent (`20261211T174457Z-f83c8451`), read from agentteams at the
  locked commit and not run: the column is the last optional signed axis, added as `expires_at=<value>` only
  when non-empty, so an empty cell on a legacy row is supported by design. Not checked: whether step F treats
  an expired sign-off row as not clearing a gate. That check belongs to S2.
- **S4b is smaller now:** it still holds the contract 1.2 design choices, S1a, S6a and S7a. (Superseded: all ruled;
  fourth and fifth entries.)

## Steps added 2026-12-11: the three accepted commands (S10a to S10m)

The operator accepted items 7, 11 and 12 as new toolkit commands, after S1 to S7. Six rows are added:
S10a writes a short specification for each command from the requester's one-off tools (read as data); S10b is
the operator's ruling on the specifications; S10c, S10d and S10e build one command each, only as ruled; S10m is
their merge path. S8 (close-out) now also waits for S10m. Nothing here starts before S7m.

## Progress, 2026-12-11, third entry: the design note (S4a)

`docs/design/survey-explorer-contract-1.2.design-note.md` sets out eight choices (C1 to C8) with options and a
recommendation each, for the operator's round S4b. Its main finding: there are two contracts with separate
version lines. Explorer 1.2 changes only the explorer contract (now 1.1). A passage registry, or a change to
the passage list's columns, changes the survey contract, which is fixed at version 1, so the registry accepted
on 2026-12-11 raises the question of a new survey contract version. That question is added to S4b. The note's
recommendation puts the passage browser and codebook display in explorer 1.3, not 1.2. The note lists the
facts it could not establish. It has not been checked by `@technical-validator` yet.

## Progress, 2026-12-11, fourth entry: the contract round (S4b)

Where this entry and earlier text of this plan differ (the scope of S4, S1 as a version 1 change, S7 holding
points 2 and 5 together, "its own pull request each"), this entry governs.

- **C1 to C8 ruled**, each as the design note recommended; the table is in the note. Two consequences:
  the passage browser and codebook display move to explorer 1.3 (rows S4f, S4g), and the passage registry
  opens **survey contract version 2** (rows S4d, S4e).
- **S1a ruled: a shared adjudications file is accepted in version 2, guarded.** S1 is therefore built with
  version 2, not as a change to version 1. Version 1 studies and their signed records are untouched. The
  requester's 1,266 `adjudication-outcome` errors remain until it moves its study to version 2.
- **S7a ruled: open point 5 goes into version 2; open point 2 gets its own design note** (rows S7b, S7c).
- **S6a not ruled.** The operator answered "I don't know. Investigate to formulate the best response." The
  result of that investigation is put to the operator before the question is asked again.
- **Replies sent** for C1 to C8 (`20261211T191323Z-ab3ac9bf`, `20261211T191317Z-eb9e36ae`). The S1a and S7a
  rulings went to the requester with the post-steps question (`20261211T191842Z-b4c2ed52`).
- **Still open inside the rulings:** where the status map of C1 is declared; the registry's field list and
  where its version is carried (asked with S4d's text); gaps 3 to 7 and 9 of issue #243.

- **S6a, the investigation's result** (read-only, in this repository): the contract (4.5) says the frame build
  runs post-steps; the code refuses any study that declares them and writes no frame; the ruling of 2026-11-26
  rested on full-privilege execution with no sandbox and on "no study needs it now", and named the plug-in
  questions and the next contract version as the time to reopen it. A design with six `@security` conditions
  exists and was never built. This repository does not show whether the requester's study declares post-steps
  or how it builds its frame. No mode exists that verifies a frame a study built itself. **Recommendation for
  the operator:** keep refusing; ask the requester what it needs; if the need is real, take a verify-only mode
  (the study runs its steps, the tool checks that only columns were added and records the hash) to version 2.
  The question went to the requester with the S1a and S7a rulings (`20261211T191842Z-b4c2ed52`). S6a is asked
  again when it answers. (Superseded: ruled, fifth entry.)

## Progress, 2026-12-11, fifth entry: step D part 2 ruled; the requester's append test

- **S6a ruled: "Stay deferred; note verify-only".** The requester answered that neither of its studies declares
  post-steps and that a verify-only form would meet any need it foresees. `survey-frame` keeps refusing a study
  that declares post-steps. S6b, S6 and S6m are closed as not run. If a study ever needs post-steps, the form
  to design is verify-only: the study runs its steps; the tool checks that units, order and existing columns
  are byte-identical with only columns added, records the final hash, and (the requester's wish) the names of
  the added columns in the provenance output. The contract text (4.5) still says the frame build runs each
  step; survey contract version 2 (S4d) should say what the tool does today. Reply sent
  (`20261211T193638Z-8cb1d168`).
- **The requester's append test** (its message `20261211T193834Z-3263278c`; a scratch copy with a throwaway
  key, reported by it, not run here): on its gates log migrated to the 24-column header, a new signed row
  appended with and without `expires_at`; the ten legacy rows still verified; the chain check passed with a
  legacy prefix of nine rows; `survey_status.py` at v1.4.2 cleared its four gates. Not tested there: an expired
  or malformed `expires_at`, a HALT row, a second chained append.
- **Two points it raised for us, not yet acted on:** `survey_verify.py` uses the agentteams installed in the
  interpreter's site-packages and ignores one on `PYTHONPATH`, so a tester can verify with an older agentteams
  without noticing (the status output names the version); and agentteams tag v1.4.5 reports itself as 1.4.4.
  Both go to step S2's list.

## Progress, 2026-12-12

- **Step G scope (operator, picker):** "Offline parts now; fetch as a design note". The query-plan runner is
  held. S0 covers a query plan in version 2 studies only (contract 13.8). `survey-validate` and `survey-rows` do
  not call the re-finder. Re-finding uses a separate comparison fold ("Separate comparison fold"); rule 1.10 is
  unchanged.
- **S2a (`@security`): CONDITIONAL PASS** to design. Eleven conditions for any network code; three for the
  offline parts. Fetch receipts (S2f) must restate them.
- **The 191 `locator-missing` errors:** the expectation that step G clears them (lines 22, 29 and 39 above) now
  belongs to row S2f, which holds fetching. The merged offline parts do not fetch.
- **Explorer 1.2 rulings (rows S4c, S4c2):** the person check on passages stays and the projection maps merged
  ids; a reason on a counted row is an error in both files; split values are `key=value` joined with `;`;
  `rollup_rule` on every rolled-up row; a split row's evidence is limited to that split's counted passages; the
  attribution status map is declared in `explorer.json`. Choices not ruled stay labelled "not ruled" in section
  9.1.
- **Merged:** PR #321 (version 2 in the tools; `d995e34`), #322 (explorer 1.2; `54cd400`), #323 (plan P11, not
  this plan's), #324 (the 1.2 projection; `ecaabe1`) and #325 (step G offline parts; `0dc1297`).
- **Follow-ups sent to "step S2's list" on 2026-12-11** (the `survey_ledger.py` message, the expired sign-off
  check, `survey_verify.py` and `PYTHONPATH`, tag v1.4.5's version) were not taken by S2. They are row S2k.

## Progress, later on 2026-12-12

- **S2f and S2q done:** design notes merged as PRs #327 and #328; the fetcher (#329, row S2fm) and the runner
  (#330, row S2qm) merged. Rulings are in the rows. `@security`'s SN-1 to SN-14 replace the S2a network
  conditions, whose text was never recorded.
- **The 191 `locator-missing` errors:** fetching alone cannot clear them (empty locators; rule 1.3). OrthodoxLLM
  writes its locators first (row S2fx).
- **New rows:** S2qa, S2qv, S2ql, S2fl, S2fx (pending); S2fm and S2qm (done, added because no row carried the builds).

## Progress, 2026-12-15, late: S10a done

Three command specifications, read from the requester's one-off tools at OrthodoxLLM `origin/main` `bb50f4f1`
(as data; nothing written there): `docs/design/survey-basis-tally.design-note.md` (item 7, `survey-basis`),
`docs/design/survey-review-page.design-note.md` (item 11, `survey-review`) and `docs/design/survey-reread-sweep.design-note.md`
(item 12, `survey-sweep`). None needs a contract change if its input file is named on the command line; the review and sweep specs
mark where a `study.json` field would instead be a new contract version question (the basis spec has none).
S10b should also rule whether a new command is a section 7 status note or, per `docs/survey-toolkit.md` ("A later
version may add commands"), a new contract version. The item 7 spec recommends
not building the operator sign-off wrapper as a bridge command, since agents may not sign (1.4, 6.2).
S10b (the operator's rulings) is next.

## Progress, 2026-12-15, late: S10b rulings (operator, picker)

- **Item 7, `survey-basis`: build as specified** (S10c) with every recommended answer. The operator sign-off
  wrapper is not built. There is no default share threshold (`--max-share` only), the denominator is all counted
  rows, the tally covers evidence-attribute outcomes only, and a warning exits 0.
- **Item 11, `survey-review`: build as specified** (S10d). The items file is named on the command line and holds
  the bibliography path. `map_section` and `frame_change` are dropped. `evidence_match` is kept uncapped, with
  match counts shown. Unresolved pointers are refused, and the page uses system fonts only.
- **Item 12, `survey-sweep`: build as specified** (S10e). Classes come from a `--sweep` file, and readings carry
  `class, reading, used_context, confidence`, keyed by `evidence_id` and `unit_id`, with no rollup key. The key
  holds final codes per outcome, `--reader` is recorded, and there is no rebuild from an earlier commit.
- **Contract:** each built command enters `docs/survey-toolkit.md` section 7 as a status note. Contract version 1
  is unchanged.
