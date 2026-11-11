#!/usr/bin/env bash
# Open a PR that introduces a demo regression.
# Usage: demo-break.sh [scenario]   (default: trending)
# Scenarios live in demo/scenarios/<name>/ as change.patch plus pr.md
# (first line = title, blank line, then the PR body).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

scenario="${1:-trending}"
dir="demo/scenarios/${scenario}"
if [[ ! -f "${dir}/change.patch" || ! -f "${dir}/pr.md" ]]; then
  echo "Unknown scenario '${scenario}'. Available:" >&2
  ls demo/scenarios >&2
  exit 1
fi
title=$(head -n 1 "${dir}/pr.md")
body=$(tail -n +3 "${dir}/pr.md")

git fetch origin main
git switch -c "feature/demo-${scenario}-$(date +%Y%m%d%H%M%S)" origin/main
git apply "${dir}/change.patch"
git add app/
git commit -m "${title}" -m "${body}"
git push -u origin HEAD

gh pr create --base main --title "${title}" --body "${body}"
