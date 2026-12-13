# Finance Tracker

A personal finance tracker for salaried people in India. Sign up, add your salary details,
upload your bank, SIP and stock files, and see your earnings, spending, net savings and
investment profit or loss in one dashboard.

Built with Python 3.13+ and Django 5.2, PostgreSQL 17, server-rendered pages and Docker.
Planned, designed, built and tested by my AI "software factory" (a CEO session and seven
specialist agents in Claude Code). The full paper trail is in [`docs/`](docs/).

**Status:** runs locally only. There is no hosted version yet.

## What it does

| Area | What you get |
|---|---|
| Sign-up and privacy | Email verification, password reset, login throttling, 30-minute inactivity timeout, consent screen, CSV export of your expenses and holdings, and "delete everything" |
| Onboarding | Name, age (18+ only), monthly salary, annual CTC and a salary slip (PDF, JPG or PNG, checked by content, not by file name) |
| Expenses | Add, edit, delete and re-categorise expenses; your own categories |
| Bank import | CSV and Excel statements: map the columns, preview every row (with reasons for bad rows), then confirm or cancel. Imports are all-or-nothing, rows already imported are skipped, and account numbers are masked to the last 4 digits |
| Investments | SIP and stock files as snapshots, profit or loss per holding and in total. Remove a holding you sold |
| Dashboard | Earnings, spending and net savings for any month, a 6-month trend, spending by category, and click-through to the exact rows behind each figure |
| Salary check (in progress) | Matches salary credits in your statements against your take-home pay and flags differences for you to accept or reject. Built, not yet verified by the tester (task T-119) |

Money is stored as exact decimals (`numeric(14,2)`), never floats. Amounts, notes and file
contents never reach the logs.

## Run it (Docker, recommended)

You need Docker Desktop.

```bash
docker compose up --build
```

Then open <http://localhost:8000>. Sign-up emails (verification, password reset) are caught
by Mailpit at <http://localhost:8025>; nothing is sent to a real inbox.

The compose file sets local-only placeholder secrets. Do not use them anywhere public; see
`.env.example` for the variables a real deployment needs.

## Run the tests

Against the real PostgreSQL, the same way CI does:

```bash
docker compose run --rm test
```

Or locally with SQLite. This needs Python 3.13+ and `libmagic` (`brew install libmagic` on
macOS, `apt install libmagic1` on Debian or Ubuntu):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/pytest
```

On SQLite, one test (`test_money_columns_are_numeric_14_2`) fails because it reads
PostgreSQL's `information_schema`, and the `test_live_*` checks are skipped because they need
the running containers. Both pass in Docker.

Lint: `.venv/bin/ruff check .`

## Project layout

```
src/apps/      accounts, profiles, ledger, imports, investments, dashboard, salary, privacy, core
src/templates/ server-rendered pages
tests/         unit, integration, security (IDOR, CSRF, uploads, formula injection), a11y, e2e
docs/          brief, requirements, architecture, design, plan, decisions, QA reports, incidents
```

## How it was built

The project follows the factory's workflow in [`CLAUDE.md`](CLAUDE.md): requirements, then
architecture, then design, then plan, each approved by me at a gate, and then sprints in which
a developer agent builds and a tester agent independently re-verifies every task. Start with:

- [`docs/00-brief.md`](docs/00-brief.md): the idea
- [`docs/01-requirements.md`](docs/01-requirements.md) and [`docs/02-architecture.md`](docs/02-architecture.md)
- [`docs/04-plan.md`](docs/04-plan.md): every task with its status
- [`docs/qa/`](docs/qa/): test reports and the release sign-off
- [`docs/decisions.md`](docs/decisions.md) and [`docs/incidents.md`](docs/incidents.md): every decision, and every time an agent claimed something that was not true

## Known gaps

- PDF bank statements are not supported yet (CSV and Excel only).
- Imported spending is put in the "Other" category; you re-categorise it yourself.
- No budgets, savings goals or forecasts yet.
