# Release sign-off: LOCAL release candidate (T-067)

Date: 2026-12-05. Tester: release tester. Commit under test: af712d7 (working tree clean before my runs). Scope: LOCAL docker compose only. No deploy, no staging, no production.

## Verdict: LOCAL RC: GO for Owner review

Reasons: full regression 780 passed, 0 failed; lint, format, migrations, bandit and pip-audit clean; axe 0 violations on 46 screens; end-to-end 154/154 twice; perf well inside targets; fresh start applies migrations and /healthz/ is OK; the Owner journey ran in a real browser at 390, 768 and 1280 wide. No Critical, High or Medium bug found. Known issues below are Low or test-process items.

Deploy needs the Owner's explicit "deploy" and is OUT OF SCOPE here. Nothing in this document approves staging or production.

## Commands and results

| # | Command | Result |
|---|---|---|
| 1 | `docker compose run --rm -e DB_NAME=qa_rc test` (first run at ce1daa3) | `1 failed, 779 passed, 1 skipped` (secret scan, dev-K report line 22) |
| 2 | same, at af712d7 | `780 passed, 1 skipped, 432 warnings in 56.76s` (0 failures) |
| 3 | `.venv/bin/ruff check .` | `All checks passed!` |
| 4 | `.venv/bin/ruff format --check .` | `194 files already formatted` |
| 5 | `docker compose run --rm test python src/manage.py makemigrations --check --dry-run` | `No changes detected` |
| 6 | `.venv/bin/bandit -r src -c pyproject.toml` | Low 0, Medium 0, High 0 (only "nosec" warnings in `src/apps/accounts/forms.py`, reviewed earlier as genuine) |
| 7 | `.venv/bin/pip-audit -r requirements.txt` | `No known vulnerabilities found` |
| 8 | `node tests/a11y/run_axe.js` (with PUPPETEER_CACHE_DIR and NODE_PATH as in its README) | `SUMMARY screens=46 violations=0 serious_critical=0`; `manual contrast failures: none`; `favicon 404s seen: 0`; delete-all dialog focus stays in dialog, Escape returns focus |
| 9 | `node tests/e2e/run.js` run 1 | `SUMMARY: 154 passed, 0 failed, 154 checks` |
| 10 | `node tests/e2e/run.js` run 2 | `SUMMARY: 154 passed, 0 failed, 154 checks` |
| 11 | `docker compose exec -T app sh -c 'cd /app/src && python -' < scripts/perf_check.py` | dashboard with 5,000 transactions: median 11 ms, 13 queries; CSV 1,000 rows parsed 1000/1000, median 11 ms; seeded user cleaned up |
| 12 | `docker compose down` then `docker compose up -d` (no `-v`) | containers recreated; app log: `No migrations to apply.`; volumes `finance-tracker_pgdata` and `finance-tracker_media` still present |
| 13 | health check from inside the app container (no host curl) | `200 {"status": "ok", "database": "up"}` |
| 14 | Browser smoke (throwaway script, puppeteer Chrome, 390 / 768 / 1280), see below | passed; see notes |
| 15 | real 404 template with DEBUG off, anonymous, via Django test client | `404`, no tab bar, no sidebar, favicon link present, heading "We could not find that page" |

The first regression run (row 1) failed on the secret scan. The Owner approved one extra round; the fix in af712d7 made row 2 pass. A final regression run after these documents were written is recorded in the last section.

## Task verification (Part 1)

| Task | Result | Evidence |
|---|---|---|
| T-060 security suite | Verified | Row 2 (780 passed including the secret scan and the IDOR, spoofed-type, zip-bomb and formula tests), rows 6 and 7 |
| T-061 accessibility | Verified | Row 8; keyboard walks and loss-not-colour-only outputs in `docs/qa/a11y/` |
| T-062 end-to-end | Verified | Rows 9 and 10 |
| T-117 polish | Verified | 390 px header is one line: header height 56 px, brand and "Sign out" both at top 6 px, height 44 px, email hidden (B-1 fixed). Name chip, single note, IST greeting seen earlier by tester V and covered by unit tests in row 2 |

Dev K visual re-check:

| Item | Result |
|---|---|
| Imports file input | Pass: dashed drop zone, styled button, `docs/qa/release-rc/390-imports.png` |
| Signed-out 404 without nav | Pass on the real template (row 15). Note the axe suite only reaches Django's debug 404 page (see known issues) |
| Favicon | Pass: `/favicon.ico` answers 200 with an SVG, axe saw 0 favicon 404s |
| Holdings at 768 | PARTIAL: Low bug L-1 below |
| Trend rows | Pass at 390: empty months show "No data" in compact rows, current month shows a bar, `docs/qa/release-rc/390-dashboard.png` |

## Owner journey in the browser (row 14)

Sign up, email verify through mailpit, consent, onboarding step 1 with a salary slip, skip step 2, empty dashboard, bank import with two tags (dashboard: earnings 85,620.00, spending 31,400.50, net 54,219.50), SIP import (investments +2,500.00 / +6.25%), expenses add/edit/delete, account page, delete-all, login fails afterwards. All passed at 768 and 1280, and at 390. No horizontal page overflow at any width. Screenshots: `docs/qa/release-rc/`. The browser was automated (puppeteer), not a human clicking by hand.

## Known issues by severity

| ID | Severity | Issue |
|---|---|---|
| L-1 | Low | Holdings preview at 768 px: the table is 616 px wide inside a 598 px scroll box, so the last column ("Gain or loss") is clipped by 18 px and its heading reads "GAIN OR LOS"; the box scrolls sideways. Fund names still wrap onto three lines. B-5 only partly fixed |
| L-2 | Low | Test gap: `tests/a11y/run_axe.js` fetches `/no-such-page-a11y/`, which in the dev stack (DEBUG on) shows Django's technical 404 page, not the app's 404 template. The template itself passes by hand (row 15), but the suite does not prove it |
| L-3 | Low (process) | Sign-up is limited to 5 per IP per hour (by design). The e2e suite uses 2 sign-ups per run and the axe suite 1, so repeated runs need `docker compose restart app` to reset the counter. No data affected |
| L-4 | Low (data hygiene) | The dev database holds 931 `live-*@example.test` users left by the live integration tests, plus 3 `qa*`/`thr*` users without a dash. Outside the cleanup prefixes, so not touched. Needs a decision by the CEO |
| L-5 | Info | Dev stack runs with DEBUG on (technical 404/500 pages, an inline style CSP violation on the debug 404 page). Production settings were NOT tested |

No Critical, High or Medium bugs open.

## NOT verified

- Real bank and broker files (only the synthetic fixtures were used).
- Safari and Firefox (Chrome for Testing only).
- Screen reader behaviour (axe and keyboard walk only).
- Staging or production environment, production settings, DEBUG off behaviour beyond the 404 page.
- Backups and restore.
- Email delivery outside mailpit.
- Load or concurrency beyond the single-user perf script.
- Manual human click-through (the smoke test was scripted).
- Why a 390x900 viewport made one scripted click land on the tab bar in my own throwaway script (it passed at 390x844, the size the suite uses). Not investigated.

## Cleanup

Throwaway users with emails starting `a11y-`, `e2e-`, `qa-`, `after-h-` were deleted through `apps.privacy.deletion.delete_account` (the app's delete-all logic): 13 found, 13 deleted, 0 rows or files left, 0 matching afterwards. `owner@example.test` and other accounts were not touched. Users in the table went from 946 to 933.

## Final regression after these documents

Run with this document, the plan status changes and the new screenshots in the tree: `780 passed, 1 skipped, 432 warnings in 55.83s` (0 failures, secret scan included).
