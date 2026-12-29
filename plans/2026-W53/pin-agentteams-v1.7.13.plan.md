---
type: plan
date: 2026-12-29
week: 2026-W53
topic: pin signed agentteams v1.7.13 (d529e60296d8) in toolchain.lock and pyproject.toml
state: closed
outcome: done
supersedes: none
---

# Plan: Pin Signed `agentteams v1.7.13` (`d529e60296d8`)

- **Date:** 2026-12-29
- **Week:** 2026-W53
- **Operator Approval:** Live, in-session approval granted on 2026-12-29 after `agentteams` signed release `v1.7.13` (`9775a6e980880a345b44bf2a52acb0327ace43d9` -> `d529e60296d8cdcd60159acece9bc49a6e944fd1`) went live on GitHub.
- **Correlation ID:** `2026-W53-researchteam-agentteams-x-discourse-template-plan`

## Design

- `jlcatonjr/agentteams` is verified in the first-party toolchain group (sequence 5).
- Move `toolchain.lock`, `pyproject.toml` (`update` and `research` extras), and `.github/agentteams-autosync-ref` from `v1.7.9` (`41dbfa6947881d3d6dc6fb463c0c08766cb50ef8`) to signed `v1.7.13` (`d529e60296d8cdcd60159acece9bc49a6e944fd1`).
- Verify `v1.7.13` SSH tag signature and pin integrity via `agentteams --verify-toolchain-pin toolchain.lock` (exit 0) and `pytest tests/test_toolchain.py tests/test_install_pins.py tests/test_x_discourse_review.py`.
- Confirm `researchteam/_manifest.py` `X_DISCOURSE_WORKER_SHA256` (`f89930329925513b2d5961901c545e95dbce5b079128a5cc062a68993a1ab80d`) matches `v1.7.13:agentteams/data/x-discourse-worker.py`.
- Run `@security` audit, commit on `chore/pin-agentteams-v1.7.13`, open PR against `main`, and notify `baseagent`.

## Steps

1. Branch `chore/pin-agentteams-v1.7.13` from `origin/main` and verify toolchain group (sequence 5).
2. Update `toolchain.lock`, `pyproject.toml`, and `.github/agentteams-autosync-ref` to `v1.7.13` (`d529e60296d8cdcd60159acece9bc49a6e944fd1`).
3. Run `agentteams --verify-toolchain-pin toolchain.lock`, `pytest`, and `@security` audit.
4. Commit, push `chore/pin-agentteams-v1.7.13`, open PR against `main`, and notify `baseagent` on the coord bus.

## Acceptance

- `agentteams --verify-toolchain-pin toolchain.lock` exits `0`.
- `pytest tests/test_toolchain.py tests/test_install_pins.py tests/test_x_discourse_review.py` passes.
- `@security` returns `PASS`.
- PR is open against `main` (no merge without separate live approval) and `baseagent` is notified.
