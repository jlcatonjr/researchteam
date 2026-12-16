# Plan: warn when `layer2_keep` holds a security-relevant file (issue #370)

**Goal.** `researchteam update` and `researchteam doctor` warn, and do not report OK, when `brief.json` `layer2_keep`
holds a file whose upstream copy may carry a security fix. `brief.json` is not a PS-2 path, so such an entry could
otherwise pass without a security review.

**In scope.** The security item of #370, and hygiene items 2 (docs), 3 (three untested paths) and 4 (the Notes sync
matches only the `.github` path).

**Out of scope.** Item 1 (split of `_run_update_body`), item 5 (duplicated backup code) and the later comments on
#370: a separate change, so that the security change stays small. Adding `layer2_keep` entries to the PS-2 review
list changes an operator rule; the operator ruled for it on 2026-12-16 (step 6, its own pull request).

**Design.** An explicit list in `_manifest.py`. Warning on every script was rejected: the bibliography explorer's
README tells users to keep `scripts/bibtex_chicago.py`. A test checks that each listed file is still managed. Only
entries that have an effect are reported.

**Constraint.** No merge into `main` until v1.6.2 is tagged.
