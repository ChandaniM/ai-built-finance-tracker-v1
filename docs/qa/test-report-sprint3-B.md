# Test report Sprint 3, Track B (Tester 2), 2026-12-01

Commit under test: 8a39a15 (images rebuilt by CEO). Evidence: `docs/qa/sprint3-screens/B/probe-run.txt` (raw output of
`qa_probe_B.py`), screenshots `docs/qa/sprint3-screens/B/b-*.png`, scripts `qa_probe_B.py`, `shots.js`.

## Where each run happened
| Run | Where | Result |
|---|---|---|
| First `docker compose run --rm test` | shared test DB, while Tester 1 ran too | 430 errors (fixture teardown AssertionError); likely a DB clash, not confirmed |
| Probe script (3 runs) | test container, but own database (`-e DB_NAME=qa_b_probe`, so its own `test_qa_b_probe`), no shared-DB clash | final: 20 passed |
| Full `docker compose run --rm test` | shared DB, run again only after Tester 1's commit 2810cc8 | 430 passed, 206 warnings |
| ruff | host `.venv` | `ruff check src tests`: All checks passed. `ruff format --check`: 1 file unformatted, `tests/unit/test_onboarding_fixes.py` (not Track B) |
| Browser + live | puppeteer on host vs running app, throwaway user `qa-b-throwaway@example.com` created and deleted | see below |

## T-010 fixtures (round 2): Verified
| Check | Evidence | Result |
|---|---|---|
| XLSX open in openpyxl | probe `T010 bank_statement rows 11`, sip 4, stock 4; header cells are str, amounts int/float; zip `testzip()` clean, creator openpyxl | Pass |
| XLSX equals CSV twin | cell-by-cell compare (assert passed) | Pass |
| Bank totals recomputed from XLSX | debits 46400.50, credits 85620, spending 31400.50, net 54219.50, closing 89219.50 = last Balance; running balance chain checked on every row | Pass (matches README) |
| SIP | invested 40000, current 42500, P/L 2500, 6.25%; rows +15.00, -10.0, +10.0 | Pass |
| Stock | invested 19641.5, current 19251.75, P/L -389.75, -1.9843%; FAKEC +460.25, 5.326% | Pass |
| Fictional | FAKECORP, TESTLANDLORD, MADEUP MART, FAKEPOWER, "Fictional ... Fund", FAKEA..C; account XXXXXX1234 | Pass |
| Generated files | 10485761 B (10 MB+1), rows_1000 (1001 lines), rows_20000 (20001 lines), rows_20001 (20002 lines) | Pass |
Not tested: opening in real Excel. `docs/qa/t010_recheck.py` is Tester 1's scratch script (untracked, stdlib-only XLSX parser, now obsolete because openpyxl is available); it is superseded and was removed.

## T-032 upload safety: Verified
| Criterion | Evidence | Result |
|---|---|---|
| 10 MB+1 rejected, reason, nothing stored | 400 "That file is 10.0 MB. The limit is 10 MB. Nothing was stored."; no file, no batch | Pass (wording nit B-1) |
| rows_20001 rejected, rows_20000 accepted | 400 "more than 20,000 rows"; rows_20000 -> 302 staged | Pass |
| exactly 10 MB passes, size lie (declared 100, real 10 MB+5) rejected | probe lines | Pass |
| .exe, .EXE, .xls, .xlsm, .xlsb, .pdf, no extension, `.csv.exe`, `.csv ` | all 400, nothing stored | Pass |
| PNG named .csv; xlsx bytes named .csv; csv bytes named .xlsx | 400 content-mismatch messages | Pass |
| macro (vbaProject.bin, macrosheets, macroEnabled content type), external links | 400 each | Pass |
| Zip bombs: one 60 MB entry (66 KB zip), 300 entries, 70 entries x 900 KB (63 MB total, my edge case) | all 400, nothing stored ("expands abnormally", "unusual structure", "expands to too much data") | Pass |
| No file name or content echoed | `name.encode() not in r.content` passed | Pass |
Not tested live: a huge (above 10 MB, e.g. 100 MB) body through the running app (covered by the developer's/CEO's `test_upload_size_limit.py`, which passed in the 430-test suite).

## T-033 parser: Verified
| Criterion | Evidence | Result |
|---|---|---|
| bad_rows CSV | good rows [1,3,5]; errors (2,Date), (4,Debit), (6,Debit/Credit) match README | Pass |
| Unknown columns | Foo/Bar/Baz/Qux each flagged "not recognised"; 4 required columns flagged missing; nothing auto-mapped; no batch stored | Pass |
| Extra unknown column beside good ones | row kept, Foo flagged | Pass |
| Edge amounts | negative, 1e5, 0, 1.234, 99999999999999, nan, inf, 29/02/2026, both filled: all reported with the right column; "1,234.50" and 29/02/2028 accepted | Pass |
| 1,000 rows under 10 s | full request incl. DB: CSV 0.021 s, XLSX 0.107 s; 20,000-row XLSX 0.905 s (392 KB) | Pass |
| XLSX formulas never evaluated | `=1+1`, `=SUM(1,2)`, `=cmd|...`, HYPERLINK: amount 2.00 never produced; formula cells read as empty | Pass |
| defusedxml | `openpyxl.xml.DEFUSEDXML == True`; XXE file:///etc/passwd doctype and entity-declaration XLSX -> 400, no "root:" in response | Pass |
Note (not a bug yet): CSV text beginning `=`/`+`/`@` is stored verbatim in `description`. Safe on this page (not displayed, templates escape); must be neutralised when expenses/exports show it (later task).

