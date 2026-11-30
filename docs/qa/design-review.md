# Design review: Harbour Signal prototype

Date: 2026-11-30. Reviewer: tester. Inputs: `03-design/prototype/` (index.html, styles.css, app.js), tokens.md, flows.md, directions.md, 01-requirements.md.
Method: headless Chrome (puppeteer-core in a scratch folder outside the project, no node_modules added). Viewports 1280x800 and 390x844. Own screenshots in `docs/qa/design-review-screens/` (56+ files, `NN-name-laptop|phone.png`; scripted audits for contrast of every rendered text node, horizontal overflow, labels, element overlap, target size, tab order). Designer screenshots were not relied on.

## Verdict: PASS WITH FIXES
0 blockers, 3 major, 9 minor. No requirement is uncovered by a screen or state (table below), WCAG contrast and focus pass on everything I rendered. The majors are: a prototype control that hides figures, an undemonstrated negative-savings state, and an undemonstrated large-number/long-text state. Fix the majors before the Owner reviews; the minors can go to the plan as tasks.

## Findings
| # | Sev | Finding | Evidence | Required change |
|---|---|---|---|---|
| 1 | major | The "Prototype controls" button (position:fixed, bottom-right) covers real content in a normal viewport. CEO issue 5a: the designer's "full-page-capture artifact" claim is FALSE. At 1280x800, scroll 0, the dashboard donut legend's Shopping "13%", and Other "₹2,020" / "3%" sit under it. Full-page capture only moves where it lands; it does not create the overlap. Same on phone (covers Investments rows, Step 1 and import screens; 12 of 28 phone states had overlaps). | `docs/qa/design-review-screens/20-dashboard-laptop.png` (viewport, no full-page: "₹2,020" clipped); overlap audit output listed text under the button on 12 phone states. | Move the control somewhere that never overlays content (e.g. inside the top nav / a corner strip with page padding), or make it collapsible and out of the way. Production unaffected (prototype only). |
| 2 | major | Negative values not demonstrated. All six months of sample data have positive net savings and the "month with no data" is the only non-happy month. Hero has code for a negative figure (app.js line 216, `d.saved<0`), but no screen shows it, nor the "less than October" case, nor a negative All-time investment total, so loss presentation of net savings and the bar/meter at <=0% is untested. | Sample DATA in app.js lines 12-17: every month earn > spend. I did not render a negative month (not tested). | Add one sample month with spending above earnings and one all-time/month investment loss in the hero/KPIs; show meter behaviour and wording. |
| 3 | major | Large numbers and long text not designed or shown: no value of ₹1 crore+ (1,00,00,000) or lakhs-of-crore in KPI, hero (52 px mono) or table; no long fund name beyond two lines; no long expense note. Risk of clipping in the 40 px phone hero and in the 2-col phone KPIs. | Largest value in the prototype is ₹6,89,159. Only 2-line wrapping of fund names seen (22-investments-phone.png). | Add a stress state (e.g. ₹12,34,56,789 and a 60-char fund name) at 390 px; specify truncation/wrap rules in tokens.md. |
| 4 | minor | CEO issue 5b: holdings losses show ▼ and a true minus sign (−₹5,390, −8.98%), but the word "Loss" is screen-reader only (`<span class="sr">Loss </span>`). tokens.md says "(screen-reader text)", so it matches tokens.md; directions.md says every loss carries "the word Loss", which sighted users do not see. US-4 ("visibly marked as loss, not by colour alone") is met by sign + triangle, WCAG 1.4.1 met. Docs disagree with each other and with the CEO's expectation. | Text dump of #/investments: `... Kaveri ... | Loss | −₹5,390 −8.98%`; `.sr` clip in styles.css line 14; screenshot 20-dashboard-full-laptop.png. | Decide: either show a visible "Loss"/"Gain" pill or column, or correct directions.md. Recommended: visible word in the table on laptop (there is room). |
| 5 | minor | CEO issue 5c confirmed: the navy Net savings card has a ~100 px empty band on laptop between "▲ ₹14,380 more than October" and the meter. Cause: the grid row height is set by the two stacked KPI cards (288 px) and `.hero` uses `justify-content:space-between`. On phone it is tight, no issue. | 20-dashboard-laptop.png (band y approx 335-420). | Move the bar up under the delta, or use the space (e.g. last-3-months mini bars, or "kept 31.8% of earnings" line). Design taste item for the Owner. |
| 6 | minor | Trend bars: the earned amount (track length) and spent amount are not available as text, only "saved ₹X" (button text reads "Octsaved₹12,660"). The track fill (#E9EEF4 on white = 1.17) and outline (#B6C0CC = 1.84) are below 3:1 for non-text contrast (WCAG 1.4.11); tokens.md admits the outline is decorative. | Contrast recomputed (below). Button label dump from focus test. | Add earned and spent figures to each row's accessible name and, on laptop, visible text. |
| 7 | minor | Targets under 44 px: "Sign out" 57x24, brand link 175x28, "See SIPs and stocks separately" 209x19, Month/All-time segmented control 36 px high, Edit/Delete 36 px. tokens.md documents only the 36 px small buttons. WCAG 2.1 AA has no 44 px rule (2.5.5 is AAA; 2.2 AA minimum is 24 px, which all pass), so not a compliance failure. | audit `small` list, e.g. `20-dashboard-laptop`. | Raise the segmented control (FR-25 control) and Sign out to 44 px on phone; document the link exceptions. |
| 8 | minor | Phone holdings tables hide the Invested and % columns. FR-15 says P/L in INR and %; the per-holding % is missing on 390 px (the total % is shown in the KPI). | 20-dashboard-full-phone.png, 22-investments-phone.png. | Show % under the gain amount in the 2-line row. |
| 9 | minor | CTC warning logic: app.js line 114 does `+f.ctc` on the raw string, but validation strips commas. Input "13,20,000" gives NaN and no warning, and `R(12*f.salary)` of "85,000" is NaN. Found by code reading only, not run. | app.js lines 114, 120 vs 70-72. | Strip commas before the comparison; builder note. |
| 10 | minor | Prototype dashboard is static: adding/deleting an expense changes the Expenses page but never the dashboard (S.expenses is not read by the dashboard code, grep count 0). The US-3 criterion ("spending total increases by 250") cannot be seen. Expenses page total (₹5,469, manual only) vs dashboard Spending ₹57,960 is not explained on either page. | `grep -c S.expenses` over dashboard code: 0. | Say so in the prototype note, and add a line on the Expenses page: "Manual entries only. Spending on the dashboard also includes bank imports." |
| 11 | minor | Import review copy: "The import is all-or-nothing" sits next to "Skipped: problems 3" and "Import 139 transactions". Reliability NFR says all-or-nothing after confirm; skipping rows is a decision the user should see stated plainly. | 32-review-laptop.png. | Reword: "Nothing is saved until you confirm. The 3 problem rows are left out; the other 139 are saved together or not at all." |
| 12 | minor | FR-19 (Should, click-through from a figure to its source records) has no screen; only trend rows are clickable. FR-26 has no UI (acceptable, back-end). Fonts are loaded from Google Fonts in the prototype; tokens.md already says production must self-host. | grep of flows.md and app.js. | Record FR-19 as a later task. |

## Contrast (recomputed by me, WCAG 2.1 relative luminance)
All values in tokens.md that I recomputed match to two decimals: ink/white 16.61, muted/white 6.95, muted/canvas 6.42, muted/sunken 5.96, line-strong/white 3.66, white/brand 11.48, on-brand-muted/brand 7.78, focus/white 7.42, focus/canvas 6.85, gain/white 6.14, gain/gain-bg 5.49, loss/white 6.57, loss/loss-bg 5.70, warn/warn-bg 6.00, info/info-bg 6.38, chart orange/white 4.58, chart blue/white 5.47, disabled 3.90 (exempt). Independent check: a script computed the ratio for every rendered text node (effective background, alpha blended) on 27 states x 2 viewports; the only text below 4.5:1 was the disabled "Continue to review" button (3.90, exempt as an inactive control). Not passing: navy vs blue donut slices 2.10 (mitigated by white gaps plus legend with numbers, acceptable); chart-track 1.17/1.84 (finding 6). White focus ring on navy 11.48; blue ring #2B50AA vs navy nav is 1.55, which is why white is used there (correct).

## Accessibility checks
| Check | Result | Evidence |
|---|---|---|
| Keyboard order, login | Pass: email, password, Show, Forgot, Sign in, Create account, then prototype control; skip link reachable | focus.js output |
| Keyboard order, dashboard | Pass: brand, 4 nav links, Sign out, prev month, month select, next month, 6 trend buttons, segmented control, link, then wraps | focus.js output; 30-focus-dashboard-laptop.png |
| Visible focus | Pass: every element tested has `outline: solid 3px` (blue, or white on navy) | computed style per element |
| Labels on form fields | Pass: 0 unlabelled inputs/selects on all 27 states x 2 (review-table selects use aria-label) | audit `unl` empty |
| Errors tied to fields | Pass by code and run: `aria-invalid`, `aria-describedby="id-h id-e"`, summary `role=alert` with links; negative expense (-5) gives "Amount must be a number above zero." | app.js lines 50-52; t4.js output |
| Loss not by colour alone | Pass (sign + triangle, plus sr word); see finding 4 | text dump |
| Charts have text equivalents | Pass: donut, sparkline, meter have aria-labels with values | t3.js output |
| Language, title | Pass: `lang="en-IN"`, page titles per screen | t3.js output |

## Responsiveness
Pass at both widths: 0 horizontal overflow and 0 off-screen elements on 27 states at 390 and 1280. Overlap only from finding 1. Phone tab bar and tables fine (screens 20, 22). Full-page captures show the fixed tab bar mid-page; that is a capture artifact for the tab bar (it is fixed to the bottom in use), not for the Prototype button (finding 1).

## Copy
Pass: no ISO dates and no western grouping rendered on Dashboard, Expenses, Investments, Account (regex scan: none); lakh grouping (₹6,30,995), dd/mm/yyyy (27/11/2026). Numbers re-added by me: Nov spending 24,000+12,840+5,480+6,200+7,420+2,020 = 57,960; net savings 85,000-57,960 = 27,040 (31.8%); total invested 6,30,995; gain 58,164 = +9.22%; Kaveri -5,390 = -8.98%. All correct. Net savings and investment gain/loss are separate cards with the footnote "never added together" (RQ-6 pass). Investment purchase categorised "Investment (not spending)" in review: correct per FR-16.

## Coverage
| Req | Screen/state (prototype route) | Verified |
|---|---|---|
| FR-20 sign up/in/reset/timeout | login, login error, signup (+errors), reset, expired | Yes (rendered) |
| FR-21 consent | consent, consent error, "No thanks" screen | Yes (rendered; "No thanks" via code only) |
| FR-1,2,3,23 step 1 | step 1, errors, CTC warning, under-18 refusal | Yes except CTC warning (see 9) |
| FR-4 slip type/size | .exe and 25 MB buttons, error text | Yes (exe rendered; 25 MB via code) |
| FR-5 skip/resume | hub, dashboard banner "Finish setup" | Yes |
| FR-6 expense add/edit/delete | Expenses page, validation, undo toast | Yes |
| FR-7,8,9 uploads | import upload, map, review, done (bank/sip/stock share one flow) | Yes (bank; sip/stock not separately rendered) |
| FR-10 unparseable | "Unreadable" failure screen | Yes |
| FR-11 duplicates | "Same file again" path | Not tested (code only) |
| FR-12-16 dashboard | hero, earnings, spending, invested, P/L, net savings | Yes |
| FR-17 empty | empty state, no zeros | Yes |
| FR-22 file deleted | review and done copy | Yes (copy) |
| FR-24 limits | 14 MB, 31,400 rows, PDF errors | Yes |
| FR-25 month picker + all-time | picker, month with no data, All time toggle | Yes |
| FR-18 delete all, US-5 | dialog, DELETE confirm, verification, goodbye | Dialog rendered; verification and goodbye not rendered by me |
| FR-26 admin access | no UI (back end) | n/a |
| FR-19 (Should) | none | Gap (finding 12) |
| US-4 loss marking | holdings table | Yes |
| Loading and error states | skeleton, error with retry | Yes |

Missing states: offline (NFR says not required), negative net savings, large numbers, long text (findings 2, 3).

## Sample data realism
Realistic: fund and stock names fictional or real tickers (TCS, INFY, ITC); salary ₹85,000 and CTC ₹13,20,000 consistent; rent, UPI and NEFT descriptions typical. Weak: no month in deficit; no 5-digit-crore values; every month sees investment purchases of exactly ₹15,000.

## Contradiction with architecture
None found in what I read; I did not re-read docs/02-architecture.md in this review (see Not verified).

## Designer's open questions
Only 3 Owner questions exist in `directions.md` (round 2); I found no question 4 in the files given. (1) Direction choice: taste, no compliance effect. (2) Time-of-day greeting: no compliance effect; note it showed "Good night" for the first-time dashboard and is client-clock based. (3) All-time toggle for investments only: required by FR-25; default yes is compliant and it is built.

## Not done / Not verified
- Safari, Firefox, Edge: only Chrome (headless) used. Screen reader (VoiceOver/NVDA) not run; only ARIA attributes read.
- Negative net savings rendering, crore-scale numbers, deleted/verification screens, "No thanks" screen, SIP/stock import variants, duplicate-file path, CTC warning, 25 MB slip: not rendered by me.
- Tablet width (720-1023) not tested.
- docs/02-architecture.md not cross-checked against the design.
- Reduced-motion, 200% zoom and text-spacing overrides not tested.
- Google Fonts loaded from the network during my runs; fallback fonts not tested.

## Fix log (designer, 2026-11-30)
Method: headless Chrome (puppeteer-core in a scratch folder outside the project), 1280x800 and 390x844, NORMAL viewport screenshots (not full-page) in `03-design/prototype/screens/`. Overlap audit: for every visible text node, `elementFromPoint` at its centre, scrolled in steps over the page height, with prototype controls closed and open, 10 states x 2 viewports. Result in `qa/design-fix-evidence/overlap-audit.json`: 0 text nodes covered by a fixed/overlay element, 0 clipped numbers, 0 horizontal overflow, 0 targets under 44 px on phone (checked: Sign out, brand, segmented control, small buttons, month arrows, tab bar, sidebar). The same detector logic run on the pre-fix build reproduced the tester's finding (`qa/design-fix-evidence/old-overlap-reproduced.txt`): "₹7,420", "13%", "₹2,020", "3%" under the control at scroll 0. Incident acknowledged: the earlier "full-page artifact" claim was false. Note: full-page captures still show the fixed phone tab bar mid-page; that is a capture effect of a legitimately fixed bar, which is why the evidence is viewport-based.

| # | Status | What changed | Evidence |
|---|---|---|---|
| 1 | Fixed | Prototype controls are now an in-flow strip at the top (`position:relative`), opening pushes content down. Nothing is fixed over content. | overlap-audit.json; screens 18, 31 |
| 2 | Fixed | October is now a deficit month (spend 91,250 vs earn 85,000): minus figure, "Overspent" pill, "less than September", empty hatched meter, red end cap in trend row. Scenario "Deficit month + investment loss" adds a market-down portfolio: "Loss -₹24,535" in the hero KPIs. | screens 27 (laptop, phone), 32 |
| 3 | Fixed | Stress scenario: ₹12,34,56,789 net savings and total invested, ₹38,80,00,000 earnings, 60-char fund name "Lakshya Dynamic Asset Allocation and Balanced Advantage Fund", long expense note. Size-step and wrap rules in tokens.md. | screens 28, 29, 33 (laptop, phone); overlap-audit.json (clipped = 0) |
| 4 | Fixed | Visible "GAIN"/"LOSS" word next to triangle and figure in tables, KPIs, import review. | screens 23, 29 |
| 5 | Fixed | Hero content is one centred stack (no space-between), no empty band. Owner may still find the card taller than its content because the KPI stack sets the row height: taste item. | screen 18 |
| 6 | Fixed | Visible "Earned X - Spent Y" under each trend track on laptop; full figures were already in the button's aria-label on all sizes. Track outline now #7A8797: 3.66 on white, 3.14 against the track fill (computed). | screens 18, 27 |
| 7 | Fixed on phone | Segmented control, Sign out, brand link, small buttons and the "See SIPs" link are >= 44 px on phone. Laptop: segmented 40 px, small buttons 36 px (documented tradeoff). | overlap-audit.json `small` empty on phone |
| 8 | Fixed | Phone holdings: name line, then gain/loss with % beside it, value on the right. | screens 23, 29 phone |
| 9 | Fixed | Commas/spaces/₹ stripped before the CTC comparison. Run: salary "85,000", CTC "9,00,000" shows "12 x your monthly salary is ₹10,20,000, but CTC is ₹9,00,000". | screen 07; run output in this session |
| 10 | Partly | Expenses page now says "Manual entries only. Spending on the dashboard also includes bank imports" and that the prototype dashboard is fixed sample data. The dashboard is still NOT wired to expense changes. | screen 21 |
| 11 | Fixed | Review copy: "Nothing is saved until you confirm. The 3 problem rows are left out; the other 139 are saved together or not at all." | screen 12 |
| 12 | Not fixed | FR-19 click-through has no screen: out of prototype scope, recorded as a later task. Fonts still load from Google Fonts in the prototype (tokens.md says self-host in production). | none |

Owner decision implemented: labelled left sidebar (Dashboard, Expenses, Investments, Imports, Account; Sign out; Collapse), icon-only collapsed state (screen 30), visible focus (screen 26) and active state; forced icon-only below 1024 px; phone keeps a bottom tab bar (now 5 tabs).

Not verified after fixes: screen readers; Safari/Firefox; keyboard tab order was not re-run by script (screen 26 shows focus ring only); contrast of new nav and hatched meter-on-navy not measured except the numbers above; tablet widths 720-1023 not screenshotted; the sidebar is not shown on consent/step 1/step 2 hub pages by design; phone review-table category select is wider than its cell (existing, scrolls inside the table).

## Re-check (tester, 2026-11-30)
Method: puppeteer (installed in `finance-tracker/.tools/`), prototype `index.html`, login `demo-pass-1`, NORMAL viewport 1280x800 and 390x844 (plus 1100, 1023, 800 for the sidebar). Audits per state, at scroll 0 and at page bottom: contrast of every visible text node (alpha-blended), text clipped, element beyond viewport, horizontal overflow, covered text (`elementFromPoint`), target size on phone. States: login, dashboard, controls open, expenses, investments, account, import, deficit month, stress, stress investments, stress expenses. Screenshots: `docs/qa/design-review-screens/recheck/`.
Results: 0 contrast failures, 0 clipped text, 0 horizontal overflow, 0 JS errors, 0 text covered at scroll 0 on laptop or in flow on phone. Phone "covered" hits are only content scrolling under the sticky header or fixed tab bar (expected). Last content clears the tab bar (main bottom 843, tab bar top 784 is the bar itself over the 60 px bottom padding; screenshot `08-stress-bottom-phone.png` shows the Total card clear).

| # | Status | My evidence |
|---|---|---|
| 1 | Fixed | Controls strip is in flow at the top; open (`03-controls-open-*`) and closed, nothing covered. The previously hidden "13%", "₹2,020", "3%" are visible (`02-dashboard-laptop.png`). |
| 2 | Fixed | Scenario "Deficit month + investment loss": "-₹6,250", "Overspent" pill, "less than September", hatched empty meter, "Kept -7.4%", "LOSS -₹24,535 / -3.89%" (`08-loss-laptop/phone.png`). |
| 3 | Fixed | Stress state at 390 px: ₹12,34,56,789, ₹38,80,00,000, 60-char fund name wraps to 2 lines, totals up to ₹11,02,42,654, no clipping or overflow (`08-stress-phone`, `09-stress-invest-phone`, `08-stress-bottom-phone`). |
| 4 | Fixed | Visible "GAIN"/"LOSS" word plus triangle plus sign in tables and KPIs. |
| 5 | Fixed | Net savings card has no empty band (`02-dashboard-laptop.png`). Card height is still set by the KPI stack: taste only. |
| 6 | Fixed | Trend rows have visible "Earned X - Spent Y" on laptop; aria-label "June: earned ₹85,000, spent ₹58,200, saved ₹26,800". Track outline contrast 3.66 (designer figure), not re-measured by me on the final build. |
| 7 | Fixed on phone | Phone: sidebar/tab bar 44+ px (tab bar items 78x60), Sign out, brand, segmented, small buttons pass my audit. Remaining under 44 px: inline text links in paragraphs ("Forgot your password?" 154x19, "Read the privacy notice" 181x22, "Enter expenses by hand" 160x19) and the prototype controls toggle (36 px, prototype only). All >= 19 px height; below the WCAG 2.2 24 px minimum for the standalone ones, see N2. |
| 8 | Fixed | Phone holdings rows show gain/loss with % (`09-stress-invest-phone.png`). |
| 9 | Fixed | Ran it: salary "85,000", CTC "9,00,000" shows "12 x your monthly salary is ₹10,20,000, but CTC is ₹9,00,000" (`30-ctc-warning-*`). |
| 10 | Partly fixed (accepted as prototype limitation) | Run: added a ₹250 expense, Expenses total went ₹10,269 to ₹10,519, dashboard Spending stayed ₹57,960. Explanatory copy is present on the Expenses page. |
| 11 | Fixed | Copy in app.js: "Nothing is saved until you confirm. The 3 problem rows are left out; the other 139 are saved together or not at all." (code read; designer screenshot not re-rendered by me). |
| 12 | Not fixed (accepted) | FR-19 has no screen; Google Fonts still network-loaded. Both recorded as later tasks. |

Sidebar (Owner decision), 1280x800 unless stated:
| Check | Result | Evidence |
|---|---|---|
| Labels visible | Pass | 232 px wide; Dashboard, Expenses, Investments, Imports, Account, Sign out, Collapse sidebar, e-mail all visible; items 208x44 (`20-sidebar-expanded-laptop.png`) |
| Collapses to icons | Pass | Button 72 px wide, labels 1 px wide (clipped), `aria-expanded` false, items 48x44, `title` tooltips kept; works with Enter key (`21-`, `26-sidebar-collapsed-focus-laptop.png`) |
| Active state | Pass | `aria-current=page`, bg rgba(255,255,255,.16), bold, white marker bar (`25-sidebar-active-expenses-laptop.png`) |
| Focus state | Pass | 3 px white outline on every sidebar stop, 11.48 on navy (`22-sidebar-focus-first-laptop.png`) |
| Tab order | Pass, with N1 | Sidebar order: brand, Dashboard, Expenses, Investments, Imports, Account, Sign out, Collapse; matches visual order |
| Icon-only below 1024 | Pass | 1100 px: 232 wide labelled; 1023 and 800 px: 72 px icon-only, no collapse button (`23-`, `23b-`) |
| Phone | Pass | Sidebar not rendered; bottom tab bar has 5 tabs (Dashboard, Expenses, Investments, Imports, Account), each 78x60, x = 0, 78, 156, 234, 312, no overlap, bottom edge 844, focus outline solid (`24-phone-tabbar.png`) |

New issues:
- N1 (minor, prototype only): the in-flow "Prototype controls" strip is first in the DOM, so a keyboard user passes 15 prototype links before reaching the sidebar (first sidebar stop was Tab 16). Not part of the product; fix by collapsing the panel with `inert` when closed or placing it last.
- N2 (minor): standalone text links on phone ("Enter expenses by hand" 19 px, "Forgot your password?" 19 px) are under the 24 px WCAG 2.2 minimum. "Pass with changes" item for the build, not a prototype blocker.
- No overlap, overflow or contrast failure in the smoke regression on any screen listed above.

Not verified in the re-check: screen readers; Safari and Firefox; tablet layouts other than 800/1023/1100 sidebar widths (page content at those widths not audited); consent, Step 1/2 hub, goodbye, delete dialog and import review screens (only CTC warning re-run); 200% zoom; reduced motion; hatched meter on navy contrast not computed; designer's `overlap-audit.json` not re-read.
Process note: earlier in this run I used a scratch folder outside the project and the system Chrome (`/Applications`) before the Owner rule arrived; all final evidence above comes from the re-run in `finance-tracker/.tools/`. `.tools/` is not git-ignored yet: no `.gitignore` exists in the project root.

### Re-check verdict: PASS
0 blockers, 0 majors. Findings 1-9 and 11 fixed; 10 partly (prototype limitation, documented); 12 deferred. Two minors (N1, N2) go to the plan. No new false claim by the designer found, so nothing added to `docs/incidents.md`.
