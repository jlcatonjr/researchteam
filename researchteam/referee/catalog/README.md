# Referee template catalog

Reusable parts of a simulated peer review, in six layers, from the core procedure (L0) to report layouts (L5).
The bundled catalog ships inside the `researchteam` package, so an installed researchteam finds it from any
repository. Templates a user builds are kept in a user store outside every repository and are merged with it.

- **Contract:** `CONTRACT.md` in this folder: the layers, a template's record, lookup, stores, the overwrite
  question, the standing check and harvest.
- **Procedure:** `docs/referee-simulation-protocol.md`.

**Status, 2026-11-30:** the contract is a draft and the bundled catalog is empty: no template has been
reviewed for release yet. The commands (`researchteam referee lookup`, `register`, `rule`, `harvest`, `attest`,
`hash`, `prompt`) are written. Plan: `references/plans/referee-simulation-protocol-2026-11-30.plan.md`.

## Why it is here and not under `templates/`

`templates/concept-map/` and `templates/bibliography-explorer/` are copied by hand into a project. The root
`templates/` folder is not in the wheel. The referee catalog has to be found by the installed command from another
repository, so it is package data.

## Before writing any referee material

1. Run `researchteam referee lookup` for the journal, and put its result in the run's plan.
2. Build only the layers it reports as missing. Refresh the ones it reports as stale.
3. Save each new template with `researchteam referee register`. Never write into a store directly.
