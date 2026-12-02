# Consistency audit: built app vs approved design (Harbour Signal)

Date 2026-12-02. Scope: audit and fix spec only; no `src/` change. Reference: `docs/03-design/tokens.md`, `flows.md`, `prototype/styles.css`, `prototype/screens/*.png`.

## How it was done (evidence)
- App: the rebuilt app at http://localhost:8000 (rebuilt by the CEO during the audit; first-pass shots from a stale container and from a HEAD build on :8001 were discarded and re-taken on :8000 after the rebuild; CSP header on).
- Throwaway user created by sign-up, verified with the mailpit link, logged in, onboarded (slip `.tools/qa/slip.pdf`), imported `bank_unknown_columns.csv`, `bank_bad_rows.csv`, `bank_statement.csv`, `sip_holdings.csv` through the UI. Scripts: `.tools/audit/audit.js`, `audit2.js` (puppeteer, headless Chrome).
- Screenshots: 1280 and 390 wide, full page, in this folder (`NN-name-1280.png`, `-390.png`). Computed-style dump: `metrics.json` (main width, card widths, button styles, fonts, tap targets, overflow). No horizontal overflow was found at 390 on any page (script check).
- Compared by eye against the prototype screens 15, 21, 23 and the prototype `styles.css`; the other screens were compared against `styles.css` and `tokens.md` rules, not opened image by image. Not covered: 720-1023 tablet width, dark theme, keyboard walk-through on every page, real screen reader, `stock_holdings.csv`, XLSX, PDF upload result page after a real PDF upload.
- Contrast ratios: not re-measured here. The built colours equal the token values (same hex in `tokens.css`), so the `tokens.md` figures hold. Hard-coded colours that are not tokens (`#E9A7A0`, `#E3B77A`, `#B8C6EA`, `#A5D3B5`, `#FAFBFC`, `#FFFBFA`, `#6B7787`, `#5F6B7A`, `#8F1B12`) were not measured; they are borders or fills, but must become tokens.
- Cleanup: the shell was used to delete throwaway users `audit-throwaway-*` (3 users: 1 through the app's own Delete-all flow, 2 by `user.delete()` in the shell). Count after: 0. Note: shell `user.delete()` does not remove the uploaded slip PDF from the `media` volume; at least one orphan slip from my run may remain in `/app/media/slips/` (not identifiable among other files; not removed).

## Root causes (why it looks uneven)
1. **Six stylesheets with overlapping rules.** `base.css`, `forms.css`, `onboarding.css` (tokens, shell, controls, and the pill/list/page-head rules) plus per-app `dashboard.css`, `preview.css`, `template.css`, `ledger.css`, `privacy.css`. `.tbl`, `.scroll`, `.check`, `.small` are defined twice with different values (`dashboard.css` vs `preview.css`); whichever loads last wins, so tables differ by page.
2. **Prototype classes that were never copied:** `.kv`, `.grid`, `.micro`, `.empty`, `select.input`, `.hold` phone layout, `.kpi`, `.hero .big` sizing, `.stack-m` is defined only for imports. The templates use them, the CSS does not exist, so the browser default shows (account details, consent eyebrow, investments card gap, phone holdings).
3. **Global `main{max-width:1200;margin:0 auto;padding}` also hits `main.auth-form`**, so the auth form box shrink-wraps (224 px login, 338 px verify, 386-516 px on the others) instead of the 420 px column.
4. **Inline `style=""` used as spacing** (25 templates; `margin-top:16px` 18 times, `width:100%` 8 times, `padding:6px` 6 times). Pages without the inline margin collapse together (investments).
5. **Different wrappers per app:** `.narrow-card` (720, centred), `.confirm-card` (520, left), `.dash-empty` (560 centred, own card), `.exp-grid`, `.content-narrow`, `.app.flat main`. No single page-width rule.
6. **No 404/500 templates**; `413.html` is a standalone page that loads only `base.css` (no `forms.css`, so its `.btn` links are plain underlined text).

## Audit table
Severity: **H** = visibly broken or off-design, fix first. **M** = inconsistent with prototype, noticeable. **L** = polish.

| # | Screen (shot) | Problem | Prototype reference | Sev |
|---|---|---|---|---|
| 1 | Account (24, 41) | "Your details" is a raw `dl.kv`: `.kv` has no CSS, so dd has the browser 40 px indent, no 160 px label column, labels not muted. | `styles.css` `.kv{grid 160px 1fr}`, phone 1 column | H |
| 2 | Account (24, 41) | "Delete slip" is `.btn.ghost.sm` = bold text with no border, 36 px high; reads as text, below the 44 px target on phone (`metrics` under44). Sits beside "Download your slip" link with no alignment. | `.btn.danger-o` / `.btn.secondary.sm`; tokens: all phone buttons >= 44 | H |
| 3 | Account (24) | Two stacked cards touch with a 16 px inline margin; the wrapper `.grid` has no CSS. Danger card uses hard-coded border `#E9A7A0`, not `.card--danger`. | `.grid{display:grid;gap:16px}`, `.danger-zone` | M |
| 4 | Dashboard with data (37, 75) | Empty-state card `.dash-empty` is 560 px wide and centred while the Investments and trend cards are full width: uneven column edge. | Prototype 15 shows the narrow empty card only when the whole page is empty; with other cards present the empty state is inside a full-width card | H |
| 5 | Dashboard month (75) | Net savings hero + 2 KPIs + 2 KPIs = 3+2 grid with an empty 6th cell. Gain/loss figure `+₹2,500.00` spills past its card edge at 1280 (card ends 946 px, text to 955). KPI and hero figures are Plex Mono 800/30 px; tokens say 600, 26/32 (hero 52/56, weight 600). | `.hero .big`, `.kpi .v`, `.kpis3` | H |
| 6 | Dashboard (75 at 390) | Holdings table on phone shows INVESTED and VALUE columns and cuts Gain/Loss and % off the edge (`.hold` rules missing); name wraps one word per line. | tokens "Phone holdings row": name line, gain line, value right; `.hold` block in `styles.css` | H |
| 7 | Dashboard (37, 75) | "Last 6 months" lists six rows; empty months take 69 px each with plain "No data". Month link is underlined 800 text, not the compact bullet row with hover and current marker. | `.trend button` rows, 44 px min, `aria-current` marker | M |
| 8 | Investments (38) | Summary card and the SIPs card touch (0 px gap); the page has no wrapper gap rule. Summary line is body-size text, no `.micro` label style (`ALL HOLDINGS` is styled, "Invested ... Value ..." is not a KPI row). | `styles.css` `.grid` gap 16, `.kpis` | M |
| 9 | Investments / Dashboard (37, 38) | Gain/loss glyph is a small triangle plus tiny "GAIN" word; correct rule but the word is 11 px caps and row text mixes sizes. Holdings review (35) uses "Profit"/"Loss" with no triangle and Plex Mono for the word, so wording differs ("Gain" vs "Profit"). | tokens: triangle + word "Gain"/"Loss", Manrope word 12 px caps | M |
| 10 | Imports (21) | Radio group is a bare `fieldset` with default grey border and legend; native radios (13 px, under 44 px target); file input is the raw browser control. The prototype and onboarding use `.drop` for files. | `.drop`, `.check` (24 px control), `.chip` | H |
| 11 | Imports (21, 30, 40) | Cards stacked with `style="margin-top:16px"` (15 inline styles on page 30); "Confirmed imports" is a bare `ul` with default bullets; no `.list`. | `.list`, `.grid` | M |
| 12 | Match columns (28) | Table is correct but the `select.sel` has a native arrow and 8 px radius with ink border, while `.input` is 1.5 px `--c-line-strong`; table headers 14 px sentence case here vs 12 px caps in dashboard `.tbl`. | `select.input`, `.tbl th` 12 px caps | M |
| 13 | Review import (31, 33) | Good structure, but: option text in `select` is Arial (not Manrope); stat tiles `.counts` are sunken tiles (a pattern that exists nowhere in the prototype); `Save tags` and `Cancel and delete file` use three button variants in one row (secondary, secondary, ghost) with no rule. | `.kpi`, `.btn-row` | M |
| 14 | Holdings review (35) | Native `input type=date` unstyled (Plex Mono 13 px, no border radius, 21 px high); "These holdings are as of" label is a `label` outside `.field`; step list shows "1 Upload, 2 Review, 3 Done" while bank flow shows four steps (consistent stepper, different counts is fine, but the heading block sits 24 px lower than the bank pages). Money here is whole rupees (`₹40,000`) while the dashboard and investments show 2 decimals. | `.field`, `.input`, tokens money format | H |
| 15 | Import template (22) | Table is `.tpl-table` (no borders, no header style, 14 px mixed weights); bullets default. Not `.tbl`. | `.tbl` | M |
| 16 | Import PDF (23) | Uses plain link "Enter expenses by hand" 19 px high, not a button; inline styles (1). | `.btn.secondary` | L |
| 17 | Expenses (19, 70) | Header row correct; the list `exp-row` uses 800 weight Plex Mono 18 px total, Edit/Delete as ghost buttons 36 px (under 44 on phone). The list card (left) is shorter than the form card (right) and top edges differ by the extra `<p>`. The Delete ghost uses colour only (`danger-t`) with identical shape to Edit. | `.list`, prototype 21: both rows aligned, same height | M |
| 18 | Expenses add (26, 27) | Date and Amount sit in a 2-column `.row2` inside a roughly 400 px card: fields are 170 px wide, hints wrap to 2-3 lines and the error message wraps in a 170 px column. Use 1 column inside a narrow card. | `.row2` | M |
| 19 | Expense edit / delete (71-74) | Delete confirm is `narrow-card` 720 centred; delete-all page is `.confirm-card` 520 left-aligned with no `h1` (h2 only) and no page head. Same job, two layouts. | `main.narrow` 720 with `.page-head` | H |
| 20 | Delete-all dialog (60) | Dialog shadow `0 12px 40px rgba(15,27,45,.3)` differs from the single token `--shadow-float`; heading and list use pure black (no `color:var(--c-ink)` on `dialog`); radius 12 ok. | `dialog{color:var(--c-ink);box-shadow:var(--shadow-float)}` | M |
| 21 | Consent (12, 13) | `.page-head` holds `<p class="micro">` and `<h1>` as siblings, so they sit left and right of one row ("Before you enter anything" ... "How we handle your data"). `.micro` has no CSS. `details` summary is the body font, no marker. Tick box row is not `.check` card-aligned (OK) but there is no visible focus style on summary. | prototype `.page-head` is one `div` with eyebrow above h1 | H |
| 22 | Step 1 (14-16) | Eyebrow-less; file input `#slip` is shown native until JS adds `.enhanced` (screenshot is post-JS, ok). Age field is half width, inconsistent with the other full-width fields; the unverified-email banner pushes the stepper down (only until verified). | `.field`, `.row2` | L |
| 23 | Step 2 (17) | Rows still say "Available in a later update" with disabled buttons although Imports, expense entry and holdings import now exist. Stale copy and dead buttons contradict the working app. | prototype 09 hub with live "Upload" buttons | H |
| 24 | Login / sign-up / reset / verify / expired / check-email (01-10, 77) | Form column is 224 to 516 px wide depending on page content (root cause 3); left art column fixed at 640. Some pages (verify, expired) centre vertically at different heights. | `.auth-form .box{max-width:420px}` | H |
| 25 | Auth forms (01-04) | "Show" password button 36 px high, "Forgot your password?" link and "Create an account" link 19-21 px high (under 44 on phone). | `.pwd button` 40 px, `.lnk{padding:10px 0}` | M |
| 26 | 404 (11) | Django debug page (Times, unstyled, lists every URL). Production will show Django's default plain 404; no 404/500 template exists. | none in prototype; use `.empty` inside the shell | H |
| 27 | 413 (42) | Standalone page, no sidebar, loads only `base.css`: "Go back" / "Back to dashboard" render as underlined links (no `.btn`), `main` max-width 36 rem inline. | `.empty` + `.btn` | H |
| 28 | Delete-all error (76) | Fine: red 2 px field and message. But the form sits in a 520 left card; no `h1`. | see 19 | M |
| 29 | Deleted receipt (77) | Good. Success callout has no `role`/icon colour issue seen; button "Start fresh" is secondary while the page has no primary action (acceptable). | `.callout.ok` | L |
| 30 | All app pages | Page flash/alerts: global messages use `.callout.nomargin` at the top (`Expense added.`) with no icon, while form errors use `.callout.err-c` with icon. Four alert variants defined as `err-c`, `warn`, `info`, `ok` (the error name `err-c` clashes with `.err` field message). | `.callout` with svg | M |
| 31 | Buttons, all pages | Variants in use: `btn`, `btn secondary`, `btn secondary sm`, `btn ghost`, `btn ghost sm`, `btn danger`, `btn danger-o`, `btn ghost sm danger-t`, `btn sm active`, plus link-as-button. Used inconsistently for the same action: Cancel is secondary (expenses), ghost (preview), plain link (mapping "Back to imports"). | tokens: primary, secondary, ghost/link, danger | H |
| 32 | Page headings | `h1` is correct (28/34, 800) everywhere except: delete-all page (none), auth (26 px by design), 404/413 (browser default or inline). The sub-line under h1 is sometimes `<p>` in `.page-head > div` (good) and sometimes a loose `<p class="muted">`. Dashboard adds an eyebrow above h1; no other page does. | `.page-head` | M |
| 33 | Tap targets (metrics `under44`, 1280) | Under 44: pager prev/next `‹ ›` 36, radios 13, native date 21, "Change column matches" 19, "Problems only" 22, "See SIPs and stocks separately" 19, Edit/Delete 36, "Delete slip" 36, template links 21. At 390 the `.btn.sm{min-height:44px}` rule fixes only buttons, not links or native controls. | tokens: all targets >= 44 on phone | M |
| 34 | Typography | Manrope is used everywhere except native `option` text (Arial) and the 404 debug page. Plex Mono is used for money, dates, counts (good) but also for the words "Profit"/"Loss" on holdings review and for `DELETE`. Weights: figures are 800 in dashboard, 600/500 elsewhere (tokens: 600/500). | `.num` | M |
| 35 | Focus | Global `:focus-visible` ring is present and matches tokens (3 px `--c-focus`, 2 px offset; white on navy). Visible in shots 26, 70. Missing: no focus style defined for `.exp-row` actions on dark none needed; `details summary` and `a.dash-mp-btn` rely on the global ring (ok); `select.sel` uses UA ring colour on some browsers. Native file input and radios take the UA ring. | `:focus-visible` | L |
| 36 | Empty states | Four different empty patterns: dashboard `.dash-empty` (own narrow card), expenses `<p class="exp-empty">`, investments `_inv_empty.html`, imports none. No illustration used (prototype has one). | `.empty` | M |
| 37 | Money formatting | `inr` (whole rupees) on account, holdings review, mapping; `inr2` (2 decimals) on dashboard, investments, expenses. A user sees `₹85,000` and `₹40,000` next to `₹40,000.00`. | tokens: `₹1,23,456` | M |

Passed (no action): sidebar and bottom tab bar (labels, active bar, 44 px items, collapse), tokens file values, h1 size/weight, card radius 12 and 1 px line border, no horizontal overflow at 390, delete-all field error pattern, success receipt, primary/secondary/danger button visuals, Manrope loaded and self-hosted, CSP keeps styling intact (inline `style-src-attr` is allowed, so the look is the same as before the rebuild).

## SHARED COMPONENT SPEC
One stylesheet: `src/static/css/app.css` (replaces `base.css`, `forms.css`, `onboarding.css`, `dashboard.css`, `preview.css`, `template.css`, `ledger.css`, `privacy.css`). `tokens.css` and `fonts.css` stay. Every page template (including `base_auth.html`, `413.html`, 404, 500) loads exactly `fonts.css`, `tokens.css`, `app.css`. Sections of `app.css` in this order: reset and type, shell, layout, card, button, form, alert, table, list, detail list, empty state, auth, page-specific (dashboard hero/KPI/trend/donut, expenses row, import steps). Page-specific blocks are prefixed (`.dash-`, `.exp-`, `.imp-`), live in the same file, and never redefine a shared class. Copy the prototype values where the prototype exists. No inline `style=""` except computed widths (`style="width:{{ n }}%"` on bars); replace spacing inline styles with `.stack`, `.mt-4` etc. below.

### Tokens (already in `tokens.css`; add the missing ones)
Add: `--c-warn-line:#E3B77A; --c-loss-line:#E9A7A0; --c-info-line:#B8C6EA; --c-gain-line:#A5D3B5; --c-disabled:#6B7787; --c-placeholder:#5F6B7A; --c-loss-hover:#8F1B12; --c-input-invalid-bg:#FFFBFA; --c-canvas-soft:#FAFBFC; --c-scrim:rgba(15,31,51,.55)`. Replace every hard-coded hex above with these. Keep `--shadow-float` as the only shadow.

### Layout
| Class | Rule |
|---|---|
| `.page` (on `<main id="main">`) | `max-width:1200px; margin:0 auto; padding:32px 24px 64px;` phone `20px 16px 96px` |
| `.page--form` | `max-width:880px` |
| `.page--narrow` | `max-width:720px` (confirm pages, expense delete, delete-all, onboarding, consent, 413/404). Centred (`margin-inline:auto`). Replaces `.narrow-card`, `.confirm-card`, `.content-narrow`, `.app.flat main`. |
| `.page-head` | `display:flex; flex-wrap:wrap; gap:16px 24px; justify-content:space-between; align-items:flex-end; margin-bottom:24px`. Children: ONE `div` (eyebrow `.micro`, `h1`, `p`) and optional actions. Never two siblings for eyebrow and h1 (fix consent, under18). |
| `.grid` | `display:grid; gap:16px` (vertical stack of cards, default 1 column). `.grid--2 {grid-template-columns:minmax(0,1.4fr) minmax(0,1fr); gap:24px; align-items:start}` for expenses; `.grid--dash` 12 columns; both collapse to 1 column at <=900 px. Every page's cards are direct children of `.grid`, so gaps come from the grid, not inline margins. |
| `.stack` | `> * + * { margin-top:16px }` for non-grid stacks. Utilities: `.mt-2 8px`, `.mt-3 12px`, `.mt-4 16px`, `.mt-5 24px`. |
| `.micro` | 12/16, 700, `letter-spacing:.07em`, uppercase, `color:var(--c-muted)` |
| `.auth-form` | Do NOT match the `.page` rule: use `<main class="auth-form">` with `.page` styles scoped as `main.page` only. `.auth-form .box{width:100%; max-width:420px}`. This fixes the 224-516 px form widths. |
| Cards on one page | All same width: nothing inside `.grid` has its own `max-width` except `.page--narrow` on the page itself. |

### Card
| Class | Rule |
|---|---|
| `.card` | `background:var(--c-surface); border:1px solid var(--c-line); border-radius:var(--r-card); padding:24px` (phone `20px 18px`). Flat, no shadow. |
| `.card__head` | flex, space-between, `gap:12px`, `margin-bottom:16px`, wraps; holds `h2` and actions |
| `.card h2` | 20/28, 700, `margin-bottom:4px` |
| `.card--tight` | `padding:16px 16px 8px` (tables) |
| `.card--danger` | `border-color:var(--c-loss-line)` (Account delete card). Heading stays ink; the button carries the red. |
| `.card--hero` | `background:var(--c-brand); color:var(--c-on-brand); border:0; padding:24px 28px` (net savings only) |
| `.kpi` (on `.card`) | `padding:16px 18px; display:flex; flex-direction:column; gap:6px; min-width:0`. `.kpi__v` Plex Mono 26/32 weight 600 (steps 22/18 by length; phone 20/17/15). `.kpi__sub` 13/18 muted. |

### Buttons (the only four)
| Class | Use | Rule |
|---|---|---|
| `.btn` | Primary: one per view | `min-height:44px; padding:0 20px; border-radius:8px; border:2px solid var(--c-brand); background:var(--c-brand); color:#fff; font:700 15px var(--f-ui)`; hover `--c-brand-hover` |
| `.btn--secondary` | Second actions, Cancel/Keep, Back, month nav | surface background, brand text and border; hover `--c-sunken` |
| `.btn--danger` | Final destructive confirm (Yes delete, Delete all my data) | `--c-loss` fill and border, white text; hover `--c-loss-hover` |
| `.btn--danger-outline` | Entry point to a destructive flow (Delete everything..., Delete slip, Delete expense in a row) | white fill, `--c-loss` text and 2 px border |
| `.btn--link` | Tertiary low-emphasis (Skip for now, Cancel and delete file, No thanks) | transparent, no border, brand text, `padding:0 12px`, underline on hover, still 44 px high |
| modifiers | `.btn--sm`: 36 px on laptop, **44 px at <=719 px** (this includes `a` and `button`). `.btn--block`: `width:100%` (replaces `style="width:100%"` x8). `.btn[disabled], .btn[aria-disabled=true]`: sunken fill, `--c-disabled` text, no opacity trick. Never use `.ghost`, `.danger-o`, `.danger-t`, `.active`, `.secondary` unprefixed names after migration; the segmented control uses `.seg` with `aria-pressed`. |
| `.btn-row` | `display:flex; gap:12px; flex-wrap:wrap; align-items:center`; phone: buttons `flex:1 1 auto`. Order: primary first, then secondary, then link. A row never contains two filled buttons. |
| Row actions in lists (Edit, Delete) | `.btn--secondary.btn--sm` and `.btn--danger-outline.btn--sm`: shape differs, not only colour (fixes colour-only Delete) |
| Inline link | `a{color:var(--c-brand); font-weight:700; text-underline-offset:3px}`; inline links in running text get `padding:0`; stand-alone links get `.lnk{display:inline-block; padding:10px 0}` for a 44 px target |

### Forms
| Class | Rule |
|---|---|
| `.field` | `margin-bottom:20px`; `label` 15/700 block `margin-bottom:6px`; `.hint` 14/20 muted `margin-top:6px`; `.err` as prototype (icon + 14/20 700 `--c-loss`) |
| `.input` | as prototype: `min-height:48px; padding:10px 14px; border:1.5px solid var(--c-line-strong); radius 8; font:500 16px var(--f-ui)`; `.input--num` Plex Mono; `[aria-invalid=true]` 2 px loss border + `--c-input-invalid-bg`. Applies to `input`, `select` (use `select.input` arrow rule from prototype), `textarea`, `input[type=date]`. Add `select option{font-family:var(--f-ui)}`. |
| `.input--sm` | table-cell select: 36 px laptop, 44 px phone (replaces `.sel`) |
| `.affix` | prototype rule (rupee prefix) |
| `.row2` | 2 columns at >= 720 and only when the container is >= 560 px; inside a card narrower than 560 use 1 column (`.row2` on expenses add form becomes single column) |
| `.check` | 24 px control, `accent-color:var(--c-brand)`, label 600, row min-height 44 px. Radios use the same `.check` (`.check--radio`) inside `fieldset.choice` |
| `fieldset.choice` | `border:0; padding:0; margin:0 0 20px`; `legend` styled like `.field label`; options stacked with 12 px gap; no default grey frame (fixes Imports) |
| `.drop` | as the built `onboarding.css` drop zone; reused for statement upload on Imports, with `.chip` |
| `.pwd` | prototype; button 44 px |

### Alerts (`.alert`, replaces `.callout`)
Markup: `<div class="alert alert--{error|warn|info|success}" role="alert|status"><svg…/><div><b>Title</b>Text</div></div>`. Rule: `display:flex; gap:12px; padding:14px 16px; border:1px solid; border-radius:8px; font-size:15px/22px`. Colours: error `--c-loss-bg` + `--c-loss-line`, icon `--c-loss`; warn `--c-warn-bg` + `--c-warn-line`; info `--c-info-bg` + `--c-info-line`; success `--c-gain-bg` + `--c-gain-line`. Text always ink. **Every alert has an icon** (including Django `messages`; map `level_tag`: success to success, warning to warn, error to error, else info) so colour is never the only signal. `role="alert"` only for errors; `role="status"` otherwise. Spacing comes from the parent grid, not `margin`. Remove `.nomargin`, `.err-c`, `.msgs` spacing hacks.

### Tables (`.table`, replaces `.tbl`, `.tpl-table`, `.hold`, `.counts`)
- Wrapper `.table-wrap{overflow-x:auto}` (replaces `.scroll`). Table: `.table{width:100%; border-collapse:collapse; font-size:14px}`.
- `th`: 12/16, 700, uppercase, `letter-spacing:.06em`, muted, `padding:8px 10px`, bottom border `1.5px solid var(--c-line-strong)`. `td`: `padding:0 10px; height:40px; border-bottom:1px solid var(--c-line)`. `.table .r` right aligned Plex Mono tabular 14 px, `white-space:nowrap`. Names `.nm` weight 700, wrap (`overflow-wrap:anywhere`), never ellipsis. `tfoot td` 700, canvas fill, 1.5 px top border.
- Row states: `tr.is-bad td` loss-bg, `tr.is-dupe td` warn-bg (state also carries a text/icon cell, never fill alone), hover `#F8FAFC` (token `--c-hover`).
- `.table--stack` (phone <= 719): rows become CSS grids per the prototype `.stack-m` and the `.hold` block (name full width, line 2 gain/loss and %, value right; columns tagged `hide-m` dropped). This is a hard requirement for dashboard and investments holdings (fixes the cut-off columns) and for imports review, mapping and template columns. Keep `role` attributes on table parts.
- Stat tiles in import review (`.counts`) become `.kpi` cards inside `.grid--kpi` (`grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px`).
- Gain/loss cell: `.gl.gain|.gl.loss|.gl.flat` = triangle glyph + word "Gain"/"Loss" (Manrope 12 px caps) + signed amount (Plex Mono). Use "Gain"/"Loss" everywhere including holdings review (replace "Profit").

### Lists and detail lists
- `.list`: prototype (`li{display:flex; gap:12px; align-items:center; padding:14px 0; border-bottom:1px solid var(--c-line)}`, last without border, `.grow{flex:1;min-width:0}`). Use for step 2 hub, confirmed imports, expense rows (`.list--rows`), file lists. No bare default-bullet `ul` for data.
- **`.detail-list`** (replaces `.kv` and the raw `dl`): `dl.detail-list{display:grid; grid-template-columns:160px minmax(0,1fr); gap:12px 16px; margin:0}`; `dt{color:var(--c-muted); font-weight:600}`; `dd{margin:0; font-weight:700; overflow-wrap:anywhere}`; figures in `dd.num`. Phone: 1 column, `dt` as micro label, 4 px under it. A row with actions: `dd .detail-actions{display:flex; flex-wrap:wrap; gap:8px 16px; align-items:center}` holding the link (`.btn--secondary.btn--sm` or link) and the `Delete slip` `.btn--danger-outline.btn--sm`. The inline `form.inline` becomes `.detail-actions form{margin:0}`.

### Empty state (`.empty-state`, replaces `.empty`, `.dash-empty`, `.exp-empty`, `_inv_empty`)
Always **inside a full-width `.card`** (so card edges line up with neighbours): `<section class="card"><div class="empty-state">…</div></section>`. `.empty-state{text-align:center; padding:32px 16px; max-width:560px; margin:0 auto}`; contents: 48 px outline icon (`display:block; margin:0 auto 16px`), `h2`, `p.muted` (`margin:8px 0 20px`), optional `ol.steps` (numbered 28 px circles from prototype), `.btn-row` centred with a primary and a secondary. Dashboard "no data this month", Expenses with no rows, Investments with no holdings and Imports "none yet" all use it. Where the whole page is empty (day one) the single card is still full width; the 560 px limit applies to the content only.

### Page wrappers and chrome
- Shell unchanged (sidebar 232/72, topbar and tab bar on phone). `base.html`: `<main id="main" class="page {% block page_class %}{% endblock %}">`. Flat shell (consent, onboarding) keeps the topbar and uses `.page--narrow`. `base_auth.html`: `<main class="auth-form">` (no `.page`).
- **Add `404.html` and `500.html`** extending `base.html` when signed in, or a minimal shell when not, built from `.page--narrow`, `.card`, `.empty-state`, and a primary `.btn` ("Back to dashboard"). **Rebuild `413.html`** the same way, loading the one stylesheet. (Dev settings keep the debug page; the templates apply when `DEBUG=False`.)
- Dialog: `dialog{border:0; border-radius:12px; padding:28px; max-width:520px; width:calc(100% - 32px); box-shadow:var(--shadow-float); color:var(--c-ink)}` with `::backdrop{background:var(--c-scrim)}`. Same markup as the confirm page card (`.card.card--danger` on the page version). Delete-all page gets `.page-head` + `h1`.
- Stepper (`.stepper`): shared by onboarding, import (4 steps) and holdings (3 steps); same spacing and `margin-bottom:24px`; place directly under `.page-head`.
- Money: one rule, in a single template filter policy: amounts of transactions, holdings, KPIs use `inr2`; profile salary and CTC (annual inputs) use `inr`. Document it in `tokens.md`, apply on holdings review and mapping.

### Hit areas and focus (acceptance for the shared sheet)
Global `:focus-visible{outline:3px solid var(--c-focus); outline-offset:2px}`; on `.side`, `.topbar`, `.tabbar`, `.card--hero` white. `.input:focus-visible` as prototype. Radios, checkboxes, file input and date input get the same ring (no UA default). At <=719 px every `a`, `button`, `input`, `select` that is interactive is >= 44 px high (links through `.lnk` padding or `min-height:44px; display:inline-flex; align-items:center`).

## Fix order (suggested)
1. Create `app.css`, switch all templates to it, delete the per-app CSS (fixes root causes 1, 2, 3, 5).
2. Account page (`.detail-list`, `.btn--danger-outline`, `.grid`), Dashboard empty and holdings phone layout, Investments gap.
3. Imports (choice fieldset, `.drop`, `.table`, `.alert`), Step 2 copy and live buttons, consent head.
4. 404, 500, 413, delete-all page, dialog.
5. Replace inline styles and the 8 legacy button/alert class names; run a grep test that fails on `style="margin` and on retired class names.

## Open questions for the Owner
1. Step 2 still says "Available in a later update" for features that now work. Should it link to real upload and expense actions, or should step 2 be removed in favour of the dashboard empty state? (Default: make the buttons live.)
2. Money format: whole rupees for salary, CTC and holdings review but 2 decimals for transactions and dashboard. Confirm this rule or choose 2 decimals everywhere. (Default: the rule in the spec.)
3. Gain/loss wording: "Gain/Loss" everywhere (tokens) instead of "Profit" on the holdings review. (Default: Gain/Loss.)
4. Should the 404 and 500 pages show the sidebar for signed-in users? (Default: yes.)
