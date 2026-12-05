# Plan: Finance Tracker

Status: **v1.0 APPROVED by Owner 2026-11-30 (local-only build); v1.1 reorder approved by Owner 2026-11-30** (dashboard earnings and spending in S5 before SIP and stock import in S6; see section 2 rationale). Checkpoint C approved with defaults for all Open Questions (resolved table below). Local-only: no AWS, SES, GitHub push, server or deploy work until the Owner says "deploy" (group "Deploy" in section 3). Plan v1.3 approved by Owner 2026-12-01 (T-116 Sprint 4 seam, Track A/B ownership, T-117 S8 polish; T-039 criteria updated). Plan v1.4: Sprint 9 (post-RC fixes) added 2026-12-05 and approved by Owner the same day ("Yes, fix top 3", docs/decisions.md): T-118 added; T-101 and T-104 moved from Deferred. MVP-local is now 76 tasks, 400 h. Count as of 2026-12-05 (status cells, calculated by a scratch run of `docs/.pm/totals.py` with S9 included; see section 2): 72 of 76 MVP-local tasks Verified (94.7%). S0 10/10, S1 8/8, S2 7/7, S3 8/8, S4 8/8, S5 6/6, S6 11/11, S7 5/5, S8 9/10, S9 0/3. Not Verified (4): T-066 (Not started) and T-118, T-101, T-104 (Not started, S9). T-060, T-061, T-062 and T-117 are Verified by the release tester in the final check after the Owner-approved round 3, evidence `docs/qa/release-signoff.md` (commit c31aabf); see the Status notes for 2026-12-05 at the end of section 3. The earlier 66 of 73 count (2026-12-04) predates that check. Status notes for changed cells are in "Status notes" at the end of section 3. Live status is in `docs/reports/2026-12-04-manager.md`. Plan v1.5 (2026-12-05, Owner approval in `docs/decisions.md`, last row): Sprint 10 added. T-102, T-103, T-106 and T-107 moved from Deferred into S10; T-119 (salary verification) added; T-105 (PDF) cancelled by Owner 2026-12-05 and kept in Deferred. The counts in the paragraph above are superseded (T-101 was Verified before them); latest counts are in section 2, "Progress 2026-12-05 (plan v1.5)".

Sources: `docs/01-requirements.md` (MVP scope, FR-1 to FR-26, US-1 to US-5, Resolved Questions), `docs/02-architecture.md` (sections 3, 8, 9, 11). Design inputs (`docs/03-design/`): prototype approved 2026-11-30; tasks marked Design-dependent are unblocked, provisional until the tester fix-round re-check is in `docs/qa/`. Hours are focused developer hours, one developer per task, max 14 h per task (about 2 days).

Status words follow CLAUDE.md: `Not started`, `In progress`, `Blocked`, `Done (self-reported)`, `Verified (by tester)`. Only the tester sets Verified.

## 1. Epics

| Epic | Scope | Requirements | Stories | Sprint(s) | Tasks |
|---|---|---|---|---|---|
| E0 | Repo (local git), Docker, CI workflow (run locally), settings, design tokens on base template; staging moved to Deploy | Arch s.8; AQ-2 | none | S0 | T-001 to T-006, T-009 to T-012 (T-007, T-008 in Deploy) |
| E1 | Accounts: sign-up, verify, login, reset, 30-min timeout, consent gate | FR-18, FR-20, FR-21 | US-5 (consent gate in US-1) | S1 | T-013 to T-020 |
| E2 | Onboarding step 1, validation, salary slip storage, step 2 resume | FR-1 to FR-5, FR-23, FR-24 | US-1 | S2 | T-021 to T-027 |
| E3 | Ledger: categories and manual expense CRUD | FR-6 | US-3 | S3 | T-028 to T-030 |
| E4 | Import core: upload safety, parsing, mapping, preview, all-or-nothing commit, errors | FR-4, FR-7, FR-10, FR-22, FR-24 | US-2 | S3 to S4 | T-032 to T-037, T-116 |
| E5 | Bank statement import (CSV/XLSX), PDF message, masking | FR-7, FR-12 (income tag), FR-22 | US-2 | S4 | T-038 to T-041 |
| E6 | SIP and stock holdings import, investment P/L maths | FR-8, FR-9, FR-15 | US-2, US-4 | S6 | T-042 to T-046 |
| E7 | Dashboard: earnings, spending, net savings, month picker, empty state (S5); investments, P/L, holdings table (S6, after SIP and stock import) | FR-12 to FR-17, FR-25 | US-4 | S5 (earnings, spending), S6 (investments) | T-047 to T-054, T-111 to T-114 |
| E8 | Privacy: delete a slip, delete all data, delete account, audit and admin logging, log hygiene | FR-18, FR-21, FR-22, FR-26, NFR Privacy | US-5 | S3 (T-031), S7 | T-031, T-055 to T-059 |
| E9 | Hardening and release (local): security tests, accessibility, E2E, performance, runbook, local release candidate | All MVP; NFR Security, Accessibility, Performance | US-1 to US-5 | S8 | T-060 to T-063, T-066, T-067, T-117 |
| E10 | Post-MVP, deferred (not in MVP totals). PDF statements cancelled by Owner 2026-12-05 | RQ-8 (PDF, cancelled) | none | Deferred | T-105 (cancelled) |
| E11 | Post-RC fixes (Owner 2026-12-05): edit my details; duplicate upload detection; editable categories and re-categorising imported expenses | FR-1 to FR-4 (edit); FR-11 (Should); editable categories (Should list, requirements s.2) | US-1 (edit details); US-2 (same file twice) | S9 | T-118, T-101, T-104 |
| E12 | Sprint 10 (Owner 2026-12-05): salary verification (new scope, no FR ID yet); spending-by-category and trend charts as SVG (no library); CSV export; dashboard click-through to source rows | FR-13 breakdown (Should); FR-19 (Should); salary rule (new, BA to add); CSV export (arch s.8 E8, Could); charts (Could); NFR Privacy | US-4 | S10 | T-119, T-102, T-103, T-106, T-107 |
| DEP | Deploy group: AWS staging and production, SES, server backups, CD, GitHub push and CI run, production deploy. Only on Owner's "deploy" | Arch s.8; AQ-1, AQ-6; NFR Hosting | none | Deploy (not scheduled, not in MVP-local totals) | T-007, T-008, T-064, T-065, T-068, T-069, T-070 |

Epics E0 to E9 cover all Must items. The Should items FR-11 (duplicate upload) and editable categories moved into E11 and Sprint 9 (Owner 2026-12-05). FR-13 breakdown and FR-19 moved from E10 to E12 and Sprint 10 (Owner 2026-12-05). The PDF statement parser is cancelled (E10, T-105).

## 2. Sprints and totals

Default sprint length is one week (CLAUDE.md). The estimates per sprint are larger than 30 productive hours, so the `Weeks` column shows the realistic duration at 30 h/week. Totals below are computed from the task table, not guessed.

| Sprint | Goal | Demo-able outcome | Tasks | Design-dep tasks | Est h (sum) | Range h (sum of low to high) | Weeks at 30 h/week |
|---|---|---|---|---|---|---|---|
| S0 | Setup, local only: repo, Docker compose, CI workflow run locally, design tokens, fixtures | Placeholder page at localhost via docker compose; local CI commands green; fixtures in repo; mailpit catches mail | 10 | 1 | 43 | 29 to 65 | 1.4 |
| S1 | Accounts and consent gate | Sign up, verify email (mailpit), log in, reset password, 30-min timeout, consent blocks data entry | 8 | 6 | 42 | 28 to 59 | 1.4 |
| S2 | Onboarding step 1 with validation and salary slip | Enter step 1 (17 rejected, 18+ accepted), attach a PDF, resume step 2 | 7 | 2 | 36 | 25 to 52 | 1.2 |
| S3 | Ledger and import core | Add and delete an expense; upload a CSV with a bad row and see the error report; commit a staged import | 8 | 1 | 48 | 35 to 70 | 1.6 |
| S4 | Bank statement import (seam T-116 first) | Map columns, preview, confirm bank CSV; PDF message shown; original file gone after confirm | 8 | 4 | 41 | 30 to 58 | 1.4 |
| S5 | Dashboard: earnings and spending (built on S3/S4 data) | Month picker; earnings, spending and net savings match hand calculation; empty state; no holdings needed | 6 | 2 | 27 | 19 to 40 | 0.9 |
| S6 | SIP and stock import, then investments on the dashboard | SIP and stock files imported; invested, current value, P/L (+1,500 / +15.00%; -1,000 / -10.00% in tests) and holdings table on the dashboard | 11 | 5 | 53 | 38 to 80 | 1.8 |
| S7 | Privacy controls | Delete one slip; delete all data; delete account; admin access logged | 5 | 2 | 26 | 18 to 39 | 0.9 |
| S8 | Hardening, polish and local release candidate | Security, a11y and E2E suites green locally; S2 polish; local RC; runbook; production deploy waits for Owner "deploy" | 10 | 2 | 56 | 41 to 81 | 1.9 |
| S9 (post-RC fixes) | Owner's top 3 fixes after the release candidate: edit my details, duplicate upload detection, editable categories with re-categorising imports | Edit details works with the 18+ rule and an audit event; a re-upload does not double totals; a category change on an imported expense moves the dashboard totals | 3 | 2 | 28 | 20 to 38 | 0.9 |
| S10 (Owner-approved 2026-12-05) | Salary verification; spending chart, trend charts (SVG); CSV export; dashboard click-through | Salary verified or difference accepted or rejected; dashboard month uses credited salary; category and trend charts as SVG; CSV export; click-through to source rows | 5 | 4 | 38 | 29 to 54 | 1.3 |
| **MVP-local total** | | | **81** | **31** | **438** | **312 to 636** | **14.6** |
| Deferred (E10) | Post-MVP; PDF cancelled by Owner 2026-12-05 | | 1 | 0 | 32 | 24 to 40 | not in MVP |
| Deploy group | Only on Owner "deploy"; AWS, SES, GitHub push, server, production | | 7 | 0 | 37 | 26 to 58 | not in MVP-local |

