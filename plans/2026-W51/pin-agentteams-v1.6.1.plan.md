# Plan: pin agentteams v1.6.1, re-render, and prepare researchteam v1.6.1

Week: 2026-W51. Request: `infrastructure-management`, bus `20261216T041653Z-22383d65` (thread `2026-W51-researchteam-v1-6-1`).

Requested:
1. Move `researchteam`'s `agentteams` pin to `v1.6.1`.
2. Include PR #368 (layer-2 divergence guard and `brief.json` `layer2_keep`).
3. Cut and sign `researchteam v1.6.1` on `release/1.6` (with merges into `main` and `release/1.6` and the signed tag executed under PS-2 with operator live approvals).

## Facts checked (agent session, 2026-12-16)

- Signed tag `v1.6.1`: tag object `792491ac4afbd0140767a8ee24d92f47d5f9553f`, peeled `d1d0d79c83139232e701316877b1ee180cf97a69` (`release/1.6`); signature good with the release key `SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`.
- `v1.6.0` is an ancestor of `v1.6.1` (`git cherry` empty); `pyproject.toml` changes only the version (`1.6.0` -> `1.6.1`); the three copied term-index core files are byte-identical.
- `gh release list -R jlcatonjr/agentteams` marks `v1.6.1` as `Latest`.
- OSV query for `agentteams==1.6.1` returns `{}` (no known advisories; `v1.6.1` ships the GHSA-47vp hardening preservation #760 and F9 #773).
- Within the already-approved 1.6 line (`release-line-agentteams-1.6` signed in `.github/agents/references/security-decisions.log.csv`), moving from `v1.6.0` to `v1.6.1` is a patch pin move.

## Steps

See `plans/2026-W51/pin-agentteams-v1.6.1.steps.csv`.
PS-2: the pin PR touches `toolchain.lock`, pins in `pyproject.toml`, `scripts/term-index-core/`, `.github/agents/` and generated Constitutional sections of `.claude/CLAUDE.md`, so it needs a `@security` review/spec naming those paths and operator live approval before merging.
