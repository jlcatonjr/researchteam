#!/usr/bin/env bash
# Cut release/1.5 at a reviewed main commit and sign researchteam v1.5.0 there with the release key.
# First release of the 1.5 line: pins agentteams v1.5.3 (PR #331). Written from 2026-W48/operator/29-cut-v1.3.0-rc.1.sh
# (creates the line; the 1.4.0 precedent likewise cut release/1.4 at the release-prep merge commit, v1.4.0, without a
# candidate) with the row-clearance and all-surface HALT checks of 2026-W48/operator/35-cut-v1.3.1.sh, the latest
# archived cut script. Different here, at the request of the session that prepared it (2026-12-13):
#   - no y/N prompts: running the script is the operator's go for v1.5.0 and for creating release/1.5; the only
#     input asked for is whatever ssh-keygen needs to sign (passphrase or agent confirmation);
#   - the GitHub release is not created here; the command is printed at the end;
#   - common.sh is inlined, so the file stands alone.
# Plan: plans/2026-W50/researchteam-release-1.5.plan.md. Policy: docs/release-policy.md, "The 1.5 line" and "Tags".
# OPERATOR ONLY, plain Terminal, from any directory:
#   /bin/bash ~/githubrepositories/researchteam/tmp/by-week/2026-W50/tag-researchteam-release-1.5.sh <prep PR number> <40-hex reviewed PR head> <40-hex merge commit on main>
# Every run writes its own log under logs/ beside this file. It pushes release/1.5 (create-only) and then the tag,
# as the precedent does.
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin

REPO="jlcatonjr/researchteam"
AT_REPO_URL="https://github.com/jlcatonjr/agentteams"
MAIN="<researchteam checkout>"
RELEASE_FP="SHA256:IPdnLwlFdHNhr7QGKVWU40BOKyYzv2u8qxP/qxnzTNM"   # agentteams SECURITY.md "Release signers"
RELEASE_PUB="<release-public-key-file>"
ALLOWED_SIGNERS="$HOME/.config/agentteams/allowed_signers"
AGENTTEAMS_BIN="<signer>"   # root-owned agentteams 1.3.2 install
SIGNER_VERSION="1.3.2"

say()  { printf '\n\033[1m== %s\033[0m\n' "$*"; }
die()  { printf '\033[31mERROR:\033[0m %s\n' "$*" >&2; exit 1; }
refuse_agent() {
  [ -z "${CLAUDECODE:-}${CLAUDE_CODE_ENTRYPOINT:-}${CLAUDE_CODE_SSE_PORT:-}${CODEX_SANDBOX:-}" ] || die "run this in your own terminal, not inside an agent session"
  [ "${TERM_PROGRAM:-}" != vscode ] || die "run this in a plain Terminal window, not an editor's terminal"
  [ -t 0 ] || die "run this interactively (a terminal is required for the signing tool)"
}
ngit() { GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 git -c core.hooksPath=/dev/null -c core.fsmonitor=false "$@"; }
run_log() {
  local here dir; here="$(cd "$(dirname "$0")" && pwd)"; dir="$here/logs"
  ngit -C "$here" check-ignore -q "$dir" || die "run the copy under the ignored tmp/: $dir is not an ignored path"
  mkdir -p "$dir"
  RUN_LOG="$dir/$1.$(date -u +%Y%m%dT%H%M%SZ).$$.log"
  [ ! -e "$RUN_LOG" ] || die "$RUN_LOG already exists"
  exec > >(tee -a "$RUN_LOG") 2>&1
  printf 'run log: %s\n' "$RUN_LOG"
}
verify_tag() {
  local dir="$1" tag="$2" err
  [ -f "$ALLOWED_SIGNERS" ] || die "missing $ALLOWED_SIGNERS"
  [ "$(ngit -C "$dir" cat-file -t "refs/tags/$tag")" = tag ] || die "$tag is not an annotated tag"
  err="$(ngit -C "$dir" -c gpg.format=ssh -c gpg.ssh.program=/usr/bin/ssh-keygen \
        -c gpg.ssh.allowedSignersFile="$ALLOWED_SIGNERS" tag -v "$tag" 2>&1 >/dev/null)" \
    || die "$tag: signature does not verify: $err"
  printf '%s\n' "$err" | grep -qF "Good \"git\" signature" || die "$tag: no good signature"
  printf '%s\n' "$err" | grep -qF "with RSA key $RELEASE_FP" || die "$tag: not signed by the release key $RELEASE_FP"
}

