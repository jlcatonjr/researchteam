"""Implementation of `researchteam update`."""

import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path

from ._manifest import (
    BRIEF_PLACEHOLDER,
    BYTE_EXACT_PREFIXES,
    FENCE_CORE_BEGIN,
    FENCE_CORE_END,
    LAYER2_KEEP_KEY,
    MERGE_STRATEGIES,
    UPSTREAM_BRANCH,
    UPSTREAM_REPO,
    Layer2KeepError,
    is_generic,
    is_security_relevant,
    load_layer2_keep,
    managed_files_for,
)
from ._drift import NOTES_HEADING_RE, clean, comparable_body, is_safe_ref, pinned_ref
from ._fetch import FetchNotFound, fetch_raw, fetch_raw_bytes
from . import _frozen_snapshot as _snap


def _split_fence(text: str) -> tuple[str, str, str] | None:
    """Split ``text`` around the researchteam:managed fence.

    Returns ``(pre, managed, post)`` where ``managed`` INCLUDES both marker lines, or ``None``
    when a well-formed fence (BEGIN then END, in order) is absent. A marker line is recognized by
    the presence of its sentinel CORE anywhere in the stripped line, so BOTH the shell-comment
    idiom (``# >>> researchteam:managed …``) used by ``.gitignore`` and the HTML-comment idiom
    (``<!-- >>> researchteam:managed … -->``) used by markdown files match, along with any
    self-documenting trailing prose. ``>>>`` vs ``<<<`` keep BEGIN and END unambiguous.
    """
    lines = text.splitlines(keepends=True)
    begin_idx = end_idx = None
    for i, ln in enumerate(lines):
        stripped = ln.strip()
        if begin_idx is None and FENCE_CORE_BEGIN in stripped:
            begin_idx = i
        elif begin_idx is not None and FENCE_CORE_END in stripped:
            end_idx = i
            break
    if begin_idx is None or end_idx is None:
        return None
    pre = "".join(lines[:begin_idx])
    managed = "".join(lines[begin_idx : end_idx + 1])
    post = "".join(lines[end_idx + 1 :])
    return pre, managed, post


def _fence_body(managed_block: str) -> str:
    """Return the managed block with its two marker lines removed (the payload only)."""
    lines = managed_block.splitlines(keepends=True)
    return "".join(lines[1:-1])


def _split_above_notes(text: str) -> tuple[str, str] | None:
    """``(upstream-owned head, repo-owned tail)`` split at the Notes heading, or None without one."""
    m = NOTES_HEADING_RE.search(text)
    return (text[:m.start()], text[m.start():]) if m else None


def _reconcile_above_notes(rel_path: str, local: str, remote: str) -> tuple[str | None, list[str]]:
    """Reconcile an ``above-notes`` file: upstream's head + the repo's own Notes section and tail.

    Returns ``(content or None, diff of the upstream-owned part)``. ``None`` with a non-empty diff
    list means the upstream copy has no Notes heading, so the local file is kept (a warning line is
    returned as the "diff"); ``None`` with an empty list means nothing to do.
    """
    r = _split_above_notes(remote)
    if r is None:
        msg = f"  [above-notes] {rel_path}: upstream copy has no Notes heading; kept local unchanged.\n"
        print(msg, end="")
        return None, [msg]
    l = _split_above_notes(local)
    l_head, l_tail = l if l is not None else (local, r[1])  # no local Notes yet: adopt upstream's
    new = r[0] + l_tail
    if new == local:
        return None, []
    diff = list(difflib.unified_diff(l_head.splitlines(keepends=True), r[0].splitlines(keepends=True),
                                     fromfile=f"local/{rel_path} (above Notes)",
                                     tofile=f"upstream/{rel_path} (above Notes)"))
    return new, diff


# After this many failed release fetches in one run, no further release is fetched: offline, each costs two timeouts.
_MAX_RELEASE_FETCH_FAILURES = 3


class _UpstreamCopies:
    """What the customisation check has read from upstream in this run: nothing is fetched or listed twice."""

    def __init__(self) -> None:
        self._files: dict[tuple[str, str], str | RuntimeError] = {}
        self._releases: dict[str, str] | RuntimeError | None = None
        self._release_failures = 0

    def read(self, commit: str, rel_path: str, *, release: bool = False) -> str:
        """``rel_path`` at ``commit``; raises FetchNotFound when it is absent there, else RuntimeError."""
        key = (commit, rel_path)
        if key not in self._files:
            if release and self._release_failures >= _MAX_RELEASE_FETCH_FAILURES:
                raise RuntimeError(f"not tried after {_MAX_RELEASE_FETCH_FAILURES} failed release fetches")
            try:
                self._files[key] = fetch_raw(UPSTREAM_REPO, commit, rel_path)
            except RuntimeError as exc:
                self._files[key] = exc
                if release and not isinstance(exc, FetchNotFound):
                    self._release_failures += 1
        found = self._files[key]
        if isinstance(found, RuntimeError):
            raise found
        return found

    def releases(self) -> dict[str, str]:
        """``{release tag: peeled commit}`` of upstream, listed on first use; raises ReleaseError."""
        from . import _release
        if self._releases is None:
            try:
                self._releases = _release.remote_release_commits(UPSTREAM_REPO)
            except _release.ReleaseError as exc:
                self._releases = exc
        if isinstance(self._releases, RuntimeError):
            raise self._releases
        return self._releases


_UPSTREAM_COPIES = _UpstreamCopies()  # reset at the start of every update run


def _upstream_has(commit: str) -> bool:
    """Whether upstream has ``commit``: a release commit, or one that serves README.md (every commit has it)."""
    try:
        if commit in _UPSTREAM_COPIES.releases().values():
            return True
    except RuntimeError:
        pass  # no release list: ask for the file
    try:
        _UPSTREAM_COPIES.read(commit, "README.md")
    except RuntimeError:
        return False
    return True


def _finals_up_to(ref: str, releases: dict[str, str]) -> tuple[list[str], str | None] | None:
    """Final releases no later than the target ``ref``, newest first, and the target's own release commit.

    One rule: a release counts when its version is not higher than the target's version. The target's version is
    the release it names (a tag, or a commit a release tag peels to). ``main`` is above every release, since each
    release is merged back to it. Any other ref has no version: None, and no release is compared, because a match
    could be with a release newer than the target and the "upgrade" a downgrade.

    Release candidates can place a target but are never compared. A repository on one normally has it as its
    locked commit; if its lock already names the target, an unmodified candidate file is reported as customised
    and kept. Leaving candidates out can only keep a file, never replace one, at a lower network cost.
    """
    from ._release import is_prerelease, tag_key
    finals = sorted((t for t in releases if not is_prerelease(t)), key=tag_key, reverse=True)
    if ref == UPSTREAM_BRANCH:
        return finals, None
    if ref in releases:
        named = [ref]
    elif re.fullmatch(r"[0-9a-f]{7,40}", ref):
        named = [t for t, commit in releases.items() if commit.startswith(ref)]
    else:
        named = []
    if len({releases[t] for t in named}) != 1:  # not a release, or an ambiguous short SHA
        return None
    target = max(named, key=tag_key)
    return [t for t in finals if tag_key(t) <= tag_key(target)], releases[target]


def _compare_releases(rel_path: str, ref: str, remote: str, same: Callable[[str], bool], *, compared_commit: str | None,
                      ) -> tuple[tuple[str, str] | None, list[str], list[str]]:
    """Compare a file with the final releases no later than ``ref``, newest first (:func:`_finals_up_to`).

    ``same(upstream copy)`` is the comparison. ``compared_commit`` was compared already and did not match, so it is
    not read again; None when no commit was. Returns ``(match, differs, unknown)``: ``match`` is ``(tag, commit)`` of the first release that
    matches, or None; then ``differs`` says what was read and does not match, and ``unknown`` what could not be told.
    """
    from ._release import ReleaseError
    try:
        releases = _UPSTREAM_COPIES.releases()
        placed = _finals_up_to(ref, releases)
    except ReleaseError as exc:
        return None, [], [f"could not list researchteam's releases ({clean(exc)})"]
    if placed is None:
        return None, [], [f"the target {clean(ref)!r} is neither {UPSTREAM_BRANCH} nor a release, "
                          "so no released version was compared"]
    tags, target_commit = placed
    compared, failed, reason = False, [], ""
    for tag in tags:
        commit = releases[tag]
        if commit == compared_commit:
            compared = True
            continue
        try:
            released = (remote if commit == target_commit
                        else _UPSTREAM_COPIES.read(commit, rel_path, release=True))
        except FetchNotFound:
            continue  # the file did not exist in that release
        except RuntimeError as exc:
            failed.append(tag)
            reason = reason or clean(exc)
            continue
        if same(released):
            return (tag, commit), [], []
        compared = True
    if failed:
        return None, [], [f"could not fetch {len(failed)} released version(s), first {failed[0]} ({reason})"]
    return None, [f"every final release up to {tags[0]}"] if compared else [], []


def _is_pristine(
    root: Path,
    rel_path: str,
    local: str,
    ref: str,
    remote: str,
    *,
    normalize=None,
) -> tuple[bool | None, str, str | None]:
    """Whether ``local`` is an unmodified upstream copy: at the locked commit, else at a released version.

    Returns ``(verdict, detail, release)``. The verdict is ``True`` when ``local`` matches upstream at the repo's
    pinned researchteam commit (``release`` is None) or at a final release no later than the target ``ref``
    (``release`` is its tag; see :func:`_finals_up_to`); ``False`` when every copy could be read and none matches;
    ``None`` when that cannot be told. Only ``True`` lets an unattended update replace the file.

    The locked commit alone is not enough: ``toolchain.lock`` may already name the target, or be older than the
    installed files. A lock that names another repository (a fork) is not compared, because GitHub serves fork
    commits under the upstream URL; its files are then judged by the releases only.
    """
    from ._release import read_lock_pin
    pin, how = pinned_ref(root)
    if not is_safe_ref(pin):
        return None, f"the pinned ref {clean(pin)!r} ({how}) is not a plain commit or name", None

    def same(upstream: str) -> bool:
        return local == upstream if normalize is None else normalize(local) == normalize(upstream)

    differs: list[str] = []  # upstream copies that were read and do not match
    unknown: list[str] = []  # what could not be compared
    lock = read_lock_pin(root, "researchteam") if how == "toolchain.lock pin" else None
    compared_pin = False
    if lock and lock[0].lower() != UPSTREAM_REPO.lower():
        unknown.append(f"toolchain.lock pins researchteam to {clean(lock[0])!r}, not {UPSTREAM_REPO}")
    else:
        try:
            # `remote` is already the copy at `ref`, so a lock that names the target needs no fetch. A lock's tag
            # line is not proof of its commit, so only a compared commit is skipped among the releases below.
            by_tag = lock is not None and lock[2] == ref
            pinned = remote if pin == ref or by_tag else _UPSTREAM_COPIES.read(pin, rel_path)
            at = ref if by_tag else pin[:12]
            if same(pinned):
                return True, f"upstream @{at}", None
            differs.append(f"upstream @{at}")
            compared_pin = not by_tag
        except FetchNotFound:
            # Not in upstream at the locked commit: a release may have added it since. A commit that upstream does
            # not have answers 404 too, and then nothing was compared.
            if not _upstream_has(pin):
                unknown.append(f"could not read upstream @{pin[:12]} ({clean(how)}); the commit could not be found there")
        except RuntimeError as exc:
            unknown.append(f"could not fetch upstream @{pin[:12]} ({clean(exc)})")

    match, more_differs, more_unknown = _compare_releases(
        rel_path, ref, remote, same, compared_commit=pin if compared_pin else None)
    if match:
        return True, f"release {match[0]} @{match[1][:12]}", match[0]
    differs += more_differs
    unknown += more_unknown
    if unknown:
        return None, "; ".join(unknown + ([f"differs from {' and '.join(differs)}"] if differs else [])), None
    if not differs:
        return None, f"upstream has no copy to compare with, @{pin[:12]} or in a release", None
    return False, " and ".join(differs), None


