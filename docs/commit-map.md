# Commit ID map

On 2026-12-13 the history was rewritten to remove `Co-Authored-By` lines from commit
messages. Code, dates, authors and messages are otherwise unchanged (the final tree hash
is identical: `c2da89b`), but every commit ID changed.

The plan, QA reports and decisions log cite the OLD IDs as evidence. Use this table to
find the matching commit in this repository.

| Old commit (cited in docs) | New commit | Subject |
|---|---|---|
| `1139407` | `c0b9258` | first commit |
| `ea85df8` | `b05cd1e` | QA: T-107 verified (round 3), T-119 in progress (B-7 /salary/ overflows at 390); regressio |
| `6f3c96b` | `f756731` | T-107 fix round 2: chart text >= 12 px at every width (4 viewBox variants), donut badge 12 |
| `b88d686` | `d793e92` | Decisions: no deploy for now |
| `69450ec` | `35b27eb` | Decisions: T-107 extra round; deploy plan to be changed |
| `e107ba2` | `bee0b06` | QA: T-102 verified, T-107 fails round 2 (SVG text under 12px at 768); T-119 not tested |
| `f79b377` | `e57d76b` | T-102, T-107 fix round 1: stacked tables on phone, phone-width chart variant (12px text),  |
| `1fd327a` | `7509c56` | QA: Sprint 9 fix round 2 and Sprint 10 verification; T-102 and T-107 fail |
| `f052939` | `6a4135f` | T-119: hand-calculated salary tests, security route classification, report, plan status |
| `0ead270` | `8c816d3` | T-119: salary matching service, dashboard card, /salary/ review, audit, delete-all, export |
| `2974002` | `62f7c10` | T-119: optional employer name on Profile, step 1 and Edit details |
| `8d46f02` | `4cf542d` | T-101: friendly message when overlapping imports race on the unique index |
| `5fa3a62` | `35abdae` | T-103, T-107, T-102: category donut, SVG trend charts, click-through to source rows |
| `e2f9a4f` | `cd569e0` | T-106: export my data as a ZIP of CSVs with formula escaping and audit event |
| `01f6927` | `73be7d5` | T-104 fix round 1: audit category_change, wrap imported row text sensibly |
| `8d95c4f` | `1b28b2b` | T-118 fix round 1: audit names changed fields, slip-kept message, Gain to Profit wording |
| `9705eb5` | `c76a0e4` | PM: totals.py recognises two-digit sprints (S10) |
| `1872456` | `1016698` | Plan v1.5: Sprint 10 (T-119 salary verification; T-102, T-103, T-106, T-107 moved from Def |
| `d5ca388` | `c184a99` | Decisions: cancel PDF, approve Sprint 10 scope |
| `a695934` | `ab8ad02` | QA: Sprint 9 verification (T-101 Verified; T-118, T-104, Profit/Loss wording Failed) |
| `5e69b24` | `6b003ab` | T-118: ruff format services.py |
| `2ccb874` | `f0f3e13` | Plan: T-101 Done (self-reported) |
| `bde3102` | `902eb79` | T-104: re-categorise imported rows, Categories page (add, rename, delete) |
| `b15b62f` | `3a50c7f` | T-101: duplicate upload detection (file warning, row-level skip, unique constraint, report |
| `553f01b` | `d211997` | T-118: add profile_edit audit action (+migration); plan row Done (self-reported) |
| `2d23c3c` | `a4ed31e` | PM: totals script discovers all sprints; release sign-off cited for T-060/061/062/117 |
| `cca032d` | `044df48` | Plan: add Sprint 9 (post-RC fixes), move T-101 and T-104 from Deferred |
| `552c6ef` | `18a4393` | T-118: guarded Edit details page (name, age, salary, CTC, optional slip replace) |
| `a42d5a8` | `7939c73` | Decisions: Sprint 9 top-3 fixes approved |
| `2d23f5b` | `cdb3fe3` | Wording: investment P/L says Profit/Loss instead of Gain/Loss |
| `8b4d7b1` | `a6d3b83` | Decisions: Owner switches wording to Profit/Loss |
| `f8f22bf` | `889e613` | QA: local cleanup of live-*@example.test accounts (943 removed) |
| `98c9e0c` | `9c659c1` | Decisions: Owner accepts all 10 defaults |
| `c31aabf` | `2a4f237` | Release tester: T-060/061/062/117/067 Verified; local RC sign-off GO for Owner review |
| `af712d7` | `792f99f` | T-060: reword dev-K line 22 to drop quoted secret-like value; add no-secret-quotes rule to |
| `7d5b2cb` | `99505d3` | Decisions: T-060 extra round, no secret-like quotes in docs |
| `afe229d` | `d303ea3` | Release tester: T-060 failed secret scan a second time; stopped per two-failure rule |
| `ce1daa3` | `a06514b` | T-061 accessibility pass: axe on all screens at 1280 and 390, keyboard walk, fixes; favico |
| `941fbd2` | `c7c23c5` | Reword visual-pass report line to avoid secret-scanner keyword match |
| `6800d33` | `e83a8f4` | T-062/T-060: generate e2e password at run time; exclude generated QA output from secret sc |
| `b280005` | `7dcc680` | Tester V visual pass: 211 screenshots, 37-row audit verdict, T-044 verified, T-117 and T-0 |
| `7e198a3` | `2ac98c0` | T-062 end-to-end browser suite (puppeteer, 1280 and 390) |
| `04b8d13` | `79992d1` | Decisions: axe-core download allowed for T-061 |
| `b978ad6` | `76e9d4d` | Add Developer F report (S8 security) |
| `3ffb940` | `941078f` | Restyle finish: phone tap targets, holdings footer, after-screenshots at 1280 and 390, mon |
| `8d61250` | `8458c7f` | T-060 security test suite: IDOR from URLconf, upload attacks, CSRF, cookies, secrets; band |
| `b7e1138` | `954f3f4` | Incidents: withdraw misattributed lint row; log interruptions |
| `578fa9c` | `81a52a2` | PM 2026-12-04: normalise plan status cells, move notes to footnotes, calculated progress 6 |
| `730ff46` | `1a77f18` | Imports templates on shared components, per-app stylesheets removed, tests updated, shared |
| `f3e57e3` | `b6bc4c3` | T-044: honest holdings confirm summary (added/updated/skipped as newer data exists) |
| `ada6091` | `9703086` | Decisions: lint finding attributed to restyle commit, not an incident |
| `7ee9d15` | `0742486` | QA S6/S8: functional verification report, plan statuses, incident for false ruff claim |
| `b4ca9ec` | `d0e6f02` | Account, delete-all, expenses and dashboard templates moved to shared components |
| `5de0e3f` | `3c42c84` | Shared app.css and tokens; base, auth, onboarding, 404/500/413 templates moved to it; Step |
| `05b292d` | `efc7f62` | Decisions: design audit defaults |
| `6f0851b` | `7f91a64` | Design audit: consistency audit of the built app and shared component spec, screenshots at |
| `2240944` | `2b94b98` | T-110 strict Content-Security-Policy middleware, javascript: href moved to static JS, CSP  |
| `4f8ec93` | `3d00444` | T-108 T-109 neutral sign-up with per-IP and per-email limit, per-IP login limit across ema |
| `ae832d8` | `560f984` | T-117 T-063: slip chip name and note polish, IST time zone, 2-decimal Expenses and preview |
| `4b27c7d` | `edcf855` | QA recheck S4/S5: T-037 T-049 T-050 verified; B-1 B-3 B-4 B-5 confirmed; open S5-5 greetin |
| `9dc58b6` | `742e955` | T-044 SIP and stock import flow: kind choice, holdings review and confirm, all-or-nothing  |
| `3e562bb` | `52d237f` | Sprint 4 fix: import saves picked tags (B-1), ignored column not a problem (B-4), mapping  |
| `0a26d44` | `a632c67` | Plan status S6 dashboard tasks and S5 fix round; decisions; dev C report |
| `738f7c8` | `d09136b` | T-048 T-111 T-051 T-114 T-112 T-113: investments on dashboard and holdings page; S5 fixes  |
| `3353bbe` | `26a4451` | T-037 fix B-2 (template page no sideways scroll at 390) and B-3 (Expenses list shows impor |
| `280cce3` | `3255427` | QA Sprint 5: T-047 T-052 T-053 T-054 verified; T-049 T-050 failed on touch targets and pic |
| `e8326bb` | `29f09aa` | QA Sprint 7: T-055 to T-059 Verified (live delete-all, IDOR, CSRF, admin off) |
| `6d18855` | `586abb2` | Holdings are snapshots: unique per user+type+name, upsert_holding replaces, older import s |
| `4b418e5` | `eeb187f` | Incidents: wrong ruff availability claim (Track A) |
| `b767332` | `ba77d58` | QA Sprint 4: T-116, T-035, T-036, T-038, T-039, T-040, T-041 Verified; T-037 In progress ( |
| `4efc49a` | `b1428fd` | Decisions: holdings snapshot rule |
| `dae2f64` | `888d6e6` | Plan status T-042 T-043 T-045 T-046 Done (self-reported); dev E report |
| `44ebbd3` | `e8724fe` | T-045 Holding model, delete-all registration, P/L services with zero-invested guard |
| `d446739` | `23a23ac` | T-042 T-043 T-046 SIP and stock parsers with templates and hand-calculated fixture tests |
| `ec3207d` | `4dce9be` | Plan status: T-055 to T-059 Done (self-reported) |
| `969a0c9` | `cf6e707` | T-057 T-058 T-059 Delete-all with verification and account deletion, sessions end; support |
| `2d13fd8` | `6229c5b` | T-036 gap fix: per-row transfer/investment tag in preview, totals follow tags, group-aware |
| `745fcc6` | `6d8f039` | T-047 T-049 T-050 T-052 T-053 T-054 Dashboard earnings, spending, net savings, month picke |
| `7a8f3f6` | `d8ecc9d` | T-056 Account and privacy page replaces placeholder; delete one salary slip (file, row, au |
| `782b8f5` | `43d1a66` | S4 integration: single confirm rule, Other category, zero-row staging, one masking, e2e te |
| `d1a67bd` | `90c189e` | T-055 Audit log app: event names and ids only, hashed IP, consent and login receivers, 12- |
| `bfe3a7c` | `508c568` | T-036 Preview screen with confirm-with-errors choice; Track A report and plan status |
| `06a5ff6` | `ea8f42d` | T-035 Column mapping screen: guess, correct, save per user, READY on |
| `eeb7b2e` | `7128c0b` | T-041 Account number masking (last 4 digits) for the import preview |
| `bbb933e` | `1611219` | T-040 Bank import integration tests; Track B report and status cells |
| `809dd80` | `8343884` | T-039 Bank import commit to the ledger, Transaction.import_batch link |
| `9fa9ac4` | `9cd6c7e` | T-038 PDF statement message; views_pdf.READY on |
| `ee4c39a` | `352af8f` | T-037 Generic CSV template page and download |
| `f4e07f3` | `e58194a` | T-116 Sprint 4 seam: stub routes and views for Track A/B, READY flags, bank_commit hook |
| `064b7ef` | `653c536` | PM plan v1.3: T-116 Sprint 4 seam with Track A/B ownership, T-117 S8 polish (S2-6, S2-7, A |
| `07caef1` | `a82739b` | Decisions: Sprint 4 start, plan v1.3 |
| `880e0ad` | `1d81229` | PM Sprint 3 close: 8 of 8 Sprint 3 verified; MVP-local 33 of 71 (46.5%) |
| `ed896b2` | `81445c3` | QA Sprint 3 round 2: T-029, T-030 Verified (by tester); B-1 to B-4 confirmed |
| `df30de9` | `1809f70` | Fix round 1: user delete cascades (RESTRICT), danger red, 390px overflow, note maxlength,  |
| `d950d2f` | `3c2e1a0` | Imports: fix Low findings B-1 to B-4 (oversize wording, 20,000 hint, cancel counts, format |
| `780aa12` | `7902493` | QA Sprint 3 track B: T-010, T-032, T-033, T-034 Verified (by tester) |
| `2810cc8` | `b40fe1f` | QA Sprint 3 track A: T-115, T-031, T-028 verified; T-029, T-030 In progress (3 bugs) |
| `8a39a15` | `447abe1` | Shared: real-page nav tests, head block, upload request-size bound with 413 page, decision |
| `aea46c1` | `5012502` | Dev B report 2026-12-01 |
| `75949b9` | `40176a8` | Plan: T-032 to T-034 status cells |
| `097944c` | `af1959f` | T-034: import batch staging, all-or-nothing confirm, cancel, original file deleted |
| `8900c3c` | `e1d4ead` | T-033: CSV and XLSX bank-statement parser, row and column error list, minimal upload page |
| `1e0dfe9` | `bad336a` | T-032: upload safety (size and row caps, content sniff, allow-list, macro, link and zip-bo |
| `5b631d1` | `705eea5` | T-031 status cell |
| `f58d6ee` | `01a8f73` | Dev A report 2026-12-01; T-028 to T-031 status cells |
| `89bde83` | `9540173` | T-031: RedactSensitiveFilter hides amounts, notes, account numbers, file contents; tests |
| `8839cb3` | `5c68e4c` | T-030: expense UI (list, add, edit, delete with confirmation), accessible forms, isolation |
| `74f9670` | `5255b54` | T-029: Transaction model, expense service (add/edit/delete/list), validation, tests |
| `bbf38d8` | `d37494a` | T-010 fix: regenerate XLSX fixtures with openpyxl; pin openpyxl and defusedxml |
| `2d74560` | `441bbae` | T-028: Category model, per-user defaults, migration, tests |
| `5fdbd06` | `3538176` | Decisions: Sprint 3 start, plan v1.2 |
| `a5e3f46` | `f43dca7` | T-115 seam: ledger and imports apps, nav URL names, IMPORTS limits, LOGGING hook |
| `6078516` | `dd33877` | QA: T-010 fixtures fail, XLSX header cells malformed; totals verified |
| `4adddb8` | `5e327b6` | PM: 2026-12-01 manager report; Sprint 2 closed 7/7; MVP-local 24/70 verified (34.3%); Spri |
| `71c7f43` | `6e65958` | QA: Sprint 2 round 2, T-023 and T-026 Verified (by tester), recheck screenshots |
| `624c51a` | `1bc212a` | Decisions: pause at usage limit |
| `43e4c5c` | `7df286a` | Sprint 2 fix round 1: slip drop zone, error copy, onboarding header, fonts, nav section pa |
| `d95b4ed` | `9c11f4c` | Plan v1.1: reorder dashboard before SIP/stock import |
| `239a2ba` | `0a1ec35` | QA: Sprint 2 test report, screenshots, T-021..T-027 statuses |
| `8db8322` | `8cafaf3` | Sprint 2 dev report, decisions, plan status T-021..T-027 |
| `c0a344a` | `277bad9` | T-023, T-024, T-026, T-027: step 1 UI, under-18 refusal, slip save, step 2 hub skip/resume |
| `7ce183f` | `5349f11` | T-022: step 1 validators with Indian digit grouping, CTC warning rule |
| `a2b6c8b` | `c3fd35b` | T-021, T-025: Profile model (numeric 14,2), slip storage (libmagic, 10 MB, private volume) |
| `01975b6` | `7885fca` | PM: plan adds Sprint 8 hardening T-108 to T-110, recalculated totals |
| `8ce9799` | `402c25e` | PM: Sprint 1 close section in manager report (T-013..T-020 verified) |
| `4a4e841` | `fe0c1e2` | Decisions: Sprint 1 rounds, Owner permissions, local test login |
| `cc2aa4f` | `441a0ee` | QA: T-017 round 3 verified |
| `338b738` | `86944a4` | T-017: ruff format; mark Done (self-reported) |
| `3dcdbcc` | `756954f` | T-017: update live reset test for redirect flow (S1-8) |
| `e83ee52` | `eea1320` | QA: set T-017 In progress (round 2 failed, S1-8) |
| `aaaaf1d` | `4814817` | QA round 2: T-017 behavior passes live, suite red (S1-8 stale live test) |
| `44ecd50` | `389969e` | T-017: keep reset/verify tokens out of logs (session redirect + redaction filter); S1-6 ti |
| `177b4ed` | `b524dae` | QA Sprint 1 part 2: T-018..T-020 verified, T-017 failed (reset token in logs) |
| `c3b9709` | `92bcb66` | T-017..T-020: plan status, decisions, dev report |
| `3747574` | `f8320c4` | T-020: access guard (login and consent), scoped manager, isolation tests; wires settings,  |
| `45ab982` | `4145ab7` | T-019: consent screen, privacy notice with 14-day backup retention, consent record with ti |
| `9090417` | `0072230` | T-018: server-side 30-minute idle timeout, warning dialog, time-shift tests (settings and  |
| `bc4ecac` | `314f752` | T-017: password reset by email (single-use 30-minute token, generic response); also holds  |
| `9029870` | `153a912` | QA Sprint 1 part 1: T-013 to T-016 verified; findings S1-1..S1-4 |
| `aa80bdb` | `52b5b50` | T-016: login, logout, generic errors, axes throttling; dev report |
| `07835fb` | `4db53fd` | T-015: single-use expiring email verification, mailpit live test |
| `b450b74` | `f4accca` | T-014: sign-up page and account creation with validation errors tied to fields |
| `1a67851` | `02bcf4d` | T-013: custom email user, Argon2, password validators, axes settings, migrate on container |
| `82a7a0c` | `aeb539f` | PM: manager report 2026-11-30 (Sprint 0 close, Sprint 1 ready) |
| `9bd20a4` | `3aa4a7d` | Allow local docker compose commands for agents (Owner-approved; curl deny unchanged) |
| `f5720ac` | `6f83c3a` | QA Sprint 0 round 2: T-011 verified after BUG-S0-1 fix |
| `c920bf3` | `8c9fa44` | Serve static files with WhiteNoise, collectstatic at build, live static regression test (B |
| `966eb44` | `0a65118` | QA Sprint 0 part 2: T-006 verified, T-011 failed (static files 404), cleanup check |
| `4ca14c1` | `6457421` | Untrack generated fixtures; ignore env variants and sqlite files |
| `9fc6491` | `e4117d9` | T-006: CI workflow file (not pushed), compose test service for Postgres, secret-scan basel |
| `46d7492` | `758ba92` | QA: Sprint 0 verification report, T-001..T-012 verdicts, T-010 fixtures README |
| `c66c0fd` | `db095f6` | T-011: apply design tokens, base layout with sidebar and tab bar, skip link, landmarks |
| `99348b9` | `fbe6649` | T-004/T-005/T-009: container verification evidence; require DB_* in staging/prod; decision |
| `c0ece4f` | `1a76b98` | Dev report and plan status for T-002..T-012, T-004/T-005/T-009 in progress |
| `6db63f3` | `daf60ab` | T-005: placeholder home page, /healthz/ with DB check, gunicorn CMD; container not yet run |
| `69b960f` | `8a7c298` | T-009: DEFAULT_FROM_EMAIL from env, mailpit SMTP wiring in compose; not yet run |
| `c0b3157` | `9ac5834` | T-004: Dockerfile and compose (app, postgres 17, mailpit); not yet run |
| `4bbc8e7` | `f88a711` | T-012: pull request template with Definition of Done |
| `0f67002` | `1d7d1f1` | T-003: fix literal-secret test (needed no env import) |
| `8ba5a94` | `0fadf0a` | T-003: env-var secrets, .env.example, prod SECRET_KEY test |
| `6280b59` | `9d102ea` | T-002: Django 5.2 scaffold, ruff, pytest-django |
| `4fb388b` | `3d69351` | T-001: correct report wording |
| `f1450b3` | `0932cb8` | T-001: add DevOps dev report |
| `aa746d0` | `157e572` | T-001: initial commit with docs, agent config, .gitignore, README stub |
