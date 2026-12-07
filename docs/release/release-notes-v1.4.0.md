First release of the researchteam 1.4 line. It pins agentteams `v1.4.0` (`71b83790`) and carries the changes merged to `main` since `v1.3.0`.

- **agentteams 1.4.0.** `toolchain.lock`, the `update` / `research` extras, `.github/agentteams-autosync-ref`, and `scripts/term-index-core/` move from `agentteams` `v1.3.3` (`894d688a`) to `v1.4.0` (`71b83790`), and the four-surface agent team is regenerated.
- **Term index core (`v1.4.0`).** `scripts/term-index-core/_term_text.py` and `term_index.py` match the signed `agentteams` `v1.4.0` tag byte-for-byte, with `PINNED.json` updated (a symlinked `terminology/index/` now emits `DEFECT[SYMLINK]` instead of per-file `DEFECT[STALE]`).
- **Referee simulation protocol & catalog (`researchteam referee`).** Adds `docs/referee-simulation-protocol.md`, the `referee-lookup` skill, Working Rule 9, and the bundled 11-template catalog (`lookup`, `register`, `rule`, `attest`, `hash`, `prompt`, `harvest`).
- **Survey toolkit (step B part 2b, step C part 1, step D part 1).** Adds `survey-rows`, `survey-agreement`, and `survey-frame`, plus CI hash-locked `survey-signoff` testing and column-set sign-off log header support.

**Moving a derived repository.** Verify the signed tags researchteam `v1.4.0` and agentteams `v1.4.0`, install `researchteam[update]` at the commit the researchteam tag peels to (with `agentteams[signing]` where signed decision rows or `toolchain-group.json` are used), drop `researchteam.tag=` and `agentteams.tag=` from `toolchain.lock` to cross from `1.3` to `1.4`, run `researchteam update --ref v1.4.0`, and run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.4.0 --tag agentteams=v1.4.0`. Both line moves are trust changes and get the repository's `@security` review.

`release/1.3` stays open for `v1.3.N` backports and keeps `agentteams` `1.3`. Policy: `docs/release-policy.md`, "The 1.4 line". Full list: `CHANGELOG.md`.
