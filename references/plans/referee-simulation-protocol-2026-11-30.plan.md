# Referee simulation protocol (plan, 2026-11-30)

A request from the infrastructure-management session, made at the operator's direction, asks researchteam to build a
referee simulation protocol with a template catalog. The request carries no directive authority. This plan is
researchteam's own scoping of it. No referee protocol, persona, journal standard or report template exists in
researchteam today.

**Privacy.** researchteam is public. This plan uses the request's generic labels ("Journal A", "Journal B",
"Pack P0", "Pack P1", "Pack P1/B"). The mapping to real venues and paths is in a private annex held outside this
repository. It is read locally and never copied here.

## Rulings this plan rests on

Operator, 2026-11-30 (picker, in this session):

- **Storage: a user-local store.** New templates are preserved in a store outside the package. The installed
  researchteam merges it with the bundled catalog. Nothing is written untracked into the checkout (PS-1).
- **Release: every template, after sanitising.** A template that cannot be sanitised is held back and put to the
  operator for a ruling. Nothing unsanitised is pushed.
- **Interface: a CLI and a skill.** The CLI holds the logic. The skill and one managed `CLAUDE.md` line tell agents
  to call it first.
- **Standing check: a recorded attestation.** Before a run, the requester states the manuscript's status. The
  answer is written to the run folder and hashed with the inputs. A run stops when the manuscript is declared as
  held under a reviewer's confidentiality duty.

Defaults adopted without a question (the operator can change either):

- **The user's human referee archive is never opened, ingested or shipped.** No file from it is used as a style
  exemplar. The same holds for the unclassified drafts the request lists, until the operator classifies them.
- **Freshness window: 90 days** for publisher (L2) and journal (L3) files, counted from the newest capture date.
  A stale file is refreshed (fetched again and diffed, with the diff shown to the user), not rebuilt.

## What is built

1. **`docs/referee-simulation-protocol.md`.** The field-agnostic procedure: building the team, the run, and one
   rule for each of the eight failure modes the request records (F1 to F8). The fail-closed audit step reuses
   `docs/citation-claim-audit-protocol.md` and does not redefine it. Humanities profiles point to
   `docs/historical-context-protocol.md` and `docs/term-index-protocol.md`.
2. **The bundled catalog,** with the file set of `templates/concept-map/` (`CONTRACT.md`, `README.md`,
   `FILES.sha256`, `example/`, `tests/`) and a `catalog.json` index. Unlike concept-map, which is vendored and
   not in the wheel, it ships inside the package, at `researchteam/referee/catalog/` (fixed in step A, with
   the contract). Hashes are relative to that folder.
   Layers:

   | Layer | Content | Scope |
   |---|---|---|
   | L0 | Core procedure, run-prompts and deviations-log patterns, single-referee variant | All fields |
   | L1 | Field profile | One field |
   | L2 | Publisher profile (reviewer AI policy, confidentiality, data policy, decision menu) | One publisher |
   | L3 | Journal standards with provenance tags and capture dates | One journal and its sibling venues |
   | L4 | Personas and journal addenda | Field, adapted per journal |
   | L5 | Report, decision and consolidated-report templates | All fields |

   Manuscripts, pre-briefings, dossiers, reports and audits are instance material and are never templates.
3. **`researchteam referee`**, a CLI group in the Python standard library only:
   - `lookup` resolves the keys (journal and ISSN, publisher, field, article type, review model, conference or
     journal), reports what it found for each layer and which layers are missing or stale. It never substitutes
     another journal's L3.
   - `register` writes a template and its provenance record into the user-local store.
   - `harvest` lists every local template that is not yet bundled and runs the sanitising check on each.
   - `attest` records the standing check for a run. `lookup --run <folder>` and the generated run prompts
     refuse a run folder that has no attestation file, or one that declares a reviewer's confidentiality duty.
   Run folders live outside the repository or in an ignored path, never in a tracked one.
4. **The user-local store and its resolution order:** `RESEARCHTEAM_TEMPLATE_PATH`, then a user config file, then
   the default store, then the bundled catalog.