refuse_agent
run_log tag-v1.5.0
TAG="v1.5.0"; AT_TAG="v1.5.3"; LINE="release/1.5"
AT_OBJ_EXPECTED="42821025f83078a1ebc842a8911c78f067b26292"   # docs/release-policy.md, "The 1.5 line"
AT_PEELED_EXPECTED="d616ea9ef8146d5aa69fa8fa531025316baa041c"
PREP_PR="${1:?usage: $0 <prep PR number> <40-hex reviewed PR head> <40-hex merge commit on main>}"
PR_HEAD="${2:?usage: $0 <prep PR number> <40-hex reviewed PR head> <40-hex merge commit on main>}"
SHA="${3:?usage: $0 <prep PR number> <40-hex reviewed PR head> <40-hex merge commit on main>}"
[[ "$PREP_PR" =~ ^[1-9][0-9]*$ ]] || die "the PR number is not a number"
[[ "$PR_HEAD" =~ ^[0-9a-f]{40}$ ]] || die "the reviewed head must be a full 40-hex SHA"
[[ "$SHA" =~ ^[0-9a-f]{40}$ ]] || die "the commit must be a full 40-hex SHA"
ROWS=(release-line-agentteams-1.5)

fp="$(/usr/bin/ssh-keygen -lf "$RELEASE_PUB" | awk '{print $2}')" || die "cannot read the release key file"
[ "$fp" = "$RELEASE_FP" ] || die "$RELEASE_PUB is $fp, not the release key $RELEASE_FP"
RT_URL="https://github.com/$REPO"
cd "$MAIN"
GH_LOGIN="jlcatonjr"
EMAIL="12754578+jlcatonjr@users.noreply.github.com"
NAME="$(git config user.name)"
[ -n "$NAME" ] || die "set git user.name in $MAIN first"
[ "$(gh api "users/$GH_LOGIN" -q .id)" = "${EMAIL%%+*}" ] || die "the no-reply address does not carry the account id of $GH_LOGIN"
SIGNING_KEYS="$(gh api "users/$GH_LOGIN/ssh_signing_keys" -q '.[].key')" || die "cannot list the signing keys of $GH_LOGIN"
registered=0
while IFS= read -r key; do
  if [ -n "$key" ] && [ "$(printf '%s\n' "$key" | /usr/bin/ssh-keygen -lf - | awk '{print $2}')" = "$RELEASE_FP" ]; then registered=1; fi
done <<EOF_KEYS
$SIGNING_KEYS
EOF_KEYS
[ "$registered" = 1 ] || die "the release key $RELEASE_FP is not a signing key on $GH_LOGIN"

[[ -x "$AGENTTEAMS_BIN" && "$(/usr/bin/stat -f %Su "$AGENTTEAMS_BIN")" == root ]] || die "no root-owned agentteams at $AGENTTEAMS_BIN"
SIGNER_PY="${AGENTTEAMS_BIN%/agentteams}/python"
[[ -x "$SIGNER_PY" ]] || die "no python beside the root-owned agentteams"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/empty"
got_version="$(cd "$TMP/empty" && "$SIGNER_PY" -I -P -c 'from importlib.metadata import version; print(version("agentteams"))')" || die "cannot read the root-owned install's version"
[ "$got_version" = "$SIGNER_VERSION" ] || die "the root-owned install is agentteams $got_version, not the expected $SIGNER_VERSION"

ngit fetch --quiet --tags "$RT_URL" "+refs/heads/main:refs/remotes/origin/main" || die "cannot fetch main and the tags"
ngit merge-base --is-ancestor "$SHA" refs/remotes/origin/main || die "$SHA is not on origin/main"
[ "$(gh pr view "$PREP_PR" -R "$REPO" --json state,headRefOid,baseRefName -q '"\(.state) \(.headRefOid) \(.baseRefName)"')" = "MERGED $PR_HEAD main" ] || die "PR #$PREP_PR is not merged into main at the reviewed head $PR_HEAD"
PR_MERGE="$(gh pr view "$PREP_PR" -R "$REPO" --json mergeCommit -q .mergeCommit.oid)" || die "cannot read the merge commit of PR #$PREP_PR"
[ "$SHA" = "$PR_MERGE" ] || die "$SHA is not the merge commit of PR #$PREP_PR (${PR_MERGE:-none})"
for check in "tests (3.10)" "tests (3.13)"; do
  got="$(gh api "repos/$REPO/commits/$SHA/check-runs" --paginate -q ".check_runs[] | select(.name == \"$check\" and .app.slug == \"github-actions\") | .conclusion" | sort -u | tr '\n' ' ')"
  [ "$got" = "success " ] || die "check '$check' on $SHA is '${got:-absent}', not success"