def _above_notes_pristine(root: Path, rel_path: str, local: str, ref: str,
                          remote: str) -> tuple[bool | None, str, str | None]:
    """:func:`_is_pristine` for the part above Notes, compared the way ``doctor --drift`` compares
    seeded files.
    """
    return _is_pristine(root, rel_path, local, ref, remote, normalize=comparable_body)


def _keep_customised(
    prefix: str,
    rel_path: str,
    verdict: tuple[bool | None, str, str | None],
    *,
    yes: bool,
    dry_run: bool,
    accept_desc: str,
    backup_note: str,
) -> bool:
    """Act on a :func:`_is_pristine` verdict: True when the file is customised or unverifiable and must be kept.

    Interactively such a file goes on to the prompt, so this says what approving does and returns False.
    """
    pristine, detail, release = verdict
    if release:
        print(f"  {prefix} {rel_path}: not customised; it matches {detail}")
    if pristine:
        return False
    why = (f"customised locally (differs from {detail})" if pristine is False
           else f"not verified as un-customised: {detail}")
    hint = (
        f"    to {accept_desc} ({backup_note}): researchteam update --accept-upstream {rel_path}\n"
        f"    or list {rel_path!r} under \"{LAYER2_KEEP_KEY}\" in brief.json to keep local permanently."
    )
    if yes or dry_run:
        print(f"  {prefix} {rel_path}: {why}; kept local unchanged\n{hint}")
        if dry_run:
            print(f"  [dry-run] Would keep: {rel_path}")
        return True
    print(f"  {prefix} {rel_path}: {why}; approving below REPLACES it\n{hint}")
    return False