5. **The overwrite query.** Every write path goes through one function. A write that would replace an existing
   template stops, shows the diff and offers keep, replace or save as a new version. No `--yes` or `--force` flag
   skips it. Without a terminal it refuses, does not write, and prints the diff and the three choices, so an
   agent can put them to the operator in the picker (PS-3) and pass the recorded answer back as a one-use token
   bound to that diff's hash. The guarantee covers the CLI. A direct file write into the store is outside it,
   and is caught afterwards by the hash check at load. The store refuses a path inside a git worktree. A name collision between a bundled and a local
   template asks which wins and records the answer. `researchteam update` never touches the store.
6. **The skill `referee-lookup`** and one line in the managed block of `CLAUDE.md`, shipped to derived
   repositories, telling agents to run the lookup before writing any referee material.
7. **Seeding.** The generic files of Packs P0, P1 and P1/B are brought in through `register`, with
   manuscript-specific items stripped, and then through `harvest` and sanitising like any other template.

## Design points found while scoping

- **The bundled catalog must ship inside the package.** `pyproject.toml` packages only `researchteam*`, with
  `scaffold/*` as package data. The root `templates/` folder is not in a wheel, so an installed researchteam in
  another repository would not see it. Step B decides between package data under `researchteam/` and a build-time
  copy, with recursive package-data globs, and tests install both the wheel and the sdist and resolve the catalog
  from a different directory.
- **The sanitising check is two layers.** A mechanical layer (a deny list held in the private store, absolute
  paths, long quotations, the instance-file names) and a `@security` review of each harvested template. A clean
  mechanical run is not proof that a template is clean. Harvest fails closed when the deny list is missing.
  Tests use invented deny terms only, and no tracked run record holds a real key.
- **Provenance is split.** The bundled record allows only source URLs, capture dates, the parent templates and a
  generic pack label. Local source paths and the building session stay in the user-local store.
- **Whether a bundled journal file may name its journal is open.** An L3 file must name the journal to be found,
  but the seeded journals are the venues of the operator's own runs. The seeded L3 and journal-addendum files
  therefore go to the operator at step H under the release ruling, before anything naming a venue is pushed.
- **The managed `CLAUDE.md` line ships only in the release that carries the CLI,** so a derived repository does
  not receive an instruction its pinned CLI cannot follow. Step A confirms how a skill reaches derived
  repositories.
- **Tests inject the clock,** so the 90-day window does not make them depend on the date.
- **Policy quotations stay short.** Each exact sentence carries its URL, its capture date, live or archived, and
  whether the policy covers journals or only books. The rest is summarised.
- **Field and publisher profiles are built when first needed**, from fetched sources. The request's table of
  fields is a list of hypotheses to verify, not content to ship. Economics is the only field with seed material.

## Gates

- `@security` reviews the store and overwrite code, the sanitising of every seeded template, and the
  managed-block change to `CLAUDE.md` (an instruction shipped to every derived repository). The seeding PR is
  not opened before its PASS.
- `@code-hygiene` audits the code steps. `@conflict-auditor` closes each multi-file step.
- Before step G, the operator confirms in this session which seed files may be read.
- Every merge into `main` needs the operator's live answer naming the PR and head SHA (PS-2).
- The release that carries this work is the operator's decision (`docs/release-policy.md`).

## Acceptance

- Asked for a Journal A or Journal B review, an agent finds the seeded templates and builds nothing.
- Asked for a journal with no template, it reuses L0, L5 and a known L2, builds only the missing layers, records
  provenance and registers the result in the local store.
- Run from a repository other than researchteam, the lookup resolves the same catalog.
- An overwrite attempt stops with a query in every code path, `update` and `harvest` included.
- Harvest output passes sanitising before any PR is opened. A failure goes to the operator.
- Each of F1 to F8 has a protocol rule and, where it is mechanical, a test.

## Revision record

2026-11-30: an `@adversarial` review of the first draft returned ten findings. All were adopted: the open question
on journal names, the split provenance record, the fail-closed deny list, the packaging correction, the agent
path through the overwrite query, the attestation check, the release timing of the managed line, review and PR
rows in the steps file, and the injected clock.

## Not in this plan

- Multi-model referees (F8 is met by disclosure for now).
- Any use of the human referee archive.
- Field profiles beyond economics, until a review in that field is requested.

Steps: `referee-simulation-protocol-2026-11-30.steps.csv`.
