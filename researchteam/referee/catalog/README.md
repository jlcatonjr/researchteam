# Referee template catalog

Reusable parts of a simulated peer review, in six layers, from the core procedure (L0) to report layouts (L5).
The bundled catalog ships inside the `researchteam` package, so an installed researchteam finds it from any
repository. Templates a user builds are kept in a user store outside every repository and are merged with it.

- **Contract:** `CONTRACT.md` in this folder: the layers, a template's record, lookup, stores, the overwrite
  question, the standing check and harvest.
- **Procedure:** `docs/referee-simulation-protocol.md`.

**Status, 2026-11-30:** the contract is a draft. The catalog holds eleven templates, listed in `catalog.json`:
the core procedure and a single-referee variant (L0), an economics field profile (L1), two publisher profiles
(L2), two journals' standards (L3), an economics referee team with two journal addenda (L4), and the report
layouts (L5). Each was sanitised and reviewed before it was added.

The publisher and journal files (L2, L3) were transcribed from pages read on 2026-11-30, several of them through
archive captures because the live pages refused the fetch. Check a quotation against its page before relying on
it. `lookup` reports each file's newest page version and the day its sources were last checked.

`catalog.json` and `FILES.sha256` are generated: run `python -m researchteam.referee._index` after a reviewed
change to a template, never edit them by hand.

## Why it is here and not under `templates/`

`templates/concept-map/` and `templates/bibliography-explorer/` are copied by hand into a project. The root
`templates/` folder is not in the wheel. The referee catalog has to be found by the installed command from another
repository, so it is package data.

## Before writing any referee material

1. Run `researchteam referee lookup` for the journal, and put its result in the run's plan.
2. Build only the layers it reports as missing. Refresh the ones it reports as stale.
3. Save each new template with `researchteam referee register`. Never write into a store directly.
