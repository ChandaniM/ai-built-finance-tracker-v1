# Performance results (T-063)

Script: `scripts/perf_check.py`. Run date 2026-12-02. Local Docker, dev settings, Postgres 17 in the same compose network. Seeded user and data deleted at the end of each run (printed `cleanup: user deleted=True, leftover transactions=0`).

Command:
`docker compose exec -T app sh -c 'cd /app/src && python -' < scripts/perf_check.py`

| Measure | Result (real output) |
|---|---|
| Seed 5,000 transactions (bulk insert) | 290 ms |
| Dashboard queries per request | 13 |
| Dashboard GET /dashboard/, 5,000 txns, in-process Django test client, 5 runs | median 14 ms, min 13 ms, max 14 ms |
| CSV parse, 1,000 rows (data_rows=1000, parsed=1000, errors=0), 5 runs | median 11 ms, min 11 ms, max 11 ms |

Target (plan): dashboard under 2 s with 5,000 rows. Met by a wide margin on this machine.

Caveats (what this does not show)
- The dashboard timing is in-process (no network, no gunicorn, no browser rendering), so it is a server-side lower bound, not what a user sees.
- Warm DB, one user, no concurrent load. Single machine; not a production number.
- The CSV timing is the parse only, not upload, preview building or commit.
- Run once on 2026-12-02 (before the last lint-only edits to the script); the tester should re-run it.
