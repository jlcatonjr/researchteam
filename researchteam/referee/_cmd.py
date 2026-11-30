"""``researchteam referee``: the command layer. It owns the terminal, the clock and the environment; the logic is
in ``core`` and ``run``. Exit codes: 0 done, 1 a finding (missing or stale layer, changed input, failed check),
2 a refusal or usage error, 3 an answer is needed and there is no terminal to ask in."""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
from pathlib import Path

from . import core, run


def add_parser(sub) -> None:
    parser = sub.add_parser("referee", help="Referee template catalog and run checks "
                                            "(docs/referee-simulation-protocol.md)")
    cmds = parser.add_subparsers(dest="referee_command", metavar="<referee command>")
    cmds.required = True

    look = cmds.add_parser("lookup", help="Report what the catalog holds for a journal, layer by layer. Run it "
                                          "before writing any referee material")
    look.add_argument("--journal")
    look.add_argument("--issn", action="append", default=[], help="May be given more than once")
    look.add_argument("--publisher")
    look.add_argument("--field")
    look.add_argument("--subfield")
    look.add_argument("--article-type")
    look.add_argument("--review-model", choices=("single", "double", "open"))
    look.add_argument("--conference", action="store_true", help="The venue is a conference")
    look.add_argument("--run", metavar="RUN_FOLDER", help="Also apply the standing check to this run folder")
    look.add_argument("--json", action="store_true")

    reg = cmds.add_parser("register", help="Save a template folder into the user store. Asks before changing an "
                                           "existing template; no flag skips the question")
    reg.add_argument("folder", help="A folder holding template.json and the template's files")
    reg.add_argument("--answer", choices=core.CHOICES,
                     help="The user's answer to the overwrite question, for a shell with no terminal")
    reg.add_argument("--diff-sha256", help="The hash printed with the differences the user was shown")
    reg.add_argument("--new-id", help="The id to save under, with --answer version")

    rule = cmds.add_parser("rule", help="Record which store lookup uses for a template two stores hold differently")
    rule.add_argument("template", help="<layer>/<id>")
    rule.add_argument("--winner", help="The store, as lookup names it")

    cmds.add_parser("harvest", help="List user-store templates that are not bundled, with the mechanical "
                                    "sanitising check. Writes nothing").add_argument("--json", action="store_true")

    att = cmds.add_parser("attest", help="Record the requester's declaration about the manuscript (the standing "
                                         "check)")
    att.add_argument("run_folder")
    att.add_argument("--manuscript", required=True, help="The manuscript file, inside the run folder")
    att.add_argument("--status", choices=run.STATUSES, help="The requester's answer, when there is no terminal")
    att.add_argument("--statement", help="The requester's own words, when there is no terminal")

    hsh = cmds.add_parser("hash", help="Fix the run's inputs (once), or compare them with --verify")
    hsh.add_argument("run_folder")
    hsh.add_argument("--verify", action="store_true")

    prm = cmds.add_parser("prompt", help="Print one launch prompt from the hashed prompts file")
    prm.add_argument("run_folder")
    prm.add_argument("prompt_id")


def _today() -> _dt.date:
    return _dt.date.today()


def _stores() -> list[core.Store]:
    return core.stores(dict(os.environ), Path.home())


