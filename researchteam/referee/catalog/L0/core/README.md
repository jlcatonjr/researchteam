# L0 core

Files a run copies into its run folder. The procedure they serve is `docs/referee-simulation-protocol.md`.

| File | Copy to | Use |
|---|---|---|
| `common-protocol.md` | `team/00-common-protocol.md` | Every role reads it first. Fill in the journal and the standards file name |
| `run-prompts.md` | `inputs/run-prompts.md` | One section per launch prompt. Fill in, review for cues, then hash |
| `run-deviations.md` | `inputs/run-deviations.md` | Every departure from the prompts or the protocol, as it occurs |
| `reconciliation.md` | `audit/reconciliation-for-R6.md` | Disagreements between dossiers and audits that R6 settles first |

Text in angle brackets is filled in for each run. Paths are relative to the run folder and are resolved to
absolute paths when a prompt is launched.
