Patch release of the researchteam 1.5 line (tag `v1.5.1`, on `release/1.5`). It pins the signed agentteams tag `v1.5.6` (tag object `3217636f`, peeled commit `3347acb3a53390fbab3ca2ba603f9918cab93fda`), up from `v1.5.3` (`d616ea9e`), and carries the survey toolkit hardening and manifest-archive changes merged to `main` since `v1.5.0`.

- **agentteams 1.5.6 (security, GHSA-56wg-549p-hvwm).** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from `v1.5.3` to `v1.5.6` (PR #348). Fixes GHSA-56wg-549p-hvwm (signed merge and toolchain authorizations trusted a verify key read from the working copy; affected <= 1.5.5). The three copied term-index core files are byte-identical at the new commit. Unsigned review spec: `docs/release/pin-agentteams-v1.5.6.decision-spec.json`.
- **Survey toolkit (S2fl, S2qv, S2ql, S2qa, S2qb).**
  - Append-only S0 manifest archive (`<ledger>/manifests/S0/sha256-<hash>.json`) and earlier-S0 verification in `survey-queryplan --verify` with CI append-only enforcement (PRs #344, #345).
  - Strict CI verification (`survey-queryplan --verify --strict`) wired into `survey sign-off` (PR #339) and shared runner setup/flag parsing + ID validation (PR #341).
  - `survey-fetch` HTML/SVG hidden-text and work-budget hardening (`MAX_DEPTH` 10,000, `MAX_WORK` 20,000,000; PR #337).

**Moving a derived repository.** Verify the signed tags researchteam `v1.5.1` and agentteams `v1.5.6`, install `researchteam[update]` at the commit `v1.5.1` peels to, run `researchteam update --ref v1.5.1`, and run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.5.1 --tag agentteams=v1.5.6`.

Policy: `docs/release-policy.md`, "The 1.5 line". Full list: `CHANGELOG.md`.
