"""The survey step of the bridge's ``validate`` (docs/design/survey-agents-and-template.design-note.md, section 5;
operator ruling Q4, 2026-12-16): for each project that ``survey_validate`` in ``.researchteam`` lists, run
``survey-validate`` and, when that passes, print ``survey-status``.

    survey_validate = first-study, second-study

The setting is opt-in: without it nothing is checked, and the output says so and names the studies there are. An error
``survey-validate`` reports, a malformed manifest or ledger, a listed project with no specification and a value that
cannot be read all fail. A gate's state is printed and never fails (contract section 7). Writes nothing.

Exit 0 when every listed study passes or none is listed, 1 when one fails, 2 when the setting is wrong.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

import survey_status  # noqa: E402
import survey_validate  # noqa: E402
from survey_core import DEFAULT_ROOT, SurveyUsageError, q, reason, safe, usage_exit  # noqa: E402
from survey_spec import PROJECT_NAME, SPEC_NAME, locate  # noqa: E402

PROG = "survey_ci.py"
KEY = "survey_validate"
MARKER = ".researchteam"


def listed(root: Path) -> list:
    """The projects ``survey_validate`` names, in order. The line is read as researchteam's marker reader reads one (a
    trailing `` #comment`` dropped, one pair of quotes stripped). A key given twice, an empty entry, a repeated one and
    a value that is no project name are errors, and so are any other key that begins ``survey`` (a misspelling) and a
    marker that is a broken link, so that such a mistake cannot switch the check off. A key misspelled in its first
    letters is not recognised; the last line of the output still names the studies that were not checked."""
    marker = root / MARKER
    if not os.path.lexists(marker):
        return []
    try:
        lines = marker.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise SurveyUsageError(f"{MARKER} cannot be read: {reason(exc)}") from exc
    values = []
    for line in lines:
        s = line.strip()
        if "=" not in s or s.startswith(("[", "#")):
            continue
        key, _, value = s.partition("=")
        key = key.strip()
        if key != KEY and key.casefold().startswith("survey"):
            raise SurveyUsageError(f"{MARKER} sets {q(key)}, which is not a setting; did you mean {KEY}?")
        if key == KEY:
            value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values.append(value)
    if not values:
        return []
    if len(values) > 1:
        raise SurveyUsageError(f"{KEY} is given {len(values)} times in {MARKER}; list every project on one line")
    names = [n.strip() for n in values[0].split(",")]
    for name in names:
        if not PROJECT_NAME.fullmatch(name):
            raise SurveyUsageError(f"{KEY} in {MARKER}: {q(name)} is not a project name (names under Projects/, "
                                   "separated by commas)")
        if names.count(name) > 1:
            raise SurveyUsageError(f"{KEY} in {MARKER} lists {q(name)} twice")
    return names


def studies(root: Path) -> list:
    """Every project that has a specification."""
    base = root / "Projects"
    if not base.is_dir():
        return []
    return [n for n in sorted(os.listdir(base)) if PROJECT_NAME.fullmatch(n) and (base / n / SPEC_NAME).is_file()]


def run(root: Path) -> int:
    names, failed = listed(root), []
    for name in names:
        print(safe(f"== {locate(name)}: survey-validate"), flush=True)
        code = survey_validate.main(["--root", str(root), name])
        if code == 0:
            print(safe(f"== {locate(name)}: survey-status (a gate's state never fails this check)"), flush=True)
            code = survey_status.main(["--root", str(root), name])
        if code != 0:
            failed.append(name)
    others = [n for n in studies(root) if n not in names]
    print(safe(f"Survey check: {len(names)} study(ies) checked, {len(failed)} failed"
               + (f" ({', '.join(failed)})" if failed else "")
               + (f"; not listed in {KEY}, so not checked: {', '.join(others)}" if others else "")))
    return 1 if failed else 0


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        if args and (len(args) != 2 or args[0] != "--root"):
            raise SurveyUsageError(f"usage: {PROG} [--root DIR]")
        return run(Path(os.path.abspath(args[1])) if args else DEFAULT_ROOT)
    except SurveyUsageError as exc:
        return usage_exit(exc)


if __name__ == "__main__":
    sys.exit(main())
