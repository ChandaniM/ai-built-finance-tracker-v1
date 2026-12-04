# End-to-end browser suite (T-062)

Puppeteer (the copy already in `.tools/node_modules`, Chrome in `.tools/browsers`). Nothing is downloaded.

## Run

Start the app and mailpit first (`docker compose up`), then from the project root:

```
node tests/e2e/run.js
```

Optional: `E2E_VIEWPORTS=1280` (or `390`) to run one viewport; `E2E_BASE` (default `http://localhost:8000`), `E2E_MAILPIT` (default `http://localhost:8025`), `E2E_CHROME` (path to a Chrome binary).
Exit code 0 = all checks passed, 1 = some failed, 2 = runner crashed.

## What it covers (at 1280 and 390 wide)

| # | Journey |
|---|---|
| J1 | Sign-up, check-email page, verification link read from mailpit's API (fetched from a browser page), verify, login, consent, onboarding step 1 with slip upload, step 2 |
| J5 | Empty-state dashboard for the new user (skip step 2) |
| J2 | Bank import of `tests/fixtures/bank_statement.csv`: mapping, preview, tag rows 5 and 6, confirm; Oct 2026 dashboard shows earnings 85,620.00, spending 31,400.50, net 54,219.50 |
| J3 | SIP import of `tests/fixtures/sip_holdings.csv`: dashboard investments +2,500.00 / +6.25% |
| J4 | Expenses: add 250, edit, delete |
| J6 | Delete-all through the dialog; login then fails |

Every page load and click is followed by a console check (console errors, page errors, CSP violations). A failing check saves a full-page screenshot in `tests/e2e/artifacts/` (git-ignored, with per-run results JSON).

## Rules and limits

- Each viewport creates one user `e2e-<timestamp>-<width>@example.test` through the UI and deletes it through the UI (J6). If a run dies early a cleanup step tries the same UI deletion. Its mailpit messages are deleted through mailpit's API from a browser page.
- Sign-up is limited to 5 per IP per hour by the app. One run uses 2 sign-ups.
- Errors the journeys provoke on purpose (410 on a used verify link, 400 on a wrong login) are expected and checked, not ignored.
- The acknowledge box only exists when rows would be skipped. `bank_statement.csv` has no bad rows, so the box is not shown and the suite records that.
- The bank data is dated Oct 2026, so the dashboard is opened with `?month=2026-10`.
