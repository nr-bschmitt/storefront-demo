# Repository notes for Copilot

This is a small FastAPI storefront (`app/`) instrumented with New Relic APM and
deployed with docker compose. `loadgen/` sends constant synthetic traffic.

- `app/catalog.py`: product listing queries. `/products` is the hottest endpoint;
  keep it to a constant number of SQL queries per request (no per-row queries).
- `app/pricing.py`: cart totals. Unknown, expired, or blank discount codes are
  normal user input and must not raise; products may have no inventory row.
- Tests live in `tests/` (pytest + FastAPI TestClient). Add regression tests for
  any bug you fix, e.g. unknown discount codes or products without inventory.
- `demo/` and `scripts/` are demo tooling, not production code. Do not modify them.
