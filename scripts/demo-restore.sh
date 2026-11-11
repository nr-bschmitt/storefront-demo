#!/usr/bin/env bash
# Open a PR that reverts the most recent demo regression merge.
# Use this when you are not merging the Copilot-generated fix.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

git fetch origin main
# Matches a merge commit ("Merge pull request #N from .../feature/demo-<scenario>-...")
# or a squash commit (PR title as subject). Also matches the legacy branch/title
# from before scenarios existed. Skips earlier reverts, whose messages quote the
# original subject.
merge_sha=$(git log origin/main --format='%H %s' \
  --grep="feature/demo-" --grep="Add trending products to catalog listing" \
  --grep="feature/catalog-refactor-" --grep="Refactor catalog listing and simplify discount lookup" \
  | grep -v ' Revert "' | head -n 1 | cut -d' ' -f1)
if [[ -z "$merge_sha" ]]; then
  echo "No demo regression merge commit found on origin/main" >&2
  exit 1
fi

# Nothing to do if a later commit already reverted it. Revert commits record
# "This reverts commit <sha>" in their message.
if [[ -n "$(git log origin/main --format=%H --grep="This reverts commit ${merge_sha}" | head -n 1)" ]]; then
  echo "origin/main has no un-reverted demo regression (${merge_sha} was already reverted)." >&2
  echo "Nothing to restore. Run demo-break.sh and merge it first." >&2
  exit 0
fi

orig_branch=$(git rev-parse --abbrev-ref HEAD)
branch="revert/demo-regression-$(date +%Y%m%d%H%M%S)"
# If anything fails before we have a commit, don't leave an empty branch behind.
cleanup() {
  local rc=$?
  if [[ $rc -ne 0 ]]; then
    git revert --abort 2>/dev/null || true
    if git rev-parse --verify -q "$branch" >/dev/null \
       && [[ "$(git rev-parse "$branch")" == "$(git rev-parse origin/main)" ]]; then
      git switch "$orig_branch" 2>/dev/null && git branch -D "$branch" >/dev/null
    fi
  fi
}
trap cleanup EXIT

git switch -c "$branch" origin/main
if [[ $(git rev-list --parents -n 1 "$merge_sha" | wc -w) -gt 2 ]]; then
  git revert --no-edit -m 1 "$merge_sha"
else
  git revert --no-edit "$merge_sha"
fi
git push -u origin HEAD
gh pr create --base main \
  --title "Revert demo regression" \
  --body "Reverts ${merge_sha}, the demo regression."