Tasks per sprint (MVP-local): S0 = 10, S1 = 8, S2 = 7, S3 = 8 (includes T-115), S4 = 8 (includes T-116), S5 = 6, S6 = 11, S7 = 5, S8 = 10 (includes T-117), S9 = 3 (T-118, T-101, T-104; added 2026-12-05). MVP-local total = 76 tasks, sum of estimates = 400 h (S0 to S8: 73 tasks, 372 h; S9: 3 tasks, 28 h). Hours by role (MVP-local): developer 374 h, devops 12 h, tester 14 h (sums to 400 h). S9 estimates are PM estimates: T-104 rises from 6 h (4 to 8) to 10 h (6 to 12) for the extended scope; T-101 stays 10 h; T-118 is 8 h (6 to 12). Deferred drops from 78 h (7 tasks) to 62 h (5 tasks). Note on the script: until 2026-12-05 `docs/.pm/totals.py` counted S0 to S8 only; it now discovers every sprint heading. `docs/.pm/totals.py` was fixed 2026-12-05 to discover every sprint heading (S0 to S9) instead of a fixed range; a plain run now gives 76 tasks and 400 h. T-115 (2 h), T-116 (1 h) and T-117 (3 h) are included; the approved +3 h for the minimal upload page (T-033, plan v1.2 Owner question 3) is NOT in these totals, as decided at approval. Totals recalculated by `docs/.pm/totals.py` on 2026-11-30 (re-run after any change to section 3). The earlier 359 h and 348 h figures were from before the T-108 to T-110 additions and the reorder; they are superseded.

Progress 2026-12-04 (calculated by `docs/.pm/totals.py`): 66 of 73 MVP-local tasks Verified = 90.4%. Per sprint: S0 10/10 (100%), S1 8/8, S2 7/7, S3 8/8, S4 8/8, S5 6/6, S6 10/11 (90.9%), S7 5/5, S8 4/10 (40.0%). Deploy group and deferred tasks are not counted. Not Verified (7): T-044 Done (self-reported), T-117 In progress, T-060, T-061, T-062, T-066, T-067 Not started. History: 33 of 73 on 2026-12-01 (Sprints 0 to 3 only). The 2026-12-01 figure was 45.2%. Earlier 29 of 71 figure was a script miscount: four status cells carried annotations; the script now rejects non-standard status words, and the three annotated S4 and S5 cells were normalised on 2026-12-04.

Progress 2026-12-05 (status cells, S9 included, scratch run of the script): 72 of 76 MVP-local tasks Verified = 94.7%. Per sprint: S0 10/10, S1 8/8, S2 7/7, S3 8/8, S4 8/8, S5 6/6, S6 11/11, S7 5/5, S8 9/10 (90.0%), S9 0/3 (0%). Not Verified (4): T-066 (Not started); S9 T-118, T-101, T-104 (Not started). T-060, T-061, T-062 and T-117 are Verified by the release sign-off (`docs/qa/release-signoff.md`, commit c31aabf).

Progress 2026-12-05 (plan v1.5, calculated by `docs/.pm/totals.py` after the Sprint 10 edit): 73 of 81 MVP-local tasks Verified = 90.1%. Per sprint: S0 10/10, S1 8/8, S2 7/7, S3 8/8, S4 8/8, S5 6/6, S6 11/11, S7 5/5, S8 9/10, S9 1/3 (T-101 Verified; T-118 and T-104 In progress), S10 0/5 (all Not started). Not Verified (8): T-066 (Not started); T-118, T-104 (In progress); T-102, T-103, T-106, T-107, T-119 (Not started). Deferred T-105 (cancelled) and the Deploy group are not counted; all rows incl. deferred and deploy: 73 of 89.

### Reorder rationale (Owner, 2026-11-30; logged in docs/decisions.md)

- Owner found dead sidebar links and asked for the dashboard before SIP and stock import. Earnings, spending and net savings need only S3 expenses (T-029) and S4 bank imports (T-039), so the dashboard can be built and seen sooner.
- Investment figures need holdings from SIP and stock import (T-042 to T-045), so they move after it in S6.
- Sprint numbers: S0 to S4 unchanged; S5 and S6 swapped in meaning; S7 (privacy) and S8 (hardening) unchanged, so references to "Sprint 8" (T-108 to T-110) stay valid. Investments are in S6 after the import tasks, not a separate sprint (see Open Questions 15).
- Splits: T-050 to T-050 (S5, earnings and spending) plus T-111 (S6, investments); T-052 to T-052 (S5) plus T-112 (S6); T-054 to T-054 (S5) plus T-113 (S6). New IDs keep the split tasks trackable. T-114 (holdings table) is new: the Owner named it in the reorder and no task existed before (PM estimate 6 h).
- Dependency check (by hand): every S5 task depends only on S0 to S4 tasks (T-011, T-021, T-027, T-029, T-039, T-010). No S5 task depends on an S6 task. Tasks that depend on T-050, T-051 or T-054 (T-061, T-062) were kept and still point to the right IDs; T-051 now depends on T-111, and T-050 no longer depends on T-048.
- Totals change: 66 to 70 tasks and 359 to 366 h (+4 tasks, +7 h). Hours: T-114 +6 h; T-052 split 4 to 3 + 2 (+1 h); T-050 split 8 to 5 + 3 (0 h); T-054 split 4 to 2 + 2 (0 h).

## 3. Tasks by sprint

Columns: Est = focused hours (low to high). Design-dep: yes if the UI needs the approved prototype. Acceptance criteria cite the BA's Given/When/Then in `docs/01-requirements.md` (FR or US ID). Status shows the state at the last calculation (see section 2 and the latest manager report).

### S0

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-001 | Local git repo on main, .gitignore, README stub (GitHub repo and branch protection moved to T-070, Deploy) | E0 | 2 (1-3) | none | AQ-2 | no | devops | Verified (by tester) |
| T-002 | Python 3.13 and Django 5.2 scaffold per architecture s.7; ruff and pytest-django configured | E0 | 4 (3-6) | T-001 | Arch s.3, s.7; NFR Platforms | no | developer | Verified (by tester) |
| T-003 | Settings split (base, dev, staging, prod); all secrets read from environment variables; .env.example with no real values | E0 | 4 (3-6) | T-002 | NFR Security (no secrets in code) | no | developer | Verified (by tester) |
| T-004 | Docker image and docker compose: app, PostgreSQL 17, mailpit | E0 | 6 (4-10) | T-002 | Arch s.8 Local | no | developer (DevOps paused) | Verified (by tester) |
| T-005 | gunicorn in container, health-check URL, placeholder home page | E0 | 3 (2-4) | T-004 | Arch s.3 Web server | no | developer | Verified (by tester) |
| T-006 | CI workflow file (GitHub Actions YAML): ruff, pytest with PostgreSQL service, pip-audit, secret scan, image build. Local only: the same commands are run locally; file is NOT pushed and the GitHub run is in T-070 (Deploy) | E0 | 6 (4-10) | T-004 | Arch s.8 CI; AQ-2 | no | devops | Verified (by tester) |
| T-009 | Email wiring, LOCAL ONLY: mailpit container in docker compose catches all mail; sender address set by environment variable. SES part moved to T-069 (Deploy) | E0 | 2 (1-3) | T-004 | FR-20 (reset by email, local catcher); AQ-4 | no | developer (DevOps paused) | Verified (by tester) |
| T-010 | Made-up test fixtures: bank CSV and XLSX, SIP, stock, wrong-type, oversized, unknown-column files, with hand-calculated expected totals | E0 | 8 (6-12) | T-002 | RQ-9; AQ-8; R-4; US-4 | no | tester | Verified (by tester) |
| T-011 | Apply approved design tokens to base template: CSS variables, base layout, skip link, landmarks | E0 | 6 (4-8) | T-005, Checkpoint B prototype (approved 2026-11-30; tester fix-round re-check pending) | NFR Accessibility; arch s.7 | yes | developer | Verified (by tester) |
| T-012 | Pull request template with Definition of Done checklist (tester-verified status) | E0 | 2 (1-3) | T-001 | CLAUDE.md Definition of Done | no | developer | Verified (by tester) |

