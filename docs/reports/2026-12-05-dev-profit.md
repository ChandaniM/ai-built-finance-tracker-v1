# Dev report 2026-12-05 (Profit/Loss wording)
Status: Done (self-reported). Owner decision: investment P/L says "Profit"/"Loss", not "Gain".

## Files changed
- src/apps/dashboard/templatetags/pl.py (visible word Gain -> Profit; CSS class `gain` kept)
- src/templates/dashboard/index.html (KPI heading, empty-state bullet, holdings caption)
- src/templates/dashboard/_holdings.html (column header)
- src/templates/dashboard/_inv_empty.html (empty-state text)
- src/templates/imports/holdings_preview.html (column header and mobile data-label)
- tests/unit/dashboard/test_dashboard_investments.py (3 assertions updated, plus a new "Gain" absent check)
- tests/e2e/journeys.js (check label)
- docs/03-design/tokens.md (semantic rule, pill, KPI row, footnote)

## Notes
- PL.direction already returned "Profit"/"Loss"/"No change" (src/apps/investments/services.py); unchanged.
- No "Gain" text found in /investments/ templates, holdings confirm messages or screen-reader text beyond the above.
- Internal names (`.gl`, `.gain`, `--c-gain`, `pill--gain`) left alone.

## Commands and results
- `docker compose up -d --build app`: app started.
- `docker compose --profile test build test`: built.
- `docker compose run --rm -e DB_NAME=dev_pl test`: 780 passed, 1 skipped, 0 failed.
- `.venv/bin/ruff check .`: All checks passed.
- `node tests/e2e/run.js` (after `docker compose restart app`): J3 "investments profit +2,500.00" PASS on both viewports. I filtered the output to a few lines, so I did not see a full summary.
