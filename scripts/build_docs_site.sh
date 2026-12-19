#!/usr/bin/env bash
# Build the ResearchTeam documentation site with the unified Obsidian Signal landing page at _site/index.html.
# Location-agnostic: resolves the repository root from this script's own path.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if [[ -x "$REPO_ROOT/.venv/bin/python" && -x "$REPO_ROOT/.venv/bin/mkdocs" ]]; then
  PYTHON="$REPO_ROOT/.venv/bin/python"
  MKDOCS="$REPO_ROOT/.venv/bin/mkdocs"
else
  PYTHON="${PYTHON:-python3}"
  MKDOCS="${MKDOCS:-mkdocs}"
fi

"$PYTHON" scripts/build_landing_index.py
"$MKDOCS" build --strict --site-dir _site

if [[ -e "_site/landing/index.html" ]]; then
  echo "ERROR: _site/landing/index.html was not unlinked by docs_hooks/promote_landing.py" >&2
  exit 1
fi

echo "Built _site/ successfully (unified Obsidian Signal landing page promoted to _site/index.html)."
