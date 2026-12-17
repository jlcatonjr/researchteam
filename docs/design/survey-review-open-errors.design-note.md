# Design: a review page that shows the open errors

**Status:** ruled by the operator on 2026-12-16, and built (`--with-errors`). The operator allowed the option that day
in the picker ("a new option builds the page and lists the open errors at the top, marked as unfinished. The default
stays as it is"), and ruled E1, E2 and E4 of section 5 as recommended. E3 was not asked; the recommended answer is the design's choice. Plan row: S5r of
`plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`. It extends
`docs/design/survey-review-page.design-note.md`, whose refusal on a failed check stays the default.

## 1. The need

`survey-review` refuses when any row check fails. OrthodoxLLM tried it on a study with 1457 validator errors and got
no page (bus `20261216T214220Z-b82284b9`). A review page helps to decide how to repair such a study, so it is needed
before the errors are gone.

## 2. The option

`survey-review <project> <items file> --out <file.html> --with-errors`

- **Without it** nothing changes: any failed check refuses.
- **With it** the same checks run. Where they find nothing, the page is byte for byte the one the command writes
  without the option. Where they find errors, the page is written and marked as below.
- **The contract.** Rule 1.2 says that a tool that finds a violation exits non-zero and writes nothing. This option
  breaks that rule, so it needs an exception written there, for this option alone (E4).
- **Exit 0** when the page is written. The command prints the number of open errors and says that the page is
  unfinished. Nobody should read exit 0 as "the study is clean"; `survey-validate` answers that.
- It writes no study file and records no ruling, like the command today.

## 3. What the page shows

- **Title:** the browser title and the heading begin "Unfinished:".
- **Banner** above the items, with no control to hide it: "this study has N open errors in its row files. Records and
  choices on this page may rest on rows that are wrong." The word stays in view beside the export button. It adds that missing sources for quotations are not checked here, since the command
  skips that check today (`citations=False`), and that `survey-validate` lists more (at most 1000 per file).
- **The errors**, grouped by rule with each rule's count, closed by default. Each group shows its first 20 errors in
  file order and says how many more there are.
- **On a record:** where an error names the line of an evidence row the page shows, that record carries the error's
  rule and message. A reader then sees which of the records in front of them is in doubt.
- **A side file that cannot be read.** Where the attribution file or the registry is missing or unreadable, every row
  breaks `unit-unknown` or `person-unknown`. The banner names the file, and those errors are listed but not marked on
  records, where they would accuse every row.
- **Blind coding.** A message can quote a code from the codes or adjudications file, so an unfinished page is kept from
  anyone who codes or reads blind. The banner says so.
- **The export** gains `"unfinished": true` and `"open_errors": N`. A finished page's export is unchanged.
- **Choices** are kept under a different browser key from the finished page's, so that a choice made beside wrong rows
  is not carried over without a word.

All of it goes through the page's one JSON data block and is shown with `textContent`. An error message quotes cells of
the study's files, so it is untrusted like every other text.

## 4. What still refuses

The option lets errors *in* the rows through. It does not let through a file whose rows cannot be told apart:

| Still refused | Why |
|---|---|
| `columns`, `id-empty`, `id-duplicate` in the evidence file (`UNLISTABLE` in `survey_evidence.py`), bytes that are not CSV or UTF-8, a NUL | a pointer could show the wrong row |
| evidence in a plug-in format | no row can be read |
| a malformed specification | no path can be trusted |
| any fault in the items file, the bibliography, a pointer or a pattern | these are the page's own input, and the author can mend them |
| an input that changes while it is read; a path or output the command refuses today | unchanged |

An error in another file (codes, adjudications, attribution, registry) is listed and does not refuse: the page shows
evidence rows only.

## 5. Choices to rule

| | Question | Recommended | Otherwise |
|---|---|---|---|
| E1 | How many errors does the page list? | The count of each rule and its first 20 | Every error; a page for 1457 of them is long and adds little |
| E2 | Are browser choices carried over to the finished page? | No; choose again, or read the earlier export | Yes, under the same key |
| E3 | Is the page's provenance record marked? | No. The record has a fixed set of fields (4.6), and no command reads the page. The page marks itself | Add a field, which changes 4.6 for every record |
| E4 | May this option break rule 1.2? | Yes, by a dated exception that names this option only: it may write an unfinished page and exit 0. Nothing may read the page as input | No: the option is dropped. Or it writes the page and exits 1, which a script cannot tell from a refusal |

Two effects of the existing rules need no ruling. An output is never overwritten with other bytes, so the finished page
needs a new file name. And the page's bytes depend only on the files read, so the same errors give the same page.

## 6. The build

- `scripts/survey/survey_finalize.py`: `open_rows` can return the report instead of refusing, off by default,
  so `survey-basis` and `survey-sweep`, which share it, refuse as before. `survey-finalize` does not use it.
- `scripts/survey/survey_review.py`: the option, the banner, the marks on records, the export fields.
- The contract: the exception to rule 1.2, and the status note on `survey-review`. Also the bridge help, the references and the changelog.

Tests:

1. Without the option a failed check refuses, and nothing is written.
2. With it, a clean study gives the same bytes as without it.
3. With it, an error gives a page that holds the banner, the count, the group and the mark on the right record.
4. Every row of section 4's table still refuses.
5. More than 20 errors of one rule show 20 and the number left out.
6. A message holding `</script>` and markup stays inert.
7. The export of a marked page has the two fields, and its browser key differs.
8. `survey-basis` and `survey-sweep` still refuse on the same error.

Reviews: `@security` (the page and the untrusted messages), `@code-hygiene`, `@conflict-auditor`.
