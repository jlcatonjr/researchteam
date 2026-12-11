# Plan P5: issue #236, false "uncited" advisories in the citation check

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** planned.

## What was found

Issue #236 (2026-11-20) reports that `scripts/check_citation_integrity.sh` raises `NEEDS-REVIEW[PE]` for
entries that are cited. A derived repository counted 69 in one release gate, all false. The issue names five
causes, each checked against the script at `69c89e1`:

1. multi-author and "et al." citations are not matched;
2. surnames with non-ASCII letters are cut or missed;
3. bulleted or numbered reference lists add no matches;
4. only top-level `.md` files are scanned;
5. `[@key]` citations are not counted (named in the title).

The finding is advisory and never blocks. The script is a managed file, so the fix reaches derived repositories
through `researchteam update`.

## Approach

1. Re-read the script on `main` first: the line numbers in the issue are three weeks old.
2. Write failing tests first, one fixture per cause, with invented authors and titles only.
3. Fix causes 1, 2, 3 and 5 in the matching functions. Keep the change advisory-only: no change to what blocks.
4. Cause 4 is a deliberate limit (the comment in the script says so). Do not change the default. Add an
   opt-in to scan subdirectories only if that can be done without changing which files the blocking checks
   read; otherwise leave it and say so in the issue.
5. Check that the fixes add no false "cited": a fixture where an entry is truly uncited must still be reported.
6. `@code-hygiene` audit, `@technical-validator` on the docs text, pull request, operator's answer, merge.

## Acceptance

- The five fixtures pass, and the truly-uncited fixture still raises the advisory.
- The blocking checks' output on the repository's own example project is byte-identical before and after.
- Issue #236 is closed by the merge, with cause 4's outcome stated.

## Risks

- Looser surname matching can hide a real uncited entry. Step 5 guards it.
- The script is shell with embedded patterns; locale affects non-ASCII classes. The tests run under `C` and a
  UTF-8 locale.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **The before-and-after comparison needs an input.** This repository has no project of its own, so the
  comparison in the first draft could have passed on an empty run. Step P5.2 now builds a fixture project that
  trips each blocking check as well as each advisory cause, and the comparison requires blocking findings that
  are identical and not empty.
- **The base is `main`'s head at the time of the work.** `69c89e1` is the commit the issue was checked against,
  not the base of the fix.
- **Who runs what.** The orchestrator runs the script and the tests; `@technical-validator` reads the outputs
  and the changed docs text.
- **Acceptance, corrected.** The comparison is made on the fixture project of step P5.2, not on an "example
  project" (there is none).
