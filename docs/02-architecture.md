# Architecture: Finance Tracker

Status: Final draft v1.0, pending Owner approval at Checkpoint A (2026-11-30). The Owner answered "go with defaults" to all 16 BA Open Questions and all 11 architect Open Questions (section 12 records them as resolved). Cost estimate added in section 13.

## 1. Summary
A website that a salaried person signs into, enters basic details, and uploads their salary slip, bank statements, mutual fund (SIP) statements and stock holdings files. The server reads spreadsheet-type files (CSV and Excel), shows the user a preview, and only saves after they confirm. A dashboard then shows earnings, spending, investments, investment profit/loss and money saved. Everything runs as one small web application with one database, hosted in an India region, with encrypted storage and a "delete everything" button. There is no bank linking, no live market prices and no money movement.

## 2. Diagrams
### Context
```mermaid
flowchart LR
  U[User in browser] -->|HTTPS| APP[Finance Tracker web app]
  APP --> DB[(PostgreSQL)]
  APP --> FS[(Private file storage, encrypted)]
  APP -->|transactional email: verify, reset| MAIL[Email provider]
  OWNER[Owner / ops] -->|deploy, backups| APP
```
No bank, broker, price or analytics systems are called in the MVP.

### Components
```mermaid
flowchart TB
  subgraph Browser
    PAGES[Server-rendered pages + small JS, charts]
  end
  subgraph Django app
    AUTH[Accounts and sessions]
    ONB[Onboarding]
    IMP[Import pipeline: validate -> parse -> map columns -> preview -> commit]
    LEDGER[Ledger: expenses, transactions, holdings]
    DASH[Dashboard calculations]
    PRIV[Privacy: consent, export, delete-all]
    AUD[Audit log]
  end
  PAGES --> AUTH & ONB & IMP & LEDGER & DASH & PRIV
  IMP --> LEDGER
  DASH --> LEDGER
  ONB --> FSTORE[File store service]
  IMP --> FSTORE
  AUTH & LEDGER & PRIV --> DB[(PostgreSQL)]
  AUD --> DB
  FSTORE --> FS[(Private disk or object storage)]
```

## 3. Tech stack
Versions checked 2026-11-30 against endoflife.date and PyPI (URLs in section 5b).

| Layer | Choice | Why | Rejected alternative |
|---|---|---|---|
| Language | Python 3.13 (3.13.18, EOL 2029-10-31) | Best libraries for tabular files; widely known | Node 24 LTS: spreadsheet parsing libraries weaker/less maintained (unverified) |
| Web framework | Django 5.2 LTS (5.2.19, EOL 2028-04-30). Plan move to next LTS in 2027 (unverified it is released) | Built-in auth, CSRF, password hashing, sessions, ORM, migrations, admin; fewest moving parts; strong security track record | FastAPI + React: two codebases, auth/CSRF hand-built, slower to MVP |
| UI | Django templates + HTMX (small) + Chart.js (Could-level charts) | One codebase, accessible plain HTML forms (WCAG), no JS build for MVP | React SPA: more build tooling and attack surface, not needed for forms + one dashboard |
| Database | PostgreSQL 17 (17.12, EOL 2029-11-08). 18 also supported | Exact decimal money type, constraints, mature backups | SQLite: simple but weak for concurrent users and managed backups |
| Money | `numeric(14,2)` / Python `Decimal`, INR only | No float rounding errors (R-4) | Floats: rounding errors |
| CSV/XLSX | stdlib `csv`, `openpyxl` 3.1.5 + `defusedxml` | Mature, MIT. openpyxl docs warn it does not guard against XML bomb attacks by default, so defusedxml is required. Note: last release June 2024 (maintenance risk) | pandas: heavy dependency, not needed for row-wise parsing |
| PDF | Salary slip: stored only, not parsed. Later: `pdfplumber` 0.11.11 (released 2026-11-21, MIT) | Matches BA default OQ-7/OQ-8 | OCR / cloud AI extraction: unreliable and sends payslips to a third party |
| File type check | `python-magic` (libmagic) content sniffing + allow-list | FR-4, NFR security | Extension only: spoofable |
| Background jobs | None in MVP (parse synchronously, 1,000 rows < 10 s target). Seam: Celery/RQ later | Simplicity | Celery now: unneeded |
| Web server | gunicorn behind Caddy or nginx (TLS) | Boring, well supported | Django dev server: not for production |
| Container | Docker + docker compose | Same environment local to prod | Bare VM install: drift |
| Hosting | One VM in AWS Mumbai (ap-south-1 exists, verified) running app container, Postgres either managed or on same VM with encrypted disk. Cost: unverified | India data residency (OQ-13 default), simple | Serverless/PaaS: cost and India region availability unverified |
| Email | Transactional provider (SES or similar), only for verify/reset | Needed for email+password accounts | No email: no password reset |
| CI/CD | GitHub Actions (unverified Owner uses GitHub) | Common, free tier for small repos (unverified) | Manual deploy |
| Tests | pytest + pytest-django, Playwright, axe | See section 9 | Selenium: heavier |
| Lint/format | ruff, mypy-lite optional | Fast, one tool | black+flake8: two tools |

