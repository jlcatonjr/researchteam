# Command specification: `survey-basis` (own words against reported, by reporter)

**Status:** ruled on 2026-12-15 (row S10b of `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`;
requester's item 7): build as specified, with every recommended option of section 7. Built as `survey-basis` (PR #374).
It changes no rule of contract version 1.

## 1. Source

Read at OrthodoxLLM `origin/main`, commit `bb50f4f1` (`bb50f4f120075313907863ac6f1cc83464adf9b9`), with
`git show`, as data:

- `OrthodoxLLM:survey/tools/basis.py@bb50f4f1` (79 lines);
- `OrthodoxLLM:survey/operator/signoff.sh@bb50f4f1` (80 lines);
- `OrthodoxLLM:survey/signoff.py@bb50f4f1` (254 lines), which the wrapper calls;
- `OrthodoxLLM:reports/2026-12-11-survey-pipeline-s10-inventory.md@bb50f4f1` (lines 50-51, 67).

**What `basis.py` does today.**

- It runs as `basis.py <project_dir> [--max-share 0.2]` (line 5, 56).
- It takes each outcome whose source is `evidence-attribute` (31-33), and the evidence rows of that attribute
  whose tier is counted (34).
- It counts those rows by `basis` and, for `reported` rows, by `reporter` (35-46). It reads both columns as
  recorded; it derives nothing (9, "contract rule 3").
- It lists three problems: `reported` with no reporter, `own` naming a reporter, and a basis that is neither
  (38-43).
- It prints, per outcome, the row count, the basis counts and the legacy-exception count (66-67), then the five
  most frequent reporters with their share (68-71). The share is of all counted rows of the outcome, own rows
  included (69).
- A reporter above `--max-share` gets `WARN: dominant reporter` (70). The default is 0.2 (56). The docstring
  gives the reason: one 1909 encyclopedia supplied about a quarter of one study's positions (12-13).
- Exit 1 on any problem; a warning alone exits 0 (13, 75). It writes no file.

**What `signoff.sh` does today.** An operator-only wrapper ("never from an agent session", line 2). It refuses
when `CLAUDECODE` is set (38); requires `AGENTTEAMS_TRUSTED_BIN` outside the repository, version 1.2.0 or later
(39-44); requires the team dir's log to have signature columns and `enforce_decision_signing` on (45-49); checks
`SIGNER` against the approver list (50-52) and `KEY_ID` against a pattern, a hard-coded frozen-key list and a
key file (53-57); runs a main-log HALT check (59); writes a decision spec through `signoff.py request` and fills in
author and key id (61-68); shows `RETROACTIVE-SIGNING.md` if present and asks for `REVIEWED` (69-75); shows the
manifest and spec (76-77); signs with `--sign-decision` (79); and verifies with `signoff.py verify` (80).

## 2. Proposed command

```
survey-basis <project> [--max-share <fraction>] [--out <file>]
```

- **Inputs.** The study's `study.json`; the evidence file it names (4.1 columns `id, attribute_kind, tier,
  basis, reporter` are read); the legacy exceptions file if declared. Nothing else.
- **Selection.** As today: outcomes with `source.kind == "evidence-attribute"`, rows of that attribute in a
  counted tier.
- **Report (stdout).** Per outcome: counted rows; counts by basis; every reporter of a `reported` row with its
  count and share; the legacy-exception count (4.6). The share is stated with its denominator (see Q3).
- **Warning.** A reporter whose share exceeds `--max-share` is printed `WARN: dominant reporter`. With no
  `--max-share`, no share is judged (see Q2).
- **`--out`.** Optional JSON file inside the study's folder, canonical JSON, with a `provenance` field (4.6).
  An existing file with other bytes is refused, as `survey-packets` does.
- **Exit codes.** 0: report printed (warnings allowed). 1: refused. 2: usage error, including a `--max-share`
  that is not a number from 0 to 1 (`error: --max-share is a number from 0 to 1` on stderr; as
  `survey_core.usage_exit`, and as `survey-fetch --limit` and `survey-queryplan --time-limit` treat a bad value).

**Evidence checks first.** The three problems of `basis.py` are already the contract's rules `counted-basis`,
`reported-reporter` and `own-reporter` (4.1; `scripts/survey/survey_evidence.py` 223-227). The command runs the
evidence checks before tallying and refuses if they fail (rule 1.2). It does not keep its own copy of the
rules. In a `legacy` study, a listed breach does not fail (4.1); its row is tallied under its basis as recorded,
including an empty one, and counted apart.

## 3. Refusals

Each prints `REFUSED: <message>` and exits 1 (`survey_core.refuse`).

- `REFUSED: <spec> is malformed; run survey-validate`
- `REFUSED: the evidence file fails its checks (<n> findings); run survey-validate` (findings printed first)
- `REFUSED: no outcome has an evidence-attribute source; nothing to tally`
- `REFUSED: evidence format "plugin": <reason the reader failed>` (a reader plug-in that cannot supply
  `basis` and `reporter` is refused, never defaulted)
- `REFUSED: <out> exists with other bytes` / `REFUSED: <out> is outside the study's folder, or is
  reached through a symbolic link` / `... is outside the repository` / `... is not an allowed path`

## 4. What stays study-specific

- Which outcomes take their source from evidence (the specification).
- Whether a dominant reporter matters, and what is done about it (a ruling, not a tool's).
- The threshold, if the study wants one (Q2).

## 5. Contract impact

None. The command reads only files and columns version 1 already defines (3; 4.1) and writes, at most, an
output with a provenance record as 4.6 requires. It adds no field to `study.json`. Adding it to section 7's table
is a status note, as `survey-queryplan` was (section 7: "No rule is changed by these notes beyond 4.4's status note and 5.4's amendment"). No OPERATOR QUESTION on contract version.

## 6. The sign-off wrapper: overlap, and whether it is a command

**Overlap with the toolkit.**

| `signoff.sh` step | Toolkit today |
|---|---|
| Write manifest and decision spec (61-68) | `survey-manifest <gate>` writes the manifest and prints the spec to sign (`survey_manifest.py` 165-183) |
| Verify (80) | `survey-status` (`survey_gates.verify_signoff`) |
| Team dir from the ledger (33-36) | `survey_ledger.check_ledger` (6.2) |
| Log signature columns, signing on (45-49) | `survey_ledger.LOG_HEADER` (the 24 columns, `prev_digest` and `signature` among them) |
| HALT check of the main log (59) | 6.2's HALT rule, every generated team location |
| agentteams >= 1.2.0 (42-44) | toolkit requires 1.3.0 (6.2) |
| Two hard-coded frozen key ids (55) | not checked; a removed key file stops clearing (6.2) |
| `CLAUDECODE` refusal, trusted-bin outside repo, signer on list, `REVIEWED` prompt (38-41, 50-52, 69-75) | not present; 6.2 says the operator signs "with one handoff script", which the toolkit does not ship |

**Assessment.** Everything except the operator-side guard rails already exists in `survey-manifest` and
`survey-status`. The guard rails belong to a script the operator runs, not to an agent-run bridge command. A
`survey-signoff` bridge command would invite an agent to run the signing path, which rule 1.4 and 6.2 forbid.
So the wrapper should not be a `survey-<verb>` command. See Q1.

## 7. Open questions for S10b

**Q1. The sign-off wrapper.**
- (a) Drop from S10c. Ship nothing; the requester keeps its script. **Recommended**: the toolkit's commands
  already cover the agent side, and the frozen-key list (line 55) is one repository's key history.
- (b) Ship an operator handoff template (not a bridge command) that calls `survey-manifest` and
  `survey-status`, with the guard rails of lines 38-57 and no hard-coded key ids. Needs `@security` (S10c note).
- (c) Refer to infrastructureManagement, which the inventory names as the other candidate (line 51).

**Q2. Threshold default.**
- (a) No default: without `--max-share` the report gives shares and judges none. **Recommended**: section 3 says
  no tool supplies a default silently, and 0.2 rests on one study's experience (12-13).
- (b) Keep 0.2 as the default, printed in the report.

**Q3. Denominator of the share.**
- (a) Share of all counted rows, as today (69), and say so. **Recommended**: parity with the reference.
- (b) Share of `reported` rows only.
- (c) Both.

**Q4. Codes outcomes.** Codes and adjudication rows also carry `basis` and `reporter` (4.2).
- (a) Evidence-attribute outcomes only, as today. **Recommended**: parity; extend later on request.
- (b) Also tally final codes.

**Q5. Does a warning change the exit code?**
- (a) No (0), as today (13). **Recommended**.
- (b) Add `--strict`, exit 1 on a warning.

## 8. Tests the build step should add

- Invented study, two evidence-attribute outcomes: counts by basis and reporter equal hand counts.
- Rows in a non-counted tier and of another attribute are left out.
- An evidence file failing `reported-reporter` is refused before any tally, exit 1, nothing written.
- Legacy study with a listed `counted-basis` exception: tallied, counted apart, exit 0.
- `--max-share 0.2`, reporter at 0.25: warning, exit 0; at exactly 0.2: no warning (strict "exceeds").
- Without `--max-share`: no warning line.
- `--max-share 1.5` and `--max-share abc`: each a usage error, exit 2, nothing written.
- `--out`: byte-identical on a second run (rule 1.5); provenance lists spec and evidence file; refused when the
  file exists with other bytes, or lies outside the study's folder.
- A study with no evidence-attribute outcome: refused.
- Bridge: `survey-basis` is routed and refuses `--root`.
