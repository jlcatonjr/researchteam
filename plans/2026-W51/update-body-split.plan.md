# Plan: split `_run_update_body` (issue #370, refactoring items)

**Goal.** Make `researchteam/_update_cmd.py` easier to review without changing what `researchteam update` does or prints.

**In scope.** #370 item 1 (one function per step and per merge strategy), item 5 (one copy of the backup-and-print code),
and the first later comment: the rename of `_is_pristine_at_pin` to `_is_pristine` with the release loop in a helper.

**Out of scope.** Every item that changes behaviour or only documents it: block-list grants and the widened-grant check for
`overwrite` files, the backup of the term-index core, the 404 wording, and the survey leftovers.

**Check.** The same scenarios are run through the old and the new code. Output, upstream reads and written files must be
identical.
