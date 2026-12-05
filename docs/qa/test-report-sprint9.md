# Test report: Sprint 9 (T-118, T-101, T-104, Profit/Loss wording)

Date 2026-12-05. Tester: Sprint 9 tester. Code state: HEAD `5e69b24` (app and test images rebuilt by the CEO). Developer reports (`docs/reports/2026-12-05-dev-{P,Q,R,profit}.md`) were treated as claims only.
Evidence: `docs/qa/sprint9/` (script `s9.js` + `s9b.js`, raw output `run.log`, `results.json`, `e2e.log`, `allornothing.py`, screenshots at 1280 and 390). Fixtures I generated are in `tests/fixtures/generated/` (git-ignored).

## Verdicts

| Item | Verdict |
|---|---|
| T-118 Edit my details | **Failed** (plan set to `In progress`) |
| T-101 Duplicate upload detection | **Verified (by tester)** |
| T-104 Editable categories | **Failed** (plan set to `In progress`) |
| Profit/Loss wording (commit 2d23f5b) | **Failed** (two user-visible "gain" strings remain) |

## Regression (run by me)

| Check | Command | Result |
|---|---|---|
| Full suite | `docker compose run --rm -e DB_NAME=qa_s9 test` | `819 passed, 1 skipped in 110.39s` (skip is the pre-existing nav parametrize) |
| Lint | ruff 0.17.6 in the test container: `ruff check --no-cache /work`, `ruff format --no-cache --check /work` | `All checks passed!`, `201 files already formatted` |
| Migrations | `docker compose exec -T app python manage.py makemigrations --check --dry-run` | `No changes detected` |
| E2E | `node tests/e2e/run.js` (after `docker compose restart app`) | `SUMMARY: 154 passed, 0 failed, 154 checks` (1280 and 390; includes J3 "investments profit +2,500.00") |
| Duplicate report | `docker compose exec -T app python manage.py report_duplicate_imports` | `Total possible duplicate rows: 0. Nothing was changed.` |
| Sprint 9 live script | `node docs/qa/sprint9/s9.js` | `TOTAL 262 checks, 259 pass, 3 FAIL` (the 3 are all wording, B-W1). 12 "no console errors" notices were 4xx responses my negative tests provoked on purpose (400/403/404), filtered and counted in the log |

An earlier script run was invalid because of my own script bugs (sidebar "Sign out" is the first `button[type=submit]` on every page, and two browser tabs in one context). Those are fixed; the numbers above are from the final run.

## T-118 criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Account has Edit details; form prefilled | Pass | link `/account/details/edit/`; prefilled `E2E Tester / 30 / 85000 / 1200000`; `118-account-1280.png`, `118-edit-1280.png` |
| 2 | Change name, age, salary, CTC with Indian commas | Pass | entered `1,25,000` and `18,00,000`; DB `125000 / 1800000`, age 31; Account shows `₹1,25,000`, `₹18,00,000` |
| 3 | Age 17 refused, nothing changes | Pass | HTTP 400, "You must be 18 or older", typed values not echoed, DB name/age/salary/CTC identical, no audit row, slip untouched (`118-age17-1280.png`, `-390.png`) |
| 4 | Age boundaries | Pass | 18 and 100 accepted; 101, 0, -3, 17.5, "abc", "" refused |
| 5 | Salary/CTC 0, negative, text: field error, nothing saved | Pass | salary `0` + CTC `abc` gives 400 with 2 errors, DB unchanged; `-5` refused (400) |
| 6 | CTC below 12 x salary warns, does not block | Pass | live warning on typing (`118-ctc-warning-live-1280.png`, `-390.png`); saved, then flash warning on Account; CTC 18,00,000 vs salary 1,25,000 shows no warning |
| 7 | Bad slip (.exe, 25 MB) rejected with reason, old slip kept | Pass (server side) | JS off: 400 with "not a PDF, JPG or PNG" / "That file is 25.0 MB. The limit is 10 MB", name not saved, old key still on disk (`118-slip-*-nojs-1280.png`). JS on: client message shown, bad file never stored. See B-118-2 |
| 8 | Valid slip replaces; old file deleted from media volume | Pass | one Document row, new key, `slip_path(old_key).exists()` = `False`; storage under `/app/media`, `MEDIA_URL` empty; download returns 200 `image/png`, 84 bytes (the new file) |
| 9 | `profile_edit` audit row, no amounts | Partly | 8 `profile_edit` rows for my saves; fields: action, `Profile` + UUID, 64-char ip hash only. The 17-year-old, CSRF and invalid attempts added none. **No "which fields changed"** (B-118-1). App log (last 30 min) contains none of the test salary/CTC/name values |
| 10 | Isolation | Pass | B's edit page shows B data; B's save changes B only (A unchanged); extra `user/user_id/id/pk` fields do not touch A; anonymous GET redirects to sign in |
| 11 | CSRF | Pass | POST with no token, wrong token, no cookie: 403 x3, DB unchanged |
| 12 | Visual consistency | Pass | only `fonts.css`, `tokens.css`, `app.css`; 0 inline `style`; primary button colour/font and h1 size equal to Expenses page (computed); 390: no horizontal scroll, no control under 44 px |