### S1

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-013 | Custom user model (email as login), password hashing, auth settings | E1 | 4 (3-6) | T-003 | FR-20; NFR Authentication | no | developer | Verified (by tester) |
| T-014 | Sign-up form and account creation with input validation | E1 | 6 (4-8) | T-013, T-011 | FR-20 (sign up with email and password) | yes | developer | Verified (by tester) |
| T-015 | Email verification on sign-up (single-use link, expiry) | E1 | 5 (3-7) | T-014, T-009 | Arch s.11 E1 "verify" (not in FR-20; see Open Questions 2) | yes | developer | Verified (by tester) |
| T-016 | Login and logout with generic error messages and login throttling | E1 | 6 (4-8) | T-013, T-011 | FR-20; NFR Authentication | yes | developer | Verified (by tester) |
| T-017 | Password reset by email (single-use token, expiry) | E1 | 6 (4-9) | T-016, T-009 | FR-20; AQ-4 | yes | developer | Verified (by tester) |
| T-018 | 30-minute inactivity timeout, server-side, with warning and re-login | E1 | 5 (3-7) | T-016 | FR-20; AQ-10 | yes | developer | Verified (by tester) |
| T-019 | Consent screen and privacy notice (states 14-day backup retention); consent recorded with time and version | E1 | 6 (4-8) | T-016, T-011 | FR-21; FR-18; AQ-6; US-1 (blocked until accepted) | yes | developer | Verified (by tester) |
| T-020 | Access guard: data pages need login and consent; tests that user A cannot read user B's records | E1 | 4 (3-6) | T-019 | FR-21; US-1; arch s.9 (user isolation) | no | developer | Verified (by tester) |

### S2

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-021 | Profile model: name, age, monthly salary, annual CTC, onboarding_step; money as numeric(14,2) | E2 | 4 (3-6) | T-013 | FR-1; arch s.4 | no | developer | Verified (by tester) |
| T-022 | Validators: age whole number 18-100; salary and CTC positive INR; warning (not block) when CTC < 12 x monthly salary | E2 | 6 (4-8) | T-021 | FR-2; FR-3; US-1 (age 17, salary 0 or negative) | no | developer | Verified (by tester) |
| T-023 | Step 1 form UI: labels, inline errors, CTC warning, keyboard use | E2 | 6 (4-9) | T-022, T-011 | FR-1; FR-2; FR-3; US-1 | yes | developer | Verified (by tester) |
| T-024 | Under-18 submit saves nothing (no profile, file or draft); test asserts zero rows and zero files | E2 | 3 (2-4) | T-023 | FR-23; US-1 (age 17 saves nothing) | no | developer | Verified (by tester) |
| T-025 | Salary slip storage: PDF/JPG/PNG allow-list, 10 MB limit, content check (python-magic), stored outside public web path | E2 | 8 (6-12) | T-021 | FR-4; FR-24; NFR Security; US-1 (.exe or 25 MB rejected, nothing stored) | no | developer | Verified (by tester) |
| T-026 | Attach slip on step 1 and save: valid submit stores slip and moves to step 2 | E2 | 5 (3-7) | T-023, T-025 | US-1 (2 MB PDF saved, move to step 2) | yes | developer | Verified (by tester) |
| T-027 | Step 2 skip and resume: progress kept via onboarding_step | E2 | 4 (3-6) | T-026 | FR-5 | no | developer | Verified (by tester) |

### S3

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-028 | Category model with default list (Food, Housing, Transport, Utilities, Shopping, Health, Entertainment, Other); default list is an assumption | E3 | 3 (2-4) | T-013 | FR-6 (category) | no | developer | Verified (by tester) |
| T-029 | Expense model and service: add, edit, delete, list; per-user; amount as Decimal | E3 | 8 (6-12) | T-028 | FR-6; US-3 | no | developer | Verified (by tester) |
| T-030 | Expense UI: add, edit, delete with confirmation, list; accessible forms | E3 | 8 (6-12) | T-029, T-011 | FR-6; US-3 (250 added, then deleted) | yes | developer | Verified (by tester) |
| T-031 | Logging filter: never log amounts, account numbers or file contents; test that logs are clean | E8 | 3 (2-4) | T-003 | NFR Privacy | no | developer | Verified (by tester) |
| T-032 | Upload safety: 10 MB and 20,000-row caps, content sniff, allow-list, reject with reason and store nothing | E4 | 6 (4-9) | T-025 | FR-4; FR-24; US-2; NFR Security | no | developer | Verified (by tester) |
| T-033 | Generic CSV and XLSX parser (csv, openpyxl, defusedxml); row and column error report; 1,000 rows under 10 s target | E4 | 10 (8-14) | T-032 | FR-7; FR-10; NFR Performance; NFR File formats | no | developer | Verified (by tester) |
| T-034 | Import staging and all-or-nothing commit; cancel; original file deleted after confirm | E4 | 8 (6-12) | T-033 | FR-22; US-2 (confirm or cancel; original deleted); NFR Reliability | no | developer | Verified (by tester) |
| T-115 | Seam: shared wiring for ledger and imports apps (apps, INSTALLED_APPS, urls, nav links, IMPORTS limits, LOGGING hook) | E3, E4 | 2 (1-3) | none | Plan v1.2 (Owner 2026-12-01) | no | developer | Verified (by tester) |

**Shared, frozen during Sprint 3 (after T-115; no track edits these, report to the CEO if a change is needed):** `src/config/settings/base.py` (INSTALLED_APPS, IMPORTS, LOGGING), `src/config/urls.py`, `src/apps/core/urls.py`, `src/apps/core/views.py`, `src/templates/base.html`, `src/templates/coming_soon.html`, `tests/unit/test_seam.py`, `tests/unit/test_nav_sections.py`, `docs/decisions.md`, `docs/04-plan.md`. Exception: T-031 edits only the body of `RedactSensitiveFilter` in `src/apps/core/logfilters.py` (and its own test). Track A owns `src/apps/ledger/`, `src/templates/ledger/`, `src/static/ledger/`, `tests/unit/ledger/`. Track B owns `src/apps/imports/`, `src/templates/imports/`, `src/static/imports/`, `tests/unit/imports/`.

### S4

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-116 | Sprint 4 seam: shared wiring for the bank import tracks. Create view modules and URL stubs `views_mapping.py`, `views_preview.py`, `views_template.py`, `views_pdf.py`, `views_bank.py`; register them in `src/apps/imports/urls.py`; no behaviour change. A-6 is NOT in this task (moved to T-117 by Owner choice) | E4, E5 | 1 (1-1) | T-115, T-034 | Plan v1.3 (Owner 2026-12-01); manager report 2026-12-01 section 9 | no | developer | Verified (by tester) |
| T-035 | Column mapping screen: map date, amount, description, debit/credit to the template; unknown columns flagged | E4 | 8 (6-12) | T-033, T-011, T-116 | US-2 (unknown columns); FR-10; RQ-9 | yes | developer | Verified (by tester) |
| T-036 | Preview screen: parsed rows, failed rows with reasons, confirm or cancel, "enter manually" option | E4 | 8 (6-12) | T-034, T-035, T-116 | US-2 (preview, confirm or cancel); FR-7; FR-10 | yes | developer | Verified (by tester) |
| T-037 | Generic CSV template: documented columns, downloadable, help text | E4 | 3 (2-4) | T-033, T-011, T-116 | RQ-9; US-2 (CSV template offered) | yes | developer | Verified (by tester) |
| T-038 | PDF statement message: "PDF statements are not supported yet" with CSV template offer | E5 | 2 (1-3) | T-032, T-037, T-116 | US-2 (PDF bank statement); RQ-8 | yes | developer | Verified (by tester) |
| T-039 | Bank import commit: credits tagged income, debits spending, rows tagged transfer excluded from spending | E5 | 10 (8-14) | T-036, T-029, T-116 | FR-7; FR-12; Glossary (spending excludes transfers). Owner decision 2026-12-01 (decisions.md): (a) confirm with errors only as an explicit choice: "Import N rows, skip M" plus a required acknowledgement; skipped count shown after confirm; fix-and-reupload option; original file kept until the user decides (the choice UI is in T-036, Track A). Given a bank file with refund or bank interest rows, When confirmed, Then they count as income, not spending. T-029 added: writes spending rows to the ledger (Track A service). | no | developer | Verified (by tester) |
| T-040 | Bank import integration tests: commit and rollback, no partial data, file deleted | E5 | 6 (4-8) | T-039 | NFR Reliability; FR-22; arch s.9 | no | developer | Verified (by tester) |
| T-041 | Account number masking: keep last 4 digits only; mask in UI | E5 | 3 (2-4) | T-039 | NFR Privacy | no | developer | Verified (by tester) |

**Sprint 4 order and ownership (plan v1.3, Owner 2026-12-01; source: `docs/reports/2026-12-01-manager.md` section 9).** T-116 runs first, alone (developer), and the tester verifies it before either track starts. Then Track A and Track B run in parallel in the same checkout; each commits only its own paths. Cross-track dependency: T-041 (Track A) waits for T-039 (Track B).

