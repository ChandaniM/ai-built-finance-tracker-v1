# Requirements: Finance Tracker

Status: Final draft v1.0 (2026-11-30), pending Owner approval at Checkpoint A. All 16 BA questions and 11 architect questions answered by Owner ("go with defaults"); see Resolved Questions. Web research: not done (no sources cited; domain claims marked "unverified").

## 1. Problem and goal
Salaried people have their money facts scattered: salary slips, bank statements, mutual fund SIP statements, stock holdings. Goal: the user uploads these once and sees one dashboard of what they earn, spend, invest, and whether they are up or down.
Idea behind the idea (assumption A-1): the user wants to know "am I saving enough and are my investments working?" without manual bookkeeping.

## 2. Personas
| Persona | Needs |
|---|---|
| Asha, 28, salaried IT employee, has SIPs and a few stocks | Quick overview, minimal typing, trust that data is private |
| Rahul, 35, salaried, many bank accounts, little investing | See where salary goes; spending by category |
| (Owner/tester) | Try the app with sample files |

## 3. Scope (MoSCoW)
**MVP (Must)**
- Email + password account (with email password reset, 30-min inactivity timeout, no 2FA); consent screen and privacy notice (RQ-3, RQ-14, AQ-4, AQ-5, AQ-10)
- Step 1 onboarding with validation; salary slip upload is stored only; user types the figures (no automatic extraction) (RQ-7)
- Step 2: manual expense entry; upload bank, SIP and stock files as CSV/XLSX only (generic template + column-mapping screen, made-up test files; max 10 MB, ~20,000 rows) (RQ-8, RQ-9, AQ-9). PDF statements are not in MVP.
- Dashboard: earnings, spending, investments, two separate figures (investment P/L and net savings); month picker plus all-time for investments; values from uploaded files only (RQ-6, RQ-10, RQ-11)
- Edit/delete own data; delete-all-my-data; statement files deleted after import, salary slip kept until user deletes it (RQ-12)
- INR only, India, single-user per login, web (phone + laptop browsers)

**Should:** spending by category with editable categories; PDF statement parsing (post-MVP release, per RQ-8; FR-7 PDF part moves out of MVP); clear error report for unreadable files.
**Could:** charts of trends, export to CSV, dark mode, live stock prices.
**Won't (this release):** multi accounts(Account Aggregator or screen scraping), buying/selling or any money movement, tax filing, financial advice, multi-currency, native mobile apps.
**Later:** live price feeds, goals/budgets, reminders, tax estimates.

## 4. Functional requirements
| ID | Requirement | Priority |
|---|---|---|
| FR-1 | Onboarding step 1 collects name, age, monthly salary, annual CTC, salary slip file | Must |
| FR-2 | Age below 18 is rejected with a message; age must be whole number, max 100 | Must |
| FR-3 | Salary and CTC must be positive numbers in INR; warn (not block) if CTC < 12 x monthly salary | Must |
| FR-4 | Salary slip accepted formats: PDF, JPG, PNG, max size 10 MB (assumption); wrong type/size gives clear error | Must |
| FR-5 | Step 2 can be skipped and resumed later; progress is saved | Must |
| FR-6 | User can add, edit, delete an expense (date, amount, category, note) | Must |
| FR-7 | User can upload bank statement (CSV/XLSX in MVP; PDF is post-MVP); transactions are listed for review before saving | Must |
| FR-8 | User can upload SIP statement; fund name, units, invested amount, current value are captured | Must |
| FR-9 | User can upload stock holdings file; symbol, quantity, buy price, current value/price captured | Must |
| FR-10 | If a file cannot be parsed, user sees which rows/columns failed and can enter data manually instead | Must |
| FR-11 | Duplicate upload of same file or same transactions is detected and not double counted | Should |
| FR-12 | Dashboard shows total earnings for selected period (salary + other credits tagged as income) | Must |
| FR-13 | Dashboard shows total spending for period, with category breakdown | Must (total), Should (breakdown) |
| FR-14 | Dashboard shows total invested, current value of investments | Must |
| FR-15 | Dashboard shows investment profit/loss = current value - invested, in INR and % | Must |
| FR-16 | Dashboard shows net savings = earnings - spending (investment purchases are not counted as spending; see Glossary and RQ-6) | Must |
| FR-17 | Empty state: dashboard shows guidance when no data exists, never zeros presented as facts | Must |
| FR-18 | User can delete all their data and account; deletion is verified. Data remains in backups up to 14 days and the privacy notice says so (AQ-6) | Must |
| FR-20 | Sign up/in with email and password; password reset by email; session expires after 30 min inactivity; no 2FA in MVP | Must |
| FR-21 | Consent screen and privacy notice shown before first data entry; consent recorded | Must |
| FR-22 | Statement files are deleted after import confirmation; only parsed records kept. Salary slip kept until user deletes it | Must |
| FR-23 | Under-18 entry: nothing is saved (no record kept) (AQ-11) | Must |
| FR-24 | Upload limits: 10 MB per file, about 20,000 rows per statement; larger is rejected with a clear message | Must |
| FR-25 | Dashboard has month picker; investments also shown all-time | Must |
| FR-26 | Support/admin access to user data: none by default; any admin access is logged (AQ-7) | Must |
| FR-19 | Every dashboard figure can be traced to its source records (click-through list) | Should |

