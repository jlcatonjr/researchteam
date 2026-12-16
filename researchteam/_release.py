"""Release-line pins: verify a signed release tag and find the newest one on a release line.

A repository is *release-locked* when its ``toolchain.lock`` records a tag beside a pin::

    agentteams=jlcatonjr/agentteams@<peeled 40-hex sha>
    agentteams.tag=v1.0.0-rc.10

The ``name=owner/repo@sha`` lines keep their old format, so older readers still parse the lock. A
release-locked pin only moves to a newer tag on the same ``vX.Y`` line, and only after that tag
verifies (shared release policy §2-§4):

1. it is an annotated tag;
2. ``git tag -v`` passes against the operator's ``allowed_signers`` under neutralised repository
   config;
3. the signing key's fingerprint is a release key named here, not just any "Good signature";
4. the verified tag object equals the one the remote advertises.

The pin is then the tag's peeled commit. Stdlib only; ``scripts/check_toolchain.py`` imports it.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile

# Operator release keys (agentteams SECURITY.md "Release signers"), from v1.0.0-rc.9 onward.
RELEASE_KEY_FINGERPRINTS = frozenset({"SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM"})
# Lives outside every write root; agents may read it, never write it. An operator-run CI job may point
# AGENTTEAMS_ALLOWED_SIGNERS at a copy it provisions from a repository secret.
DEFAULT_ALLOWED_SIGNERS = os.path.join("~", ".config", "agentteams", "allowed_signers")
TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)(?:-rc\.(\d+))?$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
# Read from `git tag -v` STDERR only, whole line: stdout carries the tag message, which the tagger controls.
_GOOD_SIG = re.compile(r'^Good "git" signature for \S+ with \S+ key (SHA256:[A-Za-z0-9+/=]+)$', re.M)
# Never let a checkout-configured hook, monitor or signing program run while verifying.
_NEUTRAL = ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-c", "gpg.format=ssh",
            "-c", "gpg.ssh.program=ssh-keygen"]


class ReleaseError(RuntimeError):
    """A tag that is not a verified release, or a release line that cannot be read."""


def tag_key(tag: str) -> tuple[int, int, int, int, int]:
    """Sort key: patch order, and a final release after every RC of the same version."""
    m = TAG_RE.match(tag)
    if not m:
        raise ReleaseError(f"{tag!r} is not a release tag (vX.Y.Z or vX.Y.Z-rc.N)")
    major, minor, patch, rc = m.groups()
    return int(major), int(minor), int(patch), 0 if rc else 1, int(rc or 0)


def release_line(tag: str) -> str:
    """``v1.0`` for ``v1.0.3`` or ``v1.0.0-rc.10``."""
    major, minor = tag_key(tag)[:2]
    return f"v{major}.{minor}"


def allowed_signers_path() -> str:
    return os.path.expanduser(os.environ.get("AGENTTEAMS_ALLOWED_SIGNERS") or DEFAULT_ALLOWED_SIGNERS)


def _git(args: list[str], cwd: str | None = None, timeout: int = 60) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    # No user or system config either: a url.*.insteadOf there would redirect fetch and ls-remote alike.
    env.update(GIT_TERMINAL_PROMPT="0", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    try:
        return subprocess.run(["git", *_NEUTRAL, *args], cwd=cwd, capture_output=True, text=True,
                              timeout=timeout, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReleaseError(f"git {args[0]} failed: {exc}") from exc


def release_signers(path: str, dest: str) -> int:
    """Copy into ``dest`` only the ``allowed_signers`` lines whose key is a release key; return the count.

    The file the environment names is then never trusted beyond the pinned fingerprints.
    """
    kept = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key = re.search(r"((?:ssh|ecdsa|sk)-[\w@.-]+\s+[A-Za-z0-9+/=]+)", line)
            if not key:
                continue
            try:
                r = subprocess.run(["ssh-keygen", "-lf", "-"], input=key.group(1) + "\n", capture_output=True,
                                   text=True, timeout=10)
            except (OSError, subprocess.TimeoutExpired):
                continue
            fields = r.stdout.split()
            if r.returncode == 0 and len(fields) > 1 and fields[1] in RELEASE_KEY_FINGERPRINTS:
                kept.append(line if line.endswith("\n") else line + "\n")
    with open(dest, "w", encoding="utf-8") as f:
        f.writelines(kept)
    return len(kept)


def _advertised_tags(repo: str) -> dict[str, str]:
    """{tag name: object} as ``ls-remote`` lists them; ``<tag>^{}`` is an annotated tag's peeled commit."""
    r = _git(["ls-remote", "--tags", f"https://github.com/{repo}", "refs/tags/v*"])
    if r.returncode != 0:
        raise ReleaseError(f"cannot list tags of {repo}: {r.stderr.strip() or r.returncode}")
    tags = {}
    for line in r.stdout.splitlines():
        obj, _, ref = line.partition("\t")
        tags[ref.removeprefix("refs/tags/")] = obj
    return tags


