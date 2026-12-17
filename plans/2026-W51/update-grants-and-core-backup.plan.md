# Plan: widened grants, term-index core backup and the 404 wording (issue #370)

**Goal.** Close the remaining `update` items of #370 that change behaviour.

**In scope.**
- The check for widened grants fails closed and covers `overwrite` files. The first version only read more ways to write
  `tools`; the security review showed that `hooks` and `mcp-servers` still passed. Now any front-matter change counts
  unless it is known to be harmless.
- Replaced `scripts/term-index-core/` files are backed up.
- A 404 for a locked commit that upstream does not have is reported as not verified.
- The note on `--accept-upstream` in `docs/agentteams-update-policy.md`.

**Out of scope.** The three survey-sweep leftovers in #370: offered to the session that works on those files.

**Base.** Written on top of `refactor/update-body-split` (PR #392). Its pull request opens after that one merges.
