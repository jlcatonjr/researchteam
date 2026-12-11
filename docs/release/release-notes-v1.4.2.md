A patch of the researchteam 1.4 line (tag `v1.4.2`, on `release/1.4`). Its one change is the agentteams pin: it pins the signed agentteams tag `v1.4.5` (`5c2d1ac7e18bfbc7b1801f86428c67078c830659`), up from `v1.4.4` (`9d63de80`).

These notes were written on 2026-12-11 from the `CHANGELOG.md` entry and the tagged files. Who signed the tag, its verification output, test results and the review record were not recorded with release notes at release time and are not repeated here.

- **agentteams 1.4.5.** `toolchain.lock`, the `update` / `research` extras in `pyproject.toml`, `.github/agentteams-autosync-ref`, and `scripts/term-index-core/PINNED.json` move from agentteams `v1.4.4` (`9d63de80`) to the signed tag `v1.4.5` (`5c2d1ac7`). All four now name commit `5c2d1ac7e18bfbc7b1801f86428c67078c830659`, and `toolchain.lock` records `agentteams.tag=v1.4.5`.
- **What the pin brings.** agentteams 1.4.5 carries the inter-agent and inter-repository coordination self-healing remediation (SH-1 to SH-4).
- **Survey sign-off log.** Unchanged from v1.4.1: the header still requires the 24 columns of `LOG_HEADER`, including `expires_at`. A repository moving straight from v1.4.0 should read the v1.4.1 notes.

**Moving a derived repository.** v1.4.2 is a move within the 1.4 line, so `toolchain.lock` keeps its `.tag=` lines. Verify the signed researchteam tag `v1.4.2`, install plain researchteam at the commit it peels to (keeping agentteams' `signing` extra where signed decision rows or `toolchain-group.json` are used), run `researchteam update --ref v1.4.2`, and run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.4.2 --tag agentteams=<the agentteams tag already locked>`. A derived repository locks agentteams separately, so it does not install the `update` extra for a patch move.

**Versions after this tag.** `release/1.4` is merged forward into `main`, which then builds the next version's `.devN` from its nearest tag.

Policy: `docs/release-policy.md`, "Moving a derived repository to a new line" and "The 1.4 line". Full entry: `CHANGELOG.md`.
