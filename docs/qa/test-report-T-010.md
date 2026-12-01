# Test report T-010 (fixtures), 2026-12-01, fresh tester

Verdict: **FAIL** (XLSX header cells are malformed). Task set to In progress.

Method: own script `docs/qa/t010_recheck.py` (kept). Did not use README totals or generator asserts.
openpyxl is NOT installed in `.venv` nor in the test container (`ModuleNotFoundError`), so the XLSX files could not be opened with openpyxl. Fallback: stdlib zipfile + XML parse of `xl/worksheets/sheet1.xml`. I did not try to install it (owner rule, local only).

| Criterion | Result | Evidence |
|---|---|---|
| Bank CSV, SIP, stock, zero-invested, bad-rows, unknown-column, empty, header-only, wrong-type (.exe, .txt, PNG-disguised) exist | Pass | `ls tests/fixtures`; PNG magic bytes `89 50 4e 47` seen via xxd |
| XLSX for bank, SIP, stock exist, open with openpyxl | **Fail / not tested with openpyxl** | openpyxl absent. Raw XML shows header cells after column A are `<c r="C1"><v>Debit</v></c>`: numeric cells (no `t=`) holding text. Invalid; Excel/openpyxl will likely error or repair. Same in SIP (`<v>Units</v>`) and stock |
| README totals recomputed | Pass | Bank: debits 46,400.50, credits 85,620.00, 7/3 rows, spending 31,400.50, net 54,219.50, closing 89,219.50, running balance matches every row. SIP: +1,500 / +15%, -1,000 / -10%, +2,000 / +10%, total 40,000 / 42,500 / +2,500 / 6.25%. Stock: 1,000/1,150; 10,000/9,000; 8,641.50/9,101.75; total 19,641.50 / 19,251.75 / -389.75 / -1.98%; FAKEC 5.33%. Zero-invested FAKEZ 0.00 invested, 250.00 current. All match |
| bad rows file matches README (3 good, 3 bad) | Pass | read by eye: rows 2 (31/02), 4 ("abc"), 6 (empty amounts) |
| All data fictional | Pass | regex for 9+ digit runs and PAN pattern: none. Only `XXXXXX1234` masked text |
| Oversized and row-cap files | Pass | oversized_10mb_plus_1.csv = 10,485,761 bytes (ls); rows_1000 / 20000 / 20001 data rows = 1000 / 20000 / 20001 (script count) |
| generated/ git-ignored and untracked | Pass | `git check-ignore -v` -> `.gitignore:23`; `git ls-files` lists none |

## Bugs
1. **High**: XLSX header cells in columns B onward are written as numeric `<v>` text with no `t="inlineStr"` (bank_statement.xlsx, sip_holdings.xlsx, stock_holdings.xlsx). Repro: `unzip -p tests/fixtures/sip_holdings.xlsx xl/worksheets/sheet1.xml`. Expected: string cells for all headers. Actual: only column A headers are strings. Fix in generate_fixtures.py XLSX writer, regenerate, then a tester re-opens with openpyxl.
2. **Low**: README says XLSX "not opened in openpyxl" and openpyxl is not installed, so XLSX parsing tests (T-042/T-043) will need it added to requirements first.
3. **Low (note)**: README assumes refund and interest credits count as income; unconfirmed assumption, not a fixture fault.

## Not tested
XLSX in openpyxl or Excel (library not installed); CSV import through the app (not built).
Incidents: none (README itself disclosed the XLSX was unchecked).