def _new_backup_stamp() -> str:
    """A per-run backup folder name (UTC, microseconds, so two runs never share one)."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")


_BACKUP_STAMP = _new_backup_stamp()  # reset at the start of every update run


def _backup(root: Path, rel_path: str, content: str | bytes) -> Path:
    """Save ``content`` under the gitignored ``tmp/researchteam-backups/<run stamp>/<rel_path>``.

    The first copy of a run wins: the Notes sync may change a file the layer-2 pass already replaced and
    saved, and its copy must not overwrite the original.
    """
    dest = root / "tmp" / "researchteam-backups" / _BACKUP_STAMP / rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        if isinstance(content, bytes):
            dest.write_bytes(content)
        else:
            dest.write_text(content, encoding="utf-8")
    return dest


def _backup_and_report(root: Path, rel_path: str, content: str, prefix: str, what: str) -> None:
    """:func:`_backup`, then say what was replaced and where the previous file is."""
    saved = _backup(root, rel_path, content)
    print(f"  {prefix} {rel_path}: {what}; previous file saved to {saved.relative_to(root)}")


# Front-matter keys that limit an agent: without the key it is not limited, so dropping one widens the grant.
_LIMIT_KEYS = ("tools", "agents")
# Keys whose names are compared, so that taking one away is not reported. ``allowed-tools`` (a skill) pre-approves
# tools; without the key nothing is pre-approved.
_GRANT_KEYS = (*_LIMIT_KEYS, "allowed-tools", "handoffs")
# Keys that grant nothing. A change to any other key counts as widening, known or not: ``hooks`` and
# ``mcp-servers`` run commands, and dropping ``disallowedTools`` or ``disable-model-invocation`` lifts a limit.
_INERT_KEYS = frozenset({"name", "description", "argument-hint", "color", "license", "version", "effort",
                         "reasoning-effort"})
_UNRECOGNISED = "unrecognised front matter"
_TOP_KEY = re.compile(r"([A-Za-z][\w-]*) *:(?: +(.*))?$")
# One-line values every YAML reader takes the same way: a closed quoted string, or plain text with no indicator
# character in front and no ``: `` or `` #`` inside.
_QUOTED = re.compile(r'"(?:[^"\\]|\\["\\/nt])*"' + r"|'(?:[^']|'')*'")
_PLAIN = re.compile(r"(?!.*(?:: | #))[\w(./][^\t\"']*(?<![:\s])")
# Characters YAML refuses, which can make the whole front matter unreadable, and those that only some readers take as
# a line break (a lone carriage return included).
_UNSAFE_CHARS = re.compile("[^\n\t\x20-\x7e\xa0-\ud7ff\ue000-\ufefe\uff00-\ufffd\U00010000-\U0010ffff]|[\u2028\u2029]")


def _front_matter(text: str) -> tuple[str, bool]:
    """``(front matter, certain)``: the text between the ``---`` lines, empty when the file has none.

    ``certain`` is False when readers may disagree about where it starts or ends, or about its lines. The text is
    then the whole file, so that any difference shows.
    """
    text = text.replace("\r\n", "\n")
    if not text.lstrip("\ufeff \t\r\n").startswith("---"):
        return "", True
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        return text, False
    inner = "\n".join(lines[1:lines.index("---", 1)])
    return (text, False) if _UNSAFE_CHARS.search(inner) else (inner, True)


def _front_matter_blocks(inner: str) -> dict[str, list[str]]:
    """The lines of each top-level key in front matter.

    A line that is neither ``key:`` nor part of the key above it (a quoted or explicit key, a merge, a flow mapping)
    goes under :data:`_UNRECOGNISED`.
    """
    blocks: dict[str, list[str]] = {}
    key = _UNRECOGNISED
    for line in inner.split("\n"):
        if not line.strip(" ") or line.startswith("#"):
            continue
        top = _TOP_KEY.match(line)
        if top:
            key = top.group(1)
        elif not line.startswith((" ", "- ")):
            key = _UNRECOGNISED
        blocks.setdefault(key, []).append(line.rstrip())
    return blocks


def _scalar(value: str) -> str | None:
    """The text of a one-line value (:data:`_QUOTED`, :data:`_PLAIN`), else None."""
    value = value.strip(" ")
    if _QUOTED.fullmatch(value):
        return value[1:-1]
    return value if _PLAIN.fullmatch(value) else None


def _grant_names(key: str, block: list[str]) -> set[str] | None:
    """The names one of :data:`_GRANT_KEYS` lists, or None when its value cannot be read for certain.

    Reads inline lists, block lists and comma-separated values; for ``handoffs`` the agents, and whether one is sent
    without asking. An empty value is not read as an empty list: for a limit it may mean no limit.
    """
    top = _TOP_KEY.match(block[0])
    if top is None or any(_TOP_KEY.match(line) or "\t" in line for line in block[1:]):  # a tab, or a key given twice
        return None
    first = re.sub(r"(^| )#.*$", "", top.group(2) or "").strip(" ")
    rest = [x for x in (re.sub(r"(^| )#.*$", "", line).rstrip() for line in block[1:]) if x.strip()]
    if key == "handoffs":
        return None if first else _handoff_names(rest)
    joined = " ".join([first, *(x.strip(" ") for x in rest)]).strip(" ")
    if joined.startswith("[") and joined.endswith("]"):
        items = joined[1:-1].split(",")
        if not items[-1].strip():  # an empty list, or a comma after the last item
            items.pop()
        if any(re.search(r"[\[\]{}]", x) for x in items):
            return None
    elif not first and rest:
        marker = re.match(r" *- ", rest[0])
        if marker is None or not all(x.startswith(marker[0]) for x in rest):  # one level, one indent
            return None
        items = [x.strip(" ")[2:] for x in rest]
    elif first and not rest:
        items = first.split(",")
        if len(items) > 1 and re.search("[\"']", first):
            return None
    else:
        return None
    names = [_scalar(x) for x in items]
    return None if None in names or {"null", "Null", "NULL"} & set(names) else set(names)


def _handoff_names(lines: list[str]) -> set[str] | None:
    """The agents a ``handoffs`` list names, plus ``send ...`` for one sent without asking; None if not certain."""
    names, indent = set(), None
    for line in lines:
        field = re.fullmatch(r"( *)(- )?(label|agent|prompt|send): +(.+)", line)
        value = _scalar(field[4]) if field else None
        if value is None:
            return None
        if indent is None:
            indent = len(field[1])
        if len(field[1]) != (indent if field[2] else indent + 2):
            return None
        if field[3] == "agent":
            names.add(value)
        elif field[3] == "send" and value != "false":
            names.add(f"send {value}")
    return names or None


def _grant_widening(local: str, remote: str) -> list[str]:
    """What upstream's front matter may grant beyond the local one (C-3: widening needs review).

    Fails closed: every difference counts, except in a plain one-line value of :data:`_INERT_KEYS` and for names
    taken away from a grant. Front matter that an agent's own reader cannot parse may leave it with no limit at all,
    so what is not certain to be read the same way everywhere counts too.
    """
    (before, _), (after, certain) = _front_matter(local), _front_matter(remote)
    if before == after:
        return []
    if not certain:
        return [f"{_UNRECOGNISED}: not readable for certain"]
    old, new = _front_matter_blocks(before), _front_matter_blocks(after)
    wider = []
    for key in (*_GRANT_KEYS, *sorted((old.keys() | new.keys()) - set(_GRANT_KEYS))):
        if key not in _GRANT_KEYS:
            if old.get(key) == new.get(key) or (key in _INERT_KEYS and (key not in new or _is_plain(new[key]))):
                continue
            wider.append(f"{key}: {'added' if key not in old else 'removed' if key not in new else 'changed'}")
        elif key not in new:
            if key in _LIMIT_KEYS and key in old:
                wider.append(f"{key}: no longer limited")
        else:
            had = _grant_names(key, old[key]) if key in old else set()
            has = _grant_names(key, new[key])
            if had is None or has is None:  # an alias may stand for a value changed elsewhere
                wider.append(f"{key}: not readable for certain")
            elif has - had and "*" not in had:
                wider.append(f"{key}: +{', '.join(clean(x) for x in sorted(has - had))}")
            elif key in old and _is_list(old[key]) != _is_list(new[key]):  # a host may ignore the type it does not expect
                wider.append(f"{key}: changed between a list and plain text")
    return wider


def _is_list(block: list[str]) -> bool:
    """Whether a readable grant value is a YAML list (inline or block), not comma-separated text."""
    return len(block) > 1 or (_TOP_KEY.match(block[0])[2] or "").startswith("[")


def _is_plain(block: list[str]) -> bool:
    """Whether a key has one line, with a value every reader takes the same way."""
    return len(block) == 1 and _scalar(_TOP_KEY.match(block[0])[2] or "") is not None


def _widening_kept(prefix: str, rel_path: str, local: str, remote: str, *, yes: bool, dry_run: bool) -> bool:
    """Report grants that upstream may widen; True when the file must be kept because nobody is there to approve.

    Constitutional C-3: widening a declared grant is a privileged change. Never apply it unattended;
    interactively the operator sees it in the prompt.
    """
    widening = _grant_widening(local, remote)
    if not widening:
        return False
    print(f"  {prefix} {rel_path}: upstream WIDENS capability grants ({'; '.join(widening)})")
    if not yes:
        return False
    if dry_run:
        print(f"  [dry-run] Would keep: {rel_path}")
        return True
    print("    kept local unchanged; re-run `researchteam update` interactively "
          "(without --yes) to review and accept it.")
    return True


def _reconcile_fenced(
    rel_path: str, local_content: str, remote_content: str, yes: bool
) -> tuple[str | None, list[str], str]:
    """Reconcile a ``fenced-preserve`` file without deleting derived-only lines.

    Returns ``(write_content, preview_diff, warn)``:
      * ``write_content is None`` — nothing to write (already current, or a safe no-op skip).
      * ``preview_diff`` — the unified diff to show interactively; for the fenced case it covers
        ONLY the managed block, so derived lines never render as spurious deletions.
      * ``warn`` — a human-readable note printed regardless of mode (empty string if none).
    """
    remote_split = _split_fence(remote_content)
    if remote_split is None:
        # Upstream copy is not fenced yet. A preserve strategy must never fall back to a wholesale
        # overwrite — that is the exact silent-deletion this fix removes. Keep local, warn.
        return None, [], (
            "upstream copy has no researchteam:managed fence; kept local unchanged "
            "(fenced-preserve refuses to wholesale-overwrite)."
        )
    _, remote_managed, _ = remote_split

    local_split = _split_fence(local_content)
    if local_split is not None:
        local_pre, local_managed, local_post = local_split
        if local_managed == remote_managed:
            return None, [], ""  # managed region already current — idempotent no-op
        new_content = local_pre + remote_managed + local_post
        diff = list(
            difflib.unified_diff(
                local_managed.splitlines(keepends=True),
                remote_managed.splitlines(keepends=True),
                fromfile=f"local/{rel_path} (managed block)",
                tofile=f"upstream/{rel_path} (managed block)",
            )
        )
        return new_content, diff, ""

    # Local has no fence — migration path.
    if local_content.strip() == _fence_body(remote_managed).strip():
        # Local is byte-equal (modulo trailing whitespace) to the upstream body: this is a
        # first-time wrap with no derived additions, so adopting the fenced upstream loses nothing.
        diff = list(
            difflib.unified_diff(
                local_content.splitlines(keepends=True),
                remote_content.splitlines(keepends=True),
                fromfile=f"local/{rel_path}",
                tofile=f"upstream/{rel_path} (fenced)",
            )
        )
        return remote_content, diff, ""

    # Local is unfenced AND diverges from upstream — it may carry derived-only lines (a project's own
    # CLAUDE.md, for one). It is never replaced (#173). Under the blind path it is kept as-is; an
    # interactive approval appends the fenced managed block below the unchanged content, as
    # `researchteam adopt` does (_adopt._append_fenced), so every existing line survives.
    if yes:
        return None, [], (
            "local copy is unfenced and diverges from upstream; kept as-is so derived lines are "
            "not deleted. Run `researchteam update` interactively to append the managed block, or add "
            "the researchteam:managed fence markers yourself."
        )
    sep = "" if local_content.endswith("\n") or not local_content else "\n"
    appended = local_content + sep + "\n" + remote_managed
    diff = list(
        difflib.unified_diff(
            local_content.splitlines(keepends=True),
            appended.splitlines(keepends=True),
            fromfile=f"local/{rel_path}",
            tofile=f"local/{rel_path} (managed block appended)",
        )
    )
    return appended, diff, (
        "local copy is unfenced and diverges from upstream; approving APPENDS the researchteam:managed "
        "block below it (every existing line is kept; nothing is replaced)."
    )


def _read_brief_profile(root: Path) -> str | None:
    """Return the brief's ``layer2_profile`` (``"scholarly"`` | ``"generic"``) or ``None``.

    A missing brief, unreadable JSON, or an absent field all return ``None`` so the caller falls
    back to the scholarly default (``managed_files_for(None)``).
    """
    brief = root / "brief.json"
    if not brief.exists():
        return None
    try:
        data = json.loads(brief.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    value = data.get("layer2_profile")
    return value if isinstance(value, str) else None


def _classify_keep(root: Path, profile: str | None, kept: frozenset[str],
                   managed: list[str]) -> tuple[list[str], list[str]]:
    """``(ignored, security-relevant)`` entries of ``layer2_keep``, each sorted.

    An entry has an effect when it names a managed file, or a copy of an agent that the Notes sync would write
    (not in the generic profile, which has no Notes sync). Any other entry is ignored. Only entries with an
    effect are reported as security-relevant. A copy of an agent whose sync is already off for another reason
    (``researchteam_notes.exclude``, or its ``.github`` file is kept too) still counts as having one.
    """
    from ._notes import agents_for, surface_paths

    effective = set(managed)
    if not is_generic(profile):
        effective |= {rel for agent in agents_for(root) for rel, _ in surface_paths(agent)}
    return sorted(kept - effective), sorted(p for p in kept & effective if is_security_relevant(p))


def _keep_warning(risky: list[str]) -> str:
    """The warning ``update`` and ``doctor`` print for security-relevant ``layer2_keep`` entries."""
    text = (f"brief.json {LAYER2_KEEP_KEY} holds security-relevant file(s): {', '.join(clean(p) for p in risky)}. "
            "A kept file also misses upstream security fixes. Have each entry reviewed, compare the file with upstream "
            "at each release, and remove the entry when it is no longer needed.")
    if any(p.startswith(BYTE_EXACT_PREFIXES) for p in risky):
        text += f" Any entry under {', '.join(BYTE_EXACT_PREFIXES)} holds that whole directory."
    return text


def _brief_has_placeholder(root: Path) -> bool:
    """True when brief.json still carries the scaffold placeholder identity.

    Running the layer-1 agentteams pass in that state would bake ``<YOUR PROJECT NAME>`` into every
    generated agent/persona file, so ``update`` and ``materialize`` refuse until the brief is
    edited.
    """
    brief = root / "brief.json"
    if not brief.exists():
        return False
    try:
        return BRIEF_PLACEHOLDER in brief.read_text(encoding="utf-8")
    except OSError:
        return False


def _run_update_body(
    root: Path,
    ref: str,
    yes: bool,
    dry_run: bool,
    layer2_only: bool,
    layer1_only: bool = False,
    accept_upstream: list[str] | tuple[str, ...] = (),
    codex: bool = True,
) -> None:
    global _BACKUP_STAMP, _UPSTREAM_COPIES
    _BACKUP_STAMP = _new_backup_stamp()  # one backup folder per run
    _UPSTREAM_COPIES = _UpstreamCopies()
    if layer1_only and layer2_only:
        sys.exit("[researchteam] --layer1-only and --layer2-only are mutually exclusive.")

    layer1 = layer1_enabled(root)
    if layer1_only and not layer1:
        print("[researchteam] .researchteam declares layer1 = off: nothing to do for --layer1-only.")
        return
    if not layer1:
        print("[researchteam] .researchteam declares layer1 = off: syncing layer 2 only "
              "(no agentteams pass for this repository).")
    if layer1_only:
        # Integrate the current agent state only — the union-descriptor agentteams merge with
        # NO layer-2 file sync. This is the safe way to keep agent infrastructure integrated on
        # the upstream repo (a layer-2 sync there would overwrite local managed-file edits with
        # the older upstream versions). Used by the auto-integration git hook.
        print("[researchteam] Layer-1 only: integrating current agent state (no file sync) ...")
        _run_agentteams(root, yes=yes, dry_run=dry_run)
        # Native claude/goose surfaces too (merge mode), so their generated MCP/sandbox/hook output keeps up.
        _render_native_surfaces(root, yes=yes, dry_run=dry_run, overwrite=False)
        # The merge may change canonical agents; keep Codex in step (native render, orchestrator-only).
        _refresh_codex_unless_frozen(root, dry_run=dry_run, codex=codex)
        # Bridges before the upstream Notes sync, so the Notes blocks are always written last.
        _merge_bridges(root, dry_run)
        from ._personalize import is_upstream
        if is_upstream(root):
            # Upstream is the source of the researchteam:notes blocks: carry its .github copies into
            # its own .claude/.goose surfaces (derived repos get them in the layer-2 sync).
            _sync_notes(root, None, yes=True, dry_run=dry_run)
        _print_frozen_summary(root, dry_run)
        return

    profile = _read_brief_profile(root)
    managed = managed_files_for(profile)
    try:
        kept = load_layer2_keep(root)
    except Layer2KeepError as exc:
        sys.exit(f"[researchteam] {exc}")
    print(
        f"[researchteam] Syncing layer-2 files from {UPSTREAM_REPO}@{ref} "
        f"(layer2_profile={profile or 'scholarly'}, {len(managed)} managed files) ..."
    )

    updated, skipped, errors = _sync_managed_files(
        root, ref, managed, kept, profile=profile, accept_upstream=accept_upstream, yes=yes, dry_run=dry_run)

    if not is_generic(profile):
        _sync_notes(root, ref, yes=yes, dry_run=dry_run)

    # Summary
    if errors:
        print("\n[researchteam] Fetch errors:")
        for err in errors:
            print(f"  {err}", file=sys.stderr)

    verb = "would update" if dry_run else "updated"
    print(
        f"\n[researchteam] Layer-2 sync complete: "
        f"{len(updated)} {verb}, {len(skipped)} skipped, {len(errors)} errors."
    )

    for note in (_toolchain_hook_note(root), _term_index_hook_note(root)):
        if note:
            print(note)

    if layer2_only or not layer1:
        return

    # Layer-1: delegate to agentteams
    _run_agentteams(root, yes=yes, dry_run=dry_run)
    # Native claude/goose surfaces too (merge mode), so their generated MCP/sandbox/hook output keeps up.
    _render_native_surfaces(root, yes=yes, dry_run=dry_run, overwrite=False)
    # The merge may change canonical agents; keep Codex in step (native render, orchestrator-only).
    _refresh_codex_unless_frozen(root, dry_run=dry_run, codex=codex)
    _merge_bridges(root, dry_run)
    _print_frozen_summary(root, dry_run)


def _sync_managed_files(
    root: Path, ref: str, managed: list[str], kept: frozenset[str], *, profile: str | None,
    accept_upstream: list[str] | tuple[str, ...], yes: bool, dry_run: bool,
) -> tuple[list[str], list[str], list[str]]:
    """Sync every managed file with upstream at ``ref``; returns ``(updated, skipped, errors)``."""
    updated: list[str] = []
    skipped: list[str] = []
    errors: list[str] = []
    accepted = _report_keep_and_accept(root, managed, kept, profile=profile, accept_upstream=accept_upstream)

    byte_set_done = False
    for rel_path in managed:
        if rel_path.startswith(BYTE_EXACT_PREFIXES):
            if not byte_set_done:  # the whole directory, once, at its first file: all files or none
                byte_set_done = True
                group = [p for p in managed if p.startswith(BYTE_EXACT_PREFIXES)]
                if _byte_exact_set_held(group, kept):
                    skipped += group
                    continue
                set_updated, set_skipped, set_errors = _sync_byte_exact_set(root, group, ref, yes=yes, dry_run=dry_run)
                updated += set_updated
                skipped += set_skipped
                errors += set_errors
            continue
        if _is_frozen(rel_path):
            print(f"  [frozen] {rel_path}: under a frozen surface; not synced (left unchanged)")
            skipped.append(rel_path)
            continue
        if rel_path in kept:
            print(f"  [keep] {rel_path}: listed in brief.json {LAYER2_KEEP_KEY}; not synced (left unchanged)")
            skipped.append(rel_path)
            continue
        try:
            remote_content = fetch_raw(UPSTREAM_REPO, ref, rel_path)
        except RuntimeError as exc:
            errors.append(str(exc))
            continue
        outcome = _sync_managed_file(root, rel_path, remote_content, ref,
                                     accepted=rel_path in accepted, yes=yes, dry_run=dry_run)
        if outcome == _UPDATED:
            updated.append(rel_path)
        elif outcome == _SKIPPED:
            skipped.append(rel_path)
    return updated, skipped, errors


def _report_keep_and_accept(root: Path, managed: list[str], kept: frozenset[str], *, profile: str | None,
                            accept_upstream: list[str] | tuple[str, ...]) -> set[str]:
    """Print what the keep list and ``--accept-upstream`` will not do; returns the normalised accepted paths."""
    ignored, risky = _classify_keep(root, profile, kept, managed)
    for path in ignored:
        print(f"  [keep] brief.json {LAYER2_KEEP_KEY}: {clean(path)!r} is not a managed file for this profile; ignored.")
    if risky:
        print(f"  [keep] WARNING: {_keep_warning(risky)}")
    acceptable = {
        p for p in managed
        if not p.startswith(BYTE_EXACT_PREFIXES) and MERGE_STRATEGIES.get(p, "overwrite") != "fenced-preserve"
    }
    accepted = {Path(p).as_posix().removeprefix("./") for p in accept_upstream}
    for path in sorted(accepted - acceptable):
        print(f"  [accept-upstream] --accept-upstream {clean(path)}: not an overridable managed file; ignored.")
    for path in sorted(accepted & kept):
        print(f"  [keep] --accept-upstream {clean(path)}: listed in brief.json {LAYER2_KEEP_KEY}; "
              f"remove it from {LAYER2_KEEP_KEY} to sync.")
    return accepted


def _byte_exact_set_held(group: list[str], kept: frozenset[str]) -> bool:
    """Whether a frozen surface or a keep entry holds the byte-exact set; one held file holds them all."""
    frozen = [p for p in group if _is_frozen(p)]
    if frozen:
        print(f"  [frozen] {', '.join(frozen)}: under a frozen surface; the byte-exact set is not synced")
        return True
    kept_group = [p for p in group if p in kept]
    if kept_group:
        print(f"  [keep] {', '.join(kept_group)}: listed in brief.json {LAYER2_KEEP_KEY}; "
              "the byte-exact set is not synced")
        return True
    return False


# What happened to one managed file. Current files need nothing and are not counted.
_UPDATED, _SKIPPED, _CURRENT = "updated", "skipped", "current"


def _sync_managed_file(root: Path, rel_path: str, remote: str, ref: str, *, accepted: bool, yes: bool,
                       dry_run: bool) -> str:
    """Bring one managed file to upstream's copy ``remote``; returns ``_UPDATED``, ``_SKIPPED`` or ``_CURRENT``."""
    local_path = root / rel_path
    if not local_path.exists():
        if dry_run:
            print(f"  [dry-run] Would create: {rel_path}")
            return _UPDATED
        _write_managed(local_path, remote)
        print(f"  Created {rel_path}")
        return _UPDATED

    local = local_path.read_text(encoding="utf-8")
    strategy = MERGE_STRATEGIES.get(rel_path, "overwrite")
    plan = {"above-notes": _plan_above_notes, "fenced-preserve": _plan_fenced}.get(strategy, _plan_overwrite)
    outcome, content, diff_lines = plan(
        root, rel_path, local, remote, ref, accepted=accepted, yes=yes, dry_run=dry_run)
    if outcome is not None:
        return outcome

    if dry_run:
        print(f"  [dry-run] Would update: {rel_path}")
        return _UPDATED
    if not yes and not _approved(rel_path, diff_lines):
        return _SKIPPED

    if strategy == "above-notes":
        # The upstream-owned part is replaced, never merged: keep the old file and show what
        # changed, even unattended (repo rules belong in Notes, which stay as they are).
        _backup_and_report(root, rel_path, local, "[above-notes]", "upstream part replaced")
        if yes:
            print("".join(diff_lines[:50]), end="")
    elif strategy == "overwrite":
        # Every replaced file is saved, a match at the locked commit included: the lock may name a fork's
        # commit under the upstream repository name, or a version newer than the target (a downgrade).
        _backup_and_report(root, rel_path, local, "[layer-2]", "local copy replaced")
        if yes and accepted:  # may hold local edits; a matched file is upstream's own text
            print("".join(diff_lines[:50]), end="")
    _write_managed(local_path, content)
    print(f"  Updated {rel_path}")
    return _UPDATED


