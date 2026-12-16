# Command specification: `survey-sweep` (a blind second reading of a subset of rows)

**Status:** ruled on 2026-12-15 (row S10b of `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`;
requester's item 12): build as specified, with every recommended option of section 6.
Built as `survey-sweep` (row S10e); its departures from this note are in the command's status note,
`docs/survey-toolkit.md` section 7. It changes no rule of contract version 1.

Requester's words: "prepare blind inputs for a second reading of a subset of rows and record the readings beside
the first, as usury did once for its ruling R-9."

## 1. Source

Read at OrthodoxLLM `origin/main`, commit `bb50f4f1`, with `git show`, as data. Folder
`OrthodoxLLM:Projects/usury/survey/rulings/r9-sweep/@bb50f4f1`:

- `rebuild_input.py` (54 lines), `supplement/build_input.py` (30), `build_part1.py` (206),
  `build_part2.py` (203), `reader-brief.txt` (23);
- the JSON files' shapes only: `sweep-input.blind.json` (366 rows), `sweep-key.json` (366),
  `sweep-input.part{1,2}.json`, `sweep-result.part1.json` (183), `supplement/sweep-result.json` (45),
  `reader-tool-calls.*.json` (keys `reader`, `n_tool_calls`, `calls`);
- `OrthodoxLLM:Projects/usury/survey/rulings/RULINGS.md@bb50f4f1` rows R-9 (lines 14-16) and the inventory report,
  line 46.

**What the one-off did.**

- **Why.** Ruling R-9 chose to "sweep the passages for interest on a debt that is not a loan before ruling on
  scope" (`RULINGS.md` 14). Two later rulings acted on the result (15-16).
- **Selection** (`rebuild_input.py`). From a fixed earlier commit's `attributions.csv`, `evidence.csv` and
  `coding/final.csv` (9-12): units with final codes (28-30), attribution `status == "secure"` (34), each evidence
  id they cite (38-41), `passage` rows only (45).
- **Blind input.** Per row: `evidence_id, unit_id, cell, author_kind, work, evidence_attribute,
  evidence_value, quote` (42-44). `cell` is `person_id|practice` (37). No code, coder or note.
- **Key.** Written separately: `evidence_id, unit_id, cell, unit_class` (48), where `unit_class` is
  `all-NA`, `all-NE` or `some-evaluative` from the final codes (36).
- **Parts.** The input is halved for two readers (51-53). It reproduces the committed files byte for byte and
  writes only to a work folder (3-5, 14).
- **Supplement** (`supplement/build_input.py`). Units whose final codes cite no evidence id were missed; their
  passages are read from the coding packets, which carry no codes (1-3, 18-28).
- **Brief** (`reader-brief.txt`). Six classes (10-15), a list of files the reader must not open (18), leave to
  read surrounding text and say so (19), and the result shape: every input row, in order, with `evidence_id`,
  `unit_id`, `cell`, `class`, `reading`, `used_context`, `confidence` (23).
- **Recording.** Each reader wrote its readings as Python literals in `build_partN.py` and ran it
  (`reader-tool-calls.part1.json`, last calls). The script asserts that every input index has a reading
  (`build_part1.py` 195; `build_part2.py` 192) and writes `sweep-result.partN.json` (part1 196-201).
- **Comparison.** No script at this commit joins results to the key. That step is not in the record.
- **Blinding, as kept.** The key sat in the same folder as the input. The brief's forbidden list (18) does not
  name it. The tool-call logs show a folder listing (first call) and no read of the key, `codes.csv` or
  `final.csv`.

## 2. Proposed command

One command, three modes, run in order.

```
survey-sweep <project> --prepare <selection file> --input-dir <dir> --key-dir <dir> [--parts N]
survey-sweep <project> --record <result file> --sweep <sweep file> --input-file <file> --reader <name> --readings-dir <dir>
survey-sweep <project> --compare --key-file <file> --readings-dir <dir> --report-file <file>
```

`--sweep` names the study's declaration of classes and confidence levels (Q1 (a)). Each flag has one meaning:
`--input-dir` and `--key-dir` are folders `--prepare` writes into; `--input-file` and `--key-file` are single files
it wrote; `--readings-dir` is the folder of readings files; `--report-file` is the comparison's output.

**`--prepare`.**
- *Selection file* (CSV, written by a person, rule 1.3): `unit_id` or `evidence_id`, one column, one per line.
  The tool never selects by code.
- *Reads:* `study.json`, evidence, attribution file; the codes file only to write the key.
- *Blind input* (JSON Lines, canonical, code-point order of `evidence_id`): per evidence row of the selection
  `evidence_id, unit_id, person_id, work, locator, attribute_kind, value, quote`. Never: any codes or
  adjudications row, any coder, evidence `note` or `downgraded_from`, the frame, the rollup.
- *Name:* `sweep-<first 16 hex of the file's SHA-256>.jsonl`, as `survey-packets` names packets. With `--parts N`,
  N consecutive slices, each hash-named.
- *Key* (JSON Lines) in **a different folder** from the input: per row, the input file's hash, `evidence_id`,
  `unit_id`, and per coded outcome the `final` code and its `evidence_ids`, plus the codes file's SHA-256.
  `--key-dir` must not equal or contain `--input-dir`, nor the reverse.
- Provenance (4.6) beside each file. The input's record lists no codes file; the key's does.
- *Existing files.* An input, key or record that already exists with the same bytes is left as it is and reported
  `unchanged` (exit 0). One that exists with other bytes is refused; nothing is written. This matches
  `survey-packets`, `survey-basis --out` and `survey-review`.

**`--record`.**
- *Result file:* JSON list, one object per input row, in input order: `evidence_id, unit_id, class, reading,
  used_context, confidence`. `evidence_id` and `unit_id` are the row keys; both are copied from the input row.
- *Checks:* every input row present once, in order; each row's `evidence_id` and `unit_id` equal the input
  row's; `class` among the declared classes (Q2); `reading` not empty; `used_context` boolean; `confidence` among the declared levels.
- *Writes* `<readings-dir>/<input hash>.<reader>.readings.jsonl`, with provenance naming the input file's hash.
  **Never overwrites:** an existing readings file for that input and reader is refused. A second reader is a
  second file. It never writes the evidence, codes, adjudications, rulings or the key.

**`--compare`.** Joins key and readings by `evidence_id`; writes a CSV with the first reading (final codes)
and each second reading side by side, plus counts by class. It judges nothing and changes no code. Any change to
codes stays an operator ruling and a normal coding step.

**Exit codes.** 0 written or unchanged; 1 refused; 2 usage error (a missing, repeated or malformed flag, as
`survey_core.usage_exit`).

## 3. Refusals

`REFUSED: <message>`, exit 1, nothing written.

- `REFUSED: selection <id> is not a unit or evidence id of the study`
- `REFUSED: selection is empty` / `REFUSED: selection names <id> twice`
- `REFUSED: --key-dir <dir> and --input-dir <dir> are the same folder or one contains the other`
- `REFUSED: <file> exists with other bytes` (prepare: input, key or record)
- `REFUSED: the row files fail their checks; run survey-validate`
- `REFUSED: the study's final codes cannot be worked out; run survey-finalize` (added in the build: the key needs them)
- `REFUSED: selection <id> has no evidence row to read` / `REFUSED: --parts <n> is more than the <m> evidence row(s)
  selected` (added in the build)
- `REFUSED: <file> is out of date: ...` (added in the build, record and compare: rule 4.6)
- `REFUSED: result covers <n> of <m> input rows` / `... row <i>: evidence_id <x>, expected <y>` /
  `... row <i>: unit_id <x>, expected <y>`
- `REFUSED: row <i>: class <c> is not declared` / `... confidence <c> is not declared`
- `REFUSED: <readings file> exists; a reading is never overwritten`
- `REFUSED: key's input hash <h> matches no readings file` (compare)
- `REFUSED: <path> is outside the repository` (rule 1.6: every path read or written stays inside the
  repository; an absolute path, a `..` segment or a link out is refused; a `repo:` path in `study.json`, such as
  an evidence file named `repo:...`, is allowed)
- `REFUSED: <path> is outside the study's folder` (the command's own choice beyond rule 1.6, for the files it
  writes and the files given on its command line: `--input-dir`, `--key-dir`, `--readings-dir`, `--report-file`,
  the selection, sweep and result files. Files named in `study.json` are read wherever rule 1.6 allows)

## 4. What stays study-specific

- The question, the classes and their meanings (the brief, `reader-brief.txt` 9-15).
- Which rows to sweep, and why (a ruling such as R-9).
- Which files a reader must not open, and enforcing it on the reader (a session's tool grant, not this command).
- What the comparison leads to (rulings 15-16).

## 5. Contract impact

The sweep's files are outputs of a new command, each with a provenance record (4.6). They are not row files of
section 4 and add no column to any. A second reading is **not** a codes row: 4.2 allows `pass` `A`, `B` or
`final` only, so recording it as a pass would be a contract change. This spec avoids that.

The classes are a study rule (rule 1.1: no tool carries a topic constant). Two ways to declare them:

- in a sweep file given on the command line, like a `survey-rows` batch: no contract change;
- in `study.json` (for example `sweeps: [{id, question, classes, confidence}]`), or required to be covered by a
  gate: **OPERATOR QUESTION: new contract version** (Q1).

## 6. Open questions for S10b

**Q1. Where the classes are declared.**
- (a) A sweep file named on the command line (`--sweep <file>`, with `id`, `classes`, `confidence`), listed in
  provenance. **Recommended**: no contract change.
- (b) A new `study.json` field. OPERATOR QUESTION: new contract version.
- (c) As (a), and the command refuses unless a gate (S5) covers the sweep file. A new rule for a new command
  only; the operator decides if that counts as a contract change.

**Q2. Fixed fields of a reading.**
- (a) `class, reading, used_context, confidence` as in the brief (23), with `evidence_id` and `unit_id` as row keys
  (the brief's `cell` is Q3). **Recommended**: parity.
- (b) `class` and `reading` only; others optional.

**Q3. `cell` in the blind input.** The one-off gave `person_id|practice` (37).
- (a) Give `person_id` and `unit_id`, no rollup key. **Recommended**: a rollup key is a passage attribute, not a
  code, but it is not needed to read a quote.
- (b) Add declared `unit.rollup_by` values.

**Q4. What the key holds.**
- (a) The final codes per outcome. **Recommended**: the raw first reading; a study may summarise it.
- (b) A summary class like `unit_class` (36). Study-specific; left to the study.

**Q5. Reader identity.**
- (a) `--reader <name>` free text, recorded. **Recommended**.
- (b) None (the one-off used `part1`, `part2`, `supplement`).

**Q6. A rebuild from an earlier commit** (`rebuild_input.py` 9-14).
- (a) Not supported; the input's provenance hashes allow a check. **Recommended**.
- (b) Add `--at <commit>`. Reads git; larger.

## 7. Tests the build step should add

- Invented study: `--prepare` writes input and key; no input byte contains a code, coder, adjudication or
  evidence `note`.
- `--key-dir` equal to, inside, or containing `--input-dir`: refused.
- `--prepare` run twice: second run reports `unchanged`, exit 0; an existing input or key with other bytes:
  refused, nothing written.
- Evidence file named `repo:...` in `study.json`: read; a command-line path outside the study's folder, or any
  path outside the repository: refused.
- Input name is hash-based and names no part or pass; `--parts 2` gives two slices covering all rows once.
- Same inputs twice: identical bytes (rule 1.5); input provenance lists no codes file.
- `--record`: missing row, extra row, wrong order, mismatched `evidence_id` or `unit_id`, unknown class, empty reading, non-boolean `used_context`:
  each refused.
- `--record` twice for the same reader: second refused; a second reader: a second file.
- After `--record`, evidence, codes and adjudications are byte-unchanged.
- `--compare`: side-by-side rows match hand-joined data; changes no study file.
- Selection by unknown id, empty or duplicate selection: refused.
- Bridge: `survey-sweep` is routed and refuses `--root`.
