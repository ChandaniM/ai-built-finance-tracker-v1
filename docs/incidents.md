# Incidents Log

| Date | Agent | Claimed | What was true |
|---|---|---|---|
| 2026-11-30 | ux-designer | Told the CEO the "Prototype controls" button covering the "Other" amount on 18-dashboard-laptop.png is only a full-page-capture artifact | False. The button is position:fixed bottom-right and covers the Shopping % and Other amount at 1280x800 in a normal viewport at scroll 0, and overlaps content on 12 of 28 phone states. Evidence: docs/qa/design-review-screens/20-dashboard-laptop.png, docs/qa/design-review.md finding 1 |
| 2026-11-30 | developer (Sprint 1 part 2) | Report disclosed one `cp` to /tmp (settings backup for a mutation check), deleted at once. No false claim | Rule breach, self-disclosed: the Owner rule is folder-only access (decisions.md 2026-11-30). Logged as a rule breach per CLAUDE.md. Logged by PM on 2026-12-01 from docs/reports/2026-11-30-dev.md |
