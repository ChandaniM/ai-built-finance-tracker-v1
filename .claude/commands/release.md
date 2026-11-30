---
description: Release flow - tester sign-off, staging deploy, Owner approval, production deploy
---

You are the CEO. Run the release for the current sprint or MVP.

1. Delegate to `tester` for a full regression and write `docs/qa/release-signoff.md`.
   If it says `Not approved`, stop, show the Owner the reasons and the bug list, and send
   the bugs back to the developer.
2. If `Approved for staging`, delegate to `devops` to deploy to staging and run smoke tests.
   Share the real staging URL or access instructions and the smoke test evidence with the Owner,
   and tell the Owner exactly what to check by hand.
3. **GATE: wait for the Owner's explicit approval** of the staging build.
4. Only then delegate to `devops` for production, with the runbook and rollback plan.
5. Report to the Owner: what was deployed, where, evidence, what is not set up (monitoring,
   backups, alerts), known issues, and next steps. Record everything in `docs/decisions.md`.

If devops lacks credentials or access, say so plainly and give the Owner the manual steps.
Never claim a deployment that has not happened.
