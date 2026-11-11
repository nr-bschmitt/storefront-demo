#!/usr/bin/env bash
# Send a New Relic Change Tracking deployment event that Autopilot will monitor.
#
# Required env: NEW_RELIC_USER_API_KEY, NEW_RELIC_ENTITY_GUID, VERSION, COMMIT, CHANGELOG
# Optional env: SHORT_DESCRIPTION, DESCRIPTION,
#               NERDGRAPH_URL (default US; EU: https://api.eu.newrelic.com/graphql), DRY_RUN=1
set -euo pipefail

: "${NEW_RELIC_ENTITY_GUID:?}" "${VERSION:?}" "${COMMIT:?}" "${CHANGELOG:?}"
NERDGRAPH_URL="${NERDGRAPH_URL:-https://api.newrelic.com/graphql}"

# tojson produces valid GraphQL string literals (quoted and escaped).
payload=$(jq -n \
  --arg version "$VERSION" \
  --arg commit "$COMMIT" \
  --arg changelog "$CHANGELOG" \
  --arg query "id = '$NEW_RELIC_ENTITY_GUID'" \
  --arg short_description "${SHORT_DESCRIPTION:-}" \
  --arg description "${DESCRIPTION:-}" \
  'def field($name; $value): if $value == "" then "" else "\($name): \($value | tojson)\n      " end;
  {query: ("mutation { changeTrackingCreateEvent(changeTrackingEvent: {
      categoryAndTypeData: {
        kind: { category: \"deployment\", type: \"basic\" }
        categoryFields: { deployment: {
          version: " + ($version | tojson) + "
          commit: " + ($commit | tojson) + "
          changelog: " + ($changelog | tojson) + "
        } }
      }
      " + field("shortDescription"; $short_description) + field("description"; $description) + "customAttributes: { watchpoint_monitoring: \"true\" }
      entitySearch: { query: " + ($query | tojson) + " }
    }) { changeTrackingEvent { changeTrackingId } messages } }")}')

if [[ "${DRY_RUN:-}" == "1" ]]; then
  echo "$payload" | jq -r .query
  exit 0
fi

: "${NEW_RELIC_USER_API_KEY:?}"
response=$(curl -sS --fail-with-body "$NERDGRAPH_URL" \
  -H "Content-Type: application/json" \
  -H "API-Key: $NEW_RELIC_USER_API_KEY" \
  -d "$payload")
echo "$response" | jq .

id=$(echo "$response" | jq -r '.data.changeTrackingCreateEvent.changeTrackingEvent.changeTrackingId // empty')
if [[ -z "$id" ]] || echo "$response" | jq -e '.errors' >/dev/null; then
  echo "::error::Change tracking event was not created" >&2
  exit 1
fi
echo "Created change tracking event $id"
