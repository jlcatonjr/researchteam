# researchteam Release Policy (1.x)

researchteam adopts the **shared v1.0.0 release policy** of agentteams, researchteam, mathAgents and
baseAgent. The operator recorded this as decision `release-policy-1.0`, and the policy's text lives in
agentteams' `tmp/by-week/2026-W42/v1.0.0-shared-release-policy.md`. This page states it for researchteam.
researchteam may add rules to it but may not weaken it.

How collaborators work within this policy (branches, installs, contributions, backports): [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Versions and branches
- SemVer. researchteam 1.x supports agentteams 1.x.
- The version comes from the tag (setuptools-scm): `v1.0.0-rc.1` builds `1.0.0rc1`, and `v1.0.0` builds
  `1.0.0`. Between tags, a build reports the next version as `.devN`, so there is no version file to bump.
- `main` is the trunk, and every fix lands on `main` first.
- `release/1.0` is cut at `1.0.0rc1`. After that it takes **selected fixes only**, already merged to `main`,
  through a regular merge or a `git cherry-pick -x` PR. It never takes a squash, so each backport keeps
  its link to the `main` commit.
- **One exception, for generated output only** (operator ruling, 2026-11-28). When a backport moves the
  agentteams pin, the agent team is regenerated on the release line's own tree, as one commit that holds
  generated output only, rendered by the pinned agentteams at its verified tag. `main`'s regeneration cannot be
  cherry-picked in its place, because it was rendered from `main`'s tree. The commit's message names the `main`
  commit it corresponds to. The session regenerates a second time in a clean worktree before the cut, and
  `@security` reviews the comparison. Only volatile values may differ: generation timestamps
  and the fingerprints and hashes derived from them, vulnerability-feed data, and the file times and build id of
  the memory indexes. Any other difference stops the cut (operator ruling, 2026-11-28, replacing "byte for
  byte", which a render that carries timestamps cannot meet). The cut script names the commit and refuses any
  path outside the generated surfaces. This exception approves neither the line's move nor the tag; each still
  needs the operator's live answer (PS-2).
- RC and final tags (`v1.0.0-rc.N`, `v1.0.0`, `v1.0.N`) are cut and signed **on `release/1.0` only**.
- After each tag, `release/1.0` is merged forward into `main` with a regular merge, so `main` always
  contains every tagged commit.
- After each tag is merged forward, `main` builds the next version's `.devN` from its nearest tag. With `v1.1.0-rc.N`
  on `main` that is `1.1.0rc(N+1).devN`; at the `v1.1.0-rc.2` commit itself it builds `1.1.0rc2`. setuptools-scm's guess-next-dev
  replaces the hand-set `1.1.0.dev0` of the shared policy.

### Moving a derived repository to a new line
A derived repository moves to a new researchteam line (1.1, 1.2, 1.3) in this order. The lock writer runs the
installed code, so the installs come before the lock.
1. **Verify both signed tags** (Rule S-9): the researchteam tag and the agentteams tag it pins, each against the
   release key, with repository config neutralised (`CONTRIBUTING.md`, "Verifying a release"). Note the commit
   each peels to.
2. **Install both at those commits,** in the interpreter that runs `scripts/check_toolchain.py`:
   `researchteam[update]` at the researchteam tag's commit installs the agentteams commit that release pins. A
   workspace with signed decision rows or a toolchain-group file also needs agentteams' `signing` extra there
   (as `scripts/bootstrap_toolchain.sh` installs it); without it the group file does not verify and the S-10
   cooldown applies to the release. `scripts/check_toolchain.py` refuses `--tag <name>=<tag>` when the installed
   commit is not the commit that tag peels to.
3. **`researchteam update --ref <researchteam tag>`.**
4. **Drop both `.tag=` lines from `toolchain.lock`** (`researchteam.tag=` and `agentteams.tag=`). A locked
   repository leaves two release lines at once, and `scripts/check_toolchain.py` refuses a `--tag` on another
   line, or an older one, under an existing lock.
5. **`python3 scripts/check_toolchain.py --write-lock --tag researchteam=<tag> --tag agentteams=<tag>`.**
6. **Both line moves are trust changes** and get the repository's own `@security` review.

The order agentteams → researchteam → derived holds throughout.

A move within a line (a patch release) is shorter and keeps the `.tag=` lines. A derived repository locks
agentteams separately and may be on a later patch of it than the researchteam release pins, so it does not
install the `update` extra here: verify the researchteam tag, install plain researchteam at the commit it peels
to (the environment keeps agentteams' `signing` extra where step 2 requires it), run `researchteam update --ref <tag>`, then `--write-lock` with `--tag researchteam=<tag>` and
`--tag agentteams=<the tag already locked>`. Each release's changelog section says what is specific to it.

### The 1.1 line
- researchteam 1.1 pins agentteams 1.1. `release/1.1` is cut from `main` at `1.1.0rc1`, after the agentteams 1.1 pin
  has merged to `main`. The 1.1 RC and final tags (`v1.1.0-rc.N`, `v1.1.0`, `v1.1.N`) are cut and signed **on
  `release/1.1` only**, and each tag is merged forward into `main` as above.
- `release/1.0` stays open for `v1.0.N` backports and keeps its own tags; it does not move to agentteams 1.1.
- Moving researchteam's own `toolchain.lock` from the 1.0 line to the 1.1 line is a trust change with its own `@security` row
  (`release-line-agentteams-1.1`), separate from the pin row. `check_toolchain.py` refuses a cross-line move under
  an existing lock, so the move drops the `agentteams.tag=` line and starts a new lock with
  `--write-lock --tag agentteams=<1.1 tag> --sync-extras`.
- The S-10 cooldown is in force again, with a carve-out for this toolchain's own repositories (see Pins). The
  release-key exemptions from before the 2026-10-26 deprecation (`s10-release-key-exemption`,
  `s10-release-key-exemption-1.1`) stay in the log as history; the local-lineage carve-out replaces them.
- Derived repositories move to 1.1 only by pinning a verified researchteam 1.1 tag, in the order given under
  "Moving a derived repository to a new line".

### The 1.2 line
- researchteam 1.2 pins agentteams 1.2 (operator ruling, 2026-11-19). `release/1.2` is cut from `main` at `1.2.0rc1`,
  after the agentteams 1.2 pin has merged to `main`. The 1.2 RC and final tags (`v1.2.0-rc.N`, `v1.2.0`, `v1.2.N`)
  are cut and signed **on `release/1.2` only**, and each tag is merged forward into `main` as above.
- `release/1.1` stays open for `v1.1.N` backports and keeps its own tags; it does not move to agentteams 1.2.
- Moving researchteam's own `toolchain.lock` from the 1.1 line to the 1.2 line is a trust change with its own `@security` row
  (`release-line-agentteams-1.2`), separate from the pin review. As for 1.1, the move drops the `agentteams.tag=`
  line and starts a new lock with `--write-lock --tag agentteams=<1.2 tag> --sync-extras`.
- researchteam 1.2.0 is the agentteams 1.2 pin release. The term-index core switch (`docs/term-index-protocol.md`,
  "Placement") is planned for researchteam 1.3, pinned to agentteams 1.3 (operator ruling, 2026-11-19,
  replacing the 2026-11-17 plan to carry it in 1.2.0).
- The survey toolkit's contract (`docs/survey-toolkit.md`, frozen as version 1 on 2026-11-23) ships in researchteam
  1.3 (operator ruling, 2026-11-19). Its tools are planned for the minor release after 1.3.0 (operator ruling,
  2026-11-23).
- Derived repositories move to 1.2 only by pinning a verified researchteam 1.2 tag ("Moving a derived repository
  to a new line").

### The 1.3 line
- researchteam 1.3 pins agentteams 1.3 (operator ruling, 2026-11-24, in researchteam's session picker), with no
  interim pin to agentteams 1.2.2. `release/1.3` is cut from `main` at `1.3.0rc1`, after the agentteams 1.3 pin has
  merged to `main`. The 1.3 candidate and final tags (`v1.3.0-rc.N`, `v1.3.0`, `v1.3.N`) are cut and signed **on
  `release/1.3` only**, and each tag is merged forward into `main` as above. 1.3.0 is released as a candidate and
  then the final (operator ruling, 2026-11-24).
- `release/1.2` stays open for `v1.2.N` backports and keeps its own tags; it does not move to agentteams 1.3.
- Moving researchteam's own `toolchain.lock` from the 1.2 line to the 1.3 line is a trust change with its own `@security` row
  (`release-line-agentteams-1.3`), separate from the pin review. As before, the move drops the `agentteams.tag=`
  line and starts a new lock with `--write-lock --tag agentteams=<1.3 tag> --sync-extras`. The new lock follows only
  verified signed tags on the 1.3 line.
- researchteam 1.3 carries the term-index core switch (`docs/term-index-protocol.md`, "Placement") and
  the survey toolkit's contract (`docs/survey-toolkit.md`, version 1), as ruled under "The 1.2 line". The survey
  tools follow in the minor release after 1.3.0.
- Derived repositories move to 1.3 only by pinning a verified researchteam 1.3 tag ("Moving a derived repository
  to a new line").

### The 1.4 line
- researchteam 1.4 pins agentteams 1.4 (`v1.4.0`, `71b8379020e276cf9600c9a7d3255b5ec1985fa4`). `release/1.4` is cut from `main` at `v1.4.0`, after the agentteams 1.4 pin merges to `main`. The 1.4 candidate and final tags (`v1.4.0`, `v1.4.N`) are cut and signed **on `release/1.4` only**, and each tag is merged forward into `main` as above.
- `release/1.3` stays open for `v1.3.N` backports and keeps its own tags; it does not move to agentteams 1.4.
- Moving researchteam's own `toolchain.lock` from the 1.3 line to the 1.4 line is a trust change recorded in `docs/release/release-line-agentteams-1.4.decision-spec.json`, separate from the pin review (`docs/release/pin-agentteams-v1.4.0.decision-spec.json`). The move updates `agentteams.tag` to the verified `v1.4.0` tag across `toolchain.lock`, `pyproject.toml`, and `.github/agentteams-autosync-ref`.
- Derived repositories move to 1.4 only by pinning a verified researchteam 1.4 tag ("Moving a derived repository to a new line").

### The 1.5 line
- researchteam 1.5 pins agentteams 1.5 (`v1.5.3`, tag object `42821025f83078a1ebc842a8911c78f067b26292`, commit `d616ea9ef8146d5aa69fa8fa531025316baa041c`; operator ruling, 2026-12-12). The pin moves from agentteams `v1.4.5` (`5c2d1ac`) because v1.5.3 fixes GHSA-f5r8-788f-39f9 and GHSA-c747-wgxg-pgcw, both of which affect v1.4.5. `release/1.5` is cut from `main` after the agentteams 1.5 pin (PR #331) merges to `main`. The 1.5 candidate and final tags (`v1.5.N`) are cut and signed **on `release/1.5` only**, and each tag is merged forward into `main` as above.
- `release/1.4` stays open for `v1.4.N` backports and keeps its own tags; it does not move to agentteams 1.5.
- Moving researchteam's own `toolchain.lock` from the 1.4 line to the 1.5 line is a trust change recorded in `docs/release/release-line-agentteams-1.5.decision-spec.json`, separate from the pin review (`docs/release/pin-agentteams-v1.5.3.decision-spec.json`). The operator signs the line decision before PR #331 merges (operator ruling, 2026-12-12). The move updates `agentteams.tag` to the verified `v1.5.3` tag across `toolchain.lock`, `pyproject.toml`, and `.github/agentteams-autosync-ref`. The signed-tag check of `v1.5.3` against the release key (condition C1) passed on 2026-12-13. The line decision merged as PR #333 (`381159c`) and the pin as PR #331 (`f39c26e`). `v1.5.0` was tagged at `e19607b` on `release/1.5`.
- Under agentteams 1.5.3, gates refuse repeated signed PASS rows for one action, so the decisions log is checked under 1.5.3 before the pin merges.
- **v1.5.1 and agentteams v1.5.6.** Within the same signed line decision, the pin moved to agentteams `v1.5.6` (tag object `3217636f7259f5ed61a214f58a104204976cb436`, commit `3347acb3a53390fbab3ca2ba603f9918cab93fda`), which fixes GHSA-56wg-549p-hvwm (affects <= 1.5.5). Pin review: `docs/release/pin-agentteams-v1.5.6.decision-spec.json`. The pin merged as PR #348 (`e866c3b`) and `v1.5.1` was tagged at `5e0210e` on `release/1.5`; the signed-tag, pip-audit and toolchain-group checks were run on that tag afterwards and passed. From agentteams 1.5.6, signed authorizations and their verify keys count only when byte-identical on the default branch, and gated verbs refuse a linked worktree.
- Derived repositories move to 1.5 only by pinning a verified researchteam 1.5 tag ("Moving a derived repository to a new line").

### The 1.6 line
- researchteam 1.6 pins agentteams 1.6 (`v1.6.0`, tag object `3c55abbf02ec5e4126774ce5bade34c2b362eae4`, commit `877353694c66f0ad77cd94f71c10b0532012e02b`; operator ruling, 2026-12-15), at infrastructure-management's request (Wave 1 of the agentteams 1.6 rollout). `release/1.6` is cut from `main` after the agentteams 1.6 pin (PR #359) merges to `main`. The 1.6 candidate and final tags (`v1.6.N`) are cut and signed **on `release/1.6` only**, and each tag is merged forward into `main` as above.
- `release/1.5` stays open for `v1.5.N` backports and keeps its own tags; it does not move to agentteams 1.6.
- Moving researchteam's own `toolchain.lock` from the 1.5 line to the 1.6 line is a trust change recorded in `docs/release/release-line-agentteams-1.6.decision-spec.json`, separate from the pin review (`docs/release/pin-agentteams-v1.6.0.decision-spec.json`). The line decision merges before the pin (operator ruling, 2026-12-15). The move updates `agentteams.tag` to the verified `v1.6.0` tag across `toolchain.lock`, `pyproject.toml`, `.github/agentteams-autosync-ref` and `scripts/term-index-core/PINNED.json`. The signed-tag check of `v1.6.0` against the release key (C1), pip-audit (C2) and the toolchain-group check (C4) passed on the pin PR's head on 2026-12-15. The line decision merged as PR #360 (`13a8529`) and the pin as PR #359 (`e789a60`). The release prep merged as PR #361 (`508a575`), and `v1.6.0` was tagged there (tag object `f3a76ba1`), with `release/1.6` cut at the same commit. `v1.6.1` pins agentteams `v1.6.1` (tag object `792491ac`, commit `d1d0d79c83139232e701316877b1ee180cf97a69`; pin PR #371, `bb86750`) and is tagged on `release/1.6` at its release-prep merge (PR #372, `d7d8ba5`; tag object `b24a60f7`). `v1.6.2` keeps that pin and is tagged on `release/1.6` after a fast-forward to its release-prep merge.
- agentteams 1.6.0 drops project hardening on `--update --merge` (advisory GHSA-47vp-rmfr-xpq9), fixed in agentteams v1.6.1. On a repository still pinned to 1.6.0, a re-render keeps `.codex/`, `.goose/sandbox.sb`, `.claude/settings.hooks.example.json` and `.goose/recipes/team-builder.yaml` from `main`, and `tests/test_hub_protections.py` must pass.
- Derived repositories move to 1.6 only by pinning a verified researchteam 1.6 tag ("Moving a derived repository to a new line").

### The 1.7 line
- researchteam 1.7 pins agentteams 1.7 (`v1.7.1`, tag object `d6a26e62a164bbe4459445706ee66a6d40629539`, commit `02102ddd77b80a412d1a3147f60b01837c69b884`; operator ruling, 2026-12-19), at infrastructure-management's request (`fleet-v170-rollout`), skipping `v1.6.2` (superseded PR #396 closed without merging; `v1.7.1` includes the fix for GHSA-f53f-mvp6-6vjx, `>= 1.2.0, <= 1.6.2`: HALTs and signed governance missed for Antigravity, `agents-md` and `wasm` team directories, as well as the `v1.7.1` local-CI, auto-spawn, and scoped auto-merge updates). `release/1.7` is cut from `main` after the agentteams 1.7 pin and release-prep merge to `main`. The 1.7 candidate and final tags (`v1.7.N`) are cut and signed **on `release/1.7` only**, and each tag is merged forward into `main` as above.
- `release/1.6` stays open for `v1.6.N` backports and keeps its own tags; it does not move to agentteams 1.7.
- Moving researchteam's own `toolchain.lock` from the 1.6 line to the 1.7 line is a trust change recorded in `docs/release/release-line-agentteams-1.7.decision-spec.json`, separate from the pin review (`docs/release/pin-agentteams-v1.7.1.decision-spec.json`). On 2026-12-19 the operator approved the 1.7 line move in the session picker (`Approve 1.7 line & close superseded PR #396`) and confirmed pivoting directly to final `v1.7.1`, dropping `agentteams.tag=v1.6.1` from `toolchain.lock` and starting the 1.7 lock across `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), `.github/agentteams-autosync-ref` and `scripts/term-index-core/PINNED.json`. The operator signs the `release-line-agentteams-1.7` decision row with `opr-2026-11`.
- Because `.agents/agents` (`antigravity`) coexists with legacy `.agents/*.md`, `agentteams --all-surfaces` would also detect `.agents/` as `agents-md`; surfaces are therefore re-rendered explicitly per surface (`.github/agents:copilot-vscode`, `.claude/agents:claude`, `.agents/agents:antigravity`, `.goose/recipes:goose`, `.codex/agents:codex`, `.grok/agents:grok`).
- **`v1.7.1` and `agentteams v1.7.2`.** Within the same signed 1.7 line decision, the pin moves to `agentteams v1.7.2` (tag object `93a6a8c50b65041805d8c075bb7ebb8649332818`, peeled commit `38081d1280c72a8ba0c5c0658e7d550771bda0f3`; pin review `docs/release/pin-agentteams-v1.7.2.decision-spec.json`), adopting PQ-HPKE + ML-DSA-87 message-bus E2EE (`enc_version=3`) and R1–R4 message-agent sandboxing (narrowed read-only `@repo-liaison`, guarded in `tests/test_hub_protections.py`). `v1.7.1` is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- **`v1.7.2` and `agentteams v1.7.4`.** Within the same signed 1.7 line decision, the pin moves to `agentteams v1.7.4` (tag object `b06d969d02da39901b73483188b5712cb4686567`, peeled commit `c91554f0938e2a747f5d3ee67d509080f5893f29`; pin review `docs/release/pin-agentteams-v1.7.4.decision-spec.json`), adopting D1–D3C safe cross-repo reception & routing, `v1.7.3`'s surface-aware directive paths, and Gate 1 `agentteams-coord` configs (`.mcp.json`, `.agents/mcp_config.json`, `.github/hooks/agentteams-coord.json`). `v1.7.2` is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- **`v1.7.4` and `agentteams v1.7.6`.** Within the same signed 1.7 line decision, the pin moves to `agentteams v1.7.6` (tag object `6f64589b1daead924332c08514dccf1651913f76`, peeled commit `2e69ac7cc8a43968fa4ac0ac35764d543e2e0e4f`; pin review `docs/release/pin-agentteams-v1.7.6.decision-spec.json`), adopting F1 default detached ML-DSA-87 signing, F2 D2/D3/Mode 2B daemon wiring, F3 macOS `/etc/ssl/cert.pem` CA fallback eliminating `Python.framework` `SSL: CERTIFICATE_VERIFY_FAILED`, live-soak A–C, and G1–G5 + G3b full cross-repo auto-reception, with all six agent surfaces re-rendered explicitly under `agentteams 1.7.6`. `v1.7.4` (following `v1.7.3`, tagged at `46f7085` alongside `v1.7.2`) is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- **`v1.7.5` and `agentteams v1.7.8`.** Within the same signed 1.7 line decision (following PR #408's `v1.7.7` pin and Explorer/API Doc Auto-Sync), the pin moves to `agentteams v1.7.8` (tag object `25168ace8f45df8abcd7bd63c02f542d6f9c6a7c`, peeled commit `7f56fe62a336d37a90b71c03958a9d3debfd75c2`; pin review `docs/release/pin-agentteams-v1.7.8.decision-spec.json`), adopting `v1.7.7` (H1–H5 daemon/Mode 2B reliability, default-on coord, `feature_catalog`, `--onboard`, Message Bus Explorer tab, unified CI dashboard) and `v1.7.8` (Zero-Missed-Messages `coord wait` filters, `bus.db` optional ML-DSA-87 signing fix, `launchd` `WorkingDirectory=/tmp`), with all six agent surfaces re-rendered explicitly under `agentteams 1.7.8`. `v1.7.5` is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- **`v1.7.6` and `agentteams v1.7.9`.** Within the same signed 1.7 line decision, the pin moves to `agentteams v1.7.9` (tag object `250db4b398853ca681b638e3ee4ced15152f28e8`, peeled commit `41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`; pin review `docs/release/pin-agentteams-v1.7.9.decision-spec.json`), adopting M1 Layer 1 `comm_graph` + Dashboard Workflow Overlay, M2 R1–R4 existing-agent discovery & multi-LS GUI routing, M3 VisualKnowledge U1–U6 cascade remediation, and M4 opt-in Playwright application-tester specialist template, with all six agent surfaces re-rendered explicitly under `agentteams 1.7.9`. `v1.7.6` is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- **`v1.7.7` and `agentteams v1.7.12`.** Within the same signed 1.7 line decision, the pin moves to `agentteams v1.7.12` (tag object `a929f4b5b4885f224eae8448d4c7d708ff4e1b91`, peeled commit `229dcf46947431491a82ace17d91740e1afacba8`; pin review `docs/release/pin-agentteams-v1.7.12.decision-spec.json`), adopting `v1.7.10` (sandboxed `secure-auto` / `DeterministicSecurityGate`, G1–G12 application-tester hardening, Overview hierarchy embed), `v1.7.11` (`message_bus` governance primitives / `Verdict`, Explorer section tabs & `#sec-bus-decrypt`), and `v1.7.12` (Google Antigravity `ask_question` interactive picker binding restricted to `orchestrator` / `mainAgent: true`, `interop_grant_check` unmapped-tool fail-closed hardening, `operator-decision.reference.md` Antigravity row, `agentteams-onboard` alignment, and Gemini/Antigravity privilege docs), with all six agent surfaces re-rendered explicitly under `agentteams 1.7.12`. `v1.7.7` is tagged on `release/1.7` after fast-forwarding `release/1.7` to the merged pin/release-prep commit on `main`.
- Derived repositories move to 1.7 only by pinning a verified researchteam 1.7 tag ("Moving a derived repository to a new line").

## Tags
- Annotated tags, **SSH-signed by the operator** with the agentteams release key, RSA
  `SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM` (agentteams SECURITY.md "Release signers"),
  from a plain terminal. No agent signs a tag.
- Consumers verify against `~/.config/agentteams/allowed_signers` with repository config neutralised.
  `researchteam/_release.py` does this, and also neutralises global and system git config.
- Tags are immutable. A defect is fixed forward with a new patch tag.
- The cut script sets the tagger email itself (the operator account's GitHub no-reply address, passed
  explicitly, not read from the checkout) and refuses to sign unless the release key is registered as a
  **signing** key on that account. After the push it reports GitHub's verification of the tag. The report
  never stops a release: the tag is already public and immutable. GitHub's "verified" badge is not the
  consumer check; consumers still verify against the allowed-signers file as above.

## Pins
- Every cross-repository pin (`toolchain.lock`, the pip extras) is the **peeled commit of a verified signed
  tag**, never a branch, a branch head or an unverified tag. A `<name>.tag=` line in `toolchain.lock` records
  the tag and release-locks the pin (`docs/agentteams-update-policy.md`, "Release-Locked Repositories").
- Each pin move gets its own `@security` row naming the tag object and the peeled SHA, except for the moves
  below.
- **Exception: first-party toolchain group members** (operator rulings T2 and R9, 2026-W46, and R16, confirmed
  by the operator in this repository's session on 2026-11-14). In a governed workspace it covers only the
  repositories listed in `.agentteams/toolchain-group.json`, which today are agentteams, researchteam, baseAgent
  and mathAgents, and only while that operator-signed file verifies (a workspace without decision signing: see
  below). A pin move to a member's release needs no decision-log row. Instead it
  needs:
  - a verified signed tag;
  - this repository's own `@security` review, recorded in the pin-move PR, naming the tag object and the peeled
    SHA and recording the S-10 known-vulnerability search;
  - the latest-stable rule, which still applies.

  The exception ends when the group file stops verifying, when its key is removed from the verify-key store, or
  on an unretracted HALT on `s10-toolchain-group`. Member moves then need their own rows again.
  `agentteams --verify-toolchain-pin` checks every group pin against the file. A derived workspace where decision
  signing is off has no group file; its exemption comes from the brief's `s10_cooldown_exempt_repos`, and its
  record and tag check are described in `docs/agentteams-update-policy.md` ("Moving a pin is a security event").
  A tracked decision spec in
  `docs/release/` (for example `pin-agentteams-v1.1.3.decision-spec.json`) is the lasting copy of the review,
  because a PR body can be edited after the fact.
- **S-10:** the 14-day release cooldown is **in force** (operator ruling 2026-11-03, reversing the 2026-10-26
  deprecation `s10-release-cooldown-deprecated`; agentteams #349/#350 restore it in the rendered `@security`). The
  two decision rows named here (`s10-release-cooldown-deprecated` and `s10-release-cooldown-restored`) are history:
  they were signed with the earlier decision key and are not signed again (operator ruling 2026-11-25). The
  cooldown rests on Rule S-10's text and on the signed toolchain-group file, not on those rows, and no check may
  depend on either row verifying. Two carve-outs:
  - **Vulnerability remediation.** A release that fixes a vulnerability found by `pip-audit`, `npm audit`,
    `cargo audit` or an OSV.dev query may be adopted inside the cooldown.
  - **First-party toolchain group.** The cooldown does not apply to releases of the repositories the
    operator-signed `.agentteams/toolchain-group.json` lists (agentteams, researchteam, baseAgent, mathAgents), in
    the workspaces it lists. The legacy `s10-cooldown-exempt:jlcatonjr/agentteams` registry entry was retired on
    2026-11-20 as redundant with the group. Such a release-key tag may be adopted the day it is published once it passes the
    signature and remote-object checks (`agentteams --verify-toolchain-pin`), and its exact `name==version`, and
    any dependency it changes, passes the known-vulnerability search (OSV/GHSA, including MAL-* entries).
  Every pin move records that search in its row or, for a group-member move, in the PR's `@security` review. Third-party packages wait out the cooldown unless the
  remediation carve-out applies.
- `check_toolchain.py` fails when an extra and the lock disagree. In researchteam itself the upstream autosync
  moves them together (`--write-lock --sync-extras`); a derived repository's `pyproject.toml` is never rewritten.

## Autosync and Layer 2
- The AgentTeams Autosync workflow (`.github/workflows/agentteams-sync.yml`) is enabled. It runs weekly and on
  dispatch, and proposes the agentteams update (regenerated team, lock and extras) as one evergreen pull
  request; it merges nothing.
- History: during the joint 1.0 cut the schedule was disabled (`gh workflow disable`) and soak syncs were
  operator-dispatched with `force=true`; under shared-policy draft 9 (operator ruling 2026-10-18) it stayed
  disabled until researchteam v1.0.1 was tagged and consumers pinned it. For the 1.3.0 cut the operator disabled
  the workflow on 2026-11-24, after `main` was frozen, and enabled it again on 2026-11-25, after the final tag.
  Enabling and disabling a workflow is a repository setting, so only the operator does it.
- Under a release lock, the gate follows verified tags on the line and never `main`. Derived repositories
  sync Layer 2 from the verified researchteam tag named in their lock.

## Codex (#210)
- **Frozen Codex (shared policy §5, draft 6).** agentteams 1.0 supports `write_policy` interop for claude and
  goose only. A repository whose roster includes adopted (bespoke) agents therefore keeps its Codex surface
  **frozen** for 1.0 (`researchteam update --no-codex`). Orchestrator-only applies to agentteams-rendered
  Codex teams; Codex interop arrives as a 1.0.x backport. researchteam's own Codex is native and
  orchestrator-only.
- **The upstream self-pin is advisory.** In researchteam's own `toolchain.lock`, the `researchteam=` line
  records the release commit the repo was last verified with. It carries no `researchteam.tag`, because the
  upstream autosync installs `main` editable and would refuse to rewrite a locked self-pin. Derived repos
  pin researchteam to a verified tag.
- Codex and Codex `AGENTS.md` are **orchestrator-only**, recorded in an Ed25519-signed decision row. A
  cooperative opt-in is not part of 1.0.

## Operator-only and delegated actions
Signing tags; installing `allowed_signers` and verify keys; the signed decision rows; the go/no-go. The
scripts that carried these out for the 1.0 cut are archived as records in
`references/plans/archive/2026-W42/operator/`.

**The agent session carries out merges, each with the operator's live approval (rule PS-2; operator rulings
2026-11-14 and 2026-11-19).** A merge into `main` or a `release/*` line needs the operator's answer in the session
naming the PR number and head SHA, as the generated "GitHub management" section of the instruction files requires.
The agent session then merges, as long as:
- the merge names the reviewed head SHA (`gh pr merge --match-head-commit <sha>`);
- CI is green on that head;
- every review the change needs (`@security`, `@code-hygiene` for code, `@conflict-auditor`) is recorded in the
  PR;
- no HALT or unmet condition stands.
- while automatic head-branch deletion is on (PS-2, "Exception: automatic head-branch deletion"): the agent has
  checked by hand that no other session or worktree still works on the head branch and that no open PR is based
  on it, and the operator's approval was asked with the statement that the head branch is deleted at the merge.

PS-2 in `.claude/CLAUDE.md` is the authority on what is delegated and what is excluded. It excludes force-pushes
and history rewrites, `--admin` merges and ruleset bypasses, changes to settings, secrets, collaborators, branch protection or rulesets,
executor-opened remediation PRs (S-VM), and writes to other repositories. Its deletion rules (S-4,
`branch-delete`) also apply, with the one dated exception PS-2 states for the head branch of a merged pull request.

Releases still need an operator-signed tag, so the agent prepares the tag command and the operator signs it.
