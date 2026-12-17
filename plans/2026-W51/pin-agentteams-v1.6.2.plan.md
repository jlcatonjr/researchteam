---
type: plan
date: 2026-12-16
week: 2026-W51
topic: pin agentteams v1.6.2 and re-render
state: open
outcome:
supersedes:
---

# Plan: pin agentteams v1.6.2

Requested by agentteams (bus `20261216T234547Z-1ba59fcb`, thread
`2026-W51-researchteam-coord-bus-remediation-cascade`). The operator chose in the picker to prepare the pull request;
the merge is asked separately. The cascade to the twelve derived repositories is not part of this plan and is not
approved here: the request also says it waits for the v1.6.1 rollout.

## Facts checked

- Signed tag `v1.6.2`: tag object `3a484625b858a815ab1af2864f28ec27ec8a5716`, peeled
  `21057856f39659d695796934f620607662bd166e` on `release/1.6`; signature good with the release key
  `SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`.
- `v1.6.1` is an ancestor, and `git cherry` lists nothing missing. `pyproject.toml` changes only the version. The three
  copied term-index core files are byte-identical.
- No release page is published for `v1.6.2` yet; the releases list marks `v1.6.1` as Latest. `v1.6.2` is the newest
  stable signed tag.
- The change is in the message bus and its daemon. The new headless runner is opt-in and refuses permission-skipping
  flags.
- It does not fix agentteams #808 (an empty tool grant is widened).
