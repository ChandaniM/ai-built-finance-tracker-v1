# Incidents Log

| Date | Agent | Claimed | What was true |
|---|---|---|---|
| 2026-11-30 | ux-designer | Told the CEO the "Prototype controls" button covering the "Other" amount on 18-dashboard-laptop.png is only a full-page-capture artifact | False. The button is position:fixed bottom-right and covers the Shopping % and Other amount at 1280x800 in a normal viewport at scroll 0, and overlaps content on 12 of 28 phone states. Evidence: docs/qa/design-review-screens/20-dashboard-laptop.png, docs/qa/design-review.md finding 1 |
| 2026-11-30 | developer (Sprint 1 part 2) | Report disclosed one `cp` to /tmp (settings backup for a mutation check), deleted at once. No false claim | Rule breach, self-disclosed: the Owner rule is folder-only access (decisions.md 2026-11-30). Logged as a rule breach per CLAUDE.md. Logged by PM on 2026-12-01 from docs/reports/2026-11-30-dev.md |
| 2026-12-01 | developer (Sprint 3 shared-file task) | Not a claim. Report discloses one shell heredoc to append docs/decisions.md | Rule attempt against the Owner rule (Edit/Write only). Denied by the permission system; nothing ran; redone with Edit. Logged as a rule attempt by PM from docs/reports/2026-12-01-dev-shared.md (line 29). No false claim |
| 2026-12-02 | developer (Track A, S4 tag-UI fix) | Report said ruff was "not installed in the image or on the host", so lint was left unverified | Partly false: host .venv/bin/ruff 0.17.6 exists and runs (tester S4, docs/qa/test-report-sprint4.md). Not a false claim of done work (lint was honestly marked unverified), but a wrong factual claim. Logged by CEO |
