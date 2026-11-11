# Storefront demo: New Relic Change Tracking for GitHub Copilot

A small FastAPI storefront, instrumented with New Relic APM, that receives constant synthetic
load. It's used to demo [New Relic Change Tracking for GitHub Copilot](https://docs.newrelic.com/docs/agentic-ai/autopilot/change-tracking-for-github-copilot/)
(Autopilot, preview).

Every merge to `main` deploys to a demo VM, creates a GitHub release, and sends a
`changeTrackingCreateEvent` with `watchpoint_monitoring: "true"`. The event's short description is the
PR title, and its description condenses the PR's `## Summary` bullets. Autopilot then compares
before and after the deploy at 10m, 30m, 1h, 2h, 24h, and 72h. If it finds a regression, it
comments on the PR and opens an issue assigned to GitHub Copilot.

```
app/        FastAPI + SQLite storefront (run under newrelic-admin)
loadgen/    Locust, headless, ~5–15 rps around the clock
demo/       scenarios/<name>/: change.patch + pr.md for each regression you can demo
scripts/    demo-break.sh, demo-restore.sh, send-change-event.sh
.github/    deploy.yml (merge → deploy → release → change event), ci.yml (PR tests)
```

## Good vs. bad state

| | Good (`main`) | Bad: `n-plus-one` scenario |
|---|---|---|
| `GET /products` | 1 JOIN query, ~2 ms | N+1 queries plus a per-row category rank scan, ~60 ms+ (more under load) |
| `POST /cart/total`, `/checkout` | Unknown discount codes ignored | `KeyError` on unknown codes, `TypeError` on products with no inventory: **~20% 500s** |
| Unit tests | pass | still pass (they only cover the happy path), so CI doesn't block the merge |

The loadgen always sends a mix of valid, expired, and garbage discount codes. The error path
only fires once the bad code is deployed.

### Scenarios

`./scripts/demo-break.sh [scenario]` picks a regression from `demo/scenarios/`. The default is
`trending`.

| Scenario | PR title | What goes wrong | Time to signal |
|---|---|---|---|
| `trending` (default) | Add trending products to catalog listing | View history is never trimmed, and every `/products` and `/products/{id}` call scans all of it. p95 on those endpoints climbs steadily and throughput sags. | Gradual: adds roughly 10 ms per hour of loadgen traffic (local benchmark), so the checkpoint at 1h shows a clear rise and 2h a large one. No errors. Verify on the runner before a live demo. |
| `n-plus-one` | Refactor catalog listing and simplify discount lookup | N+1 queries on `/products`, plus 500s on `/cart/total` and `/checkout` for unknown discount codes. | Immediate: visible at the 10m checkpoint. |

To add a scenario, create `demo/scenarios/<name>/change.patch` (must `git apply --check` on
`main`) and `pr.md` (first line is the PR title, then a blank line, then the body).

## One-time setup

### 1. New Relic
1. You need Autopilot configured. As an Organization Manager, opt in under
   **Administration > Preview & Trials**.
2. Create a fine-grained GitHub token. Set resource owner to your org, give it access to this
   repo, and grant **Read and write** on **Pull requests**, **Issues**, and **Contents**. If your
   org uses SAML SSO, authorize the token for SSO.
3. Go to **Ask AI → … → Configure → External MCP connections**. Connect GitHub with the token
   and org name, turn on **Enable deployment monitoring**, and optionally choose a Slack channel
   under **Post alerts to**. Click **Update agent**.
4. Create a **User API key** for NerdGraph.

### 2. Demo VM
Requirements: Docker with the Compose plugin, `git`, `curl`, `jq`, `rsync`, and the `gh` CLI.

```bash
# Register a self-hosted runner for this repo with the label "demo-vm"
# (Settings → Actions → Runners → New self-hosted runner), and run it as a service.
# The runner user must be able to run docker.

sudo mkdir -p /opt/storefront-demo && sudo chown "$USER" /opt/storefront-demo
git clone <this repo> /tmp/sf && rsync -a --exclude .git /tmp/sf/ /opt/storefront-demo/
cd /opt/storefront-demo
cp .env.example .env    # set NEW_RELIC_LICENSE_KEY (and NEW_RELIC_HOST for EU)
docker compose up -d --build
```

### 3. GitHub repo settings
| Type | Name | Value |
|---|---|---|
| Secret | `NEW_RELIC_USER_API_KEY` | User API key |
| Variable | `NEW_RELIC_ENTITY_GUID` | GUID of the `storefront-demo` APM entity (APM → app → metadata) |
| Variable | `NERDGRAPH_URL` | Optional. EU: `https://api.eu.newrelic.com/graphql` |
| Variable | `DEPLOY_DIR` | Optional. Defaults to `/opt/storefront-demo` |

Then run **Actions → Deploy → Run workflow** once. You should see a release, a
`changeTrackingId` in the job log, and a marker under APM → **Change tracking**.

### 4. Build a baseline
Leave the app and loadgen running for **at least 3 days** before the first demo. With less
history, every Autopilot checkpoint comes back *inconclusive*.

## Running the demo

1. `./scripts/demo-break.sh [scenario]` opens a harmless-looking PR (see Scenarios). CI passes.
2. Merge it. Then show the **Deploy** run, the new release, and the change tracking marker in APM.
3. Autopilot comments "monitoring started" on the merged PR (and posts to Slack, if connected).
4. Autopilot reports the regression at the checkpoint where it becomes visible: 10m/30m for
   `n-plus-one`, 1h/2h for `trending`. It comments with evidence and opens an issue assigned
   to Copilot.
5. Copilot opens a fix PR (requires GitHub Copilot Enterprise). Review it, merge it, and that
   deploy is monitored too.
6. If you don't use the Copilot fix, run `./scripts/demo-restore.sh` to open a revert PR, then
   merge it.

Note: the patches in `demo/scenarios/` sit in the repo, so Copilot can technically see it.
`.github/copilot-instructions.md` tells Copilot to leave `demo/` alone. If you want a cleaner
story, keep the patch outside the repo.

## Local development

```bash
cp .env.example .env    # any license key value works locally; data just won't arrive
docker compose up --build
curl localhost:8000/products | jq '.products[0]'

pip install -r app/requirements.txt pytest httpx && pytest -q tests/

# Try the bad state locally
git apply demo/scenarios/trending/change.patch && docker compose up -d --build app
git apply -R demo/scenarios/trending/change.patch
```

Dry-run the change event payload:

```bash
DRY_RUN=1 NEW_RELIC_ENTITY_GUID=XYZ VERSION=v1 COMMIT=abc CHANGELOG=https://example.com \
  ./scripts/send-change-event.sh
```
