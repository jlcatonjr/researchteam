"""X-discourse literature & outreach review feature for ResearchTeam."""

from .core import (
    PROJECT_SLUG_RE,
    XDiscourseError,
    check_audit_log,
    check_bib_leakage,
    check_worker_integrity,
    discover_x_discourse_workspaces,
    init_workspace,
    run_worker_selftest,
    scrub_env,
    sha256_file,
    validate_hard_cap_usd,
    validate_project_slug,
    verify_workspace,
)

__all__ = [
    "PROJECT_SLUG_RE",
    "XDiscourseError",
    "check_audit_log",
    "check_bib_leakage",
    "check_worker_integrity",
    "discover_x_discourse_workspaces",
    "init_workspace",
    "run_worker_selftest",
    "scrub_env",
    "sha256_file",
    "validate_hard_cap_usd",
    "validate_project_slug",
    "verify_workspace",
]
