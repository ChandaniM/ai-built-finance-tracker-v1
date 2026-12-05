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

## UPDATE: extra round (commit 6f3c96b), same day
### Verdicts (supersede the table above)
| Task | Verdict |
|---|---|
| T-107 | Verified (by tester). B-4, B-5, B-6 fixed |
| T-102 | Verified (by tester) (unchanged) |
| T-119 | In progress. Feature works; bug B-7 (phone layout of /salary/) found |

### Regression (rerun on 6f3c96b)
`docker compose run --rm -e DB_NAME=qa_s10b2 test`: `876 passed, 1 skipped`. ruff check: All checks passed; format: 197 files already formatted. `makemigrations --check --dry-run`: No changes detected. e2e after `docker compose restart app`: `154 passed, 0 failed`.

### T-107 at 320, 390, 600, 768, 900, 1024, 1280, 1440 (496 pages: dashboard 6 and 12 months x Aug/Nov/Dec, plus every rows view reached by click-through)
| Criterion | Result | Evidence |
|---|---|---|
| Every chart and donut text at least 12 px | Pass | smallest rendered text per width: 320 12.38, 390 12.38, 600 12.23, 768 12.38, 900 12.17, 1024 12.38, 1280 12.38, 1440 12.38 (0 elements under 12) |
| No horizontal overflow | Pass | no `scrollWidth > clientWidth`, no scrolling wrap, on any page; the only 43 element hits are the 1px clipped screen-reader `thead` cells at 320/390 |
| axe: landmark-unique, scrollable-region-focusable | Pass | 0 violations of any kind on all 496 pages |
| Net savings and Result visible | Pass | cells inside the viewport at every width |
| Click-through sums equal figures | Pass | 448 checks, 0 mismatches. Console/CSP: none |

### T-119 live (user A: take-home 85,000, employer "Acme Technologies Pvt Ltd"; fixture `tests/fixtures/generated/s10b_salary.csv`)
| Criterion | Result | Evidence |
|---|---|---|
| Employer name field in Edit details | Pass | saved; audit `profile_edit / Profile:employer` |
| No employer name: friendly message | Pass | card "Add your employer name to check your salary credit against your bank statement." plus button; /salary/ "You have not added your employer name, so nothing is checked." (`T119-card-no-employer-1280.png`) |
| Exact credit "NEFT-ACME TECHNOLOGIES PRIVATE LIMITED" 85,000.00 (Jan) | Pass | card "Salary credited 85,000.00: verified" (`T119-card-verified-1280.png`) |
| 83,000.00 (Feb) | Pass | "differs by 2,000.00 ... 2,000.00 less than your take-home" with Accept/Reject (`T119-card-differs-1280.png`) |
| Accept, then Reject | Pass | Accept: "accepted by you"; Reject on /salary/ row: "Rejected", card "No salary credit found". Audit rows: `salary_accept` and `salary_reject` with object type `SalaryMatch` and the match UUID only (DB query); app log: 0 lines with amounts or employer |
| Other company credit not matched | Pass | Mar "NEFT-GLOBEX CORPORATION SALARY" 85,000.00 and Nov "SALARY ACME TEST LTD": "No salary credit found" |
| Salary change re-evaluates | Pass | take-home 83,000: Feb verified, Jan differs; restored 85,000 |
| Isolation | Pass | user B (employer "Acme Technologies") sees "No credit mentioning Acme Technologies was found", only B's own credit matches B's own employer; B POST to A's accept/reject ids: 404 (4 of 4); GET: 405 |
| Delete-all | Pass | salary_salarymatch rows for A and B: 4 before, 0 after the app's delete-all dialog |
| Export | Pass | zip contains `salary_matches.csv` (`date,credited,status,difference`, 3 rows, no ids) and `employer_name` in `profile.csv` |
| axe on /salary/ and the card, 1280 and 390 | Pass | 0 violations (incomplete: color-contrast only, the usual pills, not individually computed) |
| Visual consistency | Pass at 1280 (card and page reuse the dashboard card/table/pill styles); FAIL at 390 for /salary/ (B-7) | screenshots `T119-*` |
| "The dashboard month uses the credited salary" | see verdict below | |

### Verdict on "the dashboard month uses the credited salary"
Not built as written, but nothing is broken and the intent is met in effect. Dashboard Earnings is the sum of the month's ledger income credits (Jan 85,000.00, Feb 83,000.00 while it "differs", unchanged after Accept and after Reject; June with no data shows no earnings figure). So a credited salary is already what the month uses, and the verification result never changes a figure. The plan text also said matched months override an onboarding-month default (OQ 7, default answer to OQ 19: show the onboarding take-home "not verified" for a month with no credit). That default is not built: a month with no matching credit shows "No salary credit found" and no take-home figure, and earnings stay at 0 or what was imported. Developer S disclosed this (decisions 2026-12-05 item 5), so no incident. The Owner must decide whether the plan line stands as "earnings come from credits; verification is advisory" (my reading of A-3 in the requirements is that the typed salary is the earnings source of truth, which conflicts with the plan line; BA/Owner to settle). I count the criterion as met in the sense that earnings use credited amounts, and flag the OQ 19 "not verified" default as unbuilt.

### Bugs (extra round)
| ID | Task | Severity | Steps | Expected | Actual |
|---|---|---|---|---|---|
| B-7 | T-119 | Medium | Sign in with 3 matched credits, open /salary/ at 390 wide (`docs/qa/sprint10b/T119-salary-page-390.png`) | Table fits, or stacks like the other tables | The 5-column table overflows the page (`scrollWidth` 528 in 390): Result and "Your decision" columns (the Accept/Reject buttons) are off-screen. Workaround: the dashboard card has the buttons. Same defect class as B-1 |
| B-8 | T-119 | Low | Reject a differing credit, open that month's card | Card says a credit was rejected | Card says "No salary credit found from ... this month" although a (rejected) credit exists; review page shows "Rejected" correctly |

### Not tested
Screen reader pass, keyboard-only walk, computed contrast of pills (axe "incomplete"), the delete-all button without account deletion (matches removed only observed via account deletion through the same dialog), short employer name false match (2 letters, dev disclosed).

## Cleanup
Both test users (qa-s10b) deleted via the app's delete-all dialog (`/account/deleted/` twice; 0 rows in DB). `owner@example.test` untouched. Incidents logged: none (developer disclosed the browser was not checked; the 390 fixes hold, 768 was missed).