def _interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def _git_ignored(worktree: Path, path: Path) -> bool:
    try:
        done = subprocess.run(["git", "-C", str(worktree), "check-ignore", "-q", str(path)],
                              capture_output=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def _run_folder(raw: str) -> Path:
    folder = run.run_folder(raw)
    run.refuse_tracked_run_folder(folder, _git_ignored)
    return folder


def main(args: argparse.Namespace) -> int:
    try:
        return _dispatch(args)
    except core.RefereeError as exc:
        print(f"[researchteam referee] refused: {exc}", file=sys.stderr)
        return 2


def _dispatch(args) -> int:
    handlers = {"lookup": _lookup, "register": _register, "rule": _rule, "harvest": _harvest,
                "attest": _attest, "hash": _hash, "prompt": _prompt}
    return handlers[args.referee_command](args)


def _hash(args) -> int:
    folder = _run_folder(args.run_folder)
    if not args.verify:
        print(f"inputs fixed: {run.write_hashes(folder)}")
        return 0
    changes = run.verify_hashes(folder)
    for change in changes:
        print(change)
    print("inputs unchanged" if not changes else f"{len(changes)} input(s) differ from {run.HASHES}")
    return 1 if changes else 0


def _prompt(args) -> int:
    sys.stdout.write(run.launch_prompt(_run_folder(args.run_folder), args.prompt_id))
    return 0


def _lookup(args) -> int:
    all_stores = _stores()
    query = {"journal": args.journal, "issn": args.issn, "publisher": args.publisher, "field": args.field,
             "subfield": args.subfield, "article_type": args.article_type, "review_model": args.review_model,
             "venue": "conference" if args.conference else None}
    config = core.user_config(Path.home())
    result = core.lookup(query, all_stores, _today(), core.freshness_days(config))
    if args.run:
        folder = _run_folder(args.run)
        result["standing"] = run.check_attestation(folder)
        if result["standing"]:
            result["exit"] = 2
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        return result["exit"]
    print("Referee template lookup (" + result["date"] + f", freshness window {result['freshness_days']} days)")
    for layer in core.LAYERS:
        info = result["layers"][layer]
        print(f"  {layer}: {info['state']}")
        for entry in info["templates"]:
            detail = entry["state"]
            if "store" in entry:
                detail += f", store {entry['store']}"
            if "version" in entry:
                detail += f", version {entry['version']}"
            if "newest_capture" in entry:
                detail += f", newest page version {entry['newest_capture']}"
                if "oldest_capture" in entry:
                    detail += f" (oldest {entry['oldest_capture']})"
                detail += f", last checked {entry['last_checked']}"
            if "note" in entry:
                detail += f" ({entry['note']})"
            if "stores" in entry:
                detail += ", in " + " and ".join(entry["stores"])
            print(f"      {entry['template']}: {detail}")
            for problem in entry.get("problems", []):
                print(f"          {problem}")
    for reason in result.get("standing", []):
        print(f"  standing check: {reason}")
    if result["exit"] == 1:
        print("Build the missing layers and refresh the stale ones. Do not use another journal's L3.")
    elif result["exit"] == 2:
        print("Do not start a run: settle the collision, damaged template or standing check first.")
    return result["exit"]


def _register(args) -> int:
    store = core.first_user_store(_stores())
    interactive = _interactive()
    answer, sha, new_id = args.answer, args.diff_sha256, args.new_id
    if answer and not sha:
        raise core.RefereeError("--answer needs --diff-sha256, the hash printed with the differences")
    outcome = core.register(Path(args.folder), store, today=_today(), answer=answer, diff_sha256=sha,
                            new_id=new_id, from_terminal=False)
    if isinstance(outcome, core.Pending):
        print(f"{outcome.template} already exists in {store.label} and differs:\n")
        sys.stdout.write(outcome.diff)
        print(f"\ndiff-sha256: {outcome.diff_sha256}")
        print("Choices: keep (leave the stored template), replace (the stored version moves to its .history "
              "folder), version (save the offered one under a new id).")
        if not interactive:
            print("No terminal: nothing was written. Put these choices to the user, then run register again "
                  "with --answer <choice> --diff-sha256 <hash> (and --new-id for version).")
            return 3
        answer = _ask("Your choice", core.CHOICES)
        new_id = input("New id: ").strip() if answer == "version" else None
        outcome = core.register(Path(args.folder), store, today=_today(), answer=answer,
                                diff_sha256=outcome.diff_sha256, new_id=new_id, from_terminal=True)
    print(f"{outcome.template}: {outcome.action} (version {outcome.version}) in {store.label}")
    return 0


def _ask(question: str, choices) -> str:
    while True:
        reply = input(f"{question} [{' / '.join(choices)}]: ").strip()
        if reply in choices:
            return reply


def _rule(args) -> int:
    all_stores = _stores()
    winner = args.winner
    interactive = _interactive()
    if not winner:
        if not interactive:
            raise core.RefereeError("no terminal: put the choice of store to the user and pass it with --winner")
        labels = [store.label for store in all_stores]
        winner = _ask(f"Which store should lookup use for {args.template}", labels)
    ruling = core.record_collision_ruling(all_stores, args.template, winner, today=_today(),
                                          from_terminal=interactive and not args.winner)
    print(f"{args.template}: lookup uses the copy in {ruling['winner']} until either copy changes")
    return 0


def _harvest(args) -> int:
    result = run.harvest(_stores())
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        return result["exit"]
    if not result["templates"]:
        print("Nothing to harvest: every user-store template is bundled at the same content.")
    for row in result["templates"]:
        note = " (names a venue: the operator rules before it is pushed)" if row["names_a_venue"] else ""
        print(f"{row['template']}: {row['check']}, bundled copy {row['bundled']}, store {row['store']}{note}")
        for finding in row["findings"]:
            print(f"    {finding}")
        for note in row["notes"]:
            print(f"    note: {note}")
    print("A pass is the mechanical check only. Each template still needs the @security review before it is "
          "copied to a branch. A failed template stays local and goes to the operator.")
    return result["exit"]


def _attest(args) -> int:
    folder = _run_folder(args.run_folder)
    status, statement = args.status, args.statement
    if not (status and statement):
        if not _interactive():
            print("The requester must say which applies to this manuscript:")
            for choice in run.STATUSES:
                print(f"  {choice}")
            print("No terminal: nothing was written. Put the question to the requester, then run attest again "
                  "with --status and --statement (their own words). Do not answer for them.")
            return 3
        status = status or _ask("Which applies to this manuscript", run.STATUSES)
        statement = statement or input("In your own words, why you may use it here: ").strip()
    path = run.attest(folder, args.manuscript, status, statement, _today())
    print(f"recorded: {path}")
    if status in run.REFUSED_STATUSES:
        print(f"The declared status is {status!r}: this manuscript is not reviewed.")
        return 1
    return 0
