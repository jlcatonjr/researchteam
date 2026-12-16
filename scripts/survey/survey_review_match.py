"""The matching child of ``survey-review``: one regular expression from the items file, searched in text from the
evidence file. ``survey_plan_launch.launch`` starts it and kills it at the wall-clock limit, because a pattern the
standard library accepts can still take practically for ever on some text.

Standard input: JSON ``{"pattern": string, "texts": [[string, ...], ...]}``. Standard output: JSON, ``{"error": why}``
when the pattern does not compile, otherwise ``{"matches": [i, ...]}``, the positions of the groups of texts in which
``re.search`` finds it in at least one text. No file is read or written, and nothing is imported from the toolkit.
"""
from __future__ import annotations

import json
import re
import sys


def match(pattern: str, texts: list) -> dict:
    try:
        rx = re.compile(pattern)
    except (re.error, OverflowError, RecursionError) as exc:
        return {"error": str(exc)}
    return {"matches": [i for i, group in enumerate(texts) if any(rx.search(t) for t in group)]}


def main() -> int:
    payload = json.loads(sys.stdin.buffer.read())
    sys.stdout.buffer.write(json.dumps(match(payload["pattern"], payload["texts"])).encode("ascii"))
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--child"]:
        print("survey_review_match.py is run by survey_review.py; use survey-review", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
