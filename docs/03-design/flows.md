# User flows

Notation: screen -> action -> result. "Err" = error state shown inline. All flows are clickable in `prototype/index.html` (use the "Prototype controls" button for shortcuts).

## 1. Sign up / log in (FR-20)
1. Sign up: email + password (>= 10 chars, show/hide) -> Err: invalid email, short password with count -> account created -> Consent.
2. Log in: email + password -> Err: one generic "Email or password is incorrect" (does not reveal which) -> Dashboard (or resume onboarding if step 1 unfinished).
3. Forgot password: email -> always "If an account exists, a link is on its way" (30 min) -> back to sign in.
4. Inactivity: 30 min -> "You were signed out" screen, nothing lost -> sign in.

## 2. Consent (FR-21)
Consent screen (4 plain points, expandable full notice, one required checkbox) -> Agree: Step 1. Unticked -> error "Tick the box...". "No thanks" -> "Nothing stored" screen with back / sign out. No data screen is reachable before consent (route guard).

## 3. Onboarding step 1 (FR-1..4, FR-23)
Fields: name, age, monthly take-home, annual CTC, salary slip.
- Empty submit: error summary (5 items, each links to its field) + inline errors, focus moves to summary.
- Age: not a whole number -> message; < 18 on submit -> refusal screen "You must be 18 or older. Nothing you entered has been saved", form values and slip cleared in memory, no save call (FR-23); > 100 -> message.
- Salary/CTC: empty, non-number, zero or negative -> error. CTC < 12 x salary -> amber warning, does not block.
- Slip: choose or drop; wrong type (.exe) or > 10 MB -> error with reason, nothing stored; valid -> file chip with Remove.
- Success -> "Step 1 saved" -> Step 2.

## 4. Onboarding step 2 (FR-5..10, FR-22, FR-24)
Hub: three upload rows (bank, SIP, stocks) with status + template downloads, and a manual expense form. Buttons: Skip for now, Go to dashboard.
Manual expense: date dd/mm/yyyy, amount, category, note -> Err: bad date, empty/non-positive amount -> added + toast.
File import (same 4 steps for each type): Upload -> Match columns -> Review -> Done.
1. Upload: CSV/XLSX. Errors: PDF ("not supported yet", template offered); > 10 MB; > about 20,000 rows ("split by year"); wrong type. Unreadable file -> failure screen listing rows/columns that failed, with "enter by hand" and "download template".
2. Match columns: auto-matched columns marked Matched; unmatched required fields marked Needs a match; Continue stays disabled with a message until all required fields are mapped.
3. Review: counts (read / ready / already imported / problems), sample table, problem rows tinted and labelled with the reason, category editable per row, "Problems only" filter. Duplicates (same file again) are shown as "Already imported" and skipped; if nothing is new, confirm is disabled ("Nothing new to import").
4. Confirm: all-or-nothing; "file deleted, only records kept" -> Done with next actions. Cancel anywhere leaves data untouched.

## 5. Skip and resume (FR-5)
Skip for now -> dashboard empty state with banner "You skipped step 2" and "Finish setup" -> Step 2 hub with progress kept. Uploads are also reachable from Investments and Expenses at any time.

## 6. Dashboard with month picker (FR-12..17, FR-25)
- States: loading skeleton (aria-busy), error (retry, "data is safe"), empty (3-step guidance, no zeros), month with no records (message + upload, investments still shown), data.
- Month picker: previous / next buttons, a month select, next disabled at the latest month. Trend rows are also clickable to select a month. Month changes net savings, earnings, spending, categories, sparkline.
- Investments card: segmented control "selected month | All time"; all-time is the default. Holdings table with gain/loss sign + triangle + VISIBLE word "Gain"/"Loss"; on phone the % sits beside the amount.
- Footnote: net savings and investment gain/loss are never combined.

## 7. Delete all data (FR-18, US-5)
Account -> Delete everything... -> dialog listing what is removed, type DELETE (Err if wrong) -> "Deleting..." -> verification screen ("Records found: 0, files found: 0", backups cleared within 14 days) -> login no longer works. Keep my data / Esc closes with no change.

## Navigation flow (Owner decision: labelled left sidebar)
Laptop: sidebar (Dashboard, Expenses, Investments, Imports, Account) is always visible; one click to any area. Collapse button shrinks it to icons (labels stay for screen readers; tooltips on hover). Tablet: icon-only. Phone: bottom tab bar with the same five items.
Imports item -> bank import -> match columns -> review -> done -> "See your dashboard". The sidebar stays visible during import with Imports marked active.

## Flow: read a bad month (new)
Dashboard -> pick month (picker or trend row) -> hero shows minus figure, "Overspent" pill, "less than <month>", empty hatched meter -> trend row shows end cap and "overspent" -> Investments card shows "Loss" in words -> user can open Investments for the per-holding loss. Prototype entry: Prototype controls > "Deficit month + investment loss".

## Flow: very large values (new)
Prototype controls > "Stress: crore values, 60-char name": figures step down in size, none cut; the long fund name wraps in full on Investments (screen 29).
