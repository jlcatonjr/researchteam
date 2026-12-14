# Design note: an append-only archive of S0 manifests, for a looser `survey-queryplan --verify`

**Status:** ruled design (operator, 2026-12-13, in the session's picker): Q1 A adopt, Q2 A counts under
`--strict` with its own label (@security condition 5), Q3 A ledger folder, Q4 A no backfill. Not built; the build
needs its own @security review. Originally a draft for the operator's rulings (plan `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`,
row S2qa). Nothing here is built. Until the questions in section 5 are ruled, `--verify` stays strict (operator
ruling, 2026-12-12, with the PR #330 merge).

## 1. The problem

A query-plan run record stores `s0`: the hash of gate S0's cleared manifest when the round ran. `--verify` checks
each round's record against S0's **current** cleared manifest (contract 13.9). Every manifest lists the
specification first (6.1), so any edit to `study.json` changes S0's manifest hash. Once the operator re-signs S0,
every earlier round fails `--verify` with "the record's s0 is not gate S0's current cleared manifest hash". This
happens even when the plan and corpus are unchanged and re-running the plan gives the same record.

The only ways forward today are to discard those rounds or to run them again. In both cases the history the
rounds recorded is lost.

## 2. What @security requires (conditions recorded with row S2qa)

1. The archive is content-addressed and append-only.
2. The old sign-off row is verified **now**, at `--verify` time, not trusted because it once verified.
3. No HALT binds that row or the gate.
4. The archived manifest lists the plan's hash, the same hash the round's `method` names.

## 3. Proposed design

**Where the archive lives.** It goes in `<ledger folder>/manifests/S0/sha256-<hash>.json`, beside the per-study
sign-off log (6.2). Each file holds a manifest's exact bytes, and the name is the SHA-256 of those bytes.

**Writing.** `survey-manifest S0` writes the manifest it builds into the archive as well. If a file with that name
already exists, it must have identical bytes; if it does not, the command refuses. The command never rewrites or
deletes an archive file. A CI check refuses any commit that changes or removes a tracked archive file, because
git history is what makes "append-only" hold.

**Checking.** For a round whose record `s0` differs from S0's current cleared hash, `--verify` accepts the round
as *verified under an earlier S0* only when every one of these holds:

- (a) `sha256-<s0>.json` exists in the archive, and its bytes hash to `<s0>` (condition 1);
- (b) the row for action `survey-signoff/S0/<study id>:sha256-<s0>` verifies now with the current approver list
  and verify keys: it is a valid PASS, not consumed and not superseded by a later non-PASS row. A sign-off made
  with a key that has since been retired fails here (condition 2);
- (c) no HALT binds that action or gate S0 (condition 3);
- (d) the archived manifest lists the plan path with the hash that the round's `method` names, and the
  specification entry is well-formed (condition 4);
- (e) the plan and corpus checks and the re-run are unchanged: the fresh record must equal the stored record
  byte for byte.

The output says `re-run; the record matches (verified under earlier S0 sha256-<s0>)`. Under `--strict` such a
round counts as verified. Any round that fails (a) to (d) still fails as it does today.

**What does not change.** The runner still needs S0 to be `CLEARED` for the current manifest before it writes a
new round. Rounds that ran an earlier plan or corpus are still reported as "not re-run".

## 3a. @security's conditions on this design (CONDITIONAL PASS, 2026-12-13)

1. `s0` must match `^[0-9a-f]{64}$` before any path is built. The archive file is read with `read_contained`:
   size-capped, no symbolic links, and resolving inside the ledger folder.
2. The signature check is a variant of `verify_signoff` that takes the archive file as the request. It runs
   all of `row_refusal` and agentteams' check on that file, and the file is in both snapshots. An
   `UNAVAILABLE` result means "S0 not checked", never "verified".
3. A HALT is found by the same scan `gate_status` uses. An unretracted HALT on `survey-signoff/S0/<study>`, or
   on the gate, binds every archived hash. This is how the operator revokes one old manifest without retiring a
   key.
4. An earlier-S0 round is accepted only while S0 is CLEARED for the current manifest and that manifest lists the
   current plan bytes.
5. Every earlier-S0 result keeps its own label in all output, under `--strict` too.
6. Archive files are created exclusively (`O_EXCL`, no following of symbolic links). The CI append-only check is
   a required check. A PR that changes that check or deletes an archive file needs a `@security` PASS naming
   those paths.

The implementation needs its own `@security` review.

## 4. Costs and risks

- **More trust surface.** A retired key's rows stop verifying, which is correct. But a compromised key that was
  never retired keeps old rounds valid. That is the same exposure the current gate already has.
- **Archive growth.** One small file per S0 signing; this is negligible.
- **A second reader of the sign-off log.** The check has to reuse the gate module's verifier, not reimplement it.

## 5. Questions for the operator

| # | Question | Options | Recommended |
|---|---|---|---|
| Q1 | Adopt the looser rule at all? | A: yes, as in section 3; B: no, keep it strict and close S2qa | A |
| Q2 | How `--strict` treats an earlier-S0 round | A: counts as verified; B: reported but fails `--strict` | A |
| Q3 | Archive location | A: inside the ledger folder; B: a sibling `manifests/` under the study | A |
| Q4 | Backfill manifests that are already signed | A: no; only manifests written after the build; B: rebuild past manifests from git history | A |

The design needs @security's review of its final text before it is ruled, and an implementation PR afterwards.
