# Design note: identity sources for studies with a vantage module (`P9.12`)

**Status:** draft for `@security` review and the operator's rulings (plan `plans/2026-W50/w50-p9-ledger-reconciliation-and-cleanup.steps.csv`, row `P9.12`; `plans/2026-W51/w51-high-value-low-cost-completion.steps.csv`, row `W4`). Nothing here is built.

## 1. The problem

In `scripts/survey/survey_identity.py` (`identity_refusals`), any study declaring `vantage.module` is refused with `identity-vantage` ("the identity source is the vantage module's `identities()` (5.2), project code this version does not load; not implemented (fails closed)").

On 2026-12-12 (`plans/2026-W50/orthodoxllm-survey-toolkit-completion.steps.csv`, row `S8n`), OrthodoxLLM's X1 parity run stopped on `identity-vantage`. Its study specification is under signed gates and will not be changed casually; its author identities currently come from a project-side vantage module.

The same refusal pattern applies to `evidence.format == "plugin"` (`evidence-plugin`), which also requires loading project code.

## 2. Security boundary

1. **Content is data (C-4).** Study files and study repositories are Tier-6 inert data. Importing and executing a Python module named by `study.json` turns data into executable code inside the toolkit process.
2. **Stdlib-only toolkit (Rule 1.7).** Survey scripts import only the Python standard library and never execute arbitrary project modules.
3. **Manifest binding (contract 6.1).** Any file that determines canonical person IDs must be hashed into gate S0's manifest so that changing the identity set invalidates S0 and requires re-signing.

## 3. Options

### Option A (Recommended): Declared static identity file (data-only)

Add an optional data path in `study.json` (survey contract v2, e.g., `identity.source_file` or `vantage.identities_file`) pointing to a static CSV file inside the study folder with a fixed schema:

- Required columns: `person_id`, `display_name` (optional `aliases` separated by `;`, optional `author_kind`).
- Read via `read_contained` (size-capped, no symlinks, strictly inside the study root).
- Hashed into gate S0's manifest alongside `study.json` and the overrides file.
- When `identity.source_file` is declared, `survey-registry`, `survey-frame`, and `survey-explorer` read canonical persons from that file instead of importing `vantage.module`. A study that already has `vantage.module` set can export its vantage table once into the declared CSV and run parity checks without executing project code.
- **Pros:** Zero dynamic code execution; preserves Rule 1.7 and C-4; fully reproducible and hash-bound under S0; simple for `@security` to audit.
- **Cons:** Requires a study with a `vantage.module` to export a static CSV snapshot and add the path in `study.json` (or pass an explicit CLI flag if contract v1 compatibility is desired).

### Option B: Execute `vantage.module` in an isolated subprocess under S0

Hash the named Python module in S0's manifest and invoke `python -B -I` with an allowlist environment to call `identities()` and print JSON.

- **Pros:** Runs against an unmodified `vantage.module` spec.
- **Cons:** High security surface: a Python module can import sibling files not listed in S0's manifest, perform network/filesystem I/O unless OS-sandboxed, and breaks the data-only guarantee of the survey toolkit. Requires a full `@security` execution-sandbox design.

### Option C: Keep `identity-vantage` refused (no change)

Leave `vantage.module` and `evidence.format == "plugin"` permanently refused; studies must omit `vantage.module` to use the toolkit.

- **Pros:** Zero implementation or security cost.
- **Cons:** Leaves OrthodoxLLM's X1 parity run blocked unless OrthodoxLLM edits its signed `study.json`.

## 4. Compatibility note for signed v1 studies

If the operator chooses Option A and wants OrthodoxLLM to run X1 parity before re-signing `study.json` to v2, a narrow transition question arises: should `identity.source_file` be **spec-only** (v2, cleanly hashed in S0) or also accept a CLI override `--identities <file>` (only for draft/parity runs, refused on non-draft final outputs)? Spec-only is cleaner and avoids unrecorded CLI inputs.

## 5. Questions for the operator's picker (after `@security` review)

- **Q1 (Identity source):** Adopt Option A (declared static CSV identity file, data-only, recommended), pursue Option B (isolated subprocess for `vantage.module`), or Option C (keep refused)?
- **Q2 (Contract version & transition):** Spec-only in survey contract v2 (hashed in S0, recommended), or also allow a draft-only CLI flag `--identities` for X1 parity?
- **Q3 (`evidence.format == "plugin"`):** Keep `evidence-plugin` refused until a concrete study needs it (recommended), or design a parallel static-export path now?
