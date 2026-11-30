# Test report: Sprint 0 (T-001, T-002, T-003, T-004, T-005, T-009, T-012) + T-010 note
Date 2026-11-30. Tester re-ran everything; the dev report was treated as claims only. T-006 and T-011 not verified (developer working on them).

## Commands and real output (tester run)
| # | Command | Output |
|---|---|---|
| 1 | `.venv/bin/pytest` | `collected 22 items` ... `22 passed in 0.19s` (3 health, 3 scaffold, 16 settings) |
| 2 | `.venv/bin/ruff check .` / `ruff format --check .` | `All checks passed!` / `35 files already formatted` |
| 3 | `git log -p --all` grep for secret_key/password/token/AKIA/PRIVATE KEY/sk-/ghp_ | Only `env("...")` reads, tests asserting no literal, dummy `change-me-dummy-value`, compose `local-dev-only`, a dev-only placeholder SECRET_KEY labelled `# noqa: S105`. No AKIA, private key, sk-, ghp_ hits. |
| 4 | `git ls-files \| grep -E '\.env\|\.pem\|\.key'` | only `.env.example` tracked; no `.env` |
| 5 | `git log -p --all -- .env.example` (added lines) | SECRET_KEY=change-me-dummy-value, DB_PASSWORD=change-me-dummy-value, DB_NAME/USER=finance_tracker, hosts localhost, ports 5432/1025: dummy only |
| 6 | prod and staging settings with `env -i` and no variables | `ImproperlyConfigured: Missing required environment variable: SECRET_KEY` (both) |
| 7 | same, SECRET_KEY+ALLOWED_HOSTS set, no DB_* | `Missing required environment variable: DB_NAME` (both) |
| 8 | prod, SECRET_KEY+DB_* set, no ALLOWED_HOSTS | `Missing required environment variable: ALLOWED_HOSTS` |
| 9 | prod and staging with all variables | `ok False` (DEBUG off) |
| 10 | `docker compose ps` | app Up 127.0.0.1:8000; db Up (healthy), 5432 not published to host; mailpit Up (healthy) 127.0.0.1:1025/8025 |
| 11 | `docker compose exec -T app python -c urllib ...` | `/healthz/ 200 {"status": "ok", "database": "up"}`; `/ 200` HTML "Finance Tracker ... Placeholder page"; `/health 404` |
| 12 | `docker compose exec -T app python manage.py sendtestemail qa-check@example.test`, then urllib GET `http://mailpit:8025/api/v1/messages` | `2 [('qa-check@example.test','Test email from ...16:42:20'), ('someone@example.test', ...16:41:10)]` : my email received |
| 13 | container: `python -c "import sys,django"`; `id -u` | `3.13.18 5.2.19`; uid `10001` (non-root) |

## Verdicts
| Task | Criterion | Result | Evidence |
|---|---|---|---|
| T-001 | Local git on main, .gitignore, README | Pass | `git log` shows 12+ commits on main; .gitignore covers .venv, __pycache__, *.pyc, .env, .tools, .cache, node_modules, media/uploads, .DS_Store. No `.env` tracked (#4) |
| T-002 | Python 3.13, Django 5.2 scaffold, ruff and pytest-django | Pass (note) | #1, #2, #13. Host tests run on Python 3.15.2, not 3.13 (dev disclosed); the container runs 3.13.18 and Django 5.2.19. Tests were not run inside the container (tests not copied into the image) |
| T-003 | Settings split, secrets from env, .env.example dummy | Pass | #3 to #9. Prod/staging fail without SECRET_KEY, ALLOWED_HOSTS, DB_*. Dev has a labelled insecure placeholder key (acceptable for dev). Note: I could not read `.env.example` directly (read denied by permission settings); verified via git history (#5) instead, which is the committed content |
| T-004 | Docker image, compose with app, Postgres 17, mailpit | Pass | #10, #13; Postgres 17.12 claim not re-checked by me but db image is `postgres:17` and `/healthz/` reports database up |
| T-005 | gunicorn, health URL, placeholder home | Pass | #10, #11. `/healthz/` 200 with DB up. Not tested: `/healthz/` with the DB down (not required; not stopped to avoid disturbing the running stack) |
| T-009 | Local mail catcher, sender from env | Pass | #12. Sender `noreply@finance-tracker.local` from DEFAULT_FROM_EMAIL env |
| T-012 | PR template with Definition of Done | Pass | `.github/pull_request_template.md` has 9-item DoD with evidence section, a tester-only Verified box, and a note that only the tester sets Verified |

All seven: `Verified (by tester)` in docs/04-plan.md.

## Bugs / observations (none blocking)
| ID | Severity | Finding |
|---|---|---|
| O-1 | Low | .gitignore lacks `.env.*` variants, `*.sqlite3`, `.pytest_cache/` and `.ruff_cache/` (the latter two appear untracked-clean only because the tools create their own ignore files). Add before real data exists. |
| O-2 | Low | pytest has only run on sqlite (DB_ENGINE default) and on Python 3.15.2 on the host; never against Postgres or on 3.13. T-006 CI should cover this. |
| O-3 | Info | `/health` 404 in logs is a doc mismatch (CEO gave /health; real URL is /healthz/), not a bug. |
| O-4 | Info | Developer commit c66c0fd (T-011) swept in my T-010 fixtures via `git add -A`; the files are committed, but under the wrong commit message. |

## T-010 (tester-built, not verifiable by me)
Status `Done (self-reported)`. Files in tests/fixtures/ (see README.md there): bank CSV and XLSX, SIP CSV and XLSX, stock CSV and XLSX, zero-invested stock, bad-rows, unknown-columns, wrong-type (.exe, PNG-as-.csv, .txt), empty and header-only; `generate_fixtures.py` builds oversized (10 MB + 1 byte) and 1,000, 20,000, 20,001-row files into gitignored `tests/fixtures/generated/`. Script asserts expected totals (it ran without assertion errors); hand calculations are in the README. XLSX checked only as valid zip and well-formed XML, not opened in Excel or openpyxl.

## Not tested
`.env.example` read directly (denied); `/healthz/` with DB down; pytest in container or on Postgres; pip-audit and secret-scanner tooling (T-006); T-006, T-011; any browser or screenshots (per Owner).

## Incidents
None logged: the developer's report matched what I found, and its gaps were disclosed in its own "Not verified" section.