done

# The base: main after the agentteams 1.5 pin merged (PR #331). The cut commit contains it and differs from it only
# in release files and records, with CLAUDE.md and its scaffold template limited to one changed line each (the
# install example). If more work is to ship in 1.5.0, the session moves BASE to the reviewed main commit first.
BASE="f39c26eed5e45997015695c558a4dbc2e82e5716"
ngit merge-base --is-ancestor "$BASE" "$SHA" || die "$SHA does not contain the base $BASE"
SINCE_BASE="$(ngit diff --no-renames --name-only "$BASE" "$SHA")" || die "cannot list the changes since the base"
[ -n "$SINCE_BASE" ] || die "$SHA changes nothing since the base (the release files are missing)"
EXTRA="$(printf '%s\n' "$SINCE_BASE" | grep -vxE 'CHANGELOG\.md|CLAUDE\.md|README\.md|docs/CONTRIBUTING\.md|docs/researchteam-framework\.md|researchteam/scaffold/CLAUDE\.template\.md|docs/release/.*|(docs_src|references/plans|plans|workSummaries)/.*' || true)"
[ -z "$EXTRA" ] || die "changes since the base outside release files and records: $(printf '%s' "$EXTRA" | tr '\n' ' ')"
for f in CLAUDE.md researchteam/scaffold/CLAUDE.template.md; do
  n="$(ngit diff --no-renames --numstat "$BASE" "$SHA" -- "$f" | awk '{print $1" "$2}')"
  [ -z "$n" ] || [ "$n" = "1 1" ] || die "$f changes more than one line since the base ($n)"
  ngit show "$SHA:$f" | grep -xF '# a release instead of main: append the signed tag, e.g. ...researchteam.git@v1.5.0' >/dev/null \
    || die "$f at $SHA does not carry the install example naming v1.5.0"
done

PREV="v1.4.2"; PREV_OBJ="6bbef1d662be8d7c9fe6c3bf6ce022421f2b615d"   # read from the remote on 2026-12-13
[ "$(ngit rev-parse "refs/tags/$PREV")" = "$PREV_OBJ" ] || die "local $PREV is not tag object $PREV_OBJ"
[ "$(ngit ls-remote "$RT_URL" "refs/tags/$PREV" | cut -f1)" = "$PREV_OBJ" ] || die "remote $PREV is not tag object $PREV_OBJ"
verify_tag "$MAIN" "$PREV"
ngit merge-base --is-ancestor "refs/tags/$PREV^{commit}" "$SHA" || die "$SHA does not contain $PREV"

# The agentteams pin: v1.5.3 verified HERE (signature, recorded and remote object), in the lock, both extras, the
# autosync ref and the core manifest.
ngit init -q "$TMP/at"
ngit -C "$TMP/at" fetch -q --no-tags "$AT_REPO_URL" "refs/tags/$AT_TAG:refs/tags/$AT_TAG" || die "agentteams $AT_TAG is not tagged"
verify_tag "$TMP/at" "$AT_TAG"
AT_OBJ="$(ngit -C "$TMP/at" rev-parse "refs/tags/$AT_TAG")"
AT_PEELED="$(ngit -C "$TMP/at" rev-parse "refs/tags/$AT_TAG^{commit}")"
[ "$AT_OBJ" = "$AT_OBJ_EXPECTED" ] || die "agentteams $AT_TAG is tag object $AT_OBJ, not the recorded $AT_OBJ_EXPECTED"
[ "$AT_PEELED" = "$AT_PEELED_EXPECTED" ] || die "agentteams $AT_TAG peels to $AT_PEELED, not the recorded $AT_PEELED_EXPECTED"
[ "$(ngit ls-remote "$AT_REPO_URL" "refs/tags/$AT_TAG" | cut -f1)" = "$AT_OBJ" ] || die "remote $AT_TAG object differs from the verified one"
ngit show "$SHA:toolchain.lock" | grep -x "agentteams=jlcatonjr/agentteams@$AT_PEELED" >/dev/null || die "lock at $SHA is not pinned to $AT_TAG ($AT_PEELED)"
ngit show "$SHA:toolchain.lock" | grep -x "agentteams.tag=$AT_TAG" >/dev/null || die "lock at $SHA is not release-locked at $AT_TAG"
[ "$(ngit show "$SHA:pyproject.toml" | grep -c "jlcatonjr/agentteams@$AT_PEELED")" = 2 ] || die "the update/research extras at $SHA do not both pin $AT_PEELED"
[ "$(ngit show "$SHA:.github/agentteams-autosync-ref")" = "$AT_PEELED" ] || die "the autosync ref at $SHA is not $AT_PEELED"
ngit show "$SHA:scripts/term-index-core/PINNED.json" | grep -F "\"commit\": \"$AT_PEELED\"" >/dev/null || die "the core manifest at $SHA does not name the lock's commit $AT_PEELED"
ngit cat-file -e "$SHA:.agentteams/toolchain-group.json" || die "no .agentteams/toolchain-group.json at $SHA"
ngit show "$SHA:CHANGELOG.md" | grep -xF '## 1.5.0 (tag `v1.5.0`, on `release/1.5`)' >/dev/null || die "no '## 1.5.0' CHANGELOG entry at $SHA"
NOTES_PATH="docs/release/release-notes-v1.5.0.md"
ngit cat-file -e "$SHA:$NOTES_PATH" || die "no $NOTES_PATH at $SHA"

