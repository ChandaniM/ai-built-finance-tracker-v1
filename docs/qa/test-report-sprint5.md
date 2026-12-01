# Test report, Sprint 5 (dashboard: earnings and spending), 2026-12-02

Tester S5. Scope: T-047, T-049, T-050, T-052, T-053, T-054. Dev claim file (claim only): docs/reports/2026-12-01-dev-C.md.
Live app was newer than commit 745fcc6 (the /dashboard/ page exists and renders), so no image rebuild.

## Verdicts
| Task | Verdict |
|---|---|
| T-047 calculation service | Verified (by tester) |
| T-049 month picker, period total | Failed (S5-1), set In progress |
| T-050 layout, earnings/spending/net savings | Failed (S5-2), set In progress |
| T-052 empty state | Verified (by tester) |
| T-053 performance | Verified (by tester) |
| T-054 maths tests | Verified (by tester) |

The numbers, states and performance are correct. T-049 and T-050 fail on design conformance only (touch targets and picker styling), see bugs.

## Commands and evidence
| Check | Command / method | Real output |
|---|---|---|
| Full suite | `docker compose run --rm -e DB_NAME=qa_s5 test` | `589 passed, 300 warnings in 73.47s`. No failures (privacy and others all green at that moment) |
| Perf test (dev's) | same run | `MEASURED dashboard, 5000 rows: 24 ms, 11 queries` |
| Ruff, dashboard files | `python -m ruff check --no-cache src/apps/dashboard tests/unit/dashboard`; `ruff format --check` | `All checks passed!`; `8 files already formatted` |
| Ruff, whole repo | `python -m ruff check --no-cache src tests` | `Found 5 errors` (E501/I001) ONLY in other developers' files: imports/parser_sip.py, investments/models.py, investments/parsing.py, tests/unit/imports/test_parser_sip.py. Not counted against S5 |
| Index | pg_indexes on live DB | `txn_user_date_idx` present on ledger_transaction |
| Browser perf | puppeteer, own user with 5,000 transactions over 24 months, live app, 5 loads | time to first byte 21-23 ms; load complete 42-44 ms; wall 115-132 ms. Far under 2 s |

Note: requirements-dev.txt lists ruff but it was not importable in the test container until installed by hand (`pip install ruff`); minor tooling note.

## Hand calculation (own throwaway user, seed in docs/qa/sprint5-screens/seed.py)
Refund counted as income (Owner decision 2026-12-01, decisions.md). Transfers and investment purchases excluded.
| Month | Earnings (hand) | Spending (hand) | Net savings (hand) | App showed (browser) | Match |
|---|---|---|---|---|---|
| Oct 2026 (deficit) | 60,000.00 + 1,499.50 refund = 61,499.50 | 45,000.00 + 21,234.75 + 9,999.99 (dated 31 Oct) = 76,234.74 | -14,735.24; overspent 24.0% | 61,499.50 / 76,234.74 / -₹14,735.24 / "Overspent by 24.0%" | Yes |
| Nov 2026 | 120,000.00 (dated 1 Nov) + 312.40 interest = 120,312.40 | 33,333.33 + 4,444.44 + 1,000.01 (30 Nov) = 38,777.78 | 81,534.62; kept 67.8%; +96,269.86 vs Oct | ₹1,20,312.40 / ₹38,777.78 / ₹81,534.62 / 67.8% / "₹96,269.86 more than October" | Yes |
| Dec 2026 (current) | 12,34,567.89 | 1,05,000.00 | 11,29,567.89; 91.5%; +10,48,033.27 vs Nov | ₹12,34,567.89 / ₹1,05,000 / ₹11,29,567.89 / 91.5% / ₹10,48,033.27 | Yes |
Excluded rows (transfer 15,000 and 50,000; investment 20,000, 25,000, 5,000) did not change any figure. Month boundary rows (31 Oct, 1 Nov, 30 Nov, 1 Dec) landed in the right months.

## Criteria table
| Criterion | Task | Result | Evidence |
|---|---|---|---|
| Earnings, spending, net savings match hand calculation | T-047, T-054 | Pass | table above; unit tests in the 589 passed |
| Investment and transfer excluded; net savings never combined with investments | T-047, T-050 | Pass | Dec and Oct figures above; no investment figure on the page |
| Month picker defaults to current month | T-049 | Pass | `/` and `?month=abc` and `?month=2030-01` all show December 2026 |
| Past months work | T-049 | Pass | Oct, Nov, Sep (no data) rendered, prev/next and trend links navigate; keyboard Enter works |
| Picker meets design (touch targets, joined control) | T-049 | FAIL | S5-1 |
| Deficit not by colour alone | T-050 | Pass | Oct: minus sign, down arrow, words "Deficit: you spent ₹14,735.24 more than you earned", "overspent" in trend, hatched spend bar. Text white on #1F3A5F (11.5:1, computed) |
| Indian grouping | T-050 | Pass | ₹12,34,567.89, ₹1,20,312.40 |
| dd/mm/yyyy | T-050 | Not applicable | The dashboard shows only month names, no day dates. Not tested elsewhere |
| Layout matches prototype 18 (Harbour+Signal, labelled sidebar) | T-050 | Partly | Sidebar, hero, KPI cards, trend match. Gaps below (S5-2, S5-3) |
| Empty state: no zeros, prompts step 2 | T-052 | Pass | Empty user at 1280 and 390: text has no "₹0"; "Finish step 2" button and list; skipped-step callout. `?month=` on an empty user still shows empty state |
| No-data month shows words not zeros | T-052 | Pass | Sep 2026: "No earnings or spending in September 2026" |
| Index on user and date; under 2 s at 5,000 rows | T-053 | Pass | see perf rows above |
| Layout at 390 | T-050 | Pass | No horizontal overflow on any state (scrollWidth check), 390 screenshots |
| Keyboard and visible focus | T-049, T-050 | Pass | 3 px focus ring (white on navy sidebar, blue #2B50AA in content), logical tab order, skip link works; screenshot focus-prev-month-1280.png |

## Bugs
| ID | Severity | Steps | Expected | Actual |
|---|---|---|---|---|
| S5-1 | Medium | Open /dashboard/ at 390 px, measure Previous/Next month | tokens.md: on phone every button >= 44 px ("0 under 44") | Prev/Next are 37 x 44 px (37 x 36 at 1280). Width 37 is under 44. Month label text sits directly against both buttons with no gap (visible in screenshots), prototype has a joined bordered control with padding |
| S5-2 | Medium | Same page, measure the 6-month trend month links (May, Jun...) | >= 44 px on phone, per tokens.md | 48 x 24 px on phone, 56 x 24 px on laptop. These are the "jump to month" controls. Meets WCAG 2.2 AA minimum (24 px) but contradicts the design token rule |
| S5-3 | Low | Compare with prototype 15, 18, 19 | Prototype elements | Missing: sparkline on Spending card, empty-state illustration, "Back to <month>" button in no-month state, time-of-day greeting. Dev disclosed the sparkline and greeting gaps. Investment cards and donut are S6/T-103 by plan |
| S5-4 | Low | View Dec with 105000 spending | consistent decimals | ₹1,05,000 shows no decimals while ₹12,34,567.89 does, side by side in one line (inr filter drops .00). Also appears in prototype, so cosmetic |

Dev disclosures checked: the dev said live-server and screenshot checks were NOT run and phone layout was "not viewed". Honest; I ran them. No contradiction found, so no incident logged. Dev's claimed counts (541/580 passed) were from a time with other developers' work in flux; my run is 589 passed, consistent with the claim of the 6 tasks' tests being green.

## Not tested
- dd/mm/yyyy on dashboard (no day dates there).
- Screen reader run (no tool); only aria labels read in the DOM text.
- axe automated scan (planned T-061).
- Dark mode, tablet widths other than 1280 and 390.
- Security: only checked that other users' data is excluded by the dev unit test (it passed) and that `?month=` junk falls back; no injection path (regex-validated). Secrets and logging: services.py has no logging.
- Live DB lacks investments_holding table (another developer's migration not applied to the live DB); my cleanup used FK introspection because `user.delete()` failed. Not an S5 defect, but the live app DB is behind the code.

## Cleanup
Throwaway users qa.s5.main, qa.s5.empty, qa.s5.perf deleted: `deleted users 3 remaining qa.s5 users 0`.
Artifacts: docs/qa/sprint5-screens/ (screenshots, seed.py, browser.js, browser-run.log).