## T-101 criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | First import of `bank_statement.csv` | Pass | 10 rows; dashboard Oct 2026 85,620.00 / 31,400.50 / 54,219.50 (tags on rows 5 and 6) |
| 2 | Same file again: warning, "N already imported" | Pass | `#same-file-warning` "You already imported this exact file", `#already-imported` "10 rows already imported" (`101-same-file-preview-1280.png`, `-390.png`; 390 has no overflow) |
| 3 | Confirm adds 0 rows; totals unchanged | Pass | message "Imported 0 rows. Skipped 10 already imported"; ledger count unchanged (DB); dashboard 85,620.00 / 31,400.50 / 54,219.50 again |
| 4 | Overlap file (4 old rows incl. one case/space variant, plus 5 new) adds only new rows | Pass | file `tests/fixtures/generated/s9-overlap.csv`; preview "4 rows already imported"; "Imported 5 rows. Skipped 4"; ledger 16 = 10 + 1 manual + 5; Nov spending 1,794.00, Oct spending 34,601.01 (31,400.50 + 3,200.51) |
| 5 | Manual expense identical to an imported row is not a duplicate | Pass | "MANUAL TWIN" kept twice (one manual, one import) |
| 6 | Two genuinely identical rows in one file both kept | Pass | "TWIN COFFEE" x2 |
| 7 | All-or-nothing | Pass | `docs/qa/sprint9/allornothing.py` in a throwaway user: failure after chunk 1 of 3 leaves 7 rows before and after, batch stays `previewed`; stale duplicate check + DB constraint gives `IntegrityError`, rows 8 before and after, batch `previewed`; user removed by `delete_account` (0 left) |
| 8 | Isolation | Pass (suite) | `test_other_users_rows_do_not_count_as_duplicates` passes in my full run; not re-tested live |

Not tested for T-101: the migration's data step against real duplicate groups (the constraint prevents creating them; the live DB has 0). Two simultaneous confirms of different overlapping batches: the DB rejects it, the user would see a 500 (B-101-1, Low, disclosed by the developer; shown only at service level).

## T-104 criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Change an imported expense's category | Pass | select + "Change category" on imported rows; only the category column changed, one row (date, amount, note identical) |
| 2 | Amount and date cannot be edited on imported rows | Pass | row form has 0 inputs; extra POST fields (`amount`, `txn_date`, `note`, `type`) ignored; `/expenses/<id>/edit/` GET and POST and `/delete/` POST for an imported row give 404; ledger identical afterwards |
| 3 | Add category | Pass | trimmed and space-collapsed, placed before "Other"; empty, spaces, case-insensitive duplicate refused (400); 51 chars refused server side (400); `<b>Bold</b>` escaped |
| 4 | Rename shows everywhere | Pass | Expenses list, add-expense dropdown, per-row dropdowns, Categories page (`104-after-rename-expenses-1280.png`); rename to an existing name (any case) refused |
| 5 | Delete unused / used (move to Other) | Pass | unused: confirm page, deleted; used: without tick refused (400, nothing changed); with tick rows moved to Other, count unchanged; "Other" cannot be deleted (page and direct POST 400) |
| 6 | Isolation | Pass | B gets 404 on A's category rename, delete and expense recategorise (GET and POST); B cannot move own expense into A's category (400, unchanged) |
| 7 | CSRF | Pass | recategorise POST without token: 403 |
| 8 | JS on and off | Pass | with JS disabled: add, recategorise, rename, delete-with-move all work |
| 9 | "Category totals and the dashboard update" (plan criterion) | Not testable | the app has no category totals anywhere (dashboard has no category text); dashboard spending is unchanged by re-categorising, as it should be. Needs a CEO/PM decision |
| 10 | "The change is recorded" (plan criterion) | **Fail** | recategorising writes no audit event and keeps no history (B-104-2) |
| 11 | Visual | **Fail** | B-104-1 |

