Third release of the researchteam 1.6 line (tag `v1.6.2`, on `release/1.6`). The agentteams pin stays at the signed tag `v1.6.1` (`d1d0d79c83139232e701316877b1ee180cf97a69`). It carries the work merged to `main` since `v1.6.1`.

- **`researchteam update` no longer reports unmodified files as customised** (PRs #375 and #379). A managed file that differs from upstream at the commit in `toolchain.lock` is now also compared with every final release up to the target. If one matches, the file is not customised and is updated, and `update` prints the release that matched. Before, an unmodified file was kept, and stayed stale under `--yes`, when the lock already named the target version or was older than the installed files.
- **A file held on purpose at an earlier release is now updated.** To hold it, list it in `brief.json` `layer2_keep` before you update. A kept file also misses later security fixes (issue #370).
- **Every replaced `overwrite` file is backed up** under `tmp/researchteam-backups/`, except the pinned `scripts/term-index-core/` set.
- **A lock that pins a fork of researchteam no longer counts as proof that a file is unmodified.** Such a file is kept as "not verified" unless it matches a release.
- **Three survey commands.** `survey-basis` (PR #374) counts an outcome's evidence rows by basis and shows each reporter's share. `survey-review` (PRs #377 and #378) builds one HTML page of a study's open or ruled items with the evidence each points to. `survey-sweep` (PR #381) prepares a blind second reading of chosen evidence rows, records each reader's readings, and sets them beside the final codes. None of them changes a code or records a ruling. Survey contract version 1 is unchanged.
- **`scripts/bibtex_chicago.py` is now synced to derived repositories** and refuses a `.bib` file whose `@string` abbreviations add more than 5,000,000 characters. A project that vendors the bibliography explorer takes this file and `templates/bibliography-explorer/FILES.sha256` together.

**Upgrading within the 1.6 line** (`docs/release-policy.md`, "Moving a derived repository to a new line", last paragraph):

1. Verify the signed tag researchteam `v1.6.2`.
2. Install plain researchteam at the commit the tag peels to, not the `update` extra: your repository may lock a later agentteams patch than this release pins.
3. List any file you hold on purpose in `brief.json` `layer2_keep`.
4. Run `researchteam update --ref v1.6.2 --dry-run` and check which files it would replace, then run `researchteam update --ref v1.6.2`. A file that matches no release is kept under `--yes`. Without `--yes`, `update` warns and asks, and answering `y` replaces the file after a backup.
5. Run `python3 scripts/check_toolchain.py --write-lock --tag researchteam=v1.6.2 --tag agentteams=<the tag already locked>`.

Policy: `docs/release-policy.md`, "The 1.6 line". Full list: `CHANGELOG.md`.
