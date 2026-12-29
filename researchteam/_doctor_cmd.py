"""Implementation of `researchteam doctor` — toolchain health check.

Validates the `researchteam` ↔ `agentteams` integration end-to-end and prints a
green/red report. Designed to diagnose (before it bites) the exact failure class that
produced this repo's outage: a stale editable `agentteams` install whose finder points at
a deleted temporary path.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

_EPHEMERAL_MARKERS = ("/tmp/", "/private/tmp/", "-worktree", "scratchpad", "/var/folders/")


def run_doctor(root: Path, drift: bool = False, run_worker_selftest: bool = False) -> None:
    problems = 0

    def ok(msg: str) -> None:
        print(f"  [ok]   {msg}")

    def warn(msg: str) -> None:
        print(f"  [warn] {msg}")

    def fail(msg: str) -> None:
        nonlocal problems
        problems += 1
        print(f"  [FAIL] {msg}", file=sys.stderr)

    print("[researchteam] doctor — checking researchteam ↔ agentteams toolchain\n")

    from ._update_cmd import _resolve_agentteams, layer1_enabled

    layer1 = layer1_enabled(root)
    if not layer1:
        ok(".researchteam declares layer1 = off: `update` syncs layer 2 only; agentteams checks skipped.")
    else:
        # --- 1. agentteams resolves (beside this researchteam first, else PATH) -------------

        exe, where = _resolve_agentteams()
        if exe is None:
            fail(
                "agentteams found neither beside this researchteam nor on PATH — Layer-1 "
                "`researchteam update` will fail.\n"
                "         In a derived repo: bash scripts/bootstrap_toolchain.sh"
            )
        else:
            ok(f"agentteams: {exe} ({where})")

            # --- 2. agentteams is runnable (import assertion via --version) ----------------
            probe = subprocess.run([exe, "--version"], capture_output=True, text=True)
            if probe.returncode != 0:
                tail = ((probe.stderr or probe.stdout).strip().splitlines() or ["(no output)"])[-1]
                fail(
                    "agentteams is installed but not runnable — likely a stale editable install "
                    "pointing at a deleted path.\n"
                    f"         Reinstall: <that-python> -m pip install -e <path-to-agentteams>\n"
                    f"         Detail: {tail[:200]}"
                )
            else:
                ok(f"agentteams runnable: {(probe.stdout or probe.stderr).strip()}")

                # --- 3. ephemeral-install smell -------------------------------------------
                interp = _script_interpreter(exe)
                src = _agentteams_source(interp)
                if src is None:
                    warn("could not resolve agentteams source path for the ephemeral-install check")
                elif any(marker in src for marker in _EPHEMERAL_MARKERS):
                    fail(
                        f"agentteams is installed from an EPHEMERAL path:\n         {src}\n"
                        "         This will break the moment that path is cleaned up. Reinstall "
                        "from a stable checkout:\n"
                        f"         {interp} -m pip install -e <stable-agentteams-checkout>"
                    )
                else:
                    ok(f"agentteams source is stable: {src}")

                # --- 3b. F-CODEIDX capability probe (advisory) ----------------------------
                # The code & API index (retrieval surface #2) rides in on the agentteams
                # `update` extra. If the resolved agentteams predates it, `--query-code` /
                # `/code-recall` / the bridge `code-query` command are unavailable. Advisory,
                # not fatal (the base workflow does not require it).
                help_probe = subprocess.run([exe, "--help"], capture_output=True, text=True)
                help_text = (help_probe.stdout or "") + (help_probe.stderr or "")
                if "--query-code" in help_text:
                    ok("agentteams exposes the code & API index (--query-code); surface #2 available.")
                else:
                    warn(
                        "agentteams does not expose --query-code — the code & API index (F-CODEIDX) is "
                        "unavailable.\n"
                        "         Refresh the extra: pip install -U 'agentteams @ "
                        "git+https://github.com/jlcatonjr/agentteams'. See docs/retrieval-surfaces.md."
                    )

    # --- 3c. toolchain pin (toolchain.lock) + SessionStart wiring (advisory) ------------
    _check_toolchain(root, ok, warn)

    # --- 3c'. pandoc for compile/convert steps (informational; never fails doctor) ------
    _check_pandoc(ok, warn)

    # --- 3c''. scholarly tooling capability (informational; profile-aware) ---------------
    _check_scholarly_tooling(root, ok, warn)

    # --- the pinned term-index core (a mismatch FAILS doctor: operator ruling, 2026-11-24) -
    core_ok = _check_term_core(root, ok, warn, fail)

    # --- term registers and their index (informational; never fails doctor) -------------
    if core_ok:  # a failed core check is reported once, by the line above
        _check_term_index(root, ok, warn)

    # --- frozen surfaces (brief.json frozen_surfaces) -----------------------------------
    _check_frozen_surfaces(root, ok, warn, fail)

    # --- layer-2 keep list (brief.json layer2_keep) -------------------------------------
    _check_layer2_keep(root, ok, warn, fail)

    # --- agentteams version across agent surfaces (informational; never fails doctor) ---
    _check_surface_versions(root, ok, warn)

    # --- 3d. frozen fences (offline; from the last update's shrink review report) -------
    _check_frozen_fences(root, ok, warn)

    # --- 3d'. x-discourse workspaces (strictly static by default; opt-in selftest) ------
    _check_x_discourse(root, ok, warn, fail, run_worker_selftest=run_worker_selftest)

    # --- 3e. seeded files + bridges (opt-in: network / agentteams) ---------------------
    if drift:
        _check_seeded_files(root, ok, warn)
        _check_bridges(root, ok, warn, fail)

    # --- 4. descriptor health (content vs roster reconciliation) -----------------------
    brief = root / "brief.json"
    manifest = root / ".github" / "agents" / "_build-description.json"
    brief_doc = _load(brief)
    manifest_doc = _load(manifest)

    if not brief.exists():
        warn("brief.json missing — cannot supply content fields (authority_sources, style_rules).")
    else:
        missing = [f for f in ("authority_sources", "style_rules") if not brief_doc.get(f)]
        if missing:
            warn(
                f"brief.json is missing {missing}; the corresponding managed fences "
                "(authority_sources_list / style_rules_summary) may render as placeholders."
            )
        else:
            ok("brief.json carries authority_sources + style_rules (content fences safe).")

    if not manifest.exists():
        warn(
            ".github/agents/_build-description.json missing — an update from brief.json alone "
            "may orphan registered archetypes."
        )
    else:
        roster = manifest_doc.get("selected_archetypes") or []
        if roster:
            ok(f"_build-description.json roster: {len(roster)} archetype(s) recorded.")
        else:
            warn("_build-description.json has no selected_archetypes.")

    if brief.exists() and manifest.exists():
        brief_has_roster = bool(brief_doc.get("selected_archetypes"))
        if brief_has_roster:
            ok("brief.json already carries the roster; update uses it directly.")
        else:
            ok(
                "update will reconcile brief.json (content) + _build-description.json (roster) "
                "into a union descriptor — no orphaned archetypes, no shrunk content fences."
            )

    # --- summary ----------------------------------------------------------------------
    print()
    if problems == 0:
        print("[researchteam] doctor: all critical checks passed.")
    else:
        print(
            f"[researchteam] doctor: {problems} problem(s) found (see [FAIL] above).",
            file=sys.stderr,
        )
        sys.exit(1)


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _script_interpreter(exe: str) -> str:
    """Read the console script's shebang to find the interpreter that owns it."""
    try:
        first = Path(exe).read_text(encoding="utf-8", errors="replace").splitlines()[0]
        if first.startswith("#!"):
            return first[2:].strip().split()[0]
    except (OSError, IndexError):
        pass
    return sys.executable