ngit worktree add -q --detach "$TMP/rt" "$SHA" || die "cannot check out $SHA for the checks"
trap 'ngit worktree remove --force "$TMP/rt" 2>/dev/null; rm -rf "$TMP"' EXIT
( cd "$TMP/rt" && "$AGENTTEAMS_BIN" --verify-toolchain-pin toolchain.lock --allowed-signers "$ALLOWED_SIGNERS" \
    --output .github/agents --description brief.json ) || die "the toolchain-group pin does not verify at $SHA (must exit 0)"
for a in "${ROWS[@]}"; do
  ( cd "$TMP/empty" && "$SIGNER_PY" -I -P - "$TMP/rt/.github/agents" "$a" ) <<'PY' || die "$a does not clear at $SHA; nothing was pushed or signed"
import sys
from pathlib import Path
from agentteams.cli.security_gate import check_clearance
ok, why = check_clearance(Path(sys.argv[1]), action=sys.argv[2], consume=False) if "consume" in check_clearance.__code__.co_varnames else check_clearance(Path(sys.argv[1]), action=sys.argv[2])
print(f"  {sys.argv[2]}: {'clears' if ok else 'REFUSED: ' + str(why)[:200]}")
sys.exit(0 if ok else 1)
PY
done
# Every surface's decisions log: no unretracted HALT, and no pending condition in a row added since the previous
# release (older pending rows are reported, not refused; operator ruling 2026-11-24).
SURFACES=0
for surface in .github/agents .claude/agents .codex/agents .goose/recipes; do
  ngit cat-file -e "$SHA:$surface/references/security-decisions.log.csv" 2>/dev/null || continue
  SURFACES=$((SURFACES + 1))
  ngit show "$SHA:$surface/references/security-decisions.log.csv" > "$TMP/log.now.csv" || die "cannot read the decisions log of $surface at $SHA"
  ngit show "refs/tags/$PREV^{commit}:$surface/references/security-decisions.log.csv" > "$TMP/log.prev.csv" 2>/dev/null || : > "$TMP/log.prev.csv"
  ( cd "$TMP/empty" && "$SIGNER_PY" -I -P - "$TMP/log.prev.csv" "$TMP/log.now.csv" "$surface" ) <<'PY' || die "the decisions log of $surface at $SHA has an unretracted HALT or a new pending condition; nothing was pushed or signed"
import csv, sys
def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
def key(r):
    return ((r.get("timestamp") or "").strip(), (r.get("action_reviewed") or "").strip(), (r.get("verdict") or "").strip())
prev, now = rows(sys.argv[1]), rows(sys.argv[2])
old = {key(r) for r in prev}
bad = 0
for i, r in enumerate(now):
    verdict, action = (r.get("verdict") or "").strip().upper(), (r.get("action_reviewed") or "").strip()
    if verdict == "HALT":
        retracted = any((n.get("verdict") or "").strip().upper() == "HALT-RETRACTED"
                        and (n.get("action_reviewed") or "").strip() == action for n in now[i + 1:])
        if not retracted:
            print(f"  HALT stands: {action}"); bad += 1
    if (r.get("conditions_verified") or "").strip().lower() == "pending":
        if key(r) in old:
            print(f"  reported, not refused (older than the previous release): pending condition on {action}")
        else:
            print(f"  PENDING condition on a row added since the previous release: {action}"); bad += 1
