# Plan: pin agentteams v1.6.0, re-render, and prepare a researchteam release

Week: 2026-W51. Request: infrastructure-management, bus `20261215T164809Z-389fddef` (handoff
`2026-W51-agentteams-v1-6-0-release-prep`, Wave 1). Operator ruling, 2026-12-15 (picker): pin 1.6.0 now, restore the
hardening the render drops, then release prep.

## Facts checked (agent session, 2026-12-15)

- Signed tag `v1.6.0`: tag object `3c55abbf02ec5e4126774ce5bade34c2b362eae4`, peeled
  `877353694c66f0ad77cd94f71c10b0532012e02b` (also `release/1.6`); signature good with the release key
  `SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM`.
- `v1.5.6` is an ancestor of `v1.6.0`; `pyproject.toml` changes only the version; the three copied term-index core
  files are byte-identical.
- The render regression (draft advisory GHSA-47vp-rmfr-xpq9, `<= 1.5.6`, no patched version): `v1.6.0` carries the
  Codex part (`c20fdf9f`) but not the Goose/Claude part (`d061e5b2`). The re-render is expected to drop
  `.goose/sandbox.sb` and `.claude/settings.hooks.example.json` denials and `.goose/recipes/team-builder.yaml` tool
  limits again; they are kept from main and `tests/test_hub_protections.py` must pass.
- No GitHub release page for `v1.6.0` yet (`v1.5.6` is still marked Latest).

## Steps

See the steps CSV. The pin follows #348's pattern (`toolchain.lock`, `pyproject.toml` extras,
`.github/agentteams-autosync-ref`, `scripts/term-index-core/PINNED.json`, `tests/test_term_core_pin.py`,
`docs/term-index-protocol.md`, CHANGELOG, a decision spec). The re-render follows #353's (run from the main checkout,
since 1.5.6+ gated verbs refuse a linked worktree).

PS-2: the PR touches `toolchain.lock`, pins in `pyproject.toml`, `scripts/term-index-core/`, `.github/agents/` and
the Constitutional sections' generated text, so it needs a `@security` PASS naming those paths.