# The three strategies. Each returns ``(outcome, content, diff lines)``: an outcome (``_SKIPPED`` or ``_CURRENT``)
# when nothing is to be written, else None with the new content.
_Reconciled = tuple[str | None, str, list[str]]


def _plan_above_notes(root: Path, rel_path: str, local: str, remote: str, ref: str, *, accepted: bool, yes: bool,
                     dry_run: bool) -> _Reconciled:
    """``above-notes``: upstream's part above the Notes, the repo's Notes below it."""
    content, diff_lines = _reconcile_above_notes(rel_path, local, remote)
    if content is None:  # diff lines mean the upstream copy has no Notes heading: kept local, warned
        return (_SKIPPED if diff_lines else _CURRENT), "", []
    # The upstream part is upstream's only while the repo has not retargeted it (mathAgents
    # did). A customised or unverifiable file is never replaced unless explicitly accepted.
    if not accepted and _keep_customised(
        "[above-notes]", rel_path, _above_notes_pristine(root, rel_path, local, ref, remote), yes=yes, dry_run=dry_run,
        accept_desc="take upstream's part above Notes anyway",
        backup_note="Notes kept, previous file backed up",
    ):
        return _SKIPPED, "", []
    if _widening_kept("[above-notes]", rel_path, local, remote, yes=yes, dry_run=dry_run):
        return _SKIPPED, "", []
    return None, content, diff_lines


def _plan_fenced(root: Path, rel_path: str, local: str, remote: str, ref: str, *, accepted: bool, yes: bool,
                dry_run: bool) -> _Reconciled:
    """``fenced-preserve``: upstream's managed block, the repo's lines around it."""
    content, diff_lines, warn = _reconcile_fenced(rel_path, local, remote, yes)
    if warn:
        print(f"  [fenced-preserve] {rel_path}: {warn}")
    if content is None:  # already current; with a warning, a safe no-op (degrade or migration) that keeps local
        return (_SKIPPED if warn else _CURRENT), "", []
    return None, content, diff_lines


def _plan_overwrite(root: Path, rel_path: str, local: str, remote: str, ref: str, *, accepted: bool, yes: bool,
                   dry_run: bool) -> _Reconciled:
    """``overwrite``: upstream's copy, unless the repo customised the file."""
    if local == remote:
        return _CURRENT, "", []
    if not accepted and _keep_customised(
        "[layer-2]", rel_path, _is_pristine(root, rel_path, local, ref, remote), yes=yes, dry_run=dry_run,
        accept_desc="take upstream's copy anyway",
        backup_note="previous file backed up",
    ):
        return _SKIPPED, "", []
    if _widening_kept("[layer-2]", rel_path, local, remote, yes=yes, dry_run=dry_run):  # a skill, for example
        return _SKIPPED, "", []
    return None, remote, list(difflib.unified_diff(
        local.splitlines(keepends=True), remote.splitlines(keepends=True),
        fromfile=f"local/{rel_path}", tofile=f"upstream/{rel_path}"))


def _approved(rel_path: str, diff_lines: list[str]) -> bool:
    """Show the first 50 diff lines and ask; anything but ``y`` is no."""
    print(f"\n--- {rel_path} ---")
    print("".join(diff_lines[:50]), end="")
    if len(diff_lines) > 50:
        print(f"  ... ({len(diff_lines) - 50} more lines)")
    if input("Apply? [y/N] ").strip().lower() == "y":
        return True
    print(f"  Skipped {rel_path}")
    return False