def remote_tags(repo: str) -> dict[str, str]:
    """{tag name: advertised tag object} for the release tags on ``https://github.com/<repo>``."""
    return {name: obj for name, obj in _advertised_tags(repo).items() if TAG_RE.match(name)}


def remote_release_commits(repo: str) -> dict[str, str]:
    """{tag name: peeled commit} for the annotated release tags on ``https://github.com/<repo>``.

    A lightweight tag has no peeled entry and is left out: a release tag is annotated. Signatures are not
    checked (``verify_tag`` does that), so use this to compare with releases, not to choose one to install.
    """
    tags = _advertised_tags(repo)
    return {name: tags[f"{name}^{{}}"] for name in tags
            if TAG_RE.match(name) and _SHA.match(tags.get(f"{name}^{{}}", ""))}


def is_prerelease(tag: str) -> bool:
    """True for a release candidate (``vX.Y.Z-rc.N``), False for a final release (``vX.Y.Z``)."""
    return tag_key(tag)[3] == 0


def newest_on_line(repo: str, current: str, include_prerelease: bool | None = None) -> str | None:
    """The newest release tag on ``current``'s line that is newer than ``current``, else None.

    From a final release, only final releases are candidates: adopting a release candidate takes a recorded
    ``@security`` clearance (the latest-stable rule), never an automatic move. So a ``v1.1.0`` lock is not
    offered ``v1.1.1-rc.1``. From a release candidate, newer candidates and finals stay eligible, and a newer
    final always wins over a candidate (``v1.1.0-rc.16`` moves to ``v1.1.0``, not ``v1.1.1-rc.1``).
    ``include_prerelease=True`` opts a final release in to candidates; ``False`` excludes them from any lock.
    """
    line, floor = release_line(current), tag_key(current)
    if include_prerelease is None:
        include_prerelease = is_prerelease(current)
    newer = [t for t in remote_tags(repo)
             if release_line(t) == line and tag_key(t) > floor and (include_prerelease or not is_prerelease(t))]
    finals = [t for t in newer if not is_prerelease(t)]
    pool = finals or newer   # latest-stable rule: a newer final wins over any candidate
    return max(pool, key=tag_key) if pool else None