## T-034 staging, confirm, cancel: Verified (scoped, see caveat)
| Criterion | Evidence | Result |
|---|---|---|
| Rollback on failure mid-commit | patched `ImportBatch.save` to raise (A) and to save-then-raise (B): batch stays `previewed`, `committed_at` None, original file still present (1 file). Both runs 500, nothing half-done | Pass |
| Confirm | status committed, 3 rows kept, storage_key empty, media dir empty | Pass |
| Original deleted after confirm / cancel | file count 0 after each; live app `/app/media/imports` empty after browser run | Pass |
| Cancel | status cancelled, rows [], key "" | Pass |
| Double confirm / cancel after confirm | message "already finished"; committed rows kept | Pass |
| Only the batch written | `Transaction` count unchanged before and after confirm | Pass |
| User isolation | user B confirm/cancel of A's batch -> 404; B's page does not show A's batch; anonymous -> 302; GET confirm -> 405; no CSRF token -> 403 | Pass |
| No logs of contents | 24 caplog records in the full flow; no file name, amount, description or email leaked; live `docker compose logs app` grep for amounts/names/descriptions: 0 hits; import log lines carry batch ids only | Pass |
Caveat (judgement): confirm only flips a status and deletes the file, because the ledger link is S4 work (Owner decision, decisions.md). The atomic block is real (rollback proven), but "all rows or none reach the ledger" CANNOT be tested until T-036/S4 writes ledger rows. I accept Verified for the scope the Owner set. It must be re-verified when confirm writes expenses: re-run the rollback probe with a failure on the Nth ledger insert.
Other observations: a new upload cancels the user's pending batch (1 pending, 1 file); an all-bad file creates no batch.

## Browser (puppeteer, 1280 and 390)
Screens in `docs/qa/sprint3-screens/B/`: b-01 upload, b-02 .exe rejected, b-03 error list, b-04 focus, b-05 confirmed (1280) / cancelled (390).
- No horizontal overflow (scrollWidth equals clientWidth at both widths). Error table has a caption, headers Row/Column/Problem; buttons are 44 px high (Check file, Confirm, Cancel); the layout's "Send a new link" button is 36 px high at 1280 (not Track B).
- Readable at 390; the fixed bottom nav overlapping the table in b-03-error-list-390 is a full-page screenshot artefact, not tested as a bug.
- Not measured: colour contrast of the error table (reuses base styles; not computed).

## Bugs
| ID | Sev | Description | Repro | Expected | Actual |
|---|---|---|---|---|---|
| B-1 | Low | Size message rounds: "That file is 10.0 MB. The limit is 10 MB." | upload 10 MB+1 | a message that shows why it is refused (e.g. "just over 10 MB") | reads as if equal to the limit |
| B-2 | Low | Hint says "20000 rows" without a thousands separator while errors say "20,000" | open /imports/ | consistent "20,000" | inconsistent |
| B-3 | Low | Cancelled batch keeps `row_count`/`error_count` (3/3) while rows are dropped | cancel a batch | counts reset or ignored | 3/3 stored (not displayed) |
| B-4 | Low | `tests/unit/test_onboarding_fixes.py` fails `ruff format --check` (not Track B, owner unknown) | `ruff format --check tests` | clean | 1 file unformatted |
No Critical, High or Medium bugs found.

## Open question: confirm while some rows have errors
Claim: FR-10 (Must) says the user "sees which rows/columns failed and can enter data manually instead"; FR-22 and US-2 only
require the original deleted after confirmation, only parsed records kept. None of them says a file with bad rows must be
blocked, so "confirm with bad rows skipped" does NOT contradict atomic commit: "all-or-nothing" here means the database write
(good rows together, or none), not "every row of the file valid". The risk is different: skipping rows silently changes totals
(a skipped salary row understates earnings) and the original file is deleted on confirm, so the user cannot recover the bad rows.
Recommendation for the Owner: (1) allow confirm with errors, but make it an explicit choice: button text "Import 3 rows, skip 3" plus
a required acknowledgement; (2) show "N rows skipped" on the confirmed-imports list; (3) offer "Fix file and upload again" next to Cancel; and
(4) keep the original file until the user decides (already the case). Alternative if the Owner wants strictness: block confirm when error_count > 0 for rows (keep column warnings non-blocking). My default: option 1.

## Not tested
Real Excel opening; macOS/Windows browsers other than headless Chrome; rate limiting (not built, per dev); host-level giant upload live; a ledger-level atomic rollback (nothing to roll back until S4); colour contrast computation.

## Verdicts
T-010 Verified. T-032 Verified. T-033 Verified. T-034 Verified (scoped; ledger atomicity to be re-proven in S4).

## Incidents
None logged. The developer report was accurate on every claim I checked (tests, timings, live behaviour). One minor omission: the report says 2 failing tests (nav); on 8a39a15 the suite is 430 passed, because the CEO fixed them afterwards.

---
## Low fixes B-1 to B-4 re-check, commit d950d2f (tester, 2026-12-01): all Pass
Live in browser (puppeteer, throwaway user, deleted afterwards):
- B-1: 10 MB + 1 byte file: "That file is just over 10 MB. The limit is 10 MB." 10.06 MB file: "That file is 10.1 MB. The limit is 10 MB." No "10.0 MB". HTTP 400 both.
- B-2: imports page says "CSV or XLSX, up to 10 MB and 20,000 rows."
- B-3: staged a 3-row CSV, clicked cancel: flash "Import cancelled. The file has been deleted."; DB row status cancelled, row_count 0, error_count 0, rows [], storage_key ''.
- B-4: diff of tests/unit/test_onboarding_fixes.py is quote style only (2 lines). Suite 435 passed x3.
Verdicts unchanged: T-032, T-033, T-034 stay Verified. No incidents.