## 5. User stories
**US-1 Onboarding step 1 (Must)**: As a new user, I want to enter my basic details and salary slip, so that the app knows my income baseline.
- Given I am on step 1, When I enter age 17, Then I see "You must be 18 or older" and cannot continue.
- Given valid name, age 18+, salary and CTC, When I upload a 2 MB PDF slip, Then it is saved and I move to step 2.
- Given I upload a .exe or 25 MB file, When I submit, Then it is rejected with the reason and nothing is stored.
- Given age 17, When I submit, Then no data from that attempt is saved (FR-23).
- Given I have not accepted the consent screen, When I try to enter data, Then I am blocked until I accept (FR-21).
- Given salary is 0 or negative or not a number, When I submit, Then the field shows an error.

**US-2 Onboarding step 2 (Must)**: As a user, I want to add expenses and upload bank, SIP and stock files, so that my full picture is built.
- Given a valid bank CSV, When I upload it, Then I see a preview of parsed transactions and can confirm or cancel.
- Given a file with unknown columns, When I upload, Then I see what failed and an option to enter manually.
- Given I skip step 2, When I open the dashboard, Then I see the empty state with a prompt to finish.
- Given I upload the same file twice, When I confirm, Then totals do not double (Should).
- Given a PDF bank statement, When I upload it, Then I am told PDF statements are not supported yet and offered the CSV template.
- Given I confirm an import, When it completes, Then the original statement file is deleted and only parsed records remain (FR-22).

**US-3 Manual expense (Must)**: As a user, I want to add an expense by hand, so that cash spending is counted.
- Given date, amount 250, category Food, When I save, Then spending total increases by 250 for that month.
- Given I delete that expense, When I return to the dashboard, Then the total decreases by 250.

**US-4 Dashboard (Must)**: As a user, I want one dashboard, so that I see earnings, spending, investments and profit/loss at a glance.
- Given salary slip and bank data for a month, When I open the dashboard, Then earnings, spending and net savings match a hand calculation from the same data.
- Given SIP invested 10,000 and current value 11,500, When I view investments, Then profit shows +1,500 (+15.00%).
- Given a loss (invested 10,000, value 9,000), Then it shows -1,000 (-10.00%) and is visibly marked as loss, not by colour alone.
- Given no data, Then the empty state shows (FR-17).

**US-5 Privacy control (Must)**: As a user, I want to delete all my data, so that I stay in control.
- Given I confirm deletion, When it completes, Then no uploaded files or records remain and login no longer works.

## 6. Non-functional requirements
| Area | Requirement |
|---|---|
| Security | Data encrypted in transit (HTTPS) and at rest; uploaded files stored outside public web path; no secrets in code; file type checked by content, not just extension; uploads scanned/limited (size, count) |
| Privacy | Data is personal financial data. Collect only what is listed. No third-party analytics or sharing. Never log amounts, account numbers or file contents. Mask account numbers in UI (last 4 digits). India DPDP Act 2023 likely applies (unverified; not researched) so consent text and deletion are required |
| Authentication | Email + password (RQ-3), hashed; email reset; 30-min inactivity timeout; no 2FA in MVP |
| Hosting hint | Server in an Indian (Mumbai) data centre if available (AQ-1); backups kept 14 days; cost figure to be given by architect before approval (AQ-3) |
| Performance | Dashboard loads under 2 s with 5,000 transactions (assumption); parse a 1,000-row file under 10 s |
| Platforms | Modern desktop and mobile browsers (latest Chrome, Safari, Edge, Firefox); responsive |
| Offline | Not required for MVP |
| Accessibility | WCAG 2.1 AA target: keyboard use, labels, contrast, profit/loss not colour-only |
| File formats | CSV, XLSX required; PDF for salary slip (store) and statements (Should); bank/broker formats vary, so start with a documented generic template plus 1-2 named real formats (unverified which) |
| Reliability | A failed upload never corrupts existing data; imports are all-or-nothing after user confirms |
| Locale | INR, Indian number grouping (1,00,000), dates dd/mm/yyyy |

## 7. Data and integrations
- All data comes from user input or uploaded files. No external APIs in MVP.
- Stock/fund current value: taken from the uploaded file (no live prices) for MVP. Live prices need a data provider, licence and cost: unverified, Later.
- Salary slip: PDF/image text extraction (OCR) is unreliable; MVP stores the file and user confirms key figures manually.
- Legal: storing financial documents of individuals is sensitive; need privacy notice and consent. Not legal advice; not reviewed by a lawyer.

## 8. Assumptions, risks, dependencies
**Assumptions (not facts)**
- A-1 Single-user personal app per login, Indian context, INR (from brief, to confirm).
- A-2 Users upload their own files; no bank linking.
- A-3 Salary slip is for reference; the typed salary is the source of truth for earnings.
- A-4 Web app, not native mobile.
- A-5 Small scale (tens to hundreds of users at first).