def _write_managed(path: Path, content: str) -> None:
    """Write a managed file, creating its folder; shell scripts stay executable."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    if path.name.endswith(".sh"):
        path.chmod(path.stat().st_mode | 0o111)


def _sync_byte_exact_set(root: Path, rels: list[str], ref: str, *, yes: bool,
                         dry_run: bool) -> tuple[list[str], list[str], list[str]]:
    """Sync the byte-exact directory (the pinned term-index core) as one set: all files or none.

    Returns ``(updated, skipped, errors)``. Every file is fetched as bytes and never decoded. Nothing is written
    when a fetch fails, when any component of a target path under the repository is a symbolic link (or a parent
    resolves outside it), or when the fetched files do not match the fetched PINNED.json. Interactively there is
    one prompt for the whole set. After writing, the files on disk are checked against that manifest again, by
    this package and not by the repository's own check script; a failure is reported as an error.
    """
    from ._term_core_upstream import MANIFEST_REL, CODE_SUFFIXES, link_on_path, local_mismatches, parse_pinned, \
        sha256_mismatch

    fetched, errors = {}, []
    for rel in rels:
        try:
            fetched[rel] = fetch_raw_bytes(UPSTREAM_REPO, ref, rel)
        except RuntimeError as exc:
            errors.append(str(exc))
    if errors:
        print("  [byte-exact] a fetch failed; nothing in the pinned core directory was written (all files or none)")
        return [], list(rels), errors
    linked = [rel for rel in rels if link_on_path(root, rel)]
    if linked:
        print(f"  [byte-exact] {', '.join(linked)}: a symbolic link on the path, or outside the repository; nothing in "
              "the pinned core directory was written. Replace the link with a regular directory, then update again.")
        return [], list(rels), []
    try:
        manifest = parse_pinned(fetched[MANIFEST_REL]) if MANIFEST_REL in fetched else None
    except (ValueError, RecursionError) as exc:
        manifest, why = None, str(exc)
    else:
        why = f"{MANIFEST_REL} is not in the synced set"
    entries = (manifest["files"] + manifest["data_files"]) if manifest else []
    bad = [why] if manifest is None else (
        [f"{f['local_path']}: not in the synced set" for f in entries if f["local_path"] not in fetched]
        + [f"{f['local_path']}: does not match the fetched manifest" for f in entries
           if f["local_path"] in fetched and sha256_mismatch(f, fetched[f["local_path"]]) is not None]
        + [f"{rel}: a code file the fetched manifest does not list" for rel in rels
           if rel.endswith(CODE_SUFFIXES) and rel not in {f["local_path"] for f in entries}])
    if bad:
        return [], list(rels), [f"[byte-exact] upstream {ref}: the pinned core does not verify, nothing written: {b}"
                                for b in bad]
    local = {rel: (root / rel).read_bytes() if (root / rel).is_file() else None for rel in rels}
    changed = [rel for rel in rels if local[rel] != fetched[rel]]
    if not changed:
        return [], [], []
    if dry_run:
        for rel in changed:
            print(f"  [dry-run] Would {'update' if local[rel] is not None else 'create'}: {rel}")
        return changed, [], []
    if not yes:
        print("\n--- the pinned term-index core (exact bytes; applied as one set) ---")
        for rel in changed:
            before = hashlib.sha256(local[rel]).hexdigest()[:12] if local[rel] is not None else "(absent)"
            print(f"  {rel}: sha256 {before} -> {hashlib.sha256(fetched[rel]).hexdigest()[:12]}")
        if input(f"Apply all {len(changed)}? [y/N] ").strip().lower() != "y":
            print("  Skipped the pinned core directory (no file written)")
            return [], changed, []
    replaced = [(rel, local[rel]) for rel in changed if local[rel] is not None]
    for rel, previous in replaced:  # all saved before the first write
        saved = _backup(root, rel, previous)
    if replaced:
        print(f"  [byte-exact] {len(replaced)} previous file(s) saved to {saved.parent.relative_to(root)}")
    for rel in changed:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(fetched[rel])
        print(f"  {'Updated' if local[rel] is not None else 'Created'} {rel}")
    _, problems = local_mismatches(root)
    if problems:
        print("  [byte-exact] the synced pinned core does not verify against its manifest:")
        for line in problems:
            print(f"    {line}")
    return changed, [], problems


def _merge_bridges(root: Path, dry_run: bool) -> None:
    """Refresh every recorded copilot-vscode bridge after layer 1 (non-destructive ``--bridge-merge``).

    Layer 1 rewrites canonical agents on every run (e.g. the live vulnerability-watch section of
    ``security.agent.md``), which left each bridge stale until someone merged it by hand and made
    ``doctor --drift`` warn every time. A failed merge is reported, never fatal: the bridge just stays
    as it was, and ``doctor --drift`` still shows it.
    """
    from ._drift import bridge_frameworks, bridge_outputs, write_policy_frameworks

    frameworks = bridge_frameworks(root)
    if _FROZEN:
        from ._frozen import AGENTS_MD, owned_paths
        if AGENTS_MD in owned_paths(_FROZEN):
            # Every bridge merge also writes the root AGENTS.md, which is frozen.
            if frameworks:
                print(f"[researchteam] bridges: not refreshed; {AGENTS_MD} is frozen (brief.json frozen_surfaces) "
                      "and every --bridge-merge writes it.")
            return
        for fw in [f for f in frameworks if f in _FROZEN]:
            print(f"[researchteam] bridge copilot-vscode→{fw}: {fw} is frozen (brief.json frozen_surfaces); not refreshed.")
        frameworks = [f for f in frameworks if f not in _FROZEN]
    covered = write_policy_frameworks(root)
    native = {fw for fw, _ in _native_surfaces(root)}
    for fw in sorted(covered - native - {"codex"}):
        # Covered, but no native team: with the bridge skipped, nothing would update this surface.
        print(f"[researchteam] WARNING: write_policy: orchestrator-only covers {fw}, but this repository has "
              f"no native {fw} team, so agent changes no longer reach it. Create one with "
              f"`researchteam materialize` (it renders every native surface from the brief).", file=sys.stderr)
    for fw in [f for f in frameworks if f in covered]:
        # orchestrator-only writes: the native surface is authoritative; a bridge would re-create
        # dispatching agents and undo the narrowing. Report its outputs; never delete them here.
        stale = bridge_outputs(root, fw)
        listed = (": " + ", ".join(stale[:8]) + (f" (+{len(stale) - 8} more)" if len(stale) > 8 else "")) if stale else ""
        print(f"[researchteam] bridge copilot-vscode→{fw}: skipped (write_policy: orchestrator-only covers {fw}). "
              f"Bridge agent{'s' if len(stale) != 1 else ''} still present, which keep dispatch until removed "
              f"(review, then remove via @cleanup){listed or ': none'}")
    frameworks = [f for f in frameworks if f not in covered]
    if not frameworks:
        return
    if dry_run:
        print(f"[researchteam] [dry-run] Would refresh bridges: {', '.join(frameworks)}")
        return
    exe = _preflight_agentteams()
    for fw in frameworks:
        r = subprocess.run([exe, "--bridge-from", ".github/agents", "--framework", fw, "--output", ".",
                            "--bridge-merge"], cwd=str(root), capture_output=True, text=True)
        if r.returncode == 0:
            print(f"[researchteam] bridge copilot-vscode→{fw}: merged")
        else:
            tail = ((r.stderr or r.stdout).strip().splitlines() or ["(no output)"])[-1]
            print(f"[researchteam] bridge copilot-vscode→{fw}: --bridge-merge failed ({tail[:200]}); "
                  "left as it was", file=sys.stderr)


def _notes_customised(root: Path, rel: str, ref: str, source: str) -> str | None:
    """Why ``rel``'s Notes block must not be synced, or None. Only ``above-notes`` files are judged.

    The upstream-owned part matching ``source`` (upstream at ``ref``, e.g. just upgraded by the
    layer-2 pass) is un-customised; otherwise it is ``_above_notes_pristine``'s test (the pinned
    commit, then the releases), and a file it cannot verify is treated as customised (fail safe, as the
    layer-2 pass does).
    """
    from ._notes import inside
    path = root / rel
    if MERGE_STRATEGIES.get(rel) != "above-notes" or not path.is_file() or not inside(root, path):
        return None
    local = path.read_text(encoding="utf-8")
    if comparable_body(local) == comparable_body(source):
        return None
    pristine, detail, release = _above_notes_pristine(root, rel, local, ref, source)
    if release:
        print(f"  [notes] {rel}: not customised; it matches {detail}")
    if pristine:
        return None
    return (f"customised locally (differs from {detail})" if pristine is False
            else f"not verified as un-customised ({detail})")


# --- frozen surfaces (brief.json frozen_surfaces; the shared agentteams contract, see _frozen) ---------------------
_FROZEN: frozenset[str] = frozenset()   # the validated frozen set of the current run (set by _frozen_begin)
_SNAP: "_snap.Snapshot | None" = None  # the durable AGENTS.md snapshot of the current run (W50-P11)


def _frozen_begin(root: Path, dry_run: bool = False) -> tuple[frozenset[str], dict[str, str], bytes | None]:
    """Validate ``frozen_surfaces``, refuse an unverified unfreeze, and snapshot every frozen path."""
    global _FROZEN, _SNAP
    from ._frozen import (AGENTS_MD, FrozenSurfacesError, at_head, load, owned_paths, recorded, snapshot,
                          verify_unfreeze)

    try:
        frozen = load(root)
    except FrozenSurfacesError as exc:
        sys.exit(f"[researchteam] {exc}. Nothing was changed.")
    # "Was frozen": what researchteam recorded, plus what brief.json and .researchteam say at HEAD, so editing both
    # working files together can't drop a surface unnoticed.
    dropped = sorted((recorded(root) | at_head(root)) - frozen)
    if dropped:
        exe, _ = _resolve_agentteams()
        for surface in dropped:
            ok, why = verify_unfreeze(root, surface, exe)
            if not ok:
                sys.exit(
                    f"[researchteam] Refusing to render into {surface}: brief.json no longer freezes it, but it was\n"
                    f"  frozen (.researchteam records it). Unfreezing is constraint-relaxing: it needs an operator-\n"
                    f"  signed (Ed25519) `unfreeze-{surface}` decision row that agentteams' gate verifies.\n"
                    f"  Check: {why}. To keep it frozen, put {surface!r} back in frozen_surfaces. Nothing was changed."
                )
            print(f"[researchteam] unfreeze-{surface}: verified by agentteams' gate ({why}); rendering into it again.")
    if frozen:
        print(f"[researchteam] Frozen surfaces (brief.json): {', '.join(sorted(frozen))}. researchteam will not "
              f"write {', '.join(owned_paths(frozen))}.")
    _SNAP = None
    agents_md_frozen = AGENTS_MD in owned_paths(frozen)
    gitdir = _snap.git_dir(root)  # None outside git / git missing: in-memory restore only, as before (silent)
    if gitdir is not None:
        snap = _snap.Snapshot(gitdir)
        try:
            # An interrupted run's snapshot: restore, clean up, or refuse (or, no longer frozen, report and leave).
            note = snap.recover(root, dry_run=dry_run, frozen=agents_md_frozen)
        except _snap.SnapshotRefusal as exc:
            sys.exit(f"[researchteam] Refusing to run: {_snap.refusal_message(exc, dry_run)}")
        if note:
            print(note, file=sys.stderr)
    agents_md = (root / AGENTS_MD).read_bytes() if (agents_md_frozen and (root / AGENTS_MD).is_file()) else None
    before = snapshot(root, frozen)
    # The durable snapshot and its heartbeat start last, so nothing after them can fail before the caller holds the
    # state that makes _frozen_end run. A dry run writes no snapshot; the in-memory copy still guards it.
    if gitdir is not None and agents_md is not None and not dry_run:
        try:
            snap.begin(agents_md)
            _SNAP = snap
        except BaseException as exc:
            snap.abort()  # stop the heartbeat, remove the just-written snapshot (nothing was rendered yet)
            if isinstance(exc, _snap.SnapshotRefusal):
                sys.exit(f"[researchteam] Refusing to run: {_snap.refusal_message(exc, dry_run)}")
            raise
    _FROZEN = frozen  # only once the snapshot exists, so a failed start never leaves it set
    return frozen, before, agents_md


def _frozen_end(root: Path, state: tuple[frozenset[str], dict[str, str], bytes | None], *, dry_run: bool,
                succeeded: bool) -> None:
    """Prove nothing under a frozen path changed; restore a frozen AGENTS.md that an unfrozen render wrote.

    Runs on EVERY exit of update/materialize (from a ``finally``): a body that failed half-way gets the same check
    and restore, and only a successful run records the honoured set.
    """
    global _FROZEN, _SNAP
    from ._frozen import AGENTS_MD, changed_since, record

    frozen, before, agents_md = state
    _FROZEN = frozenset()
    snap, _SNAP = _SNAP, None
    if snap is not None:
        snap.stop()
    changed = changed_since(root, frozen, before)
    if AGENTS_MD in changed and agents_md is not None:
        # An unfrozen surface's render (Goose owns AGENTS.md; Codex adds a block) wrote the frozen root file:
        # put back the exact bytes it had before this run, then re-check.
        if snap is not None:
            # Best effort: the rendered hash only sharpens recovery after a kill in the next line. Failing to
            # record it must never stop the restore (the snapshot stays until the restore succeeds).
            target = root / AGENTS_MD
            try:
                snap.note_rendered(target.read_bytes() if target.is_file() else None)
            except (OSError, _snap.SnapshotRefusal):
                pass
        _snap.write_atomic(root / AGENTS_MD, agents_md)
        print(f"[researchteam] {AGENTS_MD} is frozen; an unfrozen render wrote it, so its earlier content was restored.",
              file=sys.stderr)
        changed = changed_since(root, frozen, before)
    if snap is not None:
        snap.finish()  # AGENTS.md now holds the snapshot's bytes again
    if changed:
        sys.exit(
            "[researchteam] FAILED CLOSED: files under frozen surfaces changed during this run:\n  "
            + "\n  ".join(changed[:20]) + ("\n  …" if len(changed) > 20 else "")
            + "\n  Do not commit them; restore them with git and report this (a frozen surface must not change)."
        )
    if succeeded and not dry_run and record(root, frozen):
        print(f"[researchteam] recorded frozen_surfaces in .researchteam: {', '.join(sorted(frozen)) or '(none)'}")


def _is_frozen(rel: str) -> bool:
    from ._frozen import is_frozen_path
    return bool(_FROZEN) and is_frozen_path(rel, _FROZEN)


def _guarded(root: Path, dry_run: bool, body) -> None:
    """Run ``body(frozen)`` inside the frozen-surfaces guard; :func:`_frozen_end` runs whatever happens."""
    global _SNAP, _FROZEN
    # SIGTERM and SIGHUP (where the platform has it) -> SystemExit for the duration of the guard, so the finally
    # (the restore) runs. Main thread only: signal.signal raises elsewhere. SIGINT already raises KeyboardInterrupt;
    # SIGKILL cannot be caught.
    previous: dict = {}
    try:
        # Installed inside the try, so a signal between two installs still restores whichever were installed.
        if threading.current_thread() is threading.main_thread():
            def _on_term(signum, frame):
                raise SystemExit(128 + signum)
            for sig in (signal.SIGTERM, getattr(signal, "SIGHUP", None)):
                if sig is not None:
                    previous[sig] = signal.signal(sig, _on_term)
        try:
            state = _frozen_begin(root, dry_run=dry_run)
        except BaseException:
            # A signal after the snapshot started but before the state reached us: nothing was rendered yet, so
            # stop the heartbeat and remove the snapshot.
            snap, _SNAP, _FROZEN = _SNAP, None, frozenset()
            if snap is not None:
                snap.abort()
            raise
        ok = False
        try:
            body(state[0])
            ok = True
        finally:
            _frozen_end(root, state, dry_run=dry_run, succeeded=ok)
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def _codex_allowed(frozen: frozenset[str], codex: bool) -> bool:
    if "codex" in frozen and codex:
        print("[researchteam] frozen_surfaces lists codex: same as --no-codex.")
        return False
    return codex


def run_update(root: Path, ref: str, yes: bool, dry_run: bool, layer2_only: bool, layer1_only: bool = False,
               accept_upstream: list[str] | tuple[str, ...] = (), codex: bool = True) -> None:
    """``researchteam update``: :func:`_run_update_body` inside the frozen-surfaces guard (:func:`_guarded`)."""
    _guarded(root, dry_run, lambda frozen: _run_update_body(
        root, ref=ref, yes=yes, dry_run=dry_run, layer2_only=layer2_only, layer1_only=layer1_only,
        accept_upstream=accept_upstream, codex=_codex_allowed(frozen, codex)))


def run_materialize(root: Path, yes: bool, dry_run: bool, copilot_only: bool = False, adopt_orphans: bool = False,
                    codex: bool = True, discard_user_regions: bool = False) -> None:
    """``researchteam materialize``: :func:`_run_materialize_body` inside the frozen-surfaces guard."""
    _guarded(root, dry_run, lambda frozen: _run_materialize_body(
        root, yes=yes, dry_run=dry_run, copilot_only=copilot_only, adopt_orphans=adopt_orphans,
        codex=_codex_allowed(frozen, codex), discard_user_regions=discard_user_regions))


def _sync_notes(root: Path, ref: str | None, yes: bool, dry_run: bool) -> None:
    """Write each upstream researchteam:notes block into every surface its agent has in this repo.

    Only the NOTES_AGENTS this repo's team has get one (``_notes.agents_for``): an expert block goes
    to an expert the brief's ``components`` still define, never to a stale or unrelated one.

    ``ref`` names the upstream researchteam ref to read the blocks from; ``None`` reads this repo's
    own ``.github`` copies (the upstream repository itself). Repo-owned Notes outside the block are
    never touched; hand-copied duplicates are folded on first adoption (see ``_notes``).

    An agent is skipped on every surface, its files left byte-identical, when the brief lists it in
    ``researchteam_notes.exclude`` (checked before any fetch), or when its canonical ``.github`` file
    is an ``above-notes`` file the repo customised (``_notes_customised``): the block is written for
    researchteam's agent and would become live instructions in a retargeted one (mathAgents).
    """
    from ._notes import NotesError, agents_for, apply_block, excluded, extract_block, source_path, surfaces
    from ._personalize import is_upstream

    skip, notes = excluded(root)
    for note in notes:
        print(f"  [notes] {note}")
    if skip is None:  # malformed: never guess which agents the repo meant to protect
        print("  [notes] upstream Notes blocks not synced into any agent until that is fixed (left unchanged)")
        return
    try:
        kept = load_layer2_keep(root)
    except Layer2KeepError as exc:
        print(f"  [notes] {exc}; upstream Notes blocks not synced (left unchanged)")
        return
    check_customised = ref is not None and not is_upstream(root)  # upstream is the blocks' source
    changed = 0
    for agent in agents_for(root):
        rel = source_path(agent)
        if rel in kept:
            print(f"  [notes] {agent}: {rel} is listed in brief.json {LAYER2_KEEP_KEY}; "
                  "researchteam notes block not synced (left unchanged)")
            continue
        if agent in skip:
            print(f"  [notes] {agent}: excluded by brief.json researchteam_notes.exclude; "
                  "researchteam notes block not synced (left unchanged)")
            continue
        try:
            source = (root / rel).read_text(encoding="utf-8") if ref is None else fetch_raw(UPSTREAM_REPO, ref, rel)
            inner = extract_block(source)
        except (OSError, RuntimeError, NotesError) as exc:
            print(f"  [notes] {agent}: upstream block unavailable ({exc}); surfaces left as they are")
            continue
        if inner is None:
            continue  # upstream carries no block for this agent (yet)
        why = _notes_customised(root, rel, ref, source) if check_customised else None
        if why:
            print(f"  [notes] {agent}: {why}; researchteam notes block not synced (left unchanged)")
            continue
        for path, indent in surfaces(root, agent):
            shown = path.relative_to(root)
            if _is_frozen(shown.as_posix()):
                print(f"  [notes] {shown}: under a frozen surface; Notes block not synced (left unchanged)")
                continue
            if shown.as_posix() in kept:
                print(f"  [notes] {shown}: listed in brief.json {LAYER2_KEEP_KEY}; "
                      "Notes block not synced (left unchanged)")
                continue
            text = path.read_text(encoding="utf-8")
            try:
                new, folded = apply_block(text, inner, indent)
            except NotesError as exc:
                print(f"  [notes] {shown}: {exc}; left as it is")
                continue
            if new == text:
                continue
            if dry_run:
                print(f"  [dry-run] Would sync upstream Notes into {shown}")
                changed += 1
                continue
            if not yes:
                diff = list(difflib.unified_diff(text.splitlines(keepends=True), new.splitlines(keepends=True),
                                                 fromfile=f"local/{shown}", tofile=f"synced/{shown}"))
                print(f"\n--- {shown} (upstream Notes block) ---")
                print("".join(diff[:50]), end="")
                if input("Apply? [y/N] ").strip().lower() != "y":
                    print(f"  Skipped {shown}")
                    continue
            saved = _backup(root, str(shown), text)
            path.write_text(new, encoding="utf-8")  # surfaces() only lists paths inside root
            changed += 1
            fold = f"; folded hand-copied: {', '.join(f[:60] for f in folded)}" if folded else ""
            print(f"  [notes] synced upstream Notes into {shown} (previous: {saved.relative_to(root)}){fold}")
    if changed:
        print(f"[researchteam] Upstream Notes blocks: {changed} file(s) {'would change' if dry_run else 'synced'}.")


def _print_frozen_summary(root: Path, dry_run: bool) -> None:
    """Report the sections agentteams' shrink guard keeps frozen, per the latest report of every surface."""
    if dry_run:
        return
    from ._drift import frozen_summary
    print(frozen_summary(root))