def _agentteams_source(interp: str) -> str | None:
    """Ask the owning interpreter where build_team is imported from (for the smell check)."""
    try:
        result = subprocess.run(
            [interp, "-c", "import build_team, os; print(os.path.dirname(os.path.abspath(build_team.__file__)))"],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except OSError:
        pass
    return None


def _check_toolchain(root: Path, ok, warn) -> None:
    """Report the repo's toolchain.lock check for THIS interpreter, and whether it runs at SessionStart.

    Advisory only: a missing or stale pin never fails doctor (the autosync PR moves the pin).
    """
    from ._update_cmd import TOOLCHAIN_HOOK_EXAMPLE, TOOLCHAIN_HOOK_SCRIPT, _toolchain_hook_installed

    script = root / TOOLCHAIN_HOOK_SCRIPT
    if not script.exists():
        warn(f"{TOOLCHAIN_HOOK_SCRIPT} not present — run `researchteam update` to receive the toolchain check.")
        return
    try:
        r = subprocess.run([sys.executable, str(script), "--python", sys.executable],
                           capture_output=True, text=True, timeout=60)
        lines = [_printable(ln) for ln in (r.stdout or "").splitlines() if ln.strip()]
    except (OSError, subprocess.TimeoutExpired) as exc:
        lines = [f"[toolchain] check could not run: {exc}"]
    for line in lines or ["[toolchain] (no output)"]:
        (ok if line.startswith("[toolchain] OK") else warn)(line.removeprefix("[toolchain] "))
    if _toolchain_hook_installed(root):
        ok("toolchain check runs at SessionStart (.claude/settings.json).")
    else:
        warn(f"toolchain check is not wired to SessionStart — merge {TOOLCHAIN_HOOK_EXAMPLE} "
             "into .claude/settings.json (operator step).")


def _check_pandoc(ok, warn) -> None:
    """Report whether pandoc is on PATH (with its version). Informational: never fails doctor."""
    exe = shutil.which("pandoc")
    if exe is None:
        warn("pandoc not found on PATH — compile/convert steps (format-converter, output-compiler) need it.")
        return
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20)
        version = ((r.stdout or "").strip().splitlines() or ["(version unknown)"])[0]
    except (OSError, subprocess.TimeoutExpired) as exc:
        warn(f"pandoc found at {exe} but `pandoc --version` could not run ({exc}).")
        return
    ok(f"{version} ({exe})")


