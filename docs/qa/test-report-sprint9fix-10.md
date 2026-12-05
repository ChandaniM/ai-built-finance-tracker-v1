# Test report: Sprint 9 fix round 2, T-101 race follow-up, Sprint 10 (2026-12-05)
Tester, commit 8d46f02. Scripts: `docs/qa/sprint10/scripts/` (state and cookies kept outside the repo). Screenshots: `docs/qa/sprint10/`. Data: `docs/qa/sprint10/data/`. T-119 not verified (out of scope).

## Verdicts
| Task | Verdict |
|---|---|
| T-118 | Verified (by tester) (round 2 passes) |
| T-104 | Verified (by tester) (round 2 passes) |
| T-101 race follow-up | Pass for what could be tested (see below); T-101 stays Verified |
| T-103 | Verified (by tester) |
| T-106 | Verified (by tester) |
| T-102 | In progress (fail, bug B-1) |
| T-107 | In progress (fail, bugs B-2, B-3) |

## Regression
| Check | Result |
|---|---|
| `docker compose run --rm -e DB_NAME=qa_s10 test` (live tree, includes Dev S's uncommitted T-119 work) | `857 passed, 1 skipped` |
| Same suite on a `git archive HEAD` copy (+ git-ignored generated fixtures), run with `docker run` on the compose network | `857 passed, 1 skipped` (without the generated fixtures: 4 failed, file-not-found, environment only) |
| `.venv/bin/ruff check src tests` / `ruff format --check` | All checks passed / 192 files already formatted |
| `makemigrations --check --dry-run` on HEAD copy | `No changes detected`. On the live tree it reported pending migrations (privacy, salary) = Dev S's uncommitted T-119 work, not HEAD |
| `node tests/e2e/run.js` after `docker compose restart app` | `154 passed, 0 failed` |
| CSP / console errors on every page visited (1280 and 390) | none (the one 400 console line is the deliberate age-17 refusal) |

## T-118 (round 2)
| Criterion | Result | Evidence |
|---|---|---|
| Audit names changed fields, no values | Pass | DB `privacy_auditevent` after edits: `profile_edit / Profile:name,salary`, `Profile:slip`, `Profile` (no change). No amounts or names stored |
| JS-on rejected slip says reason plus slip kept | Pass at 1280 and 390 | .exe: "That file is not a PDF, JPG or PNG. Only those three are accepted. Choose the file again. Your current slip is kept if you save now."; 25 MB: "That file is 25.0 MB. The limit is 10 MB. ... kept if you save now." Shots `T118-slip-*-js-*.png` |
| Age 17 refused, nothing changed | Pass | `T118-age17-1280.png` |
| Valid replace saved | Pass | audit `Profile:slip` |

## T-104 (round 2)
| Criterion | Result | Evidence |
|---|---|---|
| No mid-word breaks at 1280 and 390 | Pass | Range-rect scan of every visible word in `/expenses/` rows (Oct, Nov): only one word split, the 108-character unbroken test string (cannot fit any line); no horizontal overflow (scrollWidth = clientWidth). Shots `T104-expenses-{nov,oct}-{1280,390}.png` |
| category_change audit event | Pass | 16 recategorisations gave 16 `category_change / Transaction` rows, no amount or name stored |
| Category totals update | Pass | Nov donut before: Other 100.0%. After recategorising through the UI: Housing 25,000.00 84.7%, Food 3,201.15 10.8%, Shopping 1,000.00 3.4%, Transport 320.00 1.1%, total 29,521.15. Hand check against my CSV: 25000/29521.15=84.69, (2500.75+700.40)=3201.15, correct. Shots `T103-donut-{before,after}-recategorise-1280.png` |

## Wording ("Gain")
- Grep of `src/templates src/apps src/static`: remaining "gain" hits are CSS class names and the internal key only (`pill--gain`, `gl gain`, `--c-gain`, `pl.py` key). No visible text.
- Rendered pages, with class/id/href attributes stripped, scanned for "gain" in text, titles, aria and alt: dashboard (Aug, Nov, Dec 12-month), investments, account, categories, rows pages, holdings preview (SIP and stock upload), login and sign-up (sign-in panel) at 1280 and 390: no hits. Pass.

## T-101 race follow-up (8d46f02)
- The overlapping-preview race cannot be built through the UI: a new upload finishes the earlier preview ("This import was already finished"). So the `IntegrityError` branch itself was not reproduced in a browser; it is covered only by the developer's test `tests/integration/test_dedupe_import.py`, which passes in my full run.
- What I did: 4 rounds of 3 parallel POSTs of the same confirm. Result: all HTTP 200, no 5xx, no traceback in app log, exactly 3 rows imported per round (DB), no duplicates. Friendly message text itself: not seen in a browser.

## T-103 (donut + table): Pass
Hand-checked for Aug to Dec: Aug Housing 30,000.00 66.7% / Shopping 15,000.50 33.3%; Sep 88.2% / 11.8%; Oct Housing 25,000.00 79.6, Food 4,499.50 14.3, Utilities 1,450.75 4.6, Transport 450.25 1.4; Dec 92.6 / 7.4. All match my own division. Totals equal the Spending figure. Note: percentages are rounded and can sum to 99.9 (Oct) while the footer says 100% (dev disclosed; Low). Donut at 1280 and 390 renders and is readable.

## T-106 (export): Pass
Downloaded via the browser (puppeteer download), unzipped, read.
- Files: profile, transactions, holdings, categories, import_batches CSVs. `transactions.csv` has 26 rows = 26 DB rows for the user. Dates dd/mm/yyyy; amounts 2 decimals; units 4 decimals.
- Formula escaping: descriptions `=HYPERLINK(...)`, `@SUM(1+1) CAFE`, `+CMD|...`, `-2+3 GROCERY` are exported with a leading apostrophe.
- Isolation: A's export has no user B text (`USERB`, `ZZZ`), B's has none of A's. GET gives 405 (POST only). Two `export` audit rows in DB, no object or amount.
- No account numbers, hashes or file names exported (the bank's own masked text inside a description is kept).

## T-107 and T-102 hand checks
- Deficit month (Aug: earned 40,000.00, spent 45,000.50, net -5,000.50): shown as hatched bar below the zero line, "down-arrow -5k" label, table text "overspent", hero "Deficit: you spent 5,000.50 more than you earned". Readable in greyscale (`T107-net-chart-grayscale-1280.png`). 6 and 12 month ranges both work (12 rows in table, Jan to Dec labels). Pass at 1280.
- T-102: 133 checks over Aug to Dec: every link on the dashboard (hero net, Earnings, Spending, every category, every trend Earned and Spent cell) opened; the sum of listed rows equals both the page footer and the figure on the dashboard, to the paisa. No mismatch. Bad input: `kind=bogus`, malformed or other-user category ids give 404; garbage month, SQL-style text and out-of-range months give 200 with no data; no 500. User isolation of the category id passes.

## Bugs
| ID | Task | Severity | Steps | Expected | Actual |
|---|---|---|---|---|---|
| B-1 | T-102 | High | Sign in, open `/dashboard/rows/?kind=net&month=2026-11` or `kind=spending` at 390 wide (`S10-rows-net-aug-390.png`); also at 1280 with a long description (`S10-rows-spend-nov-1280.png`) | Amount, category and totals visible, like the other tables (stacked cards at 390) | Table is 1156 to 1246 px wide inside a 320 px box (950 at 1280): Category and Amount columns, and the footer totals, are off-screen. At 390 even a normal month hides the amounts. A long unbroken description stretches the table. axe: `scrollable-region-focusable`, serious, the scroll region cannot be reached by keyboard |
| B-2 | T-107 | Medium | Dashboard at 390 (`S10-dash-aug-deficit-390.png`) | Chart text legible | Chart axis and month labels render at about 5.3 px (viewBox scale 0.44); unreadable |
| B-3 | T-107 | Medium | Same page, trend table | Table fits or scrolls with a visible cue | Table is 466 px in a 320 px box: Net savings and Result columns (the deficit word) cut off, no scroll cue, not keyboard focusable. Other tables on the page use stacked cards at 390 |

## axe (wcag2a/aa, 2.1, 2.2 aa, best-practice) at 1280 and 390
Dashboard (3 variants), investments, account, categories, rows pages: no violations except B-1. "Incomplete" color-contrast items are the aria-hidden arrow glyphs and header cells only (same as earlier sprints; not computed individually this round, so contrast of these is not tested).

## Not done / not tested
- T-119 (out of scope). Friendly race message in a browser (cannot be triggered; see above). Opening the CSVs in a real spreadsheet app (read as text only). Screen-reader pass of the new charts (not tested). Performance run of the new dashboard queries beyond the suite's 5000-row test (15 ms, 14 queries, from pytest output). Keyboard-only walkthrough of the new pages (only axe).
- Round count: T-118 and T-104 passed round 2. T-102 and T-107 are first-time failures; no same-task twice failure.

## Cleanup
Test users A and B deleted through the app's delete-all dialog; DB shows 0 `qa-s10*` users and 0 rows left; `owner@example.test` untouched. Incidents logged: none (developer claims matched what I found; they disclosed that nothing was browser-tested).
