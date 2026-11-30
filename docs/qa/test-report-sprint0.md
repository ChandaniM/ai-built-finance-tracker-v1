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

---
# Part 2 (2026-11-30): T-006, T-011, cleanup commit 4ca14c1, T-010
All commands re-run by the tester. Visual rendering NOT verified (no browser this round).

## T-006 CI workflow: Verified (by tester)
| Check | Result | Evidence |
|---|---|---|
| ci.yml read | Pass | Jobs: lint (ruff check + format), test (postgres:17 service), dependency-audit, secret-scan (baseline), image-build. Dummy creds only, marked as throwaway. permissions: contents read |
| ruff | Pass | `.venv/bin/ruff check .` All checks passed; `format --check` 38 files already formatted |
| tests on Postgres | Pass | `docker compose run --rm test` 27 passed in 0.38s |
| pip-audit | Pass | `.venv/bin/pip-audit -r requirements.txt` No known vulnerabilities found |
| detect-secrets clean | Pass | `git ls-files -z \| xargs -0 detect-secrets-hook --baseline .secrets.baseline` exit 0 |
| detect-secrets catches planted key | Pass | untracked `planted_fake.tmp.txt` (AWS example key): "Potential secrets about to be committed", exit 1. File deleted, confirmed gone |
| docker build | Pass | `docker build -q -t ft-qa .` produced an image id |
Verified despite no GitHub run: the T-006 task text says the file is not pushed and the same commands are run locally; the GitHub run is T-070. Each command in the workflow passed locally. Not tested: that the YAML executes on GitHub runners (syntax only read by eye, no actionlint run). T-070 must confirm.

## T-011 Design tokens on base template: FAILED (status In progress)
| Criterion | Result | Evidence |
|---|---|---|
| Skip link, landmarks (aside, nav aria-label, header, main#main), labelled links, collapse button (aria-expanded, aria-controls, title, text label) | Pass (HTML read) | `docker compose exec app python -c urllib ... /` returned 200, 5820 bytes |
| CSS variables match tokens.md hex | Pass | Compared tokens.css to tokens.md: canvas, surface, sunken, ink, muted, line, line-strong, brand, on-brand-muted, focus, gain, loss, warn, info, chart 1-6 all identical |
| Media queries | Pass (read) | base.css `@media (max-width: 1023px)` icon-only sidebar, `@media (max-width: 719px)` tab bar, plus reduced-motion |
| Template tests | Pass | 5 in test_base_template.py, within 27 passed |
| Fonts recorded | Pass | docs/decisions.md 2026-11-30 developer entry: Manrope/IBM Plex Mono not bundled, system fallback |
| **Tokens applied in the running app** | **FAIL** | After `docker compose up -d --build app`, inside the container: `/static/css/tokens.css` 404, `/static/css/base.css` 404, `/static/js/shell.js` 404. Confirms the CEO's browser observation. |
| Visual match to prototype | Not verified | no browser |

### BUG-S0-1 (severity: High, blocks T-011)
Steps: `docker compose up -d --build app`; `docker compose exec app python -c "import urllib.request;urllib.request.urlopen('http://localhost:8000/static/css/tokens.css')"`.
Expected 200 text/css. Actual HTTP 404. The files exist at /app/src/static/css/. Cause: the container runs gunicorn (Dockerfile CMD), which does not serve static files, and no static handler (e.g. WhiteNoise) or collectstatic is configured; STATIC_ROOT points at an empty `.cache/staticfiles`. Page is unstyled, skip link and sidebar toggle script are dead. Template tests only check HTML strings, so they cannot catch this. Fix needs a static-serving decision (architect/developer) plus a test that fetches the CSS URL through the app.

## Cleanup commit 4ca14c1: Pass
- `git ls-files tests/fixtures/generated .env.example` lists only `.env.example` (generated is untracked).
- `git check-ignore -v`: tests/fixtures/generated/ (line 23), `.env.*` (line 26) and db.sqlite3 (line 29) are ignored; `!.env.example` keeps the example tracked. `git status --ignored` shows tests/fixtures/generated/ as ignored.

## T-010 fixtures: remains Done (self-reported)
Tester authored it, so the tester cannot verify it. It will be exercised by the import tests in S3/S4.

## Incidents
None logged. T-011 was reported Done with tests passing; the tests did pass, but they did not cover static serving. Treated as a test gap and a bug, not dishonesty.

## Round 2: T-011 re-verification after c920bf3 (2026-11-30): PASS, Verified (by tester)
| Check | Result / evidence |
|---|---|
| Rebuild, fetch from inside container | `/` 200 text/html; /static/css/base.css 200 text/css; /static/css/tokens.css 200 text/css; /static/js/shell.js 200 text/javascript. BUG-S0-1 closed |
| `docker compose run --rm test` | 28 passed, 8 warnings (was 27; +1 live static test) |
| ruff (host .venv; not installed in test image) | All checks passed |
| Test catches the bug | Commented out WhiteNoiseMiddleware (base.py line 44, uncommitted), rebuilt: live test FAILED `/static/css/tokens.css -> 404`, 27 passed. Restored with git checkout, rebuilt; 28 passed; `git status` shows only .claude/settings.json (not committed) |
| 8 warnings | `UserWarning: No directory at: /work/src/staticfiles/`, from WhiteNoise in the test container where collectstatic is not run. Harmless; the running app image runs collectstatic. Cosmetic: could be silenced by mkdir in the test image. Not a defect |
| decisions.md | 2026-11-30 BUG-S0-1 entry present (WhiteNoise, collectstatic at build, manifest storage in prod/staging only, regression test) |
| Shell markup in live page | 1 skip link, 1 main, 1 header, 2 nav, aria-label x2, aria-expanded (collapse toggle), aria-current x2, tokens.css linked; base.css uses 25 var(--) references |
Not tested: visual match to prototype (no browser, per Owner rule); manifest storage in prod/staging settings was not run (only dev settings in container); contrast not recomputed this round.
Incidents: none.