def verify_tag(repo: str, tag: str) -> tuple[str, str]:
    """(tag object, peeled commit) of a verified signed release tag; raises ReleaseError otherwise."""
    tag_key(tag)  # a release tag name, or raise
    signers = allowed_signers_path()
    if not os.path.isfile(signers):
        raise ReleaseError(f"no allowed_signers file at {signers}; the operator installs it "
                           "(see agentteams SECURITY.md \"Release signers\")")
    advertised = remote_tags(repo).get(tag)
    if not advertised:
        raise ReleaseError(f"{repo} does not advertise tag {tag}")
    with tempfile.TemporaryDirectory(prefix="rt-release-") as tmp:
        r = _git(["init", "--bare", "-q", tmp])
        if r.returncode != 0:
            raise ReleaseError(f"cannot create a temporary repository for {tag}: {r.stderr.strip() or r.returncode}")
        # Only the tag object and the commit it names are needed: the signature is over the tag object, and
        # no check below reads a tree or a file. A full fetch pulls the repository's whole history and timed
        # out on slow links. The second attempt covers a git or a server that refuses object filters.
        for shallow in (["--depth=1", "--filter=tree:0"], ["--depth=1"]):
            r = _git(["-C", tmp, "fetch", "--no-tags", "-q", *shallow, f"https://github.com/{repo}",
                      f"refs/tags/{tag}:refs/tags/{tag}"], timeout=300)
            if r.returncode == 0:
                break
        else:
            raise ReleaseError(f"cannot fetch {repo} {tag}: {r.stderr.strip() or r.returncode}")
        r = _git(["-C", tmp, "rev-parse", f"refs/tags/{tag}"])
        obj = r.stdout.strip()
        if r.returncode != 0 or not _SHA.match(obj):
            raise ReleaseError(f"cannot resolve the fetched tag {tag}")
        kind = _git(["-C", tmp, "cat-file", "-t", obj])
        if kind.returncode != 0:
            raise ReleaseError(f"cannot read the fetched tag object of {tag}")
        if kind.stdout.strip() != "tag":
            raise ReleaseError(f"{tag} is a lightweight tag; a release tag is annotated and signed")
        if obj != advertised:
            raise ReleaseError(f"{tag}: fetched tag object {obj[:12]} differs from advertised {advertised[:12]}")
        trusted = os.path.join(tmp, "release_signers")
        if not release_signers(signers, trusted):
            raise ReleaseError(f"{signers} holds no release key ({', '.join(sorted(RELEASE_KEY_FINGERPRINTS))})")
        r = _git(["-c", f"gpg.ssh.allowedSignersFile={trusted}", "-C", tmp, "tag", "-v", tag])
        good = _GOOD_SIG.findall(r.stderr)
        if r.returncode != 0 or not good:
            raise ReleaseError(f"{tag}: signature does not verify against the release keys in {signers}")
        if any(fp not in RELEASE_KEY_FINGERPRINTS for fp in good):
            raise ReleaseError(f"{tag}: signed by a key that is not a release key")
        peeled = _git(["-C", tmp, "rev-parse", f"refs/tags/{tag}^{{commit}}"]).stdout.strip()
    if not _SHA.match(peeled):
        raise ReleaseError(f"{tag}: cannot peel to a commit")
    return obj, peeled


def read_lock_pin(root: "os.PathLike[str] | str", name: str) -> tuple[str, str, str | None] | None:
    """(owner/repo, sha, tag or None) for ``name`` in ``<root>/toolchain.lock``, or None."""
    path = os.path.join(str(root), "toolchain.lock")
    try:
        with open(path, encoding="utf-8") as f:
            lines = [ln.strip() for ln in f]
    except OSError:
        return None
    pin = tag = None
    for line in lines:
        if line.startswith(f"{name}=") and "@" in line:
            repo, _, sha = line.split("=", 1)[1].partition("@")
            pin = (repo.strip(), sha.strip())
        elif line.startswith(f"{name}.tag="):
            tag = line.split("=", 1)[1].strip()
    return (*pin, tag) if pin else None


def locked_layer2_ref(root, upstream_repo: str) -> tuple[str, str] | None:
    """(peeled sha, tag) to sync Layer 2 from when the lock release-locks researchteam, else None.

    Raises ReleaseError when the lock names a tag that does not verify, names another repository, or
    names a commit that is not the tag's peeled commit. The caller fails closed.
    """
    pin = read_lock_pin(root, "researchteam")
    if not pin or pin[2] is None:
        return None
    repo, sha, tag = pin
    if repo != upstream_repo:
        raise ReleaseError(f"toolchain.lock pins researchteam to {repo}, not {upstream_repo}")
    _, peeled = verify_tag(repo, tag)
    if peeled != sha:
        raise ReleaseError(f"toolchain.lock pins researchteam {sha[:7]}, but {tag} is {peeled[:7]}")
    return peeled, tag
