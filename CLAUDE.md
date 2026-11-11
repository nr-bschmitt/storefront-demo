# CLAUDE.md

Demo app for New Relic Change Tracking for GitHub Copilot (Autopilot). See README.md for the
architecture, setup, and demo runbook. This file covers what isn't obvious from the code.

## How the demo works
- `main` should be in the **good** state. Each regression is a scenario in `demo/scenarios/<name>/`
  (`change.patch` + `pr.md`). `scripts/demo-break.sh [scenario]` (default `trending`) opens a PR that
  applies it, and `scripts/demo-restore.sh` opens a revert PR.
- Every merge to `main` deploys and sends a change tracking event with `watchpoint_monitoring: "true"`.
  Autopilot needs about 3 days of steady loadgen traffic before it can evaluate a change. Avoid
  merging other PRs while a demo regression is being monitored: each merge is a new deploy and
  muddies the comparison.
- Tests cover only the happy path **on purpose**, so the bad PR passes CI. Don't add tests that would
  make any scenario patch fail CI.
- If you change `app/catalog.py` or `app/pricing.py`, regenerate every `demo/scenarios/*/change.patch`
  and check that `git apply --check` passes for each on `main`.
- The `trending` ramp depends on loadgen volume (about 5 req/s hit the affected endpoints). Changing
  `LOADGEN_USERS` or the impression constants in the patch changes how fast latency climbs.
- PR bodies feed the change event: `shortDescription` is `PR #N: <title>`, and `description` comes from
  the `## Summary` bullets via `scripts/change-description.sh`. Write PRs with a `## Summary` section
  of short bullets. A bold lead-in (`- **Fix X:** details`) is condensed to just `Fix X`.

## Deploy environment
- The deploy target is a self-hosted GitHub Actions runner on a Mac (label `demo-vm`, Docker Desktop),
  deploying to `/opt/storefront-demo` with docker compose. `.env` (license key) lives only there.
- Runner steps use Homebrew bash with BSD userland. Keep shell scripts portable: no GNU-only `sed`,
  `awk`, `date`, or `readlink` flags.
- The `deploy.yml` token permissions are explicit (`contents: write`, `pull-requests: read`). Any new
  GitHub API call in the workflow may need another permission. Testing locally with a personal `gh`
  login won't catch that.
- Repo config: secret `NEW_RELIC_USER_API_KEY`; variables `NEW_RELIC_ENTITY_GUID` (a variable, not a
  secret), plus optional `NERDGRAPH_URL` and `DEPLOY_DIR`.

## Working in the devcontainer
- The firewall blocks PyPI, and Docker and rsync aren't installed. GitHub (`gh api`,
  raw.githubusercontent.com) is reachable, so look up package versions through GitHub releases.
- Quick Python checks: `/home/node/.headroom-venv/bin/python` has FastAPI and httpx, but not pytest
  or the New Relic agent. You can call the test functions in `tests/test_app.py` directly.
- Container, loadgen, and agent behavior can only be verified on the Mac. Ask the user to run
  `docker compose ps` / `docker compose logs` in `/opt/storefront-demo`.
- `gh pr edit` fails with a Projects (classic) deprecation error. Use
  `gh api -X PATCH repos/OWNER/REPO/pulls/N -F body=@file` instead.
- `.devcontainer/` is intentionally kept out of the repo.

## Conventions
- No Claude attribution in commits or PRs: no `Co-Authored-By` trailer, no "Generated with Claude
  Code" line.
- Work on a branch and open a PR; don't push to `main` directly. Merging is the deploy.
