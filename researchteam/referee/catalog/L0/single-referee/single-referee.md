# Single-referee variant

One first-person report instead of a team. Use it when a full team is more than the question needs. The standing
check, the extraction, the evidence rules and the audit are the same as in the team procedure
(`docs/referee-simulation-protocol.md`). There is no desk screen, no agreement map and no fairness review, and the
report says that it is one simulated opinion.

## Run folder

| Path | Holds |
|---|---|
| `attestation.json` | The standing check |
| `submissionDocs/` | The manuscript as received |
| `extracted/manuscript.md` | The extracted text. Every line pointer refers to it |
| `lit-review/S1.md` ... `Sn.md` | One literature memo per perspective, with verified citations |
| `lit-review/internal-audit.md` | The audit of the memos' own citations |
| `audit/<cluster>.md` | The citation and claim audit of the manuscript, one file per cluster of references |
| `audit/AUDIT-LEDGER.md` | One consolidated ledger: every reference, its verification URL, its status, and each claim made about it |
| `audit/self-audit.md` | The audit of the report's own citations and line pointers |
| `referee-report.md` | The report |

## Steps

1. Attest, extract and copy the journal's standards. Fix the inputs with `researchteam referee hash`.
2. Write the literature memos, one per perspective the field profile lists. Audit their citations.
3. Audit the manuscript's references in clusters and consolidate the ledger.
4. Write a blind first draft from the manuscript and the standards alone. Then revise it with the memos and the
   ledger, and tag each point `[independent]` or `[seeded]`.
5. Self-audit: every work cited, every claim about a cited work, every line pointer. An open item blocks delivery.
6. Verify the inputs with `researchteam referee hash --verify`.