- **Frozen shared files in Sprint 4** (after T-116; no track edits these; report to the CEO if a change is needed): `src/config/settings/base.py`, `src/config/urls.py`, `src/apps/core/urls.py`, `src/apps/core/views.py`, `src/apps/imports/urls.py`, `src/apps/imports/views.py`, `src/apps/imports/services.py`, `src/templates/base.html`, `src/templates/coming_soon.html`, `tests/unit/test_seam.py`, `tests/unit/test_nav_sections.py`, `docs/decisions.md`, `docs/04-plan.md`.
- **Track A** (developer A: T-035, T-036, T-041) owns: `src/apps/imports/mapping.py`, `views_mapping.py`, `src/templates/imports/mapping.html`, `tests/unit/imports/test_mapping.py`; `src/apps/imports/preview.py`, `views_preview.py`, `src/templates/imports/preview.html`, `src/static/imports/preview.css`, `tests/unit/imports/test_preview.py`; `src/apps/imports/masking.py`, `tests/unit/imports/test_masking.py`.
- **Track B** (developer B: T-037, T-038, T-039, T-040) owns: `src/apps/imports/template_view.py`, `views_template.py`, `src/templates/imports/template.html`, `tests/unit/imports/test_template.py`; `src/apps/imports/pdf_message.py`, `views_pdf.py`, `src/templates/imports/pdf_message.html`, `tests/unit/imports/test_pdf_message.py`; `src/apps/imports/bank_commit.py`, `tags.py`, `views_bank.py`, `tests/unit/imports/test_bank_commit.py`; `tests/integration/test_bank_import.py`; and the `src/apps/ledger/` migration and `Transaction.import_batch` link (only Track B edits ledger in S4).

### S5 dashboard, earnings and spending (built on S3 and S4 data)

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-047 | Dashboard calculation service: earnings, spending, net savings = earnings minus spending; investment purchases and transfers excluded | E7 | 8 (6-12) | T-029, T-039, T-021 | FR-12; FR-16; US-4 (matches hand calculation) | no | developer | Verified (by tester) |
| T-049 | Month picker and period selection; spending total for the period | E7 | 5 (3-7) | T-047 | FR-25; FR-13 (total); RQ-11 | no | developer | Verified (by tester) |
| T-050 | Dashboard layout, earnings and spending part: earnings, spending and net savings as separate figures (investment figures moved to T-111, S6) | E7 | 5 (4-8) | T-049, T-011 | FR-12; FR-13 (total); FR-16; US-4 | yes | developer | Verified (by tester) |
| T-052 | Empty state, earnings and spending part: guidance when no data, no zeros shown as facts, prompt to finish step 2 (investment empty state moved to T-112, S6) | E7 | 3 (2-4) | T-050, T-027 | FR-17; US-2 (skip shows empty state) | yes | developer | Verified (by tester) |
| T-053 | Dashboard performance: indexes on user and date; load under 2 s with 5,000 transactions | E7 | 4 (3-6) | T-047 | NFR Performance | no | developer | Verified (by tester) |
| T-054 | Dashboard maths tests, earnings, spending and net savings with hand-calculated fixtures (investment P/L cases moved to T-113, S6) | E7 | 2 (1-3) | T-047, T-010 | US-4 (net savings); R-4; arch s.9 (unit) | no | developer | Verified (by tester) |

### S6 SIP and stock import, followed by investments on the dashboard

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-042 | SIP statement parser: fund name, units, invested amount, current value; template | E6 | 8 (6-12) | T-033 | FR-8; FR-10 | no | developer | Verified (by tester) |
| T-043 | Stock holdings parser: symbol, quantity, buy price, current value or price; template | E6 | 8 (6-12) | T-033 | FR-9; FR-10 | no | developer | Verified (by tester) |
| T-044 | SIP and stock import flow: mapping, preview, confirm (reuses E4 screens) | E6 | 8 (6-12) | T-042, T-043, T-036 | FR-8; FR-9; US-2 | yes | developer | Verified (by tester) |
| T-045 | Investment P/L per holding and total: current minus invested in INR and %; guard for zero invested | E6 | 4 (3-6) | T-042 | FR-15; US-4 (+1,500 / +15.00%; -1,000 / -10.00%) | no | developer | Verified (by tester) |
| T-046 | Parser unit tests with hand-calculated SIP and stock fixtures | E6 | 4 (3-6) | T-042, T-043, T-010 | Arch s.9 (unit); R-4 | no | developer | Verified (by tester) |
| T-048 | Investment totals: total invested and current value; all-time view | E7 | 4 (3-6) | T-045 | FR-14; FR-25 (all-time investments) | no | developer | Verified (by tester) |
| T-111 | Investments figures on the dashboard: total invested, current value and investment P/L as separate figures in the layout (moved from T-050; new ID for the split) | E7 | 3 (2-5) | T-048, T-050, T-011 | FR-14; FR-15; FR-25 (all-time); US-4 | yes | developer | Verified (by tester) |
| T-051 | P/L display: sign, INR and %, text "Profit" or "Loss", Indian number grouping, dd/mm/yyyy dates | E7 | 4 (3-6) | T-111 | FR-15; NFR Accessibility; NFR Locale; US-4 (loss not colour-only) | yes | developer | Verified (by tester) |
| T-114 | Holdings table on the dashboard: one row per holding with invested, current value, P/L in INR and %, text "Profit" or "Loss"; added by Owner reorder 2026-11-30 (no task existed before) | E7 | 6 (4-9) | T-045, T-048, T-051, T-011 | FR-15; FR-25; US-4 (loss not colour-only); NFR Accessibility | yes | developer | Verified (by tester) |
| T-112 | Investments empty state: no holdings shows guidance to import SIP or stock files; no zero investment values shown as facts (moved from T-052; new ID for the split) | E7 | 2 (1-3) | T-111, T-052, T-044 | FR-17; US-4 | yes | developer | Verified (by tester) |
| T-113 | P/L maths tests: both US-4 cases (+1,500 / +15.00%; -1,000 / -10.00%), zero-invested guard, hand-calculated fixtures (moved from T-054; new ID for the split) | E7 | 2 (1-3) | T-045, T-048, T-010 | US-4; FR-15; R-4; arch s.9 (unit) | no | developer | Verified (by tester) |

### S7

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-055 | Audit log for consent, deletion and admin events; no amounts recorded | E8 | 4 (3-6) | T-013 | FR-21 (consent recorded); FR-26 | no | developer | Verified (by tester) |
| T-056 | User deletes one salary slip | E8 | 3 (2-4) | T-025, T-023 | FR-22 (slip kept until user deletes it); RQ-12 | yes | developer | Verified (by tester) |
| T-057 | Delete all my data: profile, expenses, holdings, imports, slip files, staged uploads; confirm screen | E8 | 8 (6-12) | T-056, T-034, T-030 | FR-18; US-5 | yes | developer | Verified (by tester) |
| T-058 | Delete account: login stops, sessions end; test shows zero rows and zero files after deletion | E8 | 6 (4-9) | T-057, T-017 | US-5; FR-18; arch s.9 (integration) | no | developer | Verified (by tester) |
| T-059 | Admin access: admin area off by default; any admin view of user data is logged | E8 | 5 (3-8) | T-055, T-013 | FR-26; AQ-7 | no | developer | Verified (by tester) |

### S8

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-060 | Security test suite: IDOR on all user objects, spoofed file type, zip-bomb XLSX, formula-injection fixtures; bandit and pip-audit clean | E9 | 10 (8-14) | T-032, T-034, T-058 | NFR Security; arch s.9 (security) | no | developer | Verified (by tester) |
| T-061 | Accessibility pass: axe via Playwright on all screens, keyboard-only pass, contrast, loss not colour-only | E9 | 8 (6-12) | T-050, T-051, T-057, T-036 | NFR Accessibility; US-4 | yes | developer | Verified (by tester) |
| T-062 | End-to-end Playwright suite: onboarding, upload-preview-confirm, dashboard, empty state, delete-all | E9 | 10 (8-14) | T-026, T-036, T-050, T-057 | US-1 to US-5; arch s.9 (E2E) | no | developer | Verified (by tester) |
| T-063 | Performance script: dashboard with 5,000 transactions and 1,000-row parse; results recorded | E9 | 4 (3-6) | T-053, T-033 | NFR Performance | no | developer | Verified (by tester) |
| T-066 | Runbook (docs/deploy/runbook.md): deploy, rollback to previous image, restore, backward-compatible migrations. Written from local docker compose; deploy and server restore steps stay "not verified" until Deploy group | E9 | 4 (3-6) | T-004 | Arch s.8 (rollback) | no | devops | Not started |
| T-067 | Release candidate, LOCAL (docker compose): full regression run, docs/qa/release-signoff.md. Staging RC is in Deploy group | E9 | 6 (4-8) | T-060, T-061, T-062, T-063, T-066 | All MVP FR and US | no | tester | Verified (by tester) |
| T-108 | Sign-up neutral response (finding S1-1, docs/qa/test-report-sprint1.md): sign-up for a registered email shows the same "check your email" response as a new one, with no "already exists" text; sign-up rate limit per IP | E1 | 4 (3-6) | T-014, T-015 | S1-1: Given a registered email, When signing up, Then the response matches a new sign-up. Given many sign-ups from one IP, Then they are refused (limit set by developer; default proposal 5 per hour); FR-20; Owner default (decisions.md) | no | developer | Verified (by tester) |
| T-109 | Per-IP login limit across emails (finding S1-2): stops password spraying | E1 | 3 (2-5) | T-016 | S1-2: Given one IP trying one password on many emails, When failures from that IP pass the limit, Then further attempts from that IP are throttled. Client IP read through a trusted-proxy setting only; FR-20; NFR Authentication; Owner default (decisions.md) | no | developer | Verified (by tester) |
| T-110 | Strict Content-Security-Policy header (finding CSP, arch s.6): no inline scripts; inline JS moved to static files | E9 | 4 (2-6) | T-005, T-011 | CSP: Given any page, When loaded, Then the response has a strict CSP (no unsafe-inline scripts) and the page works; test asserts the header on login and data pages; arch s.6 (XSS row); Owner default (decisions.md) | no | developer | Verified (by tester) |
| T-117 | Sprint 2 and 3 polish (Lows deferred to S8 by Owner default): S2-6 step 1 at 390 px (salary chip truncates filename; header wraps "Finance Tracker" and "Sign out"); S2-7 "browser clears the chosen file" note shown only when a file was sent; A-6 `ruff format` on `src/apps/ledger/migrations/0003_transaction_category_restrict.py` | E9 | 3 (2-4) | T-023, T-026, T-029 | S2-6, S2-7 (docs/qa/test-report-sprint2.md); A-6 (docs/qa/test-report-sprint3-A.md); Owner default (decisions.md 2026-12-01) | yes | developer | Verified (by tester) |