## Wording (Profit/Loss)

| Where | Result | Evidence |
|---|---|---|
| Dashboard investments KPI | Pass | "Profit +₹2,500.00" (`wording-dashboard-1280.png`) |
| Investments page | Pass | `▲ Profit +` and `▼ Loss -₹1,000.00` cells; no "Gain" in text, aria-label, title, alt or sr-only text |
| Losses keep word, glyph and minus | Pass | cell `▼ Loss -₹1,000.00` |
| Import preview (holdings rows) | **Fail** | row cells render "▲ GAIN +₹1,500.00" (CSS upper-case of `Gain`); source `src/templates/imports/holdings_preview.html` line 39 `gl__word">Gain</span>` (`wording-holdings-preview-1280.png`) |
| Sign-in and sign-up left panel | **Fail** | "net savings and investment gain or loss" (`src/templates/base_auth.html` line 21) |
| Expenses, Account, Imports, Categories, edit details, default dashboard | Pass | scanned, no "gain" |

## Bugs

| ID | Task | Severity | Steps | Expected | Actual |
|---|---|---|---|---|---|
| B-W1 | wording | Medium | Import a SIP file (`tests/fixtures/sip_holdings.csv`), open the holdings preview | Profit word on rows with a positive result | Rows show "GAIN" (Owner asked for every visible "Gain" to become "Profit") |
| B-W2 | wording | Medium | Open `/accounts/login/` or signup | "investment profit or loss" | "investment gain or loss" |
| B-118-1 | T-118 | Medium | Save any edit, read the audit row | Plan criterion: time, user, **which fields changed**, no amounts | Row has only action, object type `Profile` + id, ip hash. `AuditEvent` has no field for changed fields |
| B-118-2 | T-118 | Low | JS on: choose a .exe or 25 MB file, change the name, Save | Either block the save or tell the user the slip was not replaced | The client clears the file and shows its message, but Save succeeds with "Your details are saved." and nothing says the slip was not replaced. With JS off the server refuses properly |
| B-104-1 | T-104 | Medium | Open `/expenses/?month=2026-10` at 1280 with imported rows | Description readable | The select and button squeeze the description column: words break mid-word ("RESTAURA / NT", "ELECTRICIT / Y BILL / FAKEPOWE / R", "TESTLAND / LORD") (`104-expenses-imported-1280.png`). 390 is fine |
| B-104-2 | T-104 | Medium | Change an imported row's category | Plan criterion: "the change is recorded" | No audit event, no history |
| B-101-1 | T-101 | Low | Confirm two different overlapping batches at the same moment | Friendly message | DB constraint stops the double insert (no partial data, shown by `allornothing.py`) but the user gets a 500 error page. Developer disclosed it |

## Not tested

- Privacy export content for category names (export URL guessed in my script returned 404; not located).
- Screen reader behaviour, keyboard-only walkthrough and contrast calculation of the new pages (shared components reused; not recomputed).
- T-101 migration data step on real duplicate groups; T-101 isolation live.
- Concurrent confirm race through the real UI.
- Prod/staging settings (local only).
- Mailpit messages from my two earlier failed runs for `qa-s9-*` addresses remain (users were deleted through the app's delete-all logic: 0 `qa-s9*` or `e2e-*` users left, checked by query).

## Incidents logged (`docs/incidents.md`)

1. Developer (Profit/Loss): report claims no "Gain" remains; the holdings preview row and the auth panel still show it.
2. Tester (me): one `python3` heredoc used to edit my own throwaway script; denied, redone with Edit. Self-disclosed.
