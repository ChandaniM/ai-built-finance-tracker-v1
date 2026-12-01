# Test fixtures (T-010)

All data is FICTIONAL (fake employers, funds, symbols, names). Written by the tester; status
`Done (self-reported)` because the author cannot verify own work. A developer or second reviewer
should re-check the hand calculations below.

Regenerate: `.venv/bin/python tests/fixtures/generate_fixtures.py` (small files, committed) and
`... --large` (oversized and row-cap files into `tests/fixtures/generated/`, gitignored, not committed).
The script asserts the totals below; the arithmetic here is done by hand.

## Files and expected results
| File | Purpose |
|---|---|
| bank_statement.csv / .xlsx | 10 rows, columns Date (dd/mm/yyyy), Description, Debit, Credit, Balance. Opening balance 50,000.00 |
| sip_holdings.csv / .xlsx | 3 SIP funds: Fund Name, Units, Invested Amount, Current Value |
| stock_holdings.csv / .xlsx | 3 stocks: Symbol, Quantity, Buy Price, Current Price |
| stock_zero_invested.csv | One holding with buy price 0.00 (bonus shares): P/L % must not divide by zero |
| bank_bad_rows.csv | 6 data rows: 3 good (rows 1, 3, 5), 3 bad (row 2 invalid date 31/02, row 4 amount "abc", row 6 no debit and no credit). Expect 3 imported candidates, 3 error lines with row numbers |
| bank_unknown_columns.csv | Headers Foo, Bar, Baz, Qux: must trigger the column-mapping screen, nothing auto-mapped |
| wrong_type_fake.exe | Harmless text with "MZ" header: reject by extension and content |
| png_disguised_as_statement.csv | PNG magic bytes with .csv name: reject by content sniff |
| notes.txt | Plain text: reject (not in allow-list for statements) |
| empty.csv, header_only.csv | Zero bytes; header with no rows: clear error, nothing stored |
| generated/oversized_10mb_plus_1.csv | 10,485,761 bytes (10 MB + 1): reject on size (FR-4/FR-24) |
| generated/rows_20000.csv | Exactly 20,000 rows: accepted at the cap |
| generated/rows_20001.csv | 20,001 rows: rejected by row cap |
| generated/rows_1000.csv | 1,000 rows: must finish under 10 s (FR-7 performance target) |

## Hand-calculated totals: bank_statement (month Oct 2026)
Credits: 85,000.00 (salary) + 120.00 (interest) + 500.00 (refund) = **85,620.00**.
Debits: 25,000.00 + 3,200.50 + 1,450.75 + 10,000.00 + 5,000.00 + 1,299.00 + 450.25 = **46,400.50**.
- Transfer to own savings (10,000.00) is tagged transfer: excluded from spending.
- SIP auto debit (5,000.00) is an investment purchase: excluded from spending (counted under invested).
- **Spending** = 46,400.50 - 10,000.00 - 5,000.00 = **31,400.50**.
- **Earnings** = **85,620.00** (assumes the refund and interest credits count as income, as the generic rule "credits are income" in plan T-039 says; this is an assumption to confirm).
- **Net savings** = 85,620.00 - 31,400.50 = **54,219.50**.
- Closing balance = 50,000.00 + 85,620.00 - 46,400.50 = 89,219.50 (matches last Balance cell).
- Row count 10; 7 debits, 3 credits.

## Hand-calculated totals: sip_holdings
| Fund | Invested | Current | P/L | P/L % |
|---|---|---|---|---|
| Growth A | 10,000.00 | 11,500.00 | +1,500.00 | +15.00% |
| Value B | 10,000.00 | 9,000.00 | -1,000.00 | -10.00% |
| Index C | 20,000.00 | 22,000.00 | +2,000.00 | +10.00% |
| **Total** | **40,000.00** | **42,500.00** | **+2,500.00** | **+6.25%** (2,500 / 40,000) |

(Rows A and B are the two US-4 cases.)

## Hand-calculated totals: stock_holdings
| Symbol | Qty x buy = invested | Qty x price = current | P/L | P/L % |
|---|---|---|---|---|
| FAKEA | 10 x 100.00 = 1,000.00 | 10 x 115.00 = 1,150.00 | +150.00 | +15.00% |
| FAKEB | 50 x 200.00 = 10,000.00 | 50 x 180.00 = 9,000.00 | -1,000.00 | -10.00% |
| FAKEC | 7 x 1,234.50 = 8,641.50 | 7 x 1,300.25 = 9,101.75 | +460.25 | +5.33% (460.25 / 8,641.50 = 5.326) |
| **Total** | **19,641.50** | **19,251.75** | **-389.75** | **-1.98%** (389.75 / 19,641.50 = 1.984) |

stock_zero_invested.csv: FAKEA as above; FAKEZ 5 x 0.00 = 0.00 invested, current 250.00, P/L +250.00, % undefined (show "n/a", no crash).

## Notes
- Rounding: ROUND_HALF_UP to 2 decimals for percentages; confirm with the architect when T-045 is built.
- XLSX files are written by openpyxl 3.1.5 itself (T-010 fix, 2026-12-01; headers are string cells, amounts numeric cells, dates text). They were re-opened with openpyxl (read-only, data_only) and give the same rows as the CSV twins; **not opened in Excel**. The import tests in `tests/unit/imports/` read them too.