## 4. Data model
```mermaid
erDiagram
  USER ||--|| PROFILE : has
  USER ||--o{ DOCUMENT : uploads
  USER ||--o{ IMPORT_BATCH : runs
  USER ||--o{ CATEGORY : owns
  USER ||--o{ TRANSACTION : owns
  USER ||--o{ HOLDING : owns
  USER ||--o{ CONSENT : gives
  USER ||--o{ AUDIT_EVENT : generates
  IMPORT_BATCH ||--o{ TRANSACTION : creates
  IMPORT_BATCH ||--o{ HOLDING : creates
  CATEGORY ||--o{ TRANSACTION : classifies
  DOCUMENT ||--o| IMPORT_BATCH : source_of
  PROFILE {
    uuid id PK
    string name
    int age "18-100"
    numeric monthly_take_home
    numeric annual_ctc
    int onboarding_step
  }
  DOCUMENT {
    uuid id PK
    string kind "salary_slip|statement"
    string storage_key
    string sha256
    string mime
    int size_bytes
    datetime uploaded_at
    datetime deleted_at
  }
  IMPORT_BATCH {
    uuid id PK
    string kind "bank|sip|stock"
    string status "previewed|committed|cancelled|failed"
    string file_sha256
    json column_mapping
    json row_errors
    datetime committed_at
  }
  TRANSACTION {
    uuid id PK
    date txn_date
    numeric amount "positive"
    string direction "in|out"
    string type "expense|income|transfer|investment"
    string note
    string account_last4
    string dedupe_hash
    string source "manual|import"
  }
  CATEGORY {
    uuid id PK
    string name
    bool is_default
  }
  HOLDING {
    uuid id PK
    string asset_type "mutual_fund|stock"
    string name_or_symbol
    numeric units_or_qty
    numeric invested_amount
    numeric current_value
    date as_of_date
    string dedupe_hash
  }
  CONSENT {
    uuid id PK
    string notice_version
    datetime given_at
    datetime withdrawn_at
  }
  AUDIT_EVENT {
    uuid id PK
    string action "login|upload|import_commit|delete|export|delete_all"
    string object_type
    datetime at
    string ip_hash
  }
```
Rules: every row carries `user_id` and every query is filtered by it (enforced in one base manager). `type` drives dashboard math: earnings = type income; spending = type expense; transfer and investment excluded (FR-16, OQ-6). Holdings P/L = current_value - invested_amount; `as_of_date` shown so stale values are visible. Dedupe: `dedupe_hash` = hash(user, date, amount, note, account_last4) for transactions; file sha256 for batches (FR-11). Full account numbers are never stored, only last 4.

## 5. File upload and parsing
Pipeline (all steps in the import module; commit is one DB transaction, so failures never corrupt data):
1. Receive upload; enforce size (10 MB, BA assumption) and per-user rate/count limit.
2. Sniff content type with libmagic; allow-list: CSV, XLSX, (PDF/JPG/PNG for salary slip only). Reject everything else. Reject XLSX with macros (xlsm), external links; cap rows (e.g. 20,000) and decompressed size (zip-bomb guard).
3. Parse in memory (CSV: stdlib; XLSX: openpyxl read-only mode with defusedxml). Never execute formulas; read cached values only.
4. Column-mapping screen: auto-guess headers (date, description, debit, credit, amount, fund, units, symbol, qty ...); user confirms or corrects; mapping saved per user for next time (R-1). Document a generic template.
5. Normalise: Indian number grouping, dd/mm/yyyy, debit/credit columns to direction, to `Decimal`. Bad rows are collected into `row_errors` (FR-10), shown with row number and reason.
6. Preview (nothing saved to ledger). User confirms (all-or-nothing) or cancels.
7. Commit: insert rows, skip duplicates, record batch. Statement file deleted after commit (OQ-12 default); salary slip kept until user deletes it.
Salary slip: stored, user types the figures (OQ-7). Seam: `extractors/` interface so a PDF parser can be added without touching the pipeline.
Password-protected PDFs: out of MVP scope as statements are CSV/XLSX only. Named bank/broker formats: none until Owner supplies samples (OQ-9).
Uploaded files are stored with random keys outside the web root, served only through an authenticated download view with `Content-Disposition: attachment` and `nosniff`.

