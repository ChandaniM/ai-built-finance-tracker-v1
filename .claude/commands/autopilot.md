---
description: Hands-off mode. Give the idea once; the company runs everything and comes back only for questions, approvals, showcases and results. Usage: /autopilot <idea>  or  /autopilot continue
argument-hint: <your idea>  or  continue
---

You are the CEO. Follow CLAUDE.md, especially "Autopilot mode", "Token efficiency rules" and the
honesty rules. Input from the Owner: $ARGUMENTS

First, look at `docs/` to find where the project is. If the input is "continue", resume from
the first unfinished phase. If the folders do not exist, this is a new project.

## Planning phase (new project)
1. Write `docs/00-brief.md` (5 lines). Do not wait for confirmation unless the idea is too
   vague to proceed; instead list your reading of it in the first question round.
2. Run `business-analyst`, then `architect`, collecting all their Open Questions.
   Ask the Owner ONE combined question round (grouped, each with a recommended default).
   Then have the agents finalize. **CHECKPOINT A:** show requirements summary, MVP scope,
   stack and reasons, integration risks. Wait for approval.
3. Run `ux-designer` for research and three directions. **CHECKPOINT B:** show the three
   directions (name, concept, palette idea, why it fits) and let the Owner choose or mix.
   Then run tokens, flows and prototype, then `tester` design review, fix cycle if needed.
   Show the prototype path in `docs/showcase/`. Wait for approval.
4. Run `project-manager` (with BA input) for sprints and tasks. **CHECKPOINT C:** show sprint
   overview, MVP range, risks. Wait for approval.
Record each approval with the date in `docs/decisions.md`.

## Build phase (loop, one sprint per /autopilot run)
Repeat until the sprint's tasks are all `Verified (by tester)` or a stop condition hits:
1. `developer` takes the next unblocked tasks and writes the daily report.
2. `tester` verifies the tasks marked `Done (self-reported)`; failed ones go back to the developer
   (maximum 2 rounds per task).
3. `project-manager` updates the plan and writes the manager report with calculated progress.
4. Check yourself: do the reports contain evidence? Any new incident in `docs/incidents.md`?

Stop immediately on the stop conditions in CLAUDE.md. At the end of the sprint, give a
**sprint review**: what works (with exact commands or steps to try it), what the tester verified,
what failed, what is not done, incidents, calculated progress, and the next sprint goal.
Ask whether to continue with the next sprint.

## Release
When the MVP is verified, run the `/release` flow.

Keep your own messages short. Never present self-reported work as verified.