TERM_INDEX_GATE = "scripts/check_term_index.py"
VALIDATE_COMMAND = "claude_researchteam_bridge.sh validate"


def _workflow_runs_validate(root: Path) -> bool:
    """Whether a workflow under .github/workflows/ runs the bridge validator (a line that is not a comment)."""
    workflows = root / ".github" / "workflows"
    if not workflows.is_dir():
        return False
    for path in sorted(workflows.glob("*.y*ml")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        if any(VALIDATE_COMMAND in line and not line.lstrip().startswith("#") for line in lines):
            return True
    return False


def _printable(text: str) -> str:
    """A line from a repository's own script, safe to show: control characters dropped."""
    return "".join(c for c in text if c.isprintable())


def _check_term_index(root: Path, ok, warn) -> None:
    """Report on the term registers and their index. Informational: never fails doctor.

    Silent where the gate script is absent: ``_check_scholarly_tooling`` already says whether it is expected.
    The gate is the authority, on defects and on how many registers there are; this relays its summary line
    and says whether the two triggers that keep an index current (the hooks, and a workflow that runs
    ``validate``) are in place.
    """
    from ._update_cmd import (TERM_INDEX_HOOK_EXAMPLE, TERM_INDEX_HOOK_SCRIPT, TERM_INDEX_PROTOCOL,
                              _hook_installed, _term_index_hook_installed)

    gate = root / TERM_INDEX_GATE
    if not gate.is_file():
        return
    env = {k: v for k, v in os.environ.items() if k not in ("RT_ROOT", "TERM_INDEX_ADVISORY")}
    try:
        r = subprocess.run([sys.executable, "-B", str(gate)], capture_output=True, text=True, timeout=120,
                           cwd=root, env=env)
        summary = next((ln for ln in (r.stdout or "").splitlines() if ln.startswith("Projects seen:")),
                       "(no summary line)")
        code = r.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        summary, code = f"the gate could not run ({type(exc).__name__})", 2
    summary = _printable(summary)
    counted = re.search(r"registers checked: (\d+)", summary)
    if code != 0 or not counted:  # a gate that exits 0 without its summary line has not done its job
        warn(f"term index: gate: {summary} — run: bash scripts/claude_researchteam_bridge.sh term-check")
    elif counted.group(1) == "0":
        ok(f"term index: no project has a term register yet ({TERM_INDEX_PROTOCOL}).")
        return
    else:
        ok(f"term index: gate: {summary}")
    if not _term_index_hook_installed(root):
        warn(f"term index: the rebuild hooks are not wired — merge {TERM_INDEX_HOOK_EXAMPLE} into "
             ".claude/settings.json (operator step), or run term-build after editing.")
    elif not _hook_installed(root, "SessionStart", TERM_INDEX_HOOK_SCRIPT):
        warn("term index: the rebuild hook runs after edits but not at SessionStart, so edits made outside a "
             f"session are not picked up when the next one starts (see {TERM_INDEX_HOOK_EXAMPLE}).")
    else:
        ok("term index: the rebuild hooks are wired (.claude/settings.json).")
    if _workflow_runs_validate(root):
        ok("term index: a workflow runs the bridge validator, so a stale index fails CI.")
    else:
        warn("term index: no workflow runs the bridge validator, so the gate depends on being run by hand — "
             "`researchteam workflow-sync --workflow validate` adds a read-only one (opt-in).")


TERM_CORE_CHECK = "scripts/check_term_core.py"
TERM_CORE_MANIFEST = "scripts/term-index-core/PINNED.json"


def _lock_agentteams_tag(root: Path) -> str | None:
    """The ``agentteams.tag=`` value of toolchain.lock, or None."""
    from ._release import read_lock_pin

    pin = read_lock_pin(root, "agentteams")
    return pin[2] if pin else None


# The offline check's summary line (scripts/check_term_core.py, SUMMARY_PREFIX): the pinned tag and short commit.
_TERM_CORE_SUMMARY = re.compile(r"^\[term-core\] SUMMARY agentteams (v\d+\.\d+\.\d+(?:-rc\.\d+)?) \(([0-9a-f]{12})\): ")


def _engine_uses_core(root: Path) -> bool:
    """Whether the repository's term-index engine is the one that loads the pinned core (it names the check)."""
    try:
        return "check_term_core" in (root / "scripts" / "term_index_engine.py").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return True  # unreadable or absent beside a present gate: treat as the new engine, so the fault is reported


def _check_term_core(root: Path, ok, warn, fail) -> bool:
    """Check the pinned copy of the agentteams term-index core (scripts/check_term_core.py). A failure FAILS doctor.

    A failed check means the code the term index would run is not the code researchteam shipped, the same class
    of fault as an agentteams that is installed but cannot run. Not applicable (silent) where the repository has
    no term index at all (no ``scripts/check_term_index.py``; ``_check_scholarly_tooling`` says whether one is
    expected). Where the gate is present but the check script or the core directory is missing, that is a failure
    too (operator ruling: a failed core check is a failure). Returns False when the check failed or could not
    run, so the term-index line stays quiet then and the fault is reported once.
    """
    if not (root / TERM_INDEX_GATE).is_file():
        return True
    missing = [rel for rel in (TERM_CORE_CHECK, TERM_CORE_MANIFEST) if not (root / rel).is_file()]
    if missing and not _engine_uses_core(root):
        # The repository still carries the engine from before the core switch (researchteam 1.2 or older). It runs
        # no pinned core, so there is nothing to verify and nothing is broken: say so, and do not fail.
        warn("term-index core: this repository's term index is the engine from before the pinned core "
             "(researchteam 1.2 or older); `researchteam update` moves it to the pinned core.")
        return True
    if missing:
        fail(f"term-index core: {', '.join(missing)} missing, so the term index cannot verify or load its pinned "
             "core and will not run.\n         Upgrade researchteam first (bash scripts/bootstrap_toolchain.sh, or "
             "pip at the tag toolchain.lock names), then run `researchteam update`; an older researchteam does not "
             "sync these files.")
        return False
    try:
        r = subprocess.run([sys.executable, "-B", "-I", str(root / TERM_CORE_CHECK)], capture_output=True, text=True,
                           timeout=60, cwd=root)
        lines, code = [_printable(ln) for ln in (r.stdout or "").splitlines() if ln.strip()], r.returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        lines, code = [f"[term-core] the check could not run ({type(exc).__name__})"], 2
    summary = next((m for m in map(_TERM_CORE_SUMMARY.match, lines) if m), None)
    if code != 0 or summary is None:
        fail("term-index core: the pinned copy does not verify; the term index will not run:\n         "
             + "\n         ".join(ln.removeprefix("[term-core] ") for ln in lines or ["(no output)"]))
        return False
    pinned = summary.group(1)
    ok(f"term-index core: {summary.string.removeprefix('[term-core] SUMMARY ')}")
    ok("term-index core: the term index runs the pinned copy (scripts/term-index-core/), never an installed agentteams.")
    from ._release import ReleaseError, release_line

    lock_tag = _lock_agentteams_tag(root)
    try:
        if lock_tag is None:
            warn(f"term-index core: pinned to agentteams {pinned}; toolchain.lock names no agentteams.tag to compare.")
        elif release_line(lock_tag) != release_line(pinned):
            warn(f"term-index core: pinned to agentteams {pinned}, but toolchain.lock is on {lock_tag} "
                 f"({release_line(lock_tag)} against {release_line(pinned)}): move the core pin with the lock.")
    except ReleaseError:
        warn(f"term-index core: toolchain.lock's agentteams.tag is not a release tag; pinned to agentteams {pinned}.")
    return True


# Capability scripts doctor reports on; they are expected only where the layer2_profile manages them.
SCHOLARLY_CAPABILITY_SCRIPTS = ("scripts/check_citation_integrity.sh", "scripts/check_literature_library_integrity.sh",
                                TERM_INDEX_GATE, TERM_CORE_CHECK, TERM_CORE_MANIFEST)


def _check_scholarly_tooling(root: Path, ok, warn) -> None:
    """Report whether the scholarly integrity checks are present. Informational: never fails doctor.

    A ``layer2_profile: "generic"`` repo does not receive them (``managed_files_for``), so it is not warned.
    """
    from ._manifest import managed_files_for
    from ._update_cmd import _read_brief_profile

    profile = _read_brief_profile(root)
    managed = set(managed_files_for(profile))
    for rel in SCHOLARLY_CAPABILITY_SCRIPTS:
        if rel not in managed:
            ok(f"scholarly tooling: {rel} not expected (layer2_profile={profile}).")
        elif (root / rel).is_file():
            ok(f"scholarly tooling: {rel} present.")
        else:
            warn(f"scholarly tooling: {rel} missing — run `researchteam update` to receive it.")


def _check_frozen_fences(root: Path, ok, warn) -> None:
    """List the sections the shrink guard kept frozen at the last update, with age and intent."""
    from ._drift import age_days, clean, first_seen, load_frozen, load_intentional

    items = load_frozen(root)
    if not items:
        ok("frozen fences: none recorded at the last `researchteam update` (or none run yet here).")
        return
    intentional, seen = load_intentional(root), first_seen(root)
    review = [i for i in items if i["section"] not in intentional]
    (warn if review else ok)(f"frozen fences: {len(items)} kept by the shrink guard "
                             f"({len(items) - len(review)} intentional, {len(review)} to review).")
    for i in items:
        since = seen.get(f"{i['surface']}|{i['section']}")
        days = age_days(since) if since else None
        age = f"frozen {days}d (since {clean(since)})" if days is not None else "age unknown"
        where = clean(f"{i['surface']}: {i['section']}")
        if i["section"] in intentional:
            ok(f"  {where} — intentional: {clean(intentional[i['section']]) or '(no reason given)'}; {age}")
        else:
            hint = " — every lost token is retired upstream; safe to release" if i["all_retired"] else ""
            release = shlex.quote(f"AGENTTEAMS_SHRINK_ALLOW={clean(i['entry'])}")
            # A section above the agents dir ('../' entry) is releasable only from agentteams 5f8503e
            # (#192); older agentteams refused such grants (researchteam keeps the report either way).
            needs = " (needs agentteams 5f8503e or later)" if clean(i["entry"]).startswith("../") else ""
            warn(f"  {where} — {age}{hint}. Release after review: {release}{needs}")


def _check_seeded_files(root: Path, ok, warn) -> None:
    """Seeded-but-unsynced files whose upstream-owned part differs from upstream at the pinned commit."""
    from ._drift import clean, comparable_body, is_safe_ref, pinned_ref
    from ._fetch import fetch_raw
    from ._manifest import SEEDED_FILES, UPSTREAM_REPO

    if not SEEDED_FILES:
        ok("seeded files: none (every file init seeds is now managed or project-owned).")
        return
    ref, how = pinned_ref(root)
    if not is_safe_ref(ref):
        warn(f"seeded files: not checked; the upstream ref {clean(ref)!r} ({how}) is not a plain commit or name")
        return
    behind = failed = 0
    for rel in SEEDED_FILES:
        local = root / rel
        try:
            upstream = fetch_raw(UPSTREAM_REPO, ref, rel)
        except RuntimeError as exc:
            warn(f"seeded {rel}: could not fetch upstream @{ref[:12]} ({clean(exc)})")
            failed += 1
            continue
        if not local.exists():
            warn(f"seeded {rel}: missing locally (upstream @{ref[:12]} has it)")
            behind += 1
        elif comparable_body(local.read_text(encoding="utf-8")) != comparable_body(upstream):
            warn(f"seeded {rel}: differs from upstream @{ref[:12]} ({how}) outside Project-Specific Notes")
            behind += 1
    if not behind and not failed:
        ok(f"seeded files match upstream @{ref[:12]} ({how}) outside Project-Specific Notes.")


# Shared with `update` (the above-notes customisation check); kept under this name for callers.


def _check_bridges(root: Path, ok, warn, fail=None) -> None:
    """Run agentteams --bridge-check for every recorded copilot-vscode bridge."""
    from ._drift import (BRIDGES_DIR, bridge_frameworks, bridge_outputs, clean, parse_bridge_report,
                         write_policy_frameworks)
    from ._update_cmd import _preflight_agentteams

    frameworks = bridge_frameworks(root)
    if not frameworks:
        ok("bridges: none recorded under references/bridges/.")
        return
    covered = write_policy_frameworks(root)
    for fw in [f for f in frameworks if f in covered]:
        stale = bridge_outputs(root, fw)
        if stale:
            # The pilot's guarantee does not hold while these exist: a failure, not a drift warning.
            (fail or warn)(f"bridge copilot-vscode→{clean(fw)}: write_policy: orchestrator-only covers {clean(fw)}, "
                           f"but bridge agents that keep dispatch are still present: {clean(', '.join(stale[:8]))}"
                           + (f" (+{len(stale) - 8} more)" if len(stale) > 8 else "")
                           + ". Review, then remove them via @cleanup with a recorded clearance.")
        else:
            ok(f"bridge copilot-vscode→{clean(fw)}: not used under write_policy: orchestrator-only; no outputs left.")
    frameworks = [f for f in frameworks if f not in covered]
    if not frameworks:
        return
    try:
        exe = _preflight_agentteams()  # the same resolution + provenance check a render gets
    except SystemExit as exc:
        warn(f"bridges: not checked; agentteams did not pass the pre-flight ({clean(exc)})")
        return
    for fw in frameworks:
        report = root / BRIDGES_DIR / f"copilot-vscode-to-{fw}" / "bridge-check.report.md"
        report.unlink(missing_ok=True)  # never show an earlier run's verdict as this one's
        try:
            r = subprocess.run([exe, "--bridge-from", ".github/agents", "--framework", fw, "--output", ".",
                                "--bridge-check"], cwd=str(root), capture_output=True, text=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as exc:
            warn(f"bridge copilot-vscode→{clean(fw)}: --bridge-check could not run ({clean(exc)})")
            continue
        result, changed = parse_bridge_report(report.read_text(encoding="utf-8")) if report.exists() else ("UNKNOWN", [])
        if r.returncode == 0 and result == "PASS":
            ok(f"bridge copilot-vscode→{clean(fw)}: PASS")
            continue
        detail = f"; changed since last merge: {clean(', '.join(changed[:5]))}" if changed else ""
        if result == "UNKNOWN":
            tail = ((r.stderr or r.stdout).strip().splitlines() or ["(no output)"])[-1]
            detail += f"; agentteams said: {clean(tail[:200])}"
        refresh = shlex.join(["agentteams", "--bridge-from", ".github/agents", "--framework", fw,
                              "--output", ".", "--bridge-merge"])
        warn(f"bridge copilot-vscode→{clean(fw)}: {clean(result)}{detail}. Refresh: {clean(refresh)}")


# Agent surface directories that carry an agentteams build-log (references/build-log.json).
_SURFACE_DIRS: tuple[str, ...] = (".github/agents", ".claude/agents", ".agents/agents", ".goose/recipes",
                                  ".codex/agents", ".grok/agents", ".agentteams/canonical")


def _check_surface_versions(root: Path, ok, warn) -> None:
    """Compare ``agentteams_version`` across every present surface's ``references/build-log.json``.

    Mixed versions mean `update` refreshed some surfaces and not others. A frozen surface is listed apart:
    `update` never writes it, so its lag is expected. An interop projection log (``origin: "interop"``) is not
    a native render, so it is skipped, as `update`'s ``_native_surfaces`` does. Informational; never fails doctor.
    """
    from ._frozen import FrozenSurfacesError, is_frozen_path, load

    try:
        frozen = load(root)
    except FrozenSurfacesError:
        frozen = frozenset()  # reported by _check_frozen_surfaces
    versions: dict[str, list[str]] = {}
    held: list[str] = []
    for rel in _SURFACE_DIRS:
        log = root / rel / "references" / "build-log.json"
        if not log.is_file():
            continue
        doc = _load(log)
        if not isinstance(doc, dict):
            doc = {}
        if doc.get("origin") == "interop":
            continue
        version = str(doc.get("agentteams_version") or "unknown")
        if is_frozen_path(rel, frozen):
            held.append(f"{rel} ({version})")
            continue
        versions.setdefault(version, []).append(rel)
    if held:
        ok(f"agent surface versions: frozen, not compared: {', '.join(held)}.")
    if not versions:
        return
    if len(versions) == 1:
        (version, dirs), = versions.items()
        ok(f"agent surface versions: {', '.join(dirs)} on agentteams {version}.")
        return
    detail = "; ".join(f"{v}: {', '.join(d)}" for v, d in sorted(versions.items()))
    warn(f"agent surfaces are on different agentteams versions ({detail}).\n"
         "         `researchteam update` refreshed some surfaces and not others. Re-render the lagging ones, "
         "and check each re-render keeps the project's deny lists and tool limits.")


def _check_frozen_surfaces(root: Path, ok, warn, fail) -> None:
    """Report brief.json frozen_surfaces (validated), what researchteam last honoured, and any pending unfreeze."""
    from ._frozen import FrozenSurfacesError, load, owned_paths, recorded

    try:
        frozen = load(root)
    except FrozenSurfacesError as exc:
        fail(f"frozen_surfaces: {exc}; `researchteam update` refuses to run until it is fixed.")
        return
    last = recorded(root)
    if frozen:
        ok(f"frozen surfaces: {', '.join(sorted(frozen))}; researchteam never writes {', '.join(owned_paths(frozen))}.")
    elif not last:
        ok("frozen surfaces: none.")
    dropped = sorted(last - frozen)
    if dropped:
        warn(f"unfreeze pending: {', '.join(dropped)} recorded as frozen but no longer in brief.json. `update` refuses to "
             "render into them without an operator-signed unfreeze-<surface> row that agentteams' gate verifies.")


def _check_layer2_keep(root: Path, ok, warn, fail) -> None:
    """Report brief.json layer2_keep (validated); warn on security-relevant and on ignored entries."""
    from ._manifest import Layer2KeepError, load_layer2_keep, managed_files_for
    from ._update_cmd import _classify_keep, _keep_warning, _read_brief_profile

    try:
        kept = load_layer2_keep(root)
    except Layer2KeepError as exc:
        fail(f"layer2_keep: {exc}; `researchteam update` refuses to run until it is fixed.")
        return
    if not kept:
        ok("layer2_keep: none.")
        return
    profile = _read_brief_profile(root)
    ignored, risky = _classify_keep(root, profile, kept, managed_files_for(profile))
    plain = sorted(kept.difference(ignored, risky))
    if plain:
        ok(f"layer2_keep: {', '.join(plain)}; `update` leaves these managed files unchanged.")
    if risky:
        warn(_keep_warning(risky))
    if ignored:
        warn(f"layer2_keep lists path(s) outside this profile's managed files: {', '.join(ignored)}.")


def _gitignore_covers_x_discourse(root: Path) -> list[str]:
    """Statically check that ``.gitignore`` ignores ``.venv-xsearch/`` and ``.env`` / ``.env.*`` / ``*.env``."""
    gi = root / ".gitignore"
    if not gi.is_file():
        return [".gitignore missing (must ignore .venv-xsearch/ and .env / .env.* / *.env)"]
    lines = {
        ln.strip()
        for ln in gi.read_text(encoding="utf-8", errors="replace").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    }
    missing: list[str] = []
    if not (lines & {".venv-xsearch/", ".venv-xsearch", "**/.venv-xsearch/", "**/.venv-xsearch"}):
        missing.append(".venv-xsearch/")
    if not (lines & {".env", "**/.env"}) or "!.env" in lines:
        missing.append(".env")
    if not (lines & {".env.*", "**/.env.*"}):
        missing.append(".env.*")
    if not (lines & {"*.env", "**/*.env"}):
        missing.append("*.env")
    return missing


def _check_x_discourse(root: Path, ok, warn, fail, *, run_worker_selftest: bool = False) -> None:
    """Static-first governance checks for X-discourse workspaces.

    By default this function NEVER executes workspace Python. Worker execution happens ONLY
    when ``run_worker_selftest=True`` AND the worker's SHA-256 matches ``_manifest.py`` exactly,
    inside a minimal allowlisted environment with ``python -B -I``.
    """
    from ._manifest import X_DISCOURSE_WORKER_RELPATH
    from .x_discourse.core import (
        check_audit_log,
        check_bib_leakage,
        check_worker_integrity,
        check_workspace_leaks,
        discover_x_discourse_workspaces,
        run_worker_selftest as _exec_worker_selftest,
    )

    workspaces = discover_x_discourse_workspaces(root)
    if not workspaces:
        if run_worker_selftest:
            warn("x-discourse: --run-worker-selftest requested, but no x-discourse workspaces were found.")
        return

    missing_gi = _gitignore_covers_x_discourse(root)
    if missing_gi:
        fail(
            f"x-discourse .gitignore hygiene (Rules S-1/S-8): missing ignore pattern(s): {', '.join(missing_gi)}."
        )
    else:
        ok("x-discourse .gitignore hygiene: .venv-xsearch/, .env, .env.*, and *.env are gitignored.")

    for ws in workspaces:
        try:
            rel_ws = str(ws.relative_to(root))
        except ValueError:
            rel_ws = str(ws)

        worker_path = ws / X_DISCOURSE_WORKER_RELPATH
        status, actual = check_worker_integrity(worker_path)
        if status == "ok":
            ok(f"x-discourse ({rel_ws}): {X_DISCOURSE_WORKER_RELPATH} SHA-256 matches _manifest.py ({actual[:12]}…).")
        elif status == "drift":
            fail(
                f"x-discourse ({rel_ws}): DRIFT — {X_DISCOURSE_WORKER_RELPATH} SHA-256 ({actual}) "
                "does not match pinned _manifest.py hash."
            )
        elif status == "missing":
            warn(f"x-discourse ({rel_ws}): {X_DISCOURSE_WORKER_RELPATH} not present.")
        else:
            warn(
                f"x-discourse ({rel_ws}): {X_DISCOURSE_WORKER_RELPATH} present ({actual[:12]}…) "
                "but _manifest.py X_DISCOURSE_WORKER_SHA256 is unset."
            )

        ws_leaks = check_workspace_leaks(ws)
        if ws_leaks:
            fail(
                f"x-discourse ({rel_ws}): Rules S-1/S-8 credential or local-path leak "
                f"({'; '.join(ws_leaks[:3])})."
            )
        else:
            ok(f"x-discourse ({rel_ws}): zero XAI_API_KEY or machine-local path leaks in workspace files.")

        bib_path = ws / "references" / "bibliography.bib"
        leaks = check_bib_leakage(bib_path)
        if leaks:
            fail(
                f"x-discourse ({rel_ws}): Rule 5 citation segregation breach — x.com/ or twitter.com/ "
                f"found in references/bibliography.bib ({'; '.join(leaks[:3])})."
            )
        else:
            ok(f"x-discourse ({rel_ws}): references/bibliography.bib free of x.com/ and twitter.com/ URLs.")

        audit = check_audit_log(ws / "AUDIT_LOG.md")
        if not audit["exists"]:
            fail(f"x-discourse ({rel_ws}): AUDIT_LOG.md is missing.")
        elif not audit["pass1_present"] or not audit["pass2_present"]:
            missing_sections = []
            if not audit["pass1_present"]:
                missing_sections.append("Pass 1 Audit")
            if not audit["pass2_present"]:
                missing_sections.append("Pass 2 Audit")
            fail(
                f"x-discourse ({rel_ws}): AUDIT_LOG.md missing required double-audit section(s): "
                f"{', '.join(missing_sections)}."
            )
        elif audit["pass1_status"] == "FAIL" or audit["pass2_status"] == "FAIL":
            fail(
                f"x-discourse ({rel_ws}): AUDIT_LOG.md recorded FAIL "
                f"(Pass 1: {audit['pass1_status']}, Pass 2: {audit['pass2_status']})."
            )
        else:
            ok(
                f"x-discourse ({rel_ws}): AUDIT_LOG.md has Pass 1 ({audit['pass1_status']}) "
                f"and Pass 2 ({audit['pass2_status']}) sections."
            )

        if run_worker_selftest:
            passed, detail = _exec_worker_selftest(worker_path)
            if passed:
                ok(f"x-discourse ({rel_ws}): opt-in --run-worker-selftest PASSED (isolated -B -I, scrubbed env).")
            else:
                fail(f"x-discourse ({rel_ws}): {detail}")