### 5b. Integrations
| System | Access | Auth | Limits / cost | Legal/ToS | Fallback |
|---|---|---|---|---|---|
| Banks, MF platforms, brokers | None. User exports files and uploads them | n/a | n/a | No API use, so no ToS issue from access; users may be bound by their provider's terms on file sharing (unverified) | Manual entry (FR-10) |
| Account Aggregator / bank linking | Not built (Won't) | n/a | n/a | Regulated in India; not researched: unverified | n/a |
| Market price feeds | Not built (OQ-10 default) | n/a | Provider, licence, cost unverified | Unverified | Values from uploaded file |
| Email provider | SMTP/API for verify and reset emails | API key in env var | Provider specific; cost and limits unverified (not opened) | Unverified | Admin-assisted reset during pilot |
| AWS (hosting, ap-south-1) | VM, disk, optional managed DB | IAM, MFA on root | Cost unverified | Region exists: https://docs.aws.amazon.com/general/latest/gr/rande.html (opened) | Any other India-region host |

Sources opened for versions: https://nodejs.org/en/about/previous-releases (Node, rejected alternative), https://endoflife.date/api/postgresql.json, https://endoflife.date/api/python.json, https://endoflife.date/api/django.json, https://pypi.org/pypi/openpyxl/json, https://pypi.org/pypi/pdfplumber/json. Not opened: DPDP Act text, SES/other email docs, hosting pricing, Django/HTMX/Caddy docs.

## 6. Security and privacy
**Data handled:** name, age, salary, CTC, salary slip image/PDF, transactions, holdings. High sensitivity (financial, identity-adjacent).

**Threat model (main threats and controls)**
| Threat | Control |
|---|---|
| Account takeover | Django password hashing (default PBKDF2; consider Argon2 via `argon2-cffi`), min length 12, breached/common password validators, login rate limiting (django-axes or similar, unverified choice), email verification, session idle timeout (30 min default), secure/HttpOnly/SameSite cookies. Optional TOTP 2FA is a seam, not MVP |
| One user reading another's data (IDOR) | `user_id` scoping in base manager; tests that user A cannot fetch user B's IDs, files, batches |
| Malicious upload (type spoof, zip bomb, XML bomb, macro, CSV formula injection) | Section 5 controls; escape leading `=,+,-,@` on any CSV export |
| XSS / CSRF / clickjacking | Django auto-escaping, CSRF middleware, strict CSP, X-Frame-Options DENY, no inline scripts |
| Data breach at rest | Encrypted disk/volume and encrypted DB storage (AWS-level encryption, to be configured by DevOps); files in private storage; field-level encryption of salary slip contents not planned (trade-off, see 10) |
| Data in transit | HTTPS only, HSTS, TLS 1.2+ ; DB connection over private network/TLS |
| Leaks via logs | Never log amounts, account numbers, filenames or file contents; log IDs and event names only; error tracker (if any) with PII scrubbing; no third-party analytics |
| Insider/ops access | Admin site disabled or restricted by IP + 2FA; no support access to user data without audit event |
| Lost data | Daily encrypted DB backups, 14-day retention (default), restore test before launch; backups age out so deleted users leave backups within the retention window (disclosed in privacy notice) |

**Secrets:** env vars only (never in repo); `.env.example` with dummy values; production secrets in the host secret store; rotated if exposed; secret scanning in CI.
**Audit log:** login, upload, import commit, delete, export, delete-all; no amounts. Kept 12 months (default).
**Privacy features:** consent screen with versioned notice, export my data (CSV/JSON), delete-all (hard delete rows, files, then verify counts are zero, then delete account; FR-18). Mask account numbers to last 4. DPDP Act applicability and obligations: unverified, lawyer review recommended before real users (OQ-14).

## 7. Folder structure and conventions
```
finance-tracker/
  docs/                   (as per CLAUDE.md)
  src/
    manage.py
    config/               settings/{base,local,staging,prod}.py, urls.py, wsgi.py
    apps/
      accounts/           user, login, email verify, reset
      profiles/           onboarding steps 1-2, consent
      documents/          upload storage service, salary slip
      imports/            pipeline, parsers/, mapping, batches
      ledger/             Transaction, Category, Holding, dedupe
      dashboard/          selectors (read-only calculations)
      privacy/            export, delete-all, audit
    templates/  static/
  tests/                  unit/, integration/, e2e/, fixtures/ (made-up files with hand-calculated totals)
  Dockerfile  docker-compose.yml  pyproject.toml  .env.example
  .github/workflows/
```
Conventions: type hints; ruff format + lint; business logic in `services.py` and `selectors.py`, views stay thin; money always `Decimal`; no raw SQL without review; every model has `user` FK and uses the scoped manager; migrations committed; conventional commit messages; one task per commit group; secrets never committed; dates stored as dates (UTC for timestamps), shown dd/mm/yyyy; Indian grouping through a single template filter.

## 8. Environments and deployment
| Env | Shape |
|---|---|
| Local | docker compose: app + Postgres + mailpit (fake mail); made-up sample files only, never real data |
| Staging | Same container on a small VM, India region, own database, fake data only, basic-auth in front |
| Production | Separate VM/account resources, managed or encrypted Postgres, Caddy/nginx TLS, daily backups; deploy only after tester sign-off and Owner OK |
CI (on each push): ruff, tests, dependency audit (pip-audit), secret scan, build image. CD: merge to main deploys to staging automatically; production is a manual approval. DevOps owns runbook (`docs/deploy/runbook.md`). Rollback: redeploy previous image tag; migrations kept backward-compatible for one release.

## 9. Testing strategy
| Level | Tools | Covers |
|---|---|---|
| Unit | pytest | parsers, normalisers, dashboard maths with hand-calculated fixtures (US-4 examples: +1,500 / +15.00%; -1,000 / -10.00%), validators (age 17, salary 0) |
| Integration | pytest-django, real Postgres in CI | pipeline commit/rollback, dedupe, user isolation, delete-all leaves zero rows and files |
| End to end | Playwright | onboarding, upload-preview-confirm, dashboard, delete-all, empty state |
| Accessibility | axe via Playwright + manual keyboard pass | WCAG 2.1 AA, loss not colour-only |
| Security | pip-audit, bandit, upload abuse fixtures (spoofed type, zip bomb, formula injection), IDOR tests | Section 6 |
| Performance | script with 5,000 transactions and 1,000-row parse | NFR targets |

## 10. Risks and trade-offs
| Risk | Note |
|---|---|
| Statement formats vary (R-1) | Mapping screen plus manual fallback; no named bank support until samples exist |
| Single VM = single point of failure | Acceptable for tens/hundreds of users (A-5); backups plus documented restore |
| No field-level encryption | Disk encryption protects stolen disks, not a compromised app. Field-level encryption adds key management complexity; revisit after MVP |
| Synchronous parsing | Large files could time out; row cap and size limit; job queue seam |
| openpyxl maintenance (last release June 2024) and XML attack warning | defusedxml, size caps; swap parser behind interface if needed |
| Server-rendered UI limits rich interactivity | Fine for MVP; API layer can be added later |
| Legal exposure holding personal financial data (R-6) | Consent, delete-all, India region, lawyer review; "local-only" alternative would remove server risk but costs sync, backup and multi-device features |
| Costs partly unverified | See section 13: EC2 and SES prices checked, EBS/snapshot/IPv4 prices for Mumbai not verified |
Deliberately NOT built: bank linking, live prices, OCR/AI of documents, background workers, mobile apps, multi-user/family, 2FA, field-level encryption, microservices, SPA frontend.

## 11. Handover to PM (ordered epics)
| # | Epic | Depends on |
|---|---|---|
| E0 | Repo, Docker, CI, settings, staging skeleton (DevOps + Dev) | none |
| E1 | Accounts: register, verify, login, reset, session timeout, consent | E0 |
| E2 | Onboarding step 1 + salary slip upload/storage + validation (FR-1..4) | E1 |
| E3 | Ledger: categories, manual expense CRUD (FR-6) | E1 |
| E4 | Import pipeline core: upload safety, parsing, mapping, preview, commit, errors (FR-7, FR-10) | E3 |
| E5 | Bank statement import (uses E4) | E4 |
| E6 | SIP and stock holdings import (FR-8, FR-9) | E4 |
| E7 | Dashboard: earnings, spending, investments, P/L, net savings, empty state, month picker (FR-12..17) | E3, E5, E6 (can start on E3) |
| E8 | Privacy: export, delete-all, audit log (FR-18) | E1, E2, E4 |
| E9 | Hardening: security tests, accessibility, performance, backups and restore test | all |
| E10 (Should) | Dedupe (FR-11), traceability click-through (FR-19), category editing, PDF statements | E4, E7 |
Step 2 skip/resume (FR-5) belongs to E2/E3 via `onboarding_step`. Design (UX) must be done before E2 UI work.

## 12. Open Questions
Status: ALL RESOLVED. Owner answered "go with defaults" to all 11 (and all 16 BA questions). The default listed in each item is now the decision; the design in this document already assumes them. OQ-3 is conditional on the figure in section 13.
1. Should the server be in an Indian data centre (Mumbai)? Default: yes. Slightly harder to find cheap options, but better for Indian privacy rules. (Related to BA 13.)
2. Do you use GitHub for the code and are you OK with it running our automatic checks? Default: yes.
3. Is a monthly running cost of roughly the price of a small cloud server plus a database backup acceptable? I have not checked prices; I will give a figure before you approve. Default: yes, subject to the figure.
4. If someone forgets their password, is an automatic email reset OK (needs an email-sending service)? Default: yes.
5. Do you want a second login step (code from a phone app)? Default: no for the first release, added later.
6. How long should we keep backups, knowing a deleted user's data remains in backups until they expire? Default: 14 days, and the privacy notice says so.
7. Who may look at user data for support? Default: nobody; the admin area is locked down and any access is logged.
8. If you or the tester need more than made-up test files, are you willing to supply your own anonymised statements (names, account numbers removed)? Default: no, made-up only.
9. Is a 10 MB limit per file and about 20,000 rows per statement acceptable? Default: yes.
10. Should the app time you out after 30 minutes of inactivity? Default: yes.
11. If a user's age is under 18, do we keep any record? Default: no, nothing is saved.

Resolution: 1 Mumbai = yes; 2 GitHub + CI = yes; 3 cost accepted subject to section 13; 4 email reset = yes; 5 no 2FA in MVP; 6 backups kept 14 days; 7 no staff access to user data, admin locked and logged; 8 made-up test files only; 9 10 MB / 20,000 rows; 10 30 min timeout; 11 under-18 = nothing stored.

Where BA answers would have changed this design (now moot because defaults were chosen): OQ-3/4 (no login / device-only) would remove accounts, server and most of section 6, becoming a local app; OQ-7 (auto-read salary slip) adds an extractor and likely OCR; OQ-8 (PDF statements) adds pdfplumber parsers and the password-PDF problem; OQ-9 (named banks) adds fixed-format parsers; OQ-10 (live prices) adds an external integration and a scheduler; OQ-5/6 change the dashboard formulas only.

## 13. Estimated monthly cost (USD, 730 h/month, checked 2026-11-30)
Production only; staging adds roughly the same VM cost unless stopped when idle. Prices exclude taxes (GST) and data transfer (unverified, expected small).

| Item | Assumption | Price | Monthly | Status |
|---|---|---|---|---|
| VM t4g.small (ARM), Mumbai, Linux on-demand | 2 vCPU, 2 GB | $0.0112/h | about $8.2 | Derived: Mumbai list shows t4g.nano $0.0028/h and t4g.large $0.0448/h; small = large/4 follows the same 2x doubling per size. Not read directly: unverified exact |
| VM t3.small (x86) alternative | 2 vCPU, 2 GB | $0.0224/h | about $16.4 | Derived from t3.nano $0.0056/h (x4); unverified exact |
| EBS gp3, 30 GB | app + Postgres + uploads | about $0.08-0.10/GB | about $2.4-3 | Unverified for Mumbai (EBS page only shows an example at $0.08/GB for an unnamed region) |
| Backups (EBS snapshots, 14 days) | incremental | about $0.05/GB-month example | about $1-2 | Unverified for Mumbai |
| Public IPv4 address | 1 | not checked | about $3.7 if charged | Unverified |
| Email (SES), a few hundred mails | $0.10 per 1,000 | verified | under $1 | Verified |
| Domain name | .in or .com | not checked | about $1 | Unverified |
| **Total production (t4g.small)** | | | **about $15-20 per month** | Mixed; EC2 derived, SES verified, rest unverified |

Notes: Postgres on the same VM (no managed DB) keeps cost low; managed RDS would add substantially (not priced, unverified). SES new accounts start in a sandbox with sending limits (unverified here; must request production access). AWS Free Tier credits for new accounts: SES page says up to $200 credits, 6-month plan (verified), which may cover early months.

Sources opened:
- https://aws.amazon.com/ses/pricing/ (SES $0.10 per 1,000 emails, $200 credits for new accounts)
- https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20(Mumbai)/Linux/index.json (Mumbai Linux rates; read only part of 430k characters, t4g.small and t3.small rows not seen)
- https://aws.amazon.com/ec2/pricing/on-demand/ and https://aws.amazon.com/ebs/pricing/ (opened; no Mumbai figures shown)
- Before approval, confirm exact figures in the AWS Pricing Calculator (Mumbai).