# Launchers that already passed _preflight_agentteams in this process; a materialize renders several
# surfaces and must not re-probe (and re-print provenance for) the same launcher each time.
_VERIFIED_LAUNCHERS: set[str] = set()


TOOLCHAIN_HOOK_SCRIPT = "scripts/check_toolchain.py"
TOOLCHAIN_HOOK_EXAMPLE = ".claude/settings.toolchain.example.json"


TERM_INDEX_HOOK_SCRIPT = "scripts/build_term_index.py"
TERM_INDEX_HOOK_EXAMPLE = ".claude/settings.terms.example.json"
TERM_INDEX_PROTOCOL = "docs/term-index-protocol.md"


def _hook_installed(root: Path, event: str, script: str) -> bool:
    """Whether .claude/settings(.local).json has a hook for ``event`` whose command names ``script``."""
    for name in ("settings.json", "settings.local.json"):
        try:
            data = json.loads((root / ".claude" / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        hooks = data.get("hooks") if isinstance(data, dict) else None
        entries = hooks.get(event) if isinstance(hooks, dict) else None
        for entry in entries if isinstance(entries, list) else []:
            inner = entry.get("hooks") if isinstance(entry, dict) else None
            for hook in inner if isinstance(inner, list) else []:
                if isinstance(hook, dict) and script in str(hook.get("command", "")):
                    return True
    return False


def _toolchain_hook_installed(root: Path) -> bool:
    """Whether .claude/settings(.local).json runs the toolchain check at SessionStart."""
    return _hook_installed(root, "SessionStart", TOOLCHAIN_HOOK_SCRIPT)


def term_registers(root: Path) -> list[Path]:
    """Every ``terminology/terms.json`` under ``Projects/`` (links not followed), sorted.

    A count for messages only. Which of them is a real register is the gate's business
    (``scripts/check_term_index.py``), not this function's.
    """
    base = root / "Projects"
    if not base.is_dir() or base.is_symlink():
        return []
    return sorted(p for p in base.rglob("terminology/terms.json") if p.is_file() and not p.is_symlink())


def _term_index_hook_installed(root: Path) -> bool:
    """Whether the term-index rebuild runs after edits (the PostToolUse entry of the example)."""
    return _hook_installed(root, "PostToolUse", TERM_INDEX_HOOK_SCRIPT)


def _term_index_hook_note(root: Path) -> str:
    """A nudge while a project has a term register and the rebuild hooks are not wired.

    Silent where the scripts are absent (a generic-profile repository) or no project has a register yet.
    researchteam never edits ``.claude/settings.json``, so it only says what to merge.
    """
    if not (root / TERM_INDEX_HOOK_SCRIPT).exists() or _term_index_hook_installed(root) or not term_registers(root):
        return ""
    return (
        "[researchteam] note: a project has a term register and the term-index hooks are not wired. To have\n"
        "  the index rebuilt after each edit and at session start, merge the `hooks` entries from\n"
        f"  {TERM_INDEX_HOOK_EXAMPLE} into .claude/settings.json (hooks run outside the sandbox; see\n"
        f"  {TERM_INDEX_PROTOCOL}). Until then, run: bash scripts/claude_researchteam_bridge.sh term-build"
    )


def _toolchain_hook_note(root: Path) -> str:
    """A nudge (printed on every update) while the toolchain check is present but not wired to SessionStart.

    researchteam never edits ``.claude/settings.json`` (hooks run code; merging them is an operator
    step, the same rule agentteams follows), so it only says what to merge.
    """
    if not (root / TOOLCHAIN_HOOK_SCRIPT).exists() or _toolchain_hook_installed(root):
        return ""
    return (
        "[researchteam] note: the toolchain check is not wired to SessionStart. To be warned at the\n"
        f"  start of each Claude session when researchteam/agentteams drift from toolchain.lock, merge\n"
        f"  the SessionStart entry from {TOOLCHAIN_HOOK_EXAMPLE} into .claude/settings.json."
    )


_LAYER1_OFF = {"off", "false", "no", "0"}


def layer1_enabled(root: Path) -> bool:
    """False when ``.researchteam`` declares ``layer1 = off``: a repo with no agentteams descriptor
    (brief.json / _build-description.json) whose agent files are maintained by hand, so `update`
    syncs layer 2 only instead of failing at layer 1."""
    from ._personalize import read_marker
    try:
        value = read_marker(root).get("layer1", "")
    except OSError:
        return True
    return value.lower() not in _LAYER1_OFF


def _resolve_agentteams() -> tuple[str | None, str]:
    """``(launcher, where)``: the ``agentteams`` beside this interpreter first, else the PATH one.

    researchteam runs the agentteams installed in its OWN environment when there is one, so an
    unactivated ``.venv/bin/researchteam`` (e.g. from ``scripts/bootstrap_toolchain.sh``) runs the
    pinned agentteams, not whichever one happens to come first on PATH. ``sys.executable`` is not
    resolved: a venv's python is a symlink, and its ``bin/`` is the environment's.
    """
    sibling = Path(sys.executable).parent / "agentteams"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling), "beside this researchteam"
    exe = shutil.which("agentteams")
    return exe, "from PATH (none installed beside this researchteam)"


def _preflight_agentteams() -> str:
    """Resolve and liveness-check the `agentteams` console script before shelling out.

    Converts the opaque failure modes of this integration into one-line, actionable
    errors instead of a raw ``ModuleNotFoundError`` traceback or a silently wrong render:
      1. `agentteams` absent from PATH.
      2. `agentteams` present but not runnable — the signature of a stale *editable*
         install whose finder points at a deleted path (e.g. a temporary git worktree).
      3. `agentteams` runnable but not reviewed code: an editable checkout off origin/main or
         with uncommitted sources, or a checkout shadowing the install
         (see ``_agentteams_provenance``; CA-033).

    The ``--version`` probe is a genuine import assertion: the console-script entry point
    is ``build_team:main``, so ``--version`` must import ``build_team`` before argparse
    runs. A green probe therefore proves the resolved interpreter can import the module —
    which is exactly the invariant a bare ``sys.executable`` invocation would violate here
    (researchteam's venv does not have ``build_team`` installed).

    Resolution: the agentteams beside ``sys.executable`` first, else PATH (``_resolve_agentteams``).

    Returns the resolved absolute path to the console script.
    """
    exe, where = _resolve_agentteams()
    if exe is not None and exe in _VERIFIED_LAUNCHERS:
        return exe
    if exe is not None:
        print(f"[researchteam] agentteams: {exe} ({where})")
    if exe is None:
        sys.exit(
            "[researchteam] Layer-1 update needs 'agentteams', found neither beside this researchteam\n"
            f"  ({Path(sys.executable).parent}) nor on PATH. In a derived repo:\n"
            "    bash scripts/bootstrap_toolchain.sh   (installs the pinned toolchain into .venv)\n"
            "  Install it into an environment on your PATH (agentteams pinned to a merged commit):\n"
            '    pip install "researchteam[update] @ git+https://github.com/jlcatonjr/researchteam.git"\n'
            "  An editable checkout (pip install -e) is accepted only while it is on origin/main and\n"
            "  clean; never install one from a temporary git worktree — the install pointer goes\n"
            "  stale when the worktree is removed (this repo's original outage).\n"
            "  To skip Layer-1 entirely:  researchteam update --layer2-only"
        )
    probe = subprocess.run([exe, "--version"], capture_output=True, text=True)
    if probe.returncode != 0:
        detail = (probe.stderr or probe.stdout).strip().splitlines()
        tail = detail[-1] if detail else "(no output)"
        sys.exit(
            f"[researchteam] 'agentteams' resolved {where} ({exe}) but is not runnable.\n"
            "  This is almost always a stale editable install whose finder points at a\n"
            "  deleted path (e.g. a temporary git worktree). Reinstall from the canonical\n"
            "  checkout, using the interpreter that owns the console script:\n"
            "    <that-python> -m pip install -e /path/to/agentteams --no-build-isolation\n"
            "  Run 'researchteam doctor' for a full diagnosis.\n"
            f"  Detail: {tail[:300]}"
        )
    # Check the launcher that will actually be executed (beside this interpreter, else the PATH one),
    # so a render never runs an unmerged or dirty agentteams (CA-033).
    from ._agentteams_provenance import check as _check_provenance
    if _check_provenance(exe) != 0:
        sys.exit(
            f"[researchteam] Refusing to run unreviewed agentteams code ({exe}); see the reason above.\n"
            "  Run researchteam from an environment whose agentteams is pinned to a merged commit, e.g.\n"
            '    pip install "researchteam[update] @ git+https://github.com/jlcatonjr/researchteam.git"\n'
            "  and put that environment first on PATH."
        )
    _VERIFIED_LAUNCHERS.add(exe)
    return exe


# P5a (agentteams f113f5d): --overwrite carries the user-editable '## Project-Specific Notes/Rules'
# regions into the new render. Its opt-out flag doubles as the capability marker.
_P5A_FLAG = "--discard-user-regions"


def _require_p5a(exe: str) -> None:
    """Refuse an overwrite render with an agentteams that would silently drop user-editable regions."""
    probe = subprocess.run([exe, "--help"], capture_output=True, text=True)
    if _P5A_FLAG not in probe.stdout:
        sys.exit(
            f"[researchteam] {exe} predates agentteams P5a (no {_P5A_FLAG}): its --overwrite would drop\n"
            "  every '## Project-Specific Notes' / '## Project-Specific Rules' region. Upgrade agentteams\n"
            "  to a commit on main at or after f113f5d before running materialize."
        )


def _resolve_descriptor(root: Path) -> tuple[str, Path | None]:
    """Reconcile the two descriptors into a single, complete one WITHOUT losing data.

    Two files carry complementary halves of the project definition, and each is missing
    what the other has:
      * ``brief.json``            — content of record: ``authority_sources``,
        ``style_rules``, ``conversion_pipeline``, ``reference_key_convention``, rich
        ``components``, and the output-path fields. **Lacks the archetype roster.**
      * ``.github/agents/_build-description.json`` — roster of record:
        ``selected_archetypes`` + ``governance_agents``. **Lacks all the content fields.**

    Passing either one alone to ``agentteams --update --merge`` silently loses data:
      * ``brief.json`` alone  → registered archetypes are treated as **orphans**
        (``--prune`` would delete them).
      * ``_build-description.json`` alone → the FENCED ``authority_sources_list`` and
        ``style_rules_summary`` sections regenerate to placeholders (only the external
        ``agentteams`` shrink-guard ``preserve`` policy currently prevents the write).

    The fix is a **union**, not a swap: use ``brief.json`` as the base (so every content
    field and today's output-path convention are preserved unchanged) and inject only the
    roster fields it lacks from ``_build-description.json``. The union is written to a
    short-lived temp descriptor beside ``brief.json`` so ``agentteams`` relative-path and
    sibling-advisory resolution behave exactly as before.

    Returns ``(descriptor_arg, tempfile_to_cleanup_or_None)`` where ``descriptor_arg`` is
    relative to ``root`` (agentteams runs with ``cwd=root``).
    """
    brief = root / "brief.json"
    manifest = root / ".github" / "agents" / "_build-description.json"

    if not brief.exists():
        if manifest.exists():
            return str(manifest.relative_to(root)), None
        sys.exit(
            "[researchteam] Neither brief.json nor .github/agents/_build-description.json found, so the\n"
            "  layer-1 agentteams pass cannot run here. Either describe the project in brief.json\n"
            "  (then `researchteam update` maintains its agent team), or, if this repository's agent\n"
            "  files are maintained by hand, add `layer1 = off` to .researchteam so `update` syncs\n"
            "  layer 2 only. To sync layer 2 just this once: researchteam update --layer2-only"
        )
    if not manifest.exists():
        return "brief.json", None

    try:
        base = json.loads(brief.read_text(encoding="utf-8"))
        roster = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(
            f"[researchteam] Could not read/parse a descriptor ({exc}); "
            "falling back to brief.json as-is.",
            file=sys.stderr,
        )
        return "brief.json", None

    injected: list[str] = []
    for field in ("selected_archetypes", "governance_agents"):
        if roster.get(field) and roster.get(field) != base.get(field):
            base[field] = roster[field]
            injected.append(field)

    if not injected:
        # brief.json already carries the roster (or the manifest adds nothing) — no union
        # needed; use brief.json directly so the dual-descriptor advisory can still fire.
        return "brief.json", None

    fd, tmp_name = tempfile.mkstemp(prefix=".rt-descriptor-", suffix=".json", dir=str(root))
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(base, fh, indent=2)
    tmp = Path(tmp_name)
    print(
        f"[researchteam] Reconciled descriptor: brief.json (content) + "
        f"{'/'.join(injected)} (roster) from _build-description.json"
    )
    return tmp.name, tmp


def _reconcile_manifest_back(root: Path) -> None:
    """Persist brief.json's content fields into ``.github/agents/_build-description.json`` (RT-5).

    ``_resolve_descriptor`` reconciles the two descriptors only into a throwaway temp file for the
    agentteams run, so the on-disk manifest stays stale and the ``[WARN] Dual descriptor detected``
    notice fires on every subsequent generation. This writes the reconciliation back: brief.json is
    the content-of-record, so every brief key EXCEPT the roster fields the manifest owns
    (``selected_archetypes`` / ``governance_agents``) is overlaid onto the manifest. Idempotent and
    silent when nothing changes or a descriptor is missing/unreadable.
    """
    brief_path = root / "brief.json"
    manifest_path = root / ".github" / "agents" / "_build-description.json"
    if not brief_path.exists() or not manifest_path.exists():
        return
    try:
        brief = json.loads(brief_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return

    roster_owned = {"selected_archetypes", "governance_agents"}
    changed = False
    for key, value in brief.items():
        if key in roster_owned:
            continue
        if manifest.get(key) != value:
            manifest[key] = value
            changed = True
    if not changed:
        return
    try:
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(
            "[researchteam] Reconciled _build-description.json content fields from brief.json "
            "(RT-5: dual-descriptor divergence resolved)."
        )
    except OSError as exc:
        print(f"[researchteam] Could not persist descriptor reconciliation: {exc}", file=sys.stderr)


#: Native agent surfaces besides the default copilot-vscode team (``.github/agents``) that a
#: scaffold may ship. Each is a separate agentteams render target with its own decisions log.
NATIVE_SURFACES: tuple[tuple[str, str], ...] = (("claude", ".claude/agents"), ("goose", ".goose/recipes"))


def _native_surfaces(root: Path) -> list[tuple[str, str]]:
    """Return the ``(framework, dir)`` native surfaces present in *root*.

    A surface counts as present when its directory holds a NATIVE agentteams build-log, i.e. a native
    team was rendered there before. A bare bridge directory is left alone, and so is a directory whose
    build-log is an interop projection marker (``origin: "interop"``) or unreadable: agentteams treats
    such a log as "no prior build", so ``--materialize-native`` would write a whole native team over
    the bridge (@security, 2026-10-10).
    """
    found = []
    for fw, d in NATIVE_SURFACES:
        log = root / d / "references" / "build-log.json"
        if not log.is_file():
            continue
        try:
            data = json.loads(log.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            print(f"[researchteam] skipping {d}: its build-log is unreadable", file=sys.stderr)
            continue
        if not isinstance(data, dict) or data.get("origin") == "interop":
            continue
        found.append((fw, d))
    return found


# Dependency manifests agentteams' project scan turns into tool agents (ingest.parse_dependency_manifests).
_SCANNED_MANIFESTS = ("pyproject.toml", "requirements.txt", "package.json", "Cargo.toml", "go.mod", "Gemfile")


def _scan_divergence(root: Path) -> list[str]:
    """Brief fields the native surfaces would infer by scanning the repo, while copilot-vscode would not.

    Native renders pass ``--project .`` (needed for ``--materialize-native``), so agentteams scans the repo
    and fills in what the brief leaves out. The copilot-vscode render uses the descriptor alone. A field the
    brief omits can therefore give the surfaces different rosters (masterTeacher 4.4: retrieval-integrator
    on claude/goose only). This is a known 1.0 limitation; 1.0.1 applies one scan rule to every surface.
    """
    try:
        brief = json.loads((root / "brief.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(brief, dict):
        return []
    found = []
    if "retrieval_integration" not in brief:
        found.append("retrieval_integration (decides whether @retrieval-integrator exists; declare it, "
                     "or set {\"mode\": \"none\"})")
    manifests = [m for m in _SCANNED_MANIFESTS if (root / m).is_file()]
    if "tools" not in brief and manifests:
        found.append(f"tools (the scan adds tool agents from {', '.join(manifests)})")
    return found


def _warn_scan_divergence(root: Path) -> None:
    found = _scan_divergence(root)
    if found:
        print("[researchteam] WARNING: native surfaces scan the repo but copilot-vscode does not, so these "
              "fields, missing from brief.json, can give the surfaces different agent rosters:\n  - "
              + "\n  - ".join(found)
              + "\n  Declare them in brief.json for one roster everywhere (see docs/researchteam-framework.md, "
              "\"Rosters across surfaces\").", file=sys.stderr)


def _render_native_surfaces(root: Path, *, yes: bool, dry_run: bool, overwrite: bool,
                            adopt_orphans: bool = False, discard_user_regions: bool = False,
                            label: str = "update") -> None:
    """Render every native surface (see :func:`_native_surfaces`) after the copilot-vscode render.

    ``overwrite`` False is the merge path (``researchteam update``); True is ``materialize``. On a
    failure it reports which surfaces were rendered and which were not attempted, then re-raises the
    non-zero exit so an autosync opens no PR.
    """
    surfaces = _native_surfaces(root)
    for fw, d in [x for x in surfaces if x[0] in _FROZEN]:
        print(f"[researchteam] {label}: native surface {d} ({fw}) is frozen (brief.json frozen_surfaces); not rendered.")
    surfaces = [x for x in surfaces if x[0] not in _FROZEN]
    if surfaces:
        _warn_scan_divergence(root)
    done = [".github/agents (copilot-vscode)"]
    for i, (framework, directory) in enumerate(surfaces):
        print(f"[researchteam] {label}: native surface {directory} ({framework})")
        try:
            _run_agentteams(root, yes=yes, dry_run=dry_run, overwrite=overwrite, framework=framework,
                            adopt_orphans=adopt_orphans, discard_user_regions=discard_user_regions)
        except SystemExit:
            pending = [f"{d} ({fw})" for fw, d in surfaces[i + 1:]]
            print(
                f"[researchteam] {label}: FAILED on {directory} ({framework}).\n"
                f"  already rendered: {', '.join(done)}\n"
                f"  not attempted: {', '.join(pending) or 'none'}"
                f"{'; README/CLAUDE not re-personalized' if label == 'materialize' else ''}.\n"
                "  Fix the cause (usually a missing clearance in that surface's decisions log) and re-run.",
                file=sys.stderr,
            )
            raise
        done.append(f"{directory} ({framework})")
    if not surfaces:
        print(f"[researchteam] {label}: no native claude/goose surfaces present.")


def _run_agentteams(
    root: Path,
    yes: bool,
    dry_run: bool,
    overwrite: bool = False,
    framework: str | None = None,
    adopt_orphans: bool = False,
    discard_user_regions: bool = False,
) -> None:
    # Frozen surfaces: never render into one (copilot-vscode/copilot-cli own .github/agents).
    surface_ids = (framework,) if framework else ("copilot-vscode", "copilot-cli")
    if _FROZEN and any(f in _FROZEN for f in surface_ids):
        print(f"[researchteam] {framework or 'copilot-vscode'} surface: frozen (brief.json frozen_surfaces); not rendered.")
        return
    if _brief_has_placeholder(root):
        msg = (
            f"[researchteam] brief.json still contains the scaffold placeholder "
            f"'{BRIEF_PLACEHOLDER}'.\n"
            "  Edit brief.json (project_name, project_goal, deliverables, authority_sources) to\n"
            "  describe YOUR project before generating the agent team — otherwise the placeholder\n"
            "  identity is baked into every generated agent file.\n"
            "  Then re-run:  researchteam update   (or  researchteam materialize  to re-render)."
        )
        if dry_run:
            print(msg + "\n[researchteam] (dry-run) skipping layer-1 agentteams pass.")
            return
        sys.exit(msg)

    exe = _preflight_agentteams()
    descriptor, tmp = _resolve_descriptor(root)

    if overwrite:
        # RT-1/RT-2 re-render path (`researchteam materialize`): --overwrite REPLACES enriched
        # bodies so a brief/domain change actually re-brands the instance. This is the cleared
        # path the `--merge --shrink-policy preserve` default deliberately refuses; agentteams'
        # destructive-overwrite security gate must be satisfied by a clearance in the target
        # surface's own decisions log (see docs/researchteam-framework.md, Decision signing).
        target = f"{framework} surface" if framework else "copilot-vscode surface"
        print(
            f"\n[researchteam] Running agentteams --update --overwrite on the {target} "
            f"(descriptor: {descriptor}) — re-rendering agent bodies from the brief ..."
        )
        cmd = [exe, "--description", descriptor, "--update", "--overwrite"]
        if framework:
            # Native (non-copilot) surfaces sit behind a bridge marker; agentteams fails closed on
            # --update against a bridge unless the native re-render is requested explicitly.
            cmd += ["--framework", framework, "--project", ".", "--materialize-native"]
        if adopt_orphans:
            # Register bespoke agent files (no agentteams template) into the orchestrator roster
            # without generating or overwriting them. agentteams does not persist adoption, so it
            # must be requested on every render.
            cmd.append("--adopt-orphans")
        if discard_user_regions:
            # Opt out of P5a's carry: drop the user-editable Project-Specific Notes/Rules regions.
            cmd.append(_P5A_FLAG)
    else:
        print(
            f"\n[researchteam] Running agentteams --update --merge "
            f"(descriptor: {descriptor}) ..."
        )
        # Pin --shrink-policy preserve explicitly (it is agentteams' default, but this pipeline can pull an
        # unreviewed agentteams from main via the autosync CI, so a future default flip must never silently
        # shrink researchteam's enriched fences into an auto-PR). See docs/agentteams-update-policy.md.
        cmd = [exe, "--description", descriptor, "--update", "--merge", "--shrink-policy", "preserve"]
        if framework:
            # A native surface sits behind a bridge marker: agentteams fails closed on --update there unless
            # the native render is requested. Merge mode keeps enriched fenced content (never overwrite).
            cmd += ["--framework", framework, "--project", ".", "--materialize-native"]
    env = None
    if not dry_run:
        from ._drift import prepare_report
        report = prepare_report(root, framework)  # drop this surface's previous report either way
        if not overwrite:
            # Ask agentteams for the shrink review report (gitignored tmp/), so a section the guard keeps
            # frozen is counted every run instead of drifting silently (see _drift.py). An overwrite
            # render freezes nothing, so its surface simply has no report afterwards.
            env = dict(os.environ, AGENTTEAMS_SHRINK_REPORT=str(report))
    if yes:
        cmd.append("--yes")
    if dry_run:
        cmd.append("--dry-run")

    try:
        result = subprocess.run(cmd, cwd=str(root), env=env)
    except BaseException:
        if not dry_run:  # e.g. a missing executable or Ctrl-C: never strand the kept report
            from ._drift import finish_report
            finish_report(root, framework, succeeded=False)
        raise
    finally:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass

    if not dry_run:
        from ._drift import finish_report
        finish_report(root, framework, succeeded=result.returncode == 0)
    if result.returncode != 0:
        print("[researchteam] agentteams update exited non-zero.", file=sys.stderr)
        sys.exit(result.returncode)

    # RT-5: persist the descriptor reconciliation so the dual-descriptor warning does not recur.
    if not dry_run and framework is None:
        _reconcile_manifest_back(root)


#: Shown when a Codex surface exists but the brief does not put codex under orchestrator-only.
_CODEX_REFUSED = (
    "[researchteam] Codex: agentteams #210 refuses to project narrow-grant agents unless write_policy is "
    "orchestrator-only for codex; set it in brief.json (\"write_policy\": \"orchestrator-only\", with "
    "\"codex\" in \"write_policy_frameworks\" and an explicit \"privilege_profile\": \"confined\"; see "
    "docs/researchteam-framework.md, \"Codex is orchestrator-only\") and re-run. A repository that keeps "
    "Codex frozen for 1.0 (adopted agents; release policy section 5) re-runs with --no-codex instead. "
    "Nothing under .codex was changed."
)


def _refresh_codex_unless_frozen(root: Path, dry_run: bool, codex: bool) -> None:
    """``update``'s Codex step: ``_refresh_codex`` unless ``--no-codex`` froze the surface.

    Release policy section 5 keeps Codex frozen for 1.0 in a repository whose roster includes adopted
    (bespoke) agents; Codex interop comes as a 1.0.x backport. ``--no-codex`` skips the whole step (no
    native render, no skills projection, no leftover warning) and says so once.
    """
    if not codex:
        print("[researchteam] Codex: --no-codex; Codex surface left unchanged (.codex, .agents/skills).")
        return
    _refresh_codex(root, dry_run=dry_run)


def _refresh_codex(root: Path, dry_run: bool) -> None:
    """Re-render the Codex surface after a render, if the instance carries one.

    Codex is orchestrator-only in every repository (release policy section 5). Under
    ``write_policy: orchestrator-only`` covering codex, it is rendered natively from the brief, so
    agentteams applies the narrowing (read-only agents, proposals, role gate). Otherwise nothing runs:
    agentteams #210 refuses to project the canonical team's narrow-grant agents onto Codex outside its
    role gate, and the cooperative opt-in (``--interop-allow-cooperative``) is not part of 1.0. A dry
    run reports that and returns; a real run exits non-zero, projecting nothing. Under the switch,
    skills are projected too (``.claude/skills`` -> ``.agents/skills``): ``--interop-skills-only``
    returns before #210's check.
    """
    if not (root / ".codex" / "agents").is_dir():
        return
    from ._drift import write_policy_frameworks
    if "codex" not in write_policy_frameworks(root):
        if dry_run:
            print(_CODEX_REFUSED + "\n[researchteam] (dry-run) a real run exits non-zero here.")
            return
        sys.exit(_CODEX_REFUSED)
    print("[researchteam] Codex: write_policy: orchestrator-only covers codex; rendering it natively "
          "from the brief.")
    _run_agentteams(root, yes=True, dry_run=dry_run, overwrite=False, framework="codex")
    _project_codex_skills(root, dry_run)
    if not dry_run:
        _warn_codex_leftovers(root)


def _warn_codex_leftovers(root: Path) -> list[str]:
    """Name the ``.codex/agents/*.toml`` files the native render did not generate; delete nothing.

    The pre-#210 interop projection wrote one agent file per canonical agent. The native render
    generates its own roster, and agentteams never rewrites a file it did not generate, so a projected
    agent the native team no longer has (``tool-pandoc``, now a skill) stays behind un-narrowed, with
    its old write sandbox, and fails the write-policy audit. Removing one is the operator's call.
    """
    agents = root / ".codex" / "agents"
    try:
        log = json.loads((agents / "references" / "build-log.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(log, dict) or log.get("origin") == "interop":
        return []  # still the projection's record: nothing to compare against yet
    # Part of the team: a file agentteams hashed, or an agent on its roster. A researchteam-managed agent
    # such as interpretation-advisor is on the roster without being in file_hashes.
    generated = {Path(k).name for k in (log.get("file_hashes") or {})}
    generated |= {f"{slug}.toml" for slug in (log.get("agent_slug_list") or []) if isinstance(slug, str)}
    leftovers = sorted(p.name for p in agents.glob("*.toml") if p.name not in generated)
    if leftovers:
        print("[researchteam] Codex: WARNING: .codex/agents holds agent file(s) the native render did not "
              f"generate: {', '.join(leftovers)}. They are not narrowed under orchestrator-only and fail "
              "agentteams' write-policy audit. Review, then remove them (git rm .codex/agents/<file>) or "
              "narrow them with agentteams.write_policy.apply.", file=sys.stderr)
    return leftovers


def _project_codex_skills(root: Path, dry_run: bool) -> None:
    """Project Claude skills into Codex (``.agents/skills``); skills carry no dispatch or write grant."""
    if not (root / ".claude" / "skills").is_dir():
        return
    exe = _preflight_agentteams()
    cmd = [exe, "--interop-from", ".claude/agents", "--interop-source-framework", "claude", "--framework", "codex",
           "--interop-skills-only", "--output", ".", "--overwrite", "--yes"] + (["--dry-run"] if dry_run else [])
    if subprocess.run(cmd, cwd=str(root)).returncode != 0:
        print("[researchteam] Codex skills projection FAILED; .agents/skills is not current.", file=sys.stderr)


def _run_materialize_body(
    root: Path,
    yes: bool,
    dry_run: bool,
    copilot_only: bool = False,
    adopt_orphans: bool = False,
    codex: bool = True,
    discard_user_regions: bool = False,
) -> None:
    """Re-render a derived instance from its (edited) brief.json — RT-1/RT-2 cleared re-render.

    ``update`` intentionally cannot re-brand an instance whose domain/identity changed, because it
    runs ``agentteams --merge --shrink-policy preserve`` (enriched bodies are protected). This is
    the distinct, explicit path that DOES replace them: it runs the destructive ``--overwrite``
    agentteams pass, then re-personalizes the layer-2 identity files (README.md / CLAUDE.md) from
    the current brief. Use it after materially changing brief.json (e.g. a new project domain).

    Every native surface the instance carries (``.claude/agents``, ``.goose/recipes``) is
    re-rendered too, from the SAME reconciled descriptor, so all surfaces share one roster.
    Rendering only copilot-vscode left the other surfaces on the scaffold's identity and let
    their rosters drift. ``copilot_only`` restores the old single-surface behaviour.

    ``adopt_orphans`` passes ``--adopt-orphans`` to every surface's render, so bespoke agents
    (files with no agentteams template) stay in the orchestrator roster. When the instance
    carries a Codex surface (``.codex/agents``), Codex is refreshed after the renders (``_refresh_codex``:
    native and orchestrator-only, or refused) unless ``codex`` is False.

    The overwrite carries every user-editable ``## Project-Specific Notes`` / ``## Project-Specific
    Rules`` region into the new files (agentteams P5a), so an agentteams without P5a is refused before
    anything runs. ``discard_user_regions`` passes ``--discard-user-regions`` to drop them instead.
    """
    from ._personalize import is_upstream, run_personalize

    if not layer1_enabled(root):
        sys.exit("[researchteam] materialize re-renders the agent team, but .researchteam declares "
                 "layer1 = off for this repository. Remove that line first if you mean it.")
    if is_upstream(root):
        sys.exit(
            "[researchteam] Refusing to materialize the UPSTREAM repository "
            "(.researchteam has is_upstream = true). Run this in a derived instance."
        )
    if _brief_has_placeholder(root):
        # _run_agentteams would also refuse, but fail early with the same actionable message.
        sys.exit(
            f"[researchteam] brief.json still contains the placeholder '{BRIEF_PLACEHOLDER}'. "
            "Edit it to describe your project before materializing."
        )

    # Fail before the prompt: the agentteams that will run must be reviewed code (provenance) and must
    # carry user-editable regions across --overwrite (P5a).
    _require_p5a(_preflight_agentteams())

    print(
        "[researchteam] materialize: this REPLACES generated agent bodies with a fresh render "
        "from brief.json (destructive to enriched fenced content)."
    )
    if not dry_run and not yes:
        answer = input("Proceed with the overwrite re-render? [y/N] ").strip().lower()
        if answer != "y":
            print("[researchteam] Aborted; nothing changed.")
            return

    # Layer-1: overwrite re-render (+ RT-5 write-back happens inside _run_agentteams on success).
    _run_agentteams(root, yes=yes, dry_run=dry_run, overwrite=True, adopt_orphans=adopt_orphans,
                    discard_user_regions=discard_user_regions)
    if not copilot_only:
        _render_native_surfaces(root, yes=yes, dry_run=dry_run, overwrite=True,
                                adopt_orphans=adopt_orphans, discard_user_regions=discard_user_regions,
                                label="materialize")
    if codex:
        _refresh_codex(root, dry_run=dry_run)

    # Layer-2 identity: re-render README/CLAUDE from the now-current brief. Files generated at init
    # and untouched since are refreshed in place; a hand-diverged file is left alone (see
    # run_personalize's content-hash guard) unless the operator passes force.
    if not dry_run:
        run_personalize(root, force=False, quiet=False)
    else:
        print("[researchteam] (dry-run) would re-personalize README.md / CLAUDE.md from brief.json.")