Moved to Deploy group (section below): T-064 (backups on server), T-065 (production environment), T-068 (production deploy).

### S9 (post-RC fixes)

Source: Owner approval 2026-12-05 ("Yes, fix top 3", `docs/decisions.md`). Three developers run in parallel, each on disjoint files: Dev P (T-118), Dev Q (T-101), Dev R (T-104). The CEO lists each developer's paths before kick-off; this plan does not assign file paths. Each task is one developer, one to two days. Acceptance criteria cite the BA's Given/When/Then in `docs/01-requirements.md` where one exists; the extra criteria are PM proposals and are listed as such.

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-118 | Edit my details: name, age, monthly salary, annual CTC, replace salary slip. Same validation as onboarding; the form saves all or nothing | E11 | 8 (6-12) | T-022, T-023, T-025, T-026, T-031, T-055 | FR-1 (edit name, age, salary, CTC, slip). FR-2 and US-1: Given I enter age 17, When I save, Then I see "You must be 18 or older", the stored age and the other fields do not change; age 18 to 100 still accepted. FR-3: Given salary or CTC is 0, negative or not a number, When I save, Then the field shows an error and nothing is saved; CTC under 12 x salary warns, not blocks. FR-4: Given I replace the slip with a .exe or 25 MB file, When I save, Then it is rejected with the reason and the old slip is kept. Given a valid PDF, JPG or PNG, When I save, Then the old file is deleted from storage and the new one is stored outside the public path. PM proposal: Given any saved change, Then an audit event is recorded (time, user, which fields changed; no amounts, no file content); Given any change, Then no amount, salary, CTC or file content reaches a log (T-031 test); Given user A, Then user A cannot edit user B's details (IDOR test) | yes | developer (Dev P) | Done (self-reported) |
| T-101 | Duplicate upload detection: same file or same transactions detected in the preview and not counted twice | E11 | 10 (8-14) | T-034, T-039 | FR-11 (Should, now in S9): duplicate upload of same file or same transactions is detected and not double counted. US-2: Given I upload the same file twice, When I confirm, Then totals do not double. PM proposal: detection rule (file hash; date, amount, description and masked account for rows) and the default for flagged rows are Open Questions 16 | no | developer (Dev Q) | Verified (by tester) |
| T-104 | Editable categories: add, rename and delete categories; re-categorise manual and imported expenses (extended 2026-12-05 from the Deferred row) | E11 | 10 (6-12) | T-028, T-030, T-039 | Should (requirements s.2: spending by category with editable categories). PM proposal: Given I rename or add a category, When I save, Then the list and every expense show it. Given an imported expense (T-039), When I change its category, Then the category totals and the dashboard (T-047, T-049) update and the change is recorded. Given a category in use, When I delete it, Then its expenses move to "Other" (default, Open Questions 17). Estimate raised from 6 h (4 to 8) for the extended scope | yes | developer (Dev R) | Done (self-reported) |

### S10 (Owner-approved 2026-12-05)

Source: Owner approval 2026-12-05 ("only 3-4 do what you recommended", `docs/decisions.md` last row, items (a) to (d)). Owners: Dev C for T-102, T-103 and T-107 (T-103 and T-107 as built-in SVG, no chart library, no download); Dev D for T-106; Dev Q for T-119. T-102, T-103, T-106 and T-107 keep their earlier estimates (moved from Deferred, unchanged). T-119 is a PM estimate. The BA has not yet written Given/When/Then for T-119; its criteria are the Owner's list below the table (OQ 19 to 22).

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-102 | Traceability click-through: each dashboard figure links to the source rows it is made of | E12 | 10 (8-14) | T-047 | FR-19 (Should); Owner 2026-12-05 (d) | yes | developer (Dev C) | Done (self-reported) |
| T-103 | Spending by category chart, built-in SVG (no chart library). Replaces the earlier "could move to S6" note | E12 | 8 (6-10) | T-047, T-028 | FR-13 breakdown (Should); Owner 2026-12-05 (b) | yes | developer (Dev C) | Done (self-reported) |
| T-106 | Export my own data to CSV: own expenses and holdings only, no files, masked account numbers. PM proposal: export shows only the signed-in user's rows (isolation test) and logs no amounts | E12 | 4 (3-6) | T-047 | Could; arch s.8 E8 (CSV export, no FR); Owner 2026-12-05 (c) | no | developer (Dev D) | Done (self-reported) |
| T-107 | Trend charts as built-in SVG (replaces Chart.js; no library download) | E12 | 8 (6-12) | T-047 | Could (charts); Owner 2026-12-05 (b) | yes | developer (Dev C) | Done (self-reported) |
| T-119 | Salary verification: employer name in profile; bank credits whose description contains the employer name are matched to take-home salary; exact match shows "Salary verified"; any difference shown for the user to accept or reject; dashboard month uses the credited salary. Criteria in the list below | E12 | 8 (6-12) | T-021, T-031, T-039, T-047, T-118 | Owner 2026-12-05 (a); FR-1 (profile); FR-12 (earnings); NFR Privacy; arch s.9 (user isolation). Given/When/Then not yet written (OQ 19 to 22) | yes (no prototype screen; OQ 22) | developer (Dev Q) | Done (self-reported) |

**T-119 acceptance criteria (Owner list, 2026-12-05 (a); BA to convert to Given/When/Then):**

