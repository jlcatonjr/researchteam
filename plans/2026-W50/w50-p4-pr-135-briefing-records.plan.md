# Plan P4: pull request #135, briefing records

**Date:** 2026-12-11 (2026-W50). **Metaplan:** `w50-open-work.metaplan.plan.md`. **Status:** planned.

## What was found

- PR #135 (`feat/briefing-records`, opened 2026-10-31) adds `scripts/briefing_library.py`, its tests, bridge
  commands and a docs section. It has 3 commits and 7 files.
- Its head `78c8fd1` is 655 commits behind `main`. It has no check runs, so it does not count as green (PS-2).
- It edits `CHANGELOG.md`, `researchteam/_manifest.py`, the bridge script and `docs_src/bridge-reference.md`,
  all of which have changed heavily since.
- It was reviewed in another repository's session (`@security` clear with conditions, `@code-hygiene`). Those
  reviews are not this repository's and are six weeks old.

## Approach

1. In the branch's existing worktree, merge `main` into the branch (no rebase: the branch is public and PS-2
   forbids history rewrites). Resolve conflicts in the four shared files by keeping `main`'s structure and
   re-adding the briefing entries.
2. Check the script against what has changed since: the literature library's layout and tokenizer that it
   reuses, the manifest's scholarly file list, and the docs-site drift tests.
3. Run the full test suite locally, then push so that both test jobs run on the head.
4. Fresh `@security` review (the script ingests external claims and refuses a tracked store) and
   `@code-hygiene` audit, both on the new head.
5. Ask the operator: merge at the new head, or close. The pull request has been open for six weeks without a
   decision, so "close" is a real option and is offered.

## Acceptance

- The pull request is merged with both test jobs green, or closed with the reason recorded. If closed, the
  branch stays as it is (deletion is a separate, cleared step).

## Risks

- A large merge from `main` can hide a semantic conflict in the manifest. The drift tests and
  `researchteam doctor` are run on the result.
- If conflicts are deep, re-implementing the 7 files on a new branch from `main` is cheaper than the merge. That
  is decided at step 1, and the old pull request is then closed in favour of the new one.

## Revision after the audits of 2026-12-11

Where this section and the text above differ, this section and the steps CSV govern.

- **The operator is asked first (step P4.0, ruling R7):** bring the pull request up to date, or close it now.
  The first draft listed the question and had no step that asked it.
- **The worktree is checked before the merge.** It was clean on 2026-12-11, with the branch 3 commits ahead of
  `main`. Step P4.1 confirms that again, so that no stray file is swept into the merge.
- **The head branch is deleted by GitHub at the merge** (PS-2 exception), and this branch is checked out in a
  linked worktree. Before the merge question, the session checks that no other session works there, and the
  question says what happens to the branch.
