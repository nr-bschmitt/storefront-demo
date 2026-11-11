#!/usr/bin/env bash
# Print a one-line description of a PR body on stdout, built from its
# "## Summary" bullets. Falls back to the first paragraph of the body.
#
# Usage: gh pr view N --json body -q .body | ./scripts/change-description.sh [max_chars]
set -euo pipefail

max="${1:-200}"
body=$(tr -d '\r')

summary=$(awk '
  /^##[[:space:]]+Summary/ { in_summary = 1; next }
  /^##/ && in_summary      { exit }
  in_summary && /^[[:space:]]*[-*][[:space:]]/ {
    sub(/^[[:space:]]*[-*][[:space:]]+/, ""); print
  }' <<<"$body")

if [[ -z "$summary" ]]; then
  summary=$(awk 'NF { found = 1; print; next } found { exit }' <<<"$body" | grep -v '^#' || true)
fi

# Join into one line, keep only bold lead-ins ("**Fix X:** details" -> "Fix X"),
# drop remaining emphasis, and trim to max chars.
line=$(sed -E 's/^\*\*([^*]+)\*\*.*/\1/; s/:$//; s/\*\*//g; s/[[:space:]]+$//; s/[.;]$//' <<<"$summary" | awk 'NR > 1 { printf "; " } { printf "%s", $0 }')
if (( ${#line} > max )); then
  line="${line:0:max-3}..."
fi
printf '%s\n' "$line"
