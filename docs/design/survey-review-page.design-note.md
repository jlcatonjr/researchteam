# Command specification: `survey-review` (a review page of ruled or open items)

**Status:** ruled on 2026-12-15 (row S10b of `plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`;
requester's item 11): build as specified, with every recommended option of section 6. Built as `survey-review` (PR #377).
It changes no rule of contract version 1.

Requester's words: the page "lists the ruled items of a study with their options and pointers to the record.
Today usury's builder parses the prose of an audit document; the general form would read a declared item file."

**Extended 2026-12-16:** `--with-errors` writes an unfinished page where the evidence checks fail, under an exception to
rule 1.2; see `docs/design/survey-review-open-errors.design-note.md`. Everything below holds without that option.

## 1. Source

Read at OrthodoxLLM `origin/main`, commit `bb50f4f1`, with `git show`, as data:

- `OrthodoxLLM:Projects/usury/survey/page/review/build_review.py@bb50f4f1` (91 lines);
- `OrthodoxLLM:Projects/usury/survey/page/review/template.html@bb50f4f1` (102 lines);
- `OrthodoxLLM:Projects/usury/survey/page/review/review-items.json@bb50f4f1` (17 lines);
- `OrthodoxLLM:reports/2026-12-11-survey-pipeline-s10-inventory.md@bb50f4f1` (lines 37-38, 63, 108).

**What the builder does today.**

- Item text comes from prose. `open_items()` reads `05-adversarial-conflict-audit.md` and takes each table
  row matching `| R-<n> | ... |` as item, problem and action (20-29).
- The item file gives, per item, `id`, `options`, and pointers: `bib` keys, `evidence` ids,
  `evidence_match` regexes, `map_section`, and a `frame_change` flag (`review-items.json` 4-15). It also
  gives a `note` shown at the top (2).
- Pointers are resolved as records (66-78): a bibliography entry, cut from the `.bib` file by regex (32-37,
  68); an evidence row, eleven columns kept (59, 74-76); regex matches over `citation`, `locator` and `note`
  of `passage` rows, at most 12 per pattern (70-73); a table under a `## <section>` heading of
  `interpretation/interpretive-map.md` (40-47, 77-78).
- A missing bibliography key or evidence id becomes a placeholder record, not an error (68, 76). An item id
  not found in the audit table is an error (80-81).
- It records `git rev-parse --short HEAD` (82) and inlines the data into the template at `__DATA__` (83-86),
  escaping `</` (84). Output: one HTML file that opens from disk (6; default `review.html`, 52).
- **The page.** One card per item: problem, the audit's suggested action, records, radio options plus
  "Other (say what in the note)", and a note box (template 77-86). Choices live in `localStorage` under
  `usury-open-items-v1` (65, 68-69) and are exported as JSON (92-94). The page says it is "a reading aid,
  not a ruling" (70); the item file says a choice changes nothing until it goes through `RULINGS.md` (2).
- **Study constants in the code.** Paths (`build_review.py` 23, 33, 41, 56); title and heading (template 6,
  53); storage keys (65, 96); export file name (94); links to `explorer.html` and `index.html` (55); footer
  (95). The page loads Google Fonts from the network (template 9).

## 2. Proposed command

```
survey-review <project> <items file> --out <file.html>
```

- **Items file** (JSON, the project's, inside the study's folder):

  ```
  { "title": string, "note": string, "bibliography"?: path,   // required when any item has "bib"
    "items": [ { "id": string, "item": string, "problem": string, "action"?: string,
                 "options": [string],            // at least one; "Other" is always added
                 "bib"?: [string], "evidence"?: [string], "evidence_match"?: [string],
                 "status"?: "open" | "ruled", "ruling"?: string } ] }
  ```

  Unknown keys are an error (as in section 3). `item`, `problem` and `action` are written in the file; nothing
  is parsed from prose. Ids are unique.
- **Other inputs.** `study.json`; the evidence file it names; the bibliography file at a path given in the items
  file (see Q3). Each read file is listed in the provenance record.
- **Records.** Bibliography entries by key; evidence rows by id; regex matches over `citation`, `locator` and
  `note` (see Q4 on the cap and the `passage` filter). Evidence columns shown: `id, person_id, citation,
  locator, quote, url, basis, reporter, tier, note, unit_id` (as line 59).
- **Output.** One self-contained HTML file inside the study's folder: data inlined, `</` escaped, no network
  request, no build commit read from git. Provenance (4.6) in `<out>.provenance.json`. Same inputs give the
  same bytes (rule 1.5). Storage key and export name are derived from the study id and the items file's hash,
  never a topic literal.
- **What the page never does.** It writes no study file, signs nothing, records no ruling. An exported choice
  is a proposal.
- **Exit codes.** 0 written or unchanged; 1 refused; 2 usage error.

## 3. Refusals

`REFUSED: <message>`, exit 1, nothing written.

- `REFUSED: <items file> is not valid: <finding>` (unknown key, missing field, empty `options`, duplicate id,
  `bib` keys with no `bibliography`)
- `REFUSED: item <id>: evidence id <x> is not in <evidence file>`
- `REFUSED: item <id>: bibliography key <k> is not in <bib file>`
- `REFUSED: item <id>: pattern <p> is not a valid regular expression`
- `REFUSED: item <id>: pattern <p> matches no evidence row`
- `REFUSED: item <id>: pattern <p> ran for more than 30 s and was stopped; write a simpler pattern` (the limit is the
  tool's choice, not ruled)
- `REFUSED: item <id>: pattern <p> was not finished: the patterns together ran for more than 300 s; ...` (the same)
- `REFUSED: <path> is outside the repository` (rule 1.6: an absolute path, a `..` segment or a link out; files
  named in `study.json`, `repo:` paths included, are read wherever rule 1.6 allows)
- `REFUSED: <path> is outside the study's folder` (the command's own choice beyond rule 1.6, for the files
  given to it directly: the items file, the bibliography the items file names, and `--out`)
- `REFUSED: <out> exists with other contents`
- `REFUSED: <out> is not an .html file`
- `REFUSED: evidence format "plugin": its reader plug-in is not loaded by this version, so no row can be shown`
- `REFUSED: the evidence file fails its checks; run survey-validate`

Unresolved pointers are refused, not shown as placeholders (a change from lines 68 and 76; see Q5).

## 4. What stays study-specific

- The items file: which items, their wording, options and pointers.
- Where rulings are recorded (`RULINGS.md` in the reference) and how an exported choice reaches it.
- Interpretive maps and any other prose document (Q2).
- Links to the study's other pages; page styling beyond the toolkit's default.

## 5. Contract impact

None. The items file is an input named on the command line, as `survey-rows` takes a batch file and
`survey-enumerate` takes `--candidates`. It is not added to `study.json`. The output is a working aid with a
provenance record (4.6), not the S8 page. Adding the command to section 7 is a status note. If the operator
wants the items file declared in `study.json` or covered by a gate, that is a new field: **OPERATOR QUESTION: new
contract version** (Q1).

## 6. Open questions for S10b

**Q1. Where the items file is named.**
- (a) On the command line only. **Recommended**: no contract change; a review page gates nothing.
- (b) A new optional `study.json` field (`review_items`). OPERATOR QUESTION: new contract version.

**Q2. `map_section` (a table under a heading of a Markdown file).**
- (a) Drop it; items point to evidence and bibliography only. **Recommended**: it parses prose, which the
  requester asked to leave behind.
- (b) Keep it generally as `{ "file": path, "heading": string }`, reading the first pipe table under the heading.

**Q3. The bibliography file.**
- (a) Named in the items file (`"bibliography": path`). **Recommended**: version 1 names no bibliography in
  `study.json`.
- (b) Fixed at `references/bibliography.bib` beside the study. Rule 1.1 argues against a fixed path.

**Q4. `evidence_match`.**
- (a) Keep, matching all attribute kinds, no cap; show the match count. **Recommended**: the cap of 12 and the
  `passage` filter (73) are silent limits.
- (b) Keep as today (cap 12, `passage` only).
- (c) Drop; ids only.

**Q5. Unresolved pointers.**
- (a) Refuse. **Recommended**: fail closed (rule 1.2).
- (b) Show a placeholder, as today.

**Q6. Fonts.**
- (a) System fonts only. **Recommended**: no network request from a file opened from disk.
- (b) Keep the web fonts.

**Q7. `frame_change` flag (template 82).**
- (a) Drop; a study may say it in `problem`. **Recommended**.
- (b) Keep as an optional boolean.

## 7. Tests the build step should add

- Invented study and items file: page written; inlined JSON parses; every item and record present.
- Same inputs twice: identical bytes; provenance lists spec, evidence, bibliography, items file.
- No `http` URL in the page other than evidence `url` values (no font or script request).
- A quote containing `</script>` stays inert.
- Each refusal of section 3, exit 1, no file written.
- Unknown key in the items file refused; "Other" appended to options once.
- Storage key contains no topic literal; differs between two items files.
- `--out` outside the study's folder, or existing with other bytes: refused.
- Bridge: `survey-review` is routed and refuses `--root`.