**Risks**
| ID | Risk | Mitigation |
|---|---|---|
| R-1 | Bank/broker statement formats vary wildly, parsing breaks | Generic CSV template, column-mapping screen, manual fallback |
| R-2 | Password-protected PDFs (common for Indian bank/MF statements, unverified) | Ask user to remove password or provide it; not stored; or CSV first |
| R-3 | Data breach of sensitive data | Encryption, minimal data, delete-all, security review by tester |
| R-4 | Wrong numbers erode trust | Traceable totals, hand-calculated test fixtures |
| R-5 | Scope creep into bank linking, advice | Won't list above |
| R-6 | Legal obligations for hosting personal data (DPDP Act applicability unverified; no legal research done) | Consent screen, delete-all, India region; lawyer check advised before real users (RQ-14) |

**Dependencies:** Owner approval at Checkpoint A; email-sending service for password reset; hosting (architect). Real sample statements are NOT available (RQ-9, AQ-8), so parser correctness on real bank/broker formats is unverified until real users or files exist.

## 9. Glossary
- **CTC**: Cost to Company, total yearly package an employer spends on you, including components not paid monthly (bonus, employer PF etc.). Not the same as take-home.
- **Salary (monthly)**: monthly take-home (net) pay (decided, RQ-5); CTC shown separately.
- **Salary slip**: monthly payslip document from employer.
- **SIP**: Systematic Investment Plan, recurring fixed amount invested in a mutual fund.
- **Holdings**: stocks currently owned, with quantity and buy price.
- **Invested amount**: total money put in at cost.
- **Current value**: quantity or units x latest price, as stated in the uploaded file.
- **Unrealised P/L**: current value - invested amount, for assets still held.
- **Realised P/L**: gain/loss on sold assets (Later).
- **Earnings**: income credited in the period (salary plus items tagged income).
- **Spending**: money out for consumption (expenses, bills); excludes transfers to own accounts and investment purchases.
- **Net savings**: earnings - spending for the period.
- **Profit/Loss (dashboard)**: shown as two figures, investment unrealised P/L and net savings; never merged into one number.

## Resolved Questions
Owner answered "go with defaults" to all (2026-11-30). RQ = BA question, AQ = architect question (docs/02-architecture.md section 12).

| ID | Question (short) | Decision |
|---|---|---|
| RQ-1 | Single person per login? | Yes, one person per login |
| RQ-2 | India / INR only? | Yes |
| RQ-3 | Account or local-only? | Account, email + password |
| RQ-4 | Data location | Hosted server, encrypted, staging first |
| RQ-5 | Salary meaning | Take-home; CTC shown separately |
| RQ-6 | Profit/loss | Two separate numbers (investment P/L, net savings), never combined; investment purchases not spending |
| RQ-7 | Salary slip reading | Store only; user types figures |
| RQ-8 | MVP file types | CSV/XLSX for bank, SIP, stocks; PDF only for salary slip; PDF statements after first release |
| RQ-9 | Real samples / named providers | None; generic CSV template + column mapping, made-up test files |
| RQ-10 | Live prices | No; values from uploaded file only |
| RQ-11 | Dashboard period | Month picker + all-time for investments |
| RQ-12 | File retention | Keep salary slip (user can delete); delete statements after import |
| RQ-13 | Cost/hosting | Cheapest reliable host, India region if available |
| RQ-14 | Privacy/consent, lawyer | Consent screen + delete-all; lawyer check advised before real users (not done) |
| RQ-15 | Look and feel | Designer free to propose |
| RQ-16 | Platforms | Responsive web, phone and laptop browsers, no app-store apps |
| AQ-1 | India data centre (Mumbai) | Yes |
| AQ-2 | GitHub + automatic checks | Yes |
| AQ-3 | Running cost acceptable | Yes, subject to architect's figure before approval (figure not yet given) |
| AQ-4 | Email password reset | Yes |
| AQ-5 | 2FA | No for MVP, later |
| AQ-6 | Backup retention | 14 days; privacy notice says deleted data persists in backups until expiry |
| AQ-7 | Support access to user data | Nobody; admin locked down, access logged |
| AQ-8 | Owner supplies real anonymised files | No, made-up only |
| AQ-9 | 10 MB / ~20,000 rows | Yes |
| AQ-10 | 30-min inactivity timeout | Yes |
| AQ-11 | Under-18 record | Nothing saved |

## Open Questions
None blocking. Carried-forward "not verified" items (not questions for the Owner):
1. DPDP Act 2023 applicability and obligations: no legal research done; unverified. Recommended: lawyer check before real users. Blocks: public launch only.
2. Real bank/broker/MF statement formats and password-protected PDFs: unverified, no real samples. Recommended: generic template now. Blocks: nothing in MVP; blocks any claim of compatibility with named providers.
3. Hosting cost figure: architect owes it before Checkpoint A approval.