- The profile has an employer name field (added through T-118's edit form).
- Bank credits whose description contains the employer name are matched to the take-home salary.
- An exact match shows "Salary verified".
- Any difference is shown, and the user accepts or rejects it.
- The dashboard month uses the credited salary (for matched months this overrides the onboarding-month default in OQ 7).
- No amounts in logs (T-031 test).
- User isolation: user A cannot see or match user B's credits (isolation test, arch s.9).

### Deferred (E10, post-MVP, not in MVP totals)

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-105 | PDF bank statement parsing. CANCELLED by Owner 2026-12-05 (`docs/decisions.md`); not scheduled, not split | E10 | 32 (24-40) | T-039 | FR-7 (PDF, post-MVP); R-2 | no | developer | Not started |

T-105 is cancelled by the Owner (2026-12-05). The status cell keeps the fixed word `Not started` (CLAUDE.md status words are fixed); the cancellation is in the title and this note. It is not scheduled and not in MVP totals.

### Deploy (only on Owner's "deploy"; not scheduled, not in MVP-local totals)

Nothing in this group starts, and no AWS, SES, GitHub or server account is requested, until the Owner has checked the local build and said "deploy". Each task then needs the Owner to provide the account or key (autopilot stop condition).

| ID | Title | Epic | Est h (range) | Depends on | Acceptance criteria (ref) | Design-dep | Role | Status |
|---|---|---|---|---|---|---|---|---|
| T-069 | SES sender identity and sandbox in staging; request production access (SES part of old T-009) | DEP | 3 (2-5) | T-007, T-009 | FR-20 (email); AQ-4; RP-9 | no | devops | Not started |
| T-070 | GitHub repo, branch protection on main, first push, CI run green on GitHub (rest of old T-001 and T-006) | DEP | 2 (1-3) | T-001, T-006 | AQ-2; Arch s.8 CI | no | devops | Not started |
| T-007 | Staging VM in AWS Mumbai (ap-south-1): encrypted disk, Caddy TLS, basic-auth, fake data only | DEP | 10 (8-16) | T-004, T-070, Owner AWS account | Arch s.8 Staging; AQ-1; NFR Hosting | no | devops | Not started |
| T-008 | CD: merge to main deploys to staging automatically, including migration step | DEP | 5 (3-8) | T-006, T-007 | Arch s.8 CD | no | devops | Not started |
| T-064 | Daily encrypted backups, 14-day retention, restore test on staging | DEP | 6 (4-10) | T-007 | AQ-6; NFR Hosting; arch s.8 | no | devops | Not started |
| T-065 | Production environment: separate VM, Caddy TLS, encrypted PostgreSQL, env-based secrets, backups | DEP | 8 (6-12) | T-064 | Arch s.8 Production; NFR Security | no | devops | Not started |
| T-068 | Production deploy after tester sign-off, Owner "deploy" and Owner OK | DEP | 3 (2-4) | T-067, T-065, T-069 | Arch s.8; OQ 11 (lawyer check on DPDP, R-6) | no | devops | Not started |

Deploy group total (not in MVP-local totals): 7 tasks, see section 2 note.

### Status notes (PM, 2026-12-04; 2026-12-05 entry first)

- **2026-12-05 release sign-off:** T-060, T-061, T-062 and T-117 are Verified (by tester) in the final release check after the Owner-approved round 3. Evidence: `docs/qa/release-signoff.md` (rows for T-060, T-061, T-062, T-117), commit c31aabf. The older notes for these four below are history.

Status cells hold only the fixed words. The notes that were in the cells before are kept here. Only the tester sets Verified. Sources are the tester reports named per line.

- **T-037** (Verified). Sprint 4 tester: In progress (Failed), B-2 page scrolled sideways at 390 px (`docs/qa/test-report-sprint4.md`). Recheck 2026-12-02: Verified, no sideways scroll at 1280 or 390 (`docs/qa/test-report-recheck-s4s5.md`). The cell used to read "Verified (by tester) (recheck 2026-12-02, docs/qa/test-report-recheck-s4s5.md)".
- **T-049** (Verified). Sprint 5 tester: Failed S5-1 (button sizes, joined month control), In progress (`docs/qa/test-report-sprint5.md`). Recheck 2026-12-02: Verified (`docs/qa/test-report-recheck-s4s5.md`).
- **T-050** (Verified). Sprint 5 tester: Failed S5-2 (trend links under 44 px), In progress. Recheck 2026-12-02: Verified, with open Medium S5-5 (greeting used server UTC) and Low S5-6 (mixed decimals) (`docs/qa/test-report-recheck-s4s5.md`). The cell used to read "Verified (by tester) (recheck 2026-12-02; open Medium S5-5 greeting uses UTC, Low S5-6; ...)". Fixes logged in `docs/decisions.md` 2026-12-02 (Developer G). The IST greeting passed live in `docs/qa/test-report-s6-s8.md`. The S5-6 fix is not re-checked by the tester.
- **T-036** (Verified): Sprint 4 Medium B-1 and Low B-3 to B-5 were fixed; recheck confirmed (`docs/qa/test-report-recheck-s4s5.md`).
- **T-041** (Verified): Sprint 4 verdict accepted the 5 to 8 digit rule. The 2026-12-02 masking change (`docs/decisions.md`, Developer A) is not listed as tested in the recheck report.
- **T-060** (In progress; FAILED a SECOND time, release tester 2026-12-05 at ce1daa3: full regression `docker compose run --rm -e DB_NAME=qa_rc test` = `1 failed, 779 passed, 1 skipped`; the failure is `test_no_unreviewed_secrets_in_repo`: `docs/reports/2026-12-04-dev-K.md:22 Secret Keyword`, a report line quoting the previous finding. Release tester stopped per the two-failures rule; CEO must tell the Owner. Earlier: tester V 2026-12-05). 72 of 73 security tests pass; `tests/security/test_secrets.py::test_no_unreviewed_secrets_in_repo` FAILS on the current tree: `tests/e2e/lib.js:14` (committed in 7e198a3, T-062) trips Secret Keyword, plus untracked `docs/qa/a11y/*.json` (T-061 work). Fix: allowlist pragma or baseline entry for the dummy e2e password. bandit and pip-audit clean; nosec and allowlist uses judged genuine (`docs/qa/visual-pass-report.md`).
- **T-044** (Verified (by tester) 2026-12-05, live older-file message checked, `docs/qa/visual-pass-report.md`; earlier note follows).
- **T-044 earlier** (was Done (self-reported)). Tester S6/S8 set In progress: S6-1 Medium (older snapshot flash said "Imported 3 holdings") and S6-4 Low (title says mapping; no mapping screen, `docs/decisions.md` 2026-12-02) (`docs/qa/test-report-s6-s8.md`). Developer E round 2 fix claims the S6-1 fix (`docs/reports/2026-12-02-dev-E-t044.md`). The tester has not re-verified it. The same report records 8 failed tests in other files at that run (restyle in progress; 679 passed).
- **T-117** (In progress, tester V 2026-12-05): chip at 390, single note, IST greeting and decimals pass; the 390 px step 1 header STILL wraps "Finance Tracker" and "Sign out" onto two lines (S2-6 second half not fixed), `docs/qa/visual-pass-report.md`. Earlier: Tester S6/S8: In progress. S2-6 (390 px chip) not tested, visual pending restyle. S6-3 Low: `ruff check .` reported 2 E501 in `src/apps/core/views.py` (`docs/qa/test-report-s6-s8.md`). Developer G self-reported Done (`docs/reports/2026-12-02-dev-G.md`). `docs/decisions.md` 2026-12-03 attributes the E501 lines to commit 5de0e3f (Developer H, after G's report). `docs/incidents.md` row 2026-12-03 disputes this; see the manager report.
- **T-051, T-111, T-112, T-114** (Verified): functional only. Tester S6/S8: "visual verdicts pending restyle". Visual conformance is not recorded (`docs/qa/test-report-s6-s8.md`). The 2026-12-02 Owner rule makes visual consistency part of every verification.
- **T-042, T-043, T-045, T-046, T-048, T-113** (Verified): functional only, no UI in scope of the check.
- **T-108, T-109, T-110** (Verified): Low notes in `docs/qa/test-report-s6-s8.md`: S6-2 (dev-only CSP console error on DEBUG 404). The per-IP sign-up limit (5 per hour) was not tested live (dev limit 200; unit tests only).
- **T-063** (Verified): S6-5 Info (in-process timing, not HTTP) (`docs/qa/test-report-s6-s8.md`).
- **T-055 to T-059** (Verified): Sprint 7 Low findings, none blocking (`docs/qa/test-report-sprint7.md`): delete-all page has no h1 (Low a11y); guard test only detects an FK named `user`; django-axes keeps email and IP after deletion when a login is attempted (retention to confirm in S8).
- **Visual caveat for Sprint 4, 5 and 7 verdicts**: those reports predate restyle commits 5de0e3f and 730ff46 (2026-12-03). A visual check of those screens after the restyle is not recorded.

## 4. Requirement and story coverage

| Item | Covered by | Status in plan |
|---|---|---|
| FR-1, FR-2, FR-3 | T-021, T-022, T-023; edit after onboarding: T-118 | Scheduled S2; edit in S9 |
| FR-4, FR-24 | T-025, T-032, T-026; replace slip: T-118 | Scheduled S2, S3; replace in S9 |
| FR-5 | T-027 | Scheduled S2 |
| FR-6 | T-028, T-029, T-030 | Scheduled S3 |
| FR-7, FR-10 | T-033, T-035, T-036, T-039 | Scheduled S3 to S4 |
| FR-8, FR-9 | T-042, T-043, T-044 | Scheduled S6 |
| FR-11 (Should) | T-101 | Scheduled S9 (Owner 2026-12-05; was OQ 5) |
| FR-12, FR-16 | T-047, T-050 | Scheduled S5 |
| FR-13 total (Must) | T-049 | Scheduled S5 |
| FR-13 breakdown (Should) | T-103 | Scheduled S10 (Owner 2026-12-05; was OQ 4) |
| Salary verification (new scope, Owner 2026-12-05) | T-119 | Scheduled S10; no FR ID yet (BA to add, OQ 19 to 22) |
| CSV export of own data (arch s.8 E8, Could) | T-106 | Scheduled S10 (Owner 2026-12-05; was OQ 8) |
| Trend charts (Could) | T-107 | Scheduled S10 (SVG, no library) |
| FR-14, FR-25 | T-048, T-049, T-050, T-111 | Scheduled S5 (T-049, T-050), S6 (T-048, T-111) |
| FR-15 | T-045, T-051, T-113, T-114 | Scheduled S6 |
| FR-17 | T-052, T-112 | Scheduled S5 (T-052), S6 (T-112) |
| FR-18 | T-019, T-057, T-058 | Scheduled S1, S7 |
| FR-19 (Should) | T-102 | Scheduled S10 (Owner 2026-12-05; was OQ 5) |
| FR-20 | T-009, T-013, T-014, T-015, T-016, T-017, T-018 | Scheduled S0, S1 |
| FR-21 | T-019, T-020, T-055 | Scheduled S1, S7 |
| FR-22 | T-034, T-040, T-056, T-057 | Scheduled S3, S4, S7 |
| FR-23 | T-024 | Scheduled S2 |
| FR-26 | T-055, T-059 | Scheduled S7 |
| US-1 | T-019 to T-026, T-062; edit details: T-118 | Covered; edit in S9 |
| US-2 | T-032 to T-038, T-044, T-052; dedupe via T-101 | Covered; dedupe in S9 (T-101) |
| Should: editable categories | T-104 | Scheduled S9 (Owner 2026-12-05) |
| US-3 | T-029, T-030 | Covered |
| US-4 | T-045, T-047, T-050, T-051, T-052, T-054, T-111 to T-114 | Covered |
| US-5 | T-057, T-058 | Covered |
| NFR (security, privacy, a11y, performance, reliability, locale) | T-003, T-031, T-041, T-053, T-060, T-061, T-063, T-034, T-051 | Covered |
| Arch s.8 environments and CI/CD, s.9 testing | Local: T-001 to T-006, T-009, T-062, T-063, T-066, T-067. Deploy group: T-007, T-008, T-064, T-065, T-068, T-069, T-070 | Local covered; deploy part not scheduled |

## 5. Sprint 0 (local) build order (historical reference; Sprint 0 is complete, see section 3)

Order and dependencies (one developer, sequential where a dependency is listed):

| Order | ID | Title (short) | Depends on | Ready now? |
|---|---|---|---|---|
| 1 | T-001 | Local git repo, .gitignore, README | none | Yes, first task |
| 2 | T-002 | Django 5.2 scaffold, ruff, pytest-django | T-001 | After 1 |
| 3 | T-003 | Settings split, env-var secrets, .env.example | T-002 | After 2 |
| 4 | T-004 | Docker image and docker compose (app, PostgreSQL 17, mailpit) | T-002 | After 2 |
| 5 | T-005 | gunicorn, health URL, placeholder page | T-004 | After 4 |
| 6 | T-006 | CI workflow file, run commands locally (not pushed) | T-004 | After 4 |
| 7 | T-009 | Mailpit email wiring, sender from env var (local) | T-004 | After 4 |
| 8 | T-010 | Fixtures with hand-calculated totals (tester) | T-002 | After 2; can run beside 3 to 7 |
| 9 | T-011 | Apply design tokens to base template | T-005, prototype approved | After 5 |
| 10 | T-012 | PR template with Definition of Done | T-001 | After 1; can run anytime after 1 |

Sprint 0 local total: 10 tasks (see section 2 for hours). Later tasks with no design and no Deploy dependency that may start after their listed dependency: T-013, T-021, T-022, T-025, T-028, T-029, T-031, T-032 to T-034, T-042, T-043, T-045, T-046, T-048, T-055, T-059. Tasks that need the Deploy group: none of these.


**Design-dependent MVP tasks (24 tasks, 130 h):** T-011, T-014, T-015, T-016, T-017, T-018, T-019, T-023, T-026, T-030, T-035, T-036, T-037, T-038, T-044, T-050, T-051, T-052, T-056, T-057, T-061, T-111, T-112, T-114. These wait for the approved prototype and any change to it re-opens them.

## 6. MVP line

**In MVP (Must):** FR-1 to FR-10, FR-12 to FR-18, FR-20 to FR-26 as listed in section 4; US-1 to US-5; INR only; web; CSV/XLSX for bank, SIP and stock; PDF only for the salary slip (stored, not parsed).

**In MVP (Should, added by Owner 2026-12-05, Sprint 9):** FR-11 duplicate upload detection (T-101); editable categories with re-categorising imported expenses (T-104); edit my details and replace the salary slip (T-118).

**In MVP (Sprint 10, Owner 2026-12-05):** salary verification (T-119); spending-by-category chart (T-103) and trend charts (T-107), both SVG; CSV export of own data (T-106); dashboard click-through to source rows (T-102).

**Out of MVP:** PDF statement parsing (cancelled by Owner 2026-12-05, T-105), dark mode, live prices, bank linking, 2FA, native apps, multi-user (outside this plan or in section 3 Deferred).

## 7. Definition of Done

1. Code committed to the local git repo on main after the tester's check (local CI commands green: ruff, tests, pip-audit, secret scan). A GitHub pull request and GitHub CI run only from the Deploy group (T-070).
2. Tests written and passing, with the command and output recorded in the developer report.
3. Tester has re-run the task and set `Verified (by tester)` with a file in `docs/qa/`.
4. Docs updated where the task changes behaviour (runbook, decisions.md).
5. Developer sets `Done (self-reported)` only. Developers never write Verified.
6. Never quote password-like or secret-like values in documents (decisions.md 2026-12-05); describe them in words.

## 8. Capacity note

- MVP-local build estimate: 438 h (sum of point estimates, 81 tasks, incl. Sprint 9 at 28 h and Sprint 10 at 38 h; plan v1.5, 2026-12-05). Previously 400 h (76 tasks). Range from the sums of low and high estimates: 312 h to 636 h. Deploy group (37 h, 26 to 58 h) is excluded. Sprint 10 T-119 (8 h) is a PM estimate with no BA criteria yet.
- Tester verification is not in the task estimates. Assumed at 25% of build hours (assumption AP-3): about 100 h.
- At 30 productive hours per week (one developer, AP-1): point estimate 500 h incl. verification = about 16.7 weeks (build only 13.3 weeks). Progress on 2026-12-05 (status cells): 368 of 400 build hours on Verified tasks (92.0%); 32 h remain (T-066 4 h, Sprint 9 28 h). The 2026-12-04 figure was 323 of 372 h (86.8%). T-060, T-061, T-062, T-117 are Verified by the release sign-off (section 2).
- Realistic range: about 10 weeks (low estimates, 35 h/week, 20% verification) to about 38 weeks (high estimates, 20 h/week, 30% verification). Calendar dates are not set (OQ 1).
- The range is wide because the parsers (T-033, T-042, T-043) and the dashboard UI (T-050) are the least certain tasks, and the real statement formats are unknown (R-1, RQ-9). Re-estimate after Sprint 3.

## 9. Risks

| ID | Risk | Effect | Mitigation |
|---|---|---|---|
| RP-1 | Owner AWS or SES accounts arrive late | Only Deploy group (T-007, T-064, T-065, T-069) is blocked; local MVP is not | Accounts requested only at the Owner's "deploy"; mailpit covers local email |
| RP-2 | Prototype changes after Checkpoint C | Re-opens 24 design-dependent tasks (130 h) | Freeze tokens and screens at approval; change request goes through CEO |
| RP-3 | Real statement formats differ from the generic template (R-1, RQ-9) | Parser tasks T-033, T-042, T-043 move to the high estimate or beyond | Template first; mapping screen; manual fallback (FR-10); re-estimate after S3 |
| RP-4 | openpyxl maintenance risk (last release June 2024) and XML attacks | Security fixes or parser swap | defusedxml; zip-bomb test in T-060; parser behind an interface |
| RP-5 | Tester capacity is not in estimates | Verification queue slows every sprint | Tester verifies per task; smoke regression per sprint; full regression only in T-067 |
| RP-6 | One developer is a single point of failure | Sprint 8 hardening slips first | Keep S8 scope fixed; move non-critical E2E to later if needed (Owner decision) |
| RP-7 | Synchronous parsing times out on large files (arch s.10) | Upload errors at the 20,000-row limit | Row cap and size cap (T-032); performance script (T-063); job queue later |
| RP-8 | Legal exposure: DPDP Act applicability not verified (R-6) | Public launch blocked until lawyer check | Owner arranges lawyer check before real users; not a dev task; no real data in staging |
| RP-9 | SES sandbox limits and production access lead time unknown | Verification and reset emails fail for real users after deploy | Request production access in T-069 at the Owner's "deploy" (Deploy group) |
| RP-10 | Users expect PDF statements and category breakdown (persona Rahul) | Scope pressure after first release | Deferred items T-103, T-105 with Owner decision (OQ 4, OQ 5) |
| RP-11 | Reorder adds scope to S6: holdings table T-114 (not in the old plan) makes S6 11 tasks, 53 h, about 1.8 weeks | S6 slips past one week; investments demo later than SIP import | Owner decides whether investments become a separate sprint (OQ 15); T-114 estimate is a PM estimate (4 to 9 h) |
| RP-12 | Investment purchases (SIP debits) are not tagged by the bank import, so FR-16 exclusion from spending has no mechanism yet | Net savings wrong if SIP debits count as spending | Owner decides (OQ 14); if yes, the tag is added to T-039 before S5 |
| RP-13 | Sprint 9 has three parallel developers on shared areas (profile, imports, ledger, categories) and T-104 depends on T-039 | Merge conflicts or broken tests across tracks; re-categorising may change dashboard totals (T-047, T-049) | CEO lists disjoint paths per developer before kick-off; each commits only its paths; tester re-runs dashboard maths (T-054, T-113) after T-104 |
| RP-14 | Sprint 9 estimates are PM estimates (T-104 raised 6 to 10 h) and the Owner's "fix top 3" scope may grow | S9 slips past one week | Owner decides on scope (OQ 16 to 18); re-estimate at the end of S9 |

## 10. Assumptions

- AP-1 One developer at 30 productive hours per week (range 20 to 35). DevOps and tester work overlaps with development.
- AP-2 Estimates are focused hours, including unit tests, not calendar time.
- AP-3 Tester verification is about 25% of build hours (range 20% to 30%). This is an assumption, not measured.
- AP-4 Each task fits one developer in one to two days; the largest is 14 h.
- AP-5 Hosting in AWS ap-south-1 (Mumbai) per AQ-1. Costs are in architecture section 13 (about USD 15 to 20 per month, unverified) and are not in this plan.
- AP-6 Requirements and architecture (Checkpoint A) do not change.
- AP-7 The approved prototype contains the screens named in the design-dependent tasks. New screens would add tasks.
- AP-8 The default expense categories (T-028) are acceptable.
- AP-9 Sprints are planned as one-week goals; the Weeks column shows realistic durations.
- AP-10 Email verification on sign-up (T-015) is included because architecture section 11 lists it for E1, although FR-20 does not mention it.

## Open Questions

Status: **RESOLVED by Owner 2026-11-30 ("go", all defaults).** Answers are in the table after the list. The designer's question (keep Imports as a sidebar item) is also resolved: yes.

1. Target date for MVP? Default: none fixed; plan is about 16 weeks at 30 h/week (range about 9 to 37 weeks).
2. Include email verification on sign-up (arch s.11, not in FR-20)? Default: yes (T-015, 5 h).
3. Include login throttling (security default, not in FR-20)? Default: yes (part of T-016).
4. Category breakdown on dashboard (FR-13, Should)? Default: defer to post-MVP (T-103, 8 h). Say yes to move it into S6.
5. Dedupe on re-upload (FR-11), traceability click-through (FR-19), editable categories? Default: defer all three (T-101, T-102, T-104; 26 h).
6. How are transfers between own accounts identified? Default: user tags a row as transfer in the preview; untagged debits count as spending.
7. How is salary counted in the month picker? Default: take-home salary counted once per calendar month from the month of onboarding (A-3).
8. Export own data to CSV (arch s.8 E8, no FR)? Default: defer (T-106).
9. Default expense categories (T-028: Food, Housing, Transport, Utilities, Shopping, Health, Entertainment, Other)? Default: accept as listed.
10. Accounts and spend: you create the AWS account and SES access (needed by T-007, T-009, T-064, T-065), and approve spend near the arch s.13 estimate. Default: yes; until then Sprint 0 runs locally.
11. Real users: production deploy (T-068) only after tester sign-off, Owner OK and a lawyer check on DPDP (R-6)? Default: yes; staging keeps fake data only.
12. Capacity: one developer at 30 productive h/week? Default: yes; tell me if you have more or fewer hours.
13. If the prototype changes, do you accept the re-estimate of the design-dependent tasks? Default: yes, reported at the next checkpoint.
14. (Reorder 2026-11-30) Investment purchases such as SIP debits are excluded from spending (FR-16). How are they identified? Default: the user tags the row as "investment purchase" in the preview, the same way transfers are tagged (OQ 6); untagged debits count as spending. T-039 does not yet include this tag, so it would be added.
15. (Reorder 2026-11-30) Investments (SIP and stock import, then investment dashboard) sit in one sprint S6 (11 tasks, 53 h). Do you want investments as a separate sprint? Default: no, keep S6. A separate sprint would renumber privacy to S8 and hardening to S9, and the "Sprint 8" references in decisions.md would need updating.
16. (Sprint 9, 2026-12-05) Duplicate upload (T-101): what counts as a duplicate, and what happens to flagged rows? Default: same file hash is a duplicate file; a row with the same date, amount, description and masked account is a duplicate row; flagged rows are shown in the preview and skipped by default, and the user can include them.
17. (Sprint 9, 2026-12-05) Deleting a category (T-104) when expenses use it? Default: its expenses move to "Other", and "Other" cannot be deleted.
18. (Sprint 9, 2026-12-05) When the salary or CTC is edited (T-118), does the new value apply to all months, or only from the edit date? Default: the new value applies to all months (take-home counted from the onboarding month, A-3), which changes past dashboard figures. Tell me if past months must keep their old values.
19. (Sprint 10, 2026-12-05) Salary verification (T-119): what does the dashboard show for a month with no matching credit? Default: the onboarding take-home salary (OQ 7), marked "not verified".
20. (Sprint 10) If the user rejects a difference, which amount counts? Default: the profile take-home stays in use, the rejection is recorded (no amounts in the log), and the user can change it later.
21. (Sprint 10) Matching rule and several matches: is the employer name a case-insensitive substring of the credit description? If several credits in one month match, which one is compared? Default: case-insensitive substring; the largest match is compared and all matches are listed to the user.
22. (Sprint 10) T-119 has no BA Given/When/Then and no prototype screen (AP-7: a new screen adds tasks). Default: BA adds a short FR for salary verification; the UX designer adds one screen to the prototype before T-119 starts (not counted in the 8 h estimate). Also confirm the CSV export field list for T-106 (default: own expenses and holdings rows, no files, masked account numbers).

### Resolved answers (Owner, 2026-11-30)

| # | Question (short) | Answer applied | Resolved |
|---|---|---|---|
| 1 | Target MVP date | No fixed date; plan about 14.5 weeks at 30 h/week incl. verification | Yes (default) |
| 2 | Email verification on sign-up | Yes, T-015 | Yes (default) |
| 3 | Login throttling | Yes, part of T-016 | Yes (default) |
| 4 | Category breakdown (FR-13 Should) | Deferred, T-103 | Yes (default) |
| 5 | Dedupe, traceability, editable categories | Deferred, T-101, T-102, T-104 | Yes (default) |
| 6 | Transfers between own accounts | User tags transfer in preview; untagged debits are spending | Yes (default) |
| 7 | Salary in month picker | Take-home salary counted once per calendar month from onboarding month (A-3) | Yes (default) |
| 8 | Export own data to CSV | Deferred, T-106 | Yes (default) |
| 9 | Default expense categories | Accepted as listed (T-028) | Yes (default) |
| 10 | AWS and SES accounts and spend | Not requested now. Needed only in Deploy group after Owner says "deploy" | Yes (default, re-scoped to Deploy group) |
| 11 | Production deploy conditions | Tester sign-off, Owner OK, DPDP lawyer check (R-6); staging fake data only | Yes (default) |
| 12 | Capacity 30 productive h/week | Yes | Yes (default) |
| 13 | Accept re-estimate if prototype changes | Yes, reported at next checkpoint | Yes (default) |
| D | Designer: keep Imports as a sidebar item | Yes | Yes (Owner) |

## Not done / not verified

- 2026-12-04 PM tidy: status cells normalised (T-037, T-049, T-050); notes moved to "Status notes" in section 3; S5 and S6 headings no longer carry "(NEXT)" and "(THEN)". The Realistic range and Open Question 1 and 12 weeks figures in sections 8 and Open Questions were not recalculated and are stale; re-estimate after S8.
- Design: prototype approved at Checkpoint B (2026-11-30). The tester fix-round re-check (labelled sidebar) is not recorded in this file; design-dependent tasks (21 MVP-local) are provisional until that check is in `docs/qa/`.
- Estimates not checked with a developer or the tester; they are PM estimates with the ranges shown. Changes in this v1.0 edit: T-001 3 to 2 h, T-009 4 to 2 h (SES part moved to T-069, 3 h), T-066 and T-067 rescoped to local.
- Deploy group (7 tasks, 37 h) not started. No AWS, SES, GitHub, server or production account requested. Starts only on Owner "deploy".
- GitHub CI: T-006 workflow file is written and run locally only; nothing pushed; no GitHub CI run exists (T-070).
- Restore, backup and deploy steps in the runbook (T-066) are not verified until the Deploy group runs.
- AWS prices and the arch s.13 figures were not re-checked.
- No legal research. DPDP applicability is unverified (carried from requirements; R-6).
- Tester has not reviewed the v1.0 plan edits. Added 2026-11-30: T-108 to T-110 (Sprint 8, from Sprint 1 review findings S1-1, S1-2 and CSP).
- Reorder v1.1 (2026-11-30): new tasks T-111 to T-114 and the split rows are PM estimates, not checked with the developer or tester. The holdings table (T-114) comes from the Owner's reorder wording, not from a BA user story; BA to confirm the story link. Open Questions 14 and 15 are unanswered; defaults apply until the Owner answers. The sprint-level developer and tester hours in section 2 were recalculated by `docs/.pm/totals.py`, which was fixed to match role text such as "developer (DevOps paused)".
- Sprint 9 (2026-12-05): T-118 (8 h), T-101 (10 h) and T-104 (10 h) are PM estimates, not checked with the developers or the tester. T-101 and T-104 acceptance criteria beyond FR-11, US-2 and the Should line are PM proposals pending OQ 16 and 17; T-118 salary-edit rule pending OQ 18. The developer owners (Dev P, Dev Q, Dev R) are labels for the parallel tracks; no file paths are assigned in this plan.
- Status (2026-12-05): T-060, T-061, T-062 and T-117 were re-verified in the release check after the Owner-approved round 3 (`docs/qa/release-signoff.md`, commit c31aabf). The older status notes (T-060 failed twice, T-117 In progress) predate that check and are kept as history.
- `docs/.pm/totals.py` now discovers all sprint headings (S0 to S9); the earlier fixed range is gone.
- Plan v1.5 (2026-12-05, Sprint 10): `totals.py` sprint-heading regex fixed from `S\d\b` to `S\d+\b` so "S10" is recognised (uncommitted in the working tree at the time of this edit). Sprint 9 statuses follow `docs/qa/test-report-sprint9.md`: T-101 Verified (by tester); T-118 and T-104 In progress (report says Failed; the plan uses the fixed word). The Profit/Loss wording item in that report is not a plan task row. T-119 criteria are the Owner list; no Given/When/Then yet (OQ 19 to 22).
- Sprint 3 caveats (tester reports, 2026-12-01; the status cells above show the plain word): T-034 is Verified for the batch-level scope only (confirm flips status and deletes the file; no ledger rows yet). Ledger-level all-or-nothing must be re-proven with a failure on the Nth ledger insert in T-039/T-040. T-010 role in the table is tester, but developer B regenerated the XLSX fixtures (commit bbf38d8); the tester re-verified (round 2). Open Low A-6 (T-029 migration 0003 not ruff-formatted) is not fixed. Actual hours were not recorded by any Sprint 3 developer report.
