# QA report, Sprint 4 (T-116, T-035 to T-041), tester S4, 2026-12-02

Method: re-ran everything myself. Live app container (http://localhost:8000) driven by puppeteer at 1280 and 390 (`docs/qa/sprint4-screens/flow.js`, `flow2.js`, fixtures in `sprint4-screens/fixtures/`, screenshots `1280-*.png`, `390-*.png`). Ledger and files checked inside the app container with `manage.py shell`. Throwaway users `qa-s4-*` deleted with `delete_account` (0 remain).

## Verdicts
| Task | Verdict |
|---|---|
| T-116 seam | Verified |
| T-035 mapping | Verified |
| T-036 preview + confirm-with-errors | Verified (open Medium B-1) |
| T-037 CSV template | In progress (Failed): B-2, page scrolls sideways at 390 |
| T-038 PDF message | Verified |
| T-039 bank commit | Verified |
| T-040 integration tests | Verified |
| T-041 masking | Verified (5-8 digit decision accepted, see below) |

## Evidence
| Check | Result | Evidence |
|---|---|---|
| Full suite | Pass | `docker compose run --rm -e DB_NAME=qa_s4 test` -> `589 passed, 300 warnings in 67.37s` (no privacy failures) |
| Ruff | Claim "not installed" is half wrong | Host `.venv/bin/ruff` 0.17.6 exists. Not in the test image (the compose command installs it only inside the default run, `docker compose run test ruff` fails). `ruff check src tests`: 3 errors, all in untracked non-S4 files (`parser_sip.py` E501, `investments/models.py` E501, `investments/parsing.py` I001). `ruff format --check`: 2 files (`dashboard/services.py` or `ledger/models.py`), not S4. S4 files clean |
| Upload -> mapping (wrong guess) | Pass | `wrong_guess.csv`: guess put "Value Date" as Date, "Txn Date" "Choose a field". Corrected via selects; preview showed the right rows |
| Unknown headers reach mapping | Pass | `bank_unknown_columns.csv` and `unknown_valid.csv` (Posted/Details/Out/In/Closing) both land on `/imports/<id>/mapping/`; submit with nothing chosen -> 400 with error, nothing saved |
| Ledger totals | Pass | User flow 1 DB: income 85620.00 + 200, expense 31400.50 + 125 (second file), transfer 10000.00, investment 5000.00. Preview "How it will be counted": Spending 31,400.50, Income 85,620, Transfers 10,000, Investments 5,000. Matches README 85,620.00 / 31,400.50 / 54,219.50 |
| Refund and interest = income | Pass | rows "SAVINGS INTEREST" and "REFUND MADEUP SHOP" type income, category None |
| Default category "Other" | Pass | all expense rows category Other; income rows None |
| Confirm with errors | Pass | `bank_bad_rows.csv`: preview "Import 3 rows, skip 3", required checkbox, POST without ack to BOTH `bank-confirm` and `confirm` -> back to preview "would be skipped", batch still pending. With ack (keyboard Space then Enter): "Imported 3 rows. Skipped 3 rows. The original file has been deleted." Fix-and-reupload link present |
| All-or-nothing | Pass | shell: CHUNK=3, 2nd insert raises after 6 rows really inserted: ledger rows after 0, batch `previewed`, file still on disk |
| Original deleted after confirm | Pass | file `a7a6...csv` existed before, `False` after confirm via browser |
| Masking | Pass | "A/C 123456789012" shows and stores `XXXXXXXX9012`. 5-8 digit decision: accepted; dates and cheque numbers would be damaged, residual gap documented in masking.py and decisions.md. Note UPI refs of 9+ digits are masked too (documented) |
| PDF message | Pass | fake.pdf -> `/imports/pdf/` "PDF statements are not supported yet", template offered, nothing stored; no overflow at 390 |
| CSV template | Pass at 1280 | `/imports/template.csv` 200, text/csv, attachment, body `Date,Description,Debit,Credit` |
| Old confirm route | Pass | see confirm-with-errors |
| User isolation | Pass | user B: GET mapping/preview 404; POST bank-confirm, confirm, cancel 404; tags GET 405 |
| Logs | Pass | `docker compose logs app`: 0 hits for descriptions, amounts, headers; only status lines |
| Keyboard | Pass | mapping selects set by type-ahead, Tab to "Continue to review", Enter; preview tab order: tag selects, Save tags, Import, links, cancel; focus outline 3px solid everywhere |
| Screens vs prototype 11-14 | Partly matches | Mapping matches 11 closely. Preview (12) differs: no per-row category column, no "already imported" count, no inline problem rows (problems in a separate table), no All/Problems toggle styling. Done screen (13) is a flash message on the Imports page, not a dedicated screen. Unreadable (14) is the index error / zero-row preview. Developers declared the category and dedupe gaps; not S4 criteria |

## Bugs
| ID | Sev | Task | Steps / expected / actual |
|---|---|---|---|
| B-1 | Medium | T-036 | Preview: pick "Transfer"/"Investment" in the selects, click "Import 10 rows" without pressing "Save tags" (separate form). Expected: choices applied or a warning. Actual: tags silently dropped; ledger got expense 46,400.50, transfer/investment none (reproduced, user c1). Mitigated only by help text. Fix: put selects and confirm in one form, or save tags on confirm |
| B-2 | Medium | T-037 | At 390 px `/imports/template/` scrolls sideways by 51 px (TABLE overflows). Expected no horizontal scroll (Sprint 3 precedent). Screenshot `390-32-template.png` |
| B-3 | Low | T-036/T-039 | Imported transactions are not listed anywhere: Expenses page is "manual entries only" and shows total 0 after an import; only dashboard totals include them. Not an S4 criterion; CEO/Owner to decide whether a list is wanted |
| B-4 | Low | T-036 | Preview with 0 problem rows still shows a "Rows and columns we could not read" card for an ignored column ("Column not recognised; it is ignored"), contradicting "Rows with problems 0" |
| B-5 | Low | T-035 | Re-saving the mapping replaces staged rows, so saved tags are lost (developer-declared) |

## Not tested
Screen reader; axe (T-061); XLSX bank file through the browser; files over 1,000 rows in the browser; dashboard page (parallel tester; test user had no onboarding); CSV template at 390 beyond the overflow; the "mapping saved per user for next upload" behaviour live; concurrent double-confirm.

## Incidents
None new. Developer A's addendum said ruff is "not installed ... on the host": untrue, host `.venv/bin/ruff` runs (logged in docs/incidents.md is not done by this tester because writes were limited to the files named in the Owner rules; CEO to log).
