A patch of the researchteam 1.3 line. Its one change is the agentteams pin: it pins agentteams v1.3.3 (894d688a), up from v1.3.0. It is v1.3.0 plus the pin files, the regenerated agent team, the release files and install instructions that name v1.3.1. No package code and no workflow differs from v1.3.0.

- **agentteams 1.3.3.** `toolchain.lock`, the `update` / `research` extras and the autosync ref move from agentteams v1.3.0 to v1.3.3, and the agent team is regenerated. The copied term-index core is unchanged upstream; its manifest names the new tag and commit.
- **For a repository that updates.** Since agentteams 1.3.2 the `agentteams` command starts at `agentteams.cli.entry:main`, and `agentteams --merge-pr` requires `--team-id`. agentteams 1.3.3 adds agents and a module for teams whose brief turns pull-request management on; a brief that does not set it renders the same team as before.
- **Not in this release.** The survey tools merged to `main` since v1.3.0 follow in the next minor release.
- **Trust state.** `release/1.3` keeps the trust state of v1.3.0.

**Moving a derived repository.** Verify the signed tags researchteam `v1.3.1` and agentteams `v1.3.3`, install `researchteam[update]` at the commit the researchteam tag peels to, run `researchteam update`, and record the pin in `toolchain.lock` with the tags. A pin move is a security event in the repository that makes it.

**Versions after this tag.** `release/1.3` is merged forward into `main`, which then builds `1.3.2.devN` until the next minor's first tag.

Policy: `docs/release-policy.md`, "The 1.3 line". Full entry: `CHANGELOG.md`.
