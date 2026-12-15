# Plan: make `survey sign-off (3.13)` a required check on main

Week: 2026-W51. Owed since PR #345 (S2qb): until this check is required, any PR touching `manifests/S0/`,
`scripts/survey/check_manifest_archive.py` or the survey-signoff job needs that job green plus a named
`@security` PASS (standing condition).

## Route

`python -m agentteams.release_required_checks` handles only a release (integration-branch) or `hotfix/*` PR, and
main is protected by a ruleset (`agents-pilot-main`), which the tool refuses; the generated GitHub-management rule
sends that case to an operator handoff. Changing rulesets is operator-only under PS-2.

- Handoff script (operator runs it): `tmp/by-week/2026-W51/require-survey-signoff-check.sh`. It changes only the
  `required_status_checks` rule of ruleset 27289499, adding `survey sign-off (3.13)` (GitHub Actions app). It
  refuses unless the required checks are exactly `tests (3.10)` and `tests (3.13)` and the survey job passed on
  main's latest Tests run; it saves a backup, reads back, and checks that no other rule or enforcement changed.
- The job has no path filter and runs on every pull request to main, so requiring it cannot strand a PR.

## After

The standing condition from S2qb lifts only for `manifests/S0/` (@security): a PR changing `check_manifest_archive.py` or the survey-signoff job runs its own edited checker, so it keeps the named `@security` PASS. Record it in the survey plan's S2qb row and the daily summary.
`tests (3.14)` stays advisory (PS-2 defines green as 3.10 and 3.13).
