# Test report: T-102 / T-107 round 2, regression (2026-12-05)
Tester, commit f79b377, app image rebuilt with migrations applied (`makemigrations --check`: No changes detected). Script: `docs/qa/sprint10b/scripts/s2_layout.js` (setup `s1_setup.js`). Screenshots: `docs/qa/sprint10b/`. Fixtures (git-ignored): `tests/fixtures/generated/s10b_*.csv`.

## Verdicts
| Task | Verdict |
|---|---|
| T-102 | Verified (by tester): overflow, axe and sums all pass |
| T-107 | In progress. FAIL round 2 (second failure of the same task; CEO must tell the Owner) |
| T-119 | NOT TESTED. Stopped after the T-107 round 2 failure, as instructed |

## Regression
| Check | Result |
|---|---|
| `docker compose run --rm -e DB_NAME=qa_s10b test` | `876 passed, 1 skipped` |
| `.venv/bin/ruff check src tests` / `format --check` | All checks passed / 197 files already formatted |
| `makemigrations --check --dry-run` (in app container) | No changes detected; salary 0001, privacy 0004, profiles 0003 applied |
| e2e `node tests/e2e/run.js` | not run (stopped) |

## T-102 / T-107 criteria (user A, Aug/Nov/Dec 2026, 6 and 12 months, 390/768/1280; 186 pages measured)
| Criterion | Result | Evidence |
|---|---|---|
| No horizontal overflow, /dashboard/ (6 and 12) | Pass | `scrollWidth == clientWidth` on all 18 dashboard loads; no scrolling table wrap |
| No overflow on any /dashboard/rows/ view (every link: net, earnings, spending, each category) | Pass | 28 distinct rows pages x 3 widths; only hits are the 1px clipped screen-reader `thead` cells (false positive, `.table--stack thead` clip) |
| Net savings and Result visible | Pass | trend table cells inside viewport at all widths (e.g. 390: right 355 of 390) |
| axe `scrollable-region-focusable` | Pass | none on any page |
| Click-through sums equal figures | Pass | 168 checks, 0 mismatches (rows sum = footer = dashboard figure) |
| SVG text at least 12 px | FAIL | see bugs |

## Bugs
| ID | Task | Severity | Steps | Expected | Actual |
|---|---|---|---|---|---|
| B-4 | T-107 | Medium | Dashboard at 768 wide (`docs/qa/sprint10b/dash-2026-08-r12-768.png`) | Chart text at least 12 px | Between 720 and about 1000 px the wide chart is scaled down; axis and month labels render at 9.97 px (e.g. "50k", "0", "1L" in `#tr-es`). The phone variant only applies below 720 |
| B-5 | T-107/T-103 | Low-Medium | Any dashboard with spending, all widths | Segment number text at least 12 px | Donut segment badge "1" renders at 10.9 px at 390, 768 and 1280 |
| B-6 | dashboard (not part of this round) | Low | User with no investments, any width | axe clean | axe `landmark-unique` (moderate, best-practice): two sections named "Investments" (`.kpi--wide`). Looks pre-existing for the empty-investments state; not caused by this fix |

## Not done / not tested
- T-119 live verification (all of part 2), e2e run, axe on /salary/ and the salary card (the Salary card text with no employer name was only seen in a screenshot: "Add your employer name to check your salary credit against your bank statement").
- Keyboard-only walk and screen reader pass.

## Cleanup
Both test users (qa-s10b) deleted via the app's delete-all dialog (`/account/deleted/` twice; 0 rows in DB). `owner@example.test` untouched. Incidents logged: none (developer disclosed the browser was not checked; the 390 fixes hold, 768 was missed).
