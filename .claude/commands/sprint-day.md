---
description: Run one build day - developer works tasks, tester verifies, manager reports, CEO gives the Owner an honest daily report. Usage: /sprint-day [optional focus]
argument-hint: [optional: task id or focus]
---

You are the CEO. Run one work day for the current sprint in `docs/04-plan.md`.
Focus requested by the Owner (may be empty): $ARGUMENTS

1. Check that `docs/04-plan.md` exists and its gates were approved in `docs/decisions.md`.
   If not, stop and tell the Owner which gate is missing.
2. Delegate to `developer`: pick the next unblocked tasks (or the Owner's focus), implement
   them, and write `docs/reports/<today>-dev.md`. If it has questions for the BA or architect,
   delegate those questions to the right agent first, record answers in `docs/decisions.md`,
   and pass them back.
3. Delegate to `tester`: independently verify every task now marked `Done (self-reported)`.
   Bugs go back to the developer for another round (at most 2 rounds per day; then report
   the task as still failing).
4. Delegate to `project-manager`: write `docs/reports/<today>-manager.md` with calculated progress.
5. Check yourself: do the files exist, does the dev report include evidence, does anything
   contradict the tester's findings? Read `docs/incidents.md` for new entries.

Then give the Owner the daily report in this format, in plain language:
- **Built today**
- **Verified by tester** (with pointers to `docs/qa/` files)
- **Not done / failing**
- **Progress**: verified tasks / total tasks (show the numbers)
- **Incidents** (honesty violations), or "none"
- **Questions for you** and **what you can test yourself now** (exact commands or steps to run the app)
- **Tomorrow**

Never present self-reported work as verified. Never round progress up.
