# P9.1, P9.2, P9.3 and P9.6: verification results (read-only, 2026-12-11)

Read-only check by a subagent for plan P9 (`w50-p9-ledger-reconciliation-and-cleanup`); nothing was changed. The evidence comes from `references/plans/`, `git log`, `git tag`, `gh pr list --state all` and `git worktree list`.

## 1. P9.1: part A rows

| Source (`references/plans/`) | Row | Recorded | Evidence | Verdict |
|---|---|---|---|---|
| `open-1119-p4-unreproduced-test-failure.steps.csv` | 4 | in progress | Commit 7acdf68 ("P4 runs and closing") merged in PR #235 (merge 69c89e1, 2026-11-20). `open-1119-p4-runs.md` and `open-1119-p4-test-triage.md` exist. `workSummaries/daily/2026-11-20.md` line 140 says "P4 closed": 25 runs, 0 failures. | **DONE** for the record part. The row's second part, "orchestrator deletes the scratch files", cannot be checked from git. |
| `open-items-execution-2026-11-20.steps.csv` | 25 | in progress | PR #240 merged 2026-11-21, merge commit 6ea20df, which is an ancestor of `origin/main`. | **DONE** |
| `open-items-metaplan-2026-11-19.steps.csv` | 12 | blocked | The plan's own note at line 68 says P1 phases 1 and 2 "are carried by `release-1.3.0.metaplan.md` … T1, T2 and T6". In P1's steps, 1.1 to 2.4 are all `superseded` by those plans. T6 has 11 of 11 rows done; T1 and T2 have only done or superseded rows. The term-index core switch is PR #256 (merge e15b3fb, 2026-11-24, inside tag v1.3.0). The agentteams 1.3.3 pin is PR #285 (1f56296). | **SUPERSEDED** by release-1.3.0 T1, T2 and T6 (shipped in v1.3.0) |
| `survey-tools-2026-11-23.steps.csv` | A | pending | PR #263 (507cc94) | **DONE** |
| same | B | pending | PRs #264 (7db59bb), #267 (f22ac9d), #269 (251b1f0) | **DONE** |
| same | C | pending | PRs #270 (aa578bc), #272 (599dc90) | **DONE** |
| same | D | pending | Part 1 is PR #273 (40c9902). Part 2, running post-steps, was deferred by the operator on 2026-11-26 (H5 step D1 notes). | **Part 1 DONE.** Part 2 was open when this was read; since closed as not run by the operator's ruling of 2026-12-11 ("Stay deferred; note verify-only"; P2 rows S6a to S6m). At the time: **STILL OPEN** and moved to P2 S6. |
| same | E, G, H | pending | No PR. Owned by the P2 plan (`orthodoxllm-survey-toolkit-completion`), steps S3, S2 and S5. | **STILL OPEN** when read, moved to P2. Since: E is done (PR #316, merged 2026-12-11); G and H are still open. |
| same | F | pending | PR #266 (df97881), plus #265, #268 and #271 | **DONE** |
| `post-1.3.0-h5-survey-tools-a-d.steps.csv` | X1 | pending | No record of the requester's parity run. Rows D2 and F9 record only partial checks. | **STILL OPEN**, moved to P2 S8 |
| `post-1.3.0-high-items.metaplan.steps.csv` | M11, M13 | pending | See section 3 | **STILL OPEN** (both) |
| `wave-1.3.3-pr-management-integration.steps.csv` | B1 to B4 | deferred | There is no `dev` branch locally or on `origin`. P7 states that part B was not done. | **STILL OPEN**, moved to P7 |
| `hidden-material-2026-11-14.steps.csv` | 4 | halted | The work is in the infrastructureManagement repository, which I did not check. | **CANNOT TELL** (operator-held, P8) |
| `ps2-repo-management-2026-11-14.steps.csv` | 4 | open | Waits for the operator's decision on `tmp/` originals; nothing in git records one. | **STILL OPEN** (operator-held) |
| `post-1.3.0-h3-retire-op-2026.steps.csv` | 17 | pending | Disposition of the old private key is done outside git by the operator. | **CANNOT TELL** (operator-held) |

**Correction to the plan text:** survey steps A to D part 1 and F did not ship in 1.3.x. They were merged on 2026-11-25 and 2026-11-26, after v1.3.0 (2026-11-24). `git tag --contains` lists v1.4.0 as the first tag holding 40c9902 and df97881, and v1.3.1 is not among them.

## 2. P9.2: the frozen `AGENTS.md` restore after a killed run

**What item 2 says was wrong:** the restore runs only while the process is alive. The proposed fix was to snapshot the bytes under `.git/` and restore them at the next `_frozen_begin`, with a regression test sketched in `references/plans/open-p5/repro-result.md`.

**Verdict: NOT FIXED.**
- In `researchteam/_update_cmd.py`, `_frozen_begin` (line ~636) still reads `AGENTS.md` into memory only (`agents_md = (root / AGENTS_MD).read_bytes()`).
- `_frozen_end` (line ~670) restores from that in-memory copy inside the `finally` of `_guarded`. A SIGKILL or a harness timeout therefore loses it.
- Nothing writes under `.git/`, and `_frozen_begin` has no restore-on-start path.
- No test covers a killed run. A search of `tests/` finds no `_frozen_begin` or kill test related to this.
- Commits on `main` since 2026-11-14 that touch `_update_cmd.py`, `_frozen.py` or the tests address other matters: b473448 (docs about private imports), 8542e2b (test import setup) and e58817d (term-index).

As P9's plan provides, this becomes a small plan of its own.

## 3. P9.3: the post-1.3.0 metaplan (`references/plans/post-1.3.0-high-items.metaplan.steps.csv`)

| Row | Status | Evidence checked |
|---|---|---|
| M1 to M4 | done | Plan-writing and review rows; the commits are cited (789bc4e, 0e58084). I did not re-audit these. |
| M5 | done | H1 steps: 5 of 5 done |
| M6 | done | #262 (f97e9d3) and #263 (507cc94), both on `main`. H2 steps: 5 of 5 done. |
| M7 | done | #264, #265, #266, #267, #268, #269 and #271 are all merged |
| M8 | done | #270 and #272 are merged |
| M9 | done | #273 (40c9902) is merged. Part 2 was deferred and now sits with P2 S6. |
| M10 | done | #275 (8e827f9) and #277 (c0a8468) are on `main`. H3 step 16 was done by #283 (e8ad83a). H3 step 17 is still pending (operator). |
| M11 | pending | H4, the fleet-agent Tier-1 App authorization row. Its 10 steps in `post-1.3.0-h4-app-authorization.steps.csv` are all pending. The branch is `governance/fleet-agent-tier1` at 25b77f2: 5 commits ahead of `main`, not merged, no PR. **What remains:** wait for the operator's request; then re-date the spec, merge `main` into the branch, run checks without signing, have the operator sign with script 26, merge, and return the exception cap. It is carried to P8 item 1. |
| M12 | done | `workSummaries/daily/2026-11-25.md` and `2026-11-26.md` exist |
| M13 | pending | The read-only close-out audit, which is P9 part B. **What remains:** write the audit note, recording M11 as carried. |

Apart from M11 and M13, every row is `done`, and M5 to M12 have merge or file evidence. Two residues are recorded inside rows marked done rather than as open rows: H3 step 17 and survey step D part 2.

## 4. P9.6: branches and worktrees

There are 216 local branches; 203 are merged into `origin/main` (by ancestry). No PR was open in the repository when this was read (earlier on 2026-12-11, before PRs #313 to #318).

### Grouped: merged and unused (189 branches, 0 ahead, no worktree)

- **184 branches, ancestor of `main` and a merged PR exists**, last commits from 2026-07-09 to 2026-12-09. The prefixes are `agentteams/`, `backport/`, `build/`, `chore/`, `ci/`, `docs/`, `feat/`, `fix/`, `governance/`, `merge-forward/`, `pin/`, `plan/`, `plans/`, `records/`, `release-prep/` (not protected), `test/` and `tests/`. Examples: `feat/survey-tools-a` through `-d` and `-f2` (#263 to #273), `release-prep/v1.1.2` through `v1.2.1`, and `records/v1.1.5-cut` through `v1.2.1-cut`. The full name-to-PR list can be regenerated from `git branch --merged origin/main` joined with `gh pr list --state merged`.
- **1 branch, ancestor of `main` with no PR:** `fix/pr-303-advisor-notes` (2026-12-09; its upstream is the removed head of #303).
- **4 branches, ancestor of `main`, made by Claude Code subagent worktrees:** `worktree-agent-a6799ff…`, `-ab94b1c…`, `-ad72626…`, `-adfcd5d…` (2026-12-11). These belong to the agent worktrees currently in use, so I classify them as **in use or unknown**.

### Individually: not clearly merged

| Branch | Upstream | Ahead/behind `main` | PR | Last commit | Class |
|---|---|---|---|---|---|
| `chore/agentteams-1.1.0-rc.14` | gone | 4/675 | #137 closed | 2026-11-03, rc.14 decision spec (unsigned) | unmerged work |
| `chore/agentteams-agent-update-20260908` | gone | 1/980 | #18 merged (not by ancestry) | 2026-09-08 | merged via PR; unused |
| `fix/validator-allow-vscode-tasks` | gone | 1/984 | #13 merged | 2026-09-01 | merged via PR; unused |
| `fix/validator-exempt-bridge-inventory` | gone | 1/981 | #16 merged | 2026-09-02 | merged via PR; unused |
| `fix/validator-fence-count-real-markers` | gone | 1/983 | #14 merged | 2026-09-02 | merged via PR; unused |
| `feat/survey-tools-f` | `origin/main` | 7/262 | none | 2026-11-25 | unmerged work. The name suggests #266 (`-f2`) superseded it; contents not compared. |
| `fix/survey-ledger-log-header` | `origin/main` | 1/262 | none | 2026-11-25 | unmerged work. The name suggests #265 (`-header2`) superseded it; not compared. |
| `chore/root-owned-agentteams-1.3.0` | origin | 4/274 | none | 2026-11-25, script 32 | unmerged work; has a worktree |
| `docs/install-pins-v1.1.2` | origin | 1/612 | #156 closed | 2026-11-12 | unmerged work; has a worktree |
| `feat/briefing-records` | origin | 3/681 | #135 closed | 2026-10-30 | unmerged work; has a worktree (P4) |
| `governance/fleet-agent-tier1` | origin | 5/338 | none | 2026-11-23 | unmerged work; has a worktree (H4) |
| `test/roster-equality-across-surfaces` | `origin/main` | 1/0 | none | d4cf9b0, 2026-12-11 16:47 (P6.4) | in use: new commit today, locked worktree |

### Protected (`release/`, `archive/`)

| Branch | Ahead/behind | PR | Last commit | Worktree |
|---|---|---|---|---|
| `archive/fix-autosync-cooldown-safe-installs-wip` | 1/618 | none | 2026-11-14 | none |
| `archive/w50-uncommitted-render-2026-12-09` | 2/34 | none | 2026-12-11 | none |
| `release/1.4` | 0/26 | none | 2026-12-09 | `researchteam-wt-pin-143` |
| `release/final-1.3.0` | 0/298 | #261 merged | 2026-11-24 | none |
| `release/pin-agentteams-1.3` | 0/329 | #254 merged | 2026-11-24 | `researchteam-wt-pin13` |
| `release/prep-1.3.0` | 0/303 | #260 merged | 2026-11-24 | none |
| `release/v1.4.0-pin-agentteams-1.4.0` | 0/38 | #302 merged | 2026-12-06 | none |

### Worktrees

Paths are relative to the repository's parent folder.

| Path | Branch | Uncommitted files | Another session? | Class |
|---|---|---|---|---|
| `researchteam` (main) | `main` | 2 (untracked `.github/hooks/`, `.mcp.json`) | yes (this session) | in use |
| `.worktrees-at140-core/researchteam` | `chore/agentteams-140-canonical-debridge` (#303 merged) | 0 | no recent files | merged and unused |
| `researchteam-wt-at11-gov` | `governance/agentteams-1.1` (#115 merged) | 2 (two `docs/open-items-2026-10-19` files modified) | no recent files | in use or unknown (holds uncommitted work) |
| `researchteam-wt-briefing-records` | `feat/briefing-records` | 0 | no recent files | unmerged work |
| `researchteam-wt-docpins` | `docs/install-pins-v1.1.2` | 0 | no recent files | unmerged work |
| `researchteam-wt-h3b` | `chore/root-owned-agentteams-1.3.0` | 0 | no recent files | unmerged work |
| `researchteam-wt-mgr-roster` | `chore/authorize-infrastructure-management` (no upstream; at #140's merge) | 2 (`brief.json`, `.github/agents/_build-description.json`) | no recent files | in use or unknown (holds uncommitted work) |
| `researchteam-wt-pin-143` | `release/1.4` | 0 | no recent files | protected |
| `researchteam-wt-pin13` | `release/pin-agentteams-1.3` | 0 | no recent files | protected |
| `researchteam-wt-soak13` | detached at 440b526 (#259 merge) | 0 | newest file 2026-11-26 | merged and unused |
| `researchteam-wt-survey-toolkit` | `governance/fleet-agent-tier1` | 0 | no recent files | unmerged work (H4) |
| `researchteam-wt-w50-dryrun` | `chore/w50-render-agentteams-1.4.5` (merged) | **110** | newest file 2026-12-11 12:39 | in use or unknown |
| `researchteam.worktrees/vulnscan-mirror` | detached at a55767b (#305 merge) | 0 | newest file 2026-12-10 | in use or unknown |
| `researchteam/.claude/worktrees/agent-a6799ff…` | `docs/survey-contract-version-2-text` | 1 | locked by a running Claude agent | in use |
| `researchteam/.claude/worktrees/agent-ab94b1c…` | `fix/issue-236-citation-advisories` | 2 | locked | in use |
| `researchteam/.claude/worktrees/agent-ad72626…` | `feat/survey-step-e-projection` | 0 | locked | in use |
| `researchteam/.claude/worktrees/agent-adfcd5d…` | `test/roster-equality-across-surfaces` | 0 | locked; committed today | in use |

There are 16 linked worktrees, not the 11 the plan counted. The difference is the four locked agent worktrees plus `vulnscan-mirror`. I recommend that nothing be deleted.

## Could not determine

- P4 row 4: whether the scratch files were deleted, since they were outside git.
- Hidden-material row 4 and the infrastructureManagement worktree: they live in another repository, which I did not inspect.
- H3 row 17 and ps2 row 4: these are operator actions outside git.
- Whether `feat/survey-tools-f` and `fix/survey-ledger-log-header` are fully contained in #266 and #265. I inferred it from the names and did not diff them.
- Whether `researchteam-wt-w50-dryrun` (110 dirty files, touched today) and `vulnscan-mirror` are used by another session: there is no lock file, so I record both as unknown.
- I did not re-check M1 to M4's review outcomes; only their cited commits are recorded.
- The branch counts moved during the check (216 local branches against the plan's 206). The agent worktrees are creating branches and commits while this runs.
## Audit of this file (P9.1, P9.3), 2026-12-12

`@conflict-auditor`, read-only. Section 1: every verdict is supported or partly supported; the two rows that had
gone stale (survey D part 2, and E) are corrected above. Three rows rest on commit or pull-request claims that no
tracked file corroborates (execution row 25 and PR #240; PRs #256 and #285; commits 789bc4e and 0e58084).

**Close-out note for the post-1.3.0 metaplan (row M13).** M1 to M10 and M12 are done: H1, H2 and H6 closed in
full; H5 steps A to D part 1 merged (PRs #263 to #273); H3 retired the old key (PRs #275, #277) and its step 16
was done in PR #283. Carried: M11 (H4) to plan P8 item 1 ("still waiting", 2026-12-11); H3 step 17 to P8 item 4;
H5 row X1 to the survey plan's S8. H5 step D part 2 was closed by ruling. M13 does not wait for H4, as the
handoff file and plan P9 allow.

**Six items of the handoff file `references/plans/post-1.3.0-high-items.handoff.md` were carried in no week 50
plan.** They are now rows P9.12 to P9.17 of plan P9, listed for the operator, not closed: the plug-in questions
(vantage module, evidence reader); moving the family-HALT scan in `scripts/survey/survey_ledger.py` to the
upstream open-HALT listing; Python 3.14 in CI; removing the GitHub App installation from this repository; the old
key's name still in the memory indexes; an upstream observation not yet passed on.

## Adversarial qualifications (P9.4), 2026-12-14

`@adversarial` (CONDITIONAL PASS, 2026-12-14) identified three qualifications applied here before P9.7 closes:

1. **Omitted handoff items (`references/plans/post-1.3.0-high-items.handoff.md`):**
   - `tmp/by-week/2026-W48/operator/` release cut logs (lines 108–112): already tracked as operator-held in Plan P8 item 7 (scrub and commit after operator review, or record not kept).
   - Unconfirmed release-coordinator read / missing C6 before-note (lines 78–80) and unconfirmed upstream H3 request (lines 91–92): informational notices from 2026-11-26; superseded by subsequent 1.4.x and 1.5.x release coordination on the bus.
2. **Scoped verification in section 3:**
   - M1–M4 were not re-audited (cited commits `789bc4e`, `0e58084` only); M5 (H1) and M12 (daily summaries) were checked by status/file presence.
   - H6 is closed **except** row `P9.13` (moving the interim family-HALT scan in `scripts/survey/survey_ledger.py` once upstream `agentteams` exposes a public open-HALT listing).
   - M7/M8 merged PRs `#264` (`7db59bb`), `#265`, `#266` (`df97881`), `#267` (`f22ac9d`), `#268`, `#269` (`251b1f0`), `#270` (`aa578bc`), `#271`, `#272` (`599dc90`).
3. **Per-row verification dates in section 1:** All section 1 verdicts were gathered on 2026-12-11 and audited on 2026-12-12 (only survey D part 2 and E were refreshed on 2026-12-12; G was subsequently merged in PRs #325/#329/#330 on 2026-12-12, and operator-held rows remain with Plan P8).
4. **Picker rulings of 2026-12-14:** `P9.12` ruled Option A (spec-only v2 declared static CSV identity file hashed in S0; `evidence-plugin` stays refused); `S7b` ruled Option A (defer author-study frame until a concrete study needs it; `S7c` closed as not run).

