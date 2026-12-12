# Plan P11: restore a frozen `AGENTS.md` after a killed run

**Week:** 2026-W50. **Status:** done on 2026-12-12 (all rows done; PR 323 merged). **Source:** plan P9, step P9.2
(`w50-p9-ledger-verification.md`, section 2); open-items list of 2026-11-14, item 2.

## The defect

`researchteam update` holds the frozen `AGENTS.md` bytes in memory only while layer 1 runs. If the run is
killed between the freeze and the restore, the file on disk is whatever the render left, and nothing puts the
frozen bytes back. No test covers a killed run. Verified as not fixed on `main` on 2026-12-11.

## Approach

1. Reproduce: a test that kills the update between freeze and restore and shows the file is not restored.
2. Design, for the operator's ruling, between: (0) the fix first proposed in the open-items list: snapshot
   the bytes under `.git/` and restore them at the next freeze (a regression test is sketched in
   `references/plans/open-p5/repro-result.md`; start step 1 from it); (a) write the frozen bytes to a sidecar file beside the
   original before the render and restore from it at the next start; (b) render into a temporary copy and
   replace only on success. The sidecar must not be tracked, must not be left behind on success, and its
   restore must refuse when the file was edited after the kill.
3. Build as ruled, with tests for: a normal run, a killed run then a new run, a killed run then a hand edit.
4. Reviews: `@security` (the restore overwrites a file: C-5 class to check), `@code-hygiene`, conflict audit.
5. Merge path under PS-2.

**Ruled 2026-12-12:** option (0), "Snapshot under the git directory". Limits accepted: an edit saved within
about 2 seconds of a hard kill can be overwritten; a leftover snapshot stops every run until resolved; Windows
untested.

## Not in scope

Any other frozen file; the hub render; a release.