print(f"  decisions log of {sys.argv[3]}: {len(now)} rows; {bad} blocking")
sys.exit(1 if bad else 0)
PY
done
[ "$SURFACES" -ge 1 ] || die "no decisions log was scanned"
( cd "$TMP/empty" && AGENTTEAMS_ALLOWED_SIGNERS="$ALLOWED_SIGNERS" "$SIGNER_PY" -I -B -c 'import sys, runpy
sys.path.insert(0, sys.argv[1]); sys.argv = ["researchteam._term_core_upstream", "--root", sys.argv[1]]
runpy.run_module("researchteam._term_core_upstream", run_name="__main__")' "$TMP/rt" ) || die "the copied term-index core does not equal the signed agentteams tag at $SHA; nothing was pushed or signed"

ngit rev-parse -q --verify "refs/tags/$TAG" >/dev/null && die "$TAG already exists; tags are immutable. If an earlier run signed it here but did not push it, stop and tell the researchteam session; do not delete it yourself"
remote_tag="$(ngit ls-remote "$RT_URL" "refs/tags/$TAG")" || die "cannot list the remote's tags; nothing was pushed or signed"
[ -z "$remote_tag" ] || die "$TAG already exists on the remote; tags are immutable"
existing="$(ngit ls-remote "$RT_URL" "refs/heads/$LINE" | cut -f1)" || die "cannot read $LINE on the remote; nothing was pushed or signed"
[ -z "$existing" ] || [ "$existing" = "$SHA" ] || die "$LINE already exists at $existing, not $SHA"

say "$LINE and $TAG at $SHA (pins agentteams $AT_TAG ${AT_PEELED:0:12})"
ngit log -1 --format='  %h %s' "$SHA"
echo "  Paths that differ from the base ${BASE:0:12}:"; printf '%s\n' "$SINCE_BASE" | sed 's/^/    /'
# Create-only push: the empty lease means the branch must not exist.
[ "$existing" = "$SHA" ] || git -c core.hooksPath=/dev/null push --quiet --force-with-lease="refs/heads/$LINE:" "$RT_URL" "$SHA:refs/heads/$LINE"
[ "$(ngit ls-remote "$RT_URL" "refs/heads/$LINE" | cut -f1)" = "$SHA" ] || die "remote $LINE is not at $SHA after the push; nothing was signed"
ngit -c user.name="$NAME" -c user.email="$EMAIL" -c gpg.format=ssh -c gpg.ssh.program=/usr/bin/ssh-keygen \
  -c user.signingkey="$RELEASE_PUB" tag -s "$TAG" "$SHA" -m "researchteam 1.5.0 — first release of the 1.5 line (release/1.5): agentteams 1.5.3

Pins agentteams $AT_TAG ($AT_PEELED). See CHANGELOG.md and docs/release-policy.md."
verify_tag "$MAIN" "$TAG"
[ "$(ngit describe --tags --match 'v[0-9]*' --exact-match "$SHA")" = "$TAG" ] || die "git describe does not name $TAG at $SHA"
OBJ="$(ngit rev-parse "refs/tags/$TAG")"; PEELED="$(ngit rev-parse "refs/tags/$TAG^{commit}")"
[ "$PEELED" = "$SHA" ] || die "peeled $PEELED != $SHA"
git -c core.hooksPath=/dev/null push --quiet "$RT_URL" "refs/tags/$TAG"
[ "$(ngit ls-remote "$RT_URL" "refs/tags/$TAG" | cut -f1)" = "$OBJ" ] || die "remote tag object differs"
VERIFIED="unknown"
for _ in 1 2 3 4 5 6; do
  VERIFIED="$(gh api "repos/$REPO/git/tags/$OBJ" -q '"\(.verification.verified) (\(.verification.reason))"' 2>/dev/null || echo unknown)"
  case "$VERIFIED" in true*) break ;; esac
  sleep 10
done
say "Signed and pushed $TAG"
echo "  tag object : $OBJ"
echo "  peeled     : $PEELED"
echo "  $LINE: $(ngit ls-remote "$RT_URL" "refs/heads/$LINE" | cut -f1)"
echo "  GitHub verification : $VERIFIED"
echo "  run log    : $RUN_LOG"
echo "Not done here: the GitHub release. To create it (marked Latest):"
echo "  gh release create $TAG -R $REPO --verify-tag --latest --title 'researchteam 1.5.0' --notes-file <(git -C '$MAIN' show $SHA:$NOTES_PATH)"
echo "Tell the researchteam session. release/1.5 equals main at that commit, so no merge-forward is needed."
