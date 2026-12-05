# Design tokens: Harbour Signal (blend)

Direction: Harbour shell (labelled left sidebar on laptop, bottom tab bar on phone, Net savings hero, 12 px cards on pale canvas, donut + legend, hatched spending bars, roomy phone layout) with Signal data styling (sparkline KPI, bullet trend bars with "saved" label, tight holdings rows, IBM Plex Mono for figures only). Light theme now; every colour is a role variable in `prototype/styles.css :root`, so a dark theme is a second set of values, not a rewrite.
Contrast ratios below were computed with the WCAG 2.1 relative-luminance formula (script run 2026-11-30). "Not measured" is stated where true.

## Colour roles
| Role (CSS var) | Hex | Use | Contrast |
|---|---|---|---|
| canvas `--c-canvas` | #F4F6F8 | Page background | ink on it 15.33 |
| surface `--c-surface` | #FFFFFF | Cards, inputs | ink 16.61 |
| sunken `--c-sunken` | #E9EEF4 | Disabled fill, chips, hover | muted on it 5.96 |
| ink `--c-ink` | #0F1F33 | Body text, headings | 16.61 on white |
| muted `--c-muted` | #4B5B6E | Secondary text, micro labels (min 12 px) | 6.95 white, 6.42 canvas |
| line `--c-line` | #D5DCE4 | Card borders, row dividers (decorative only) | 1.38, not relied on |
| line-strong `--c-line-strong` | #7A8797 | Input, select, button-outline borders | 3.66 on white (needs 3) |
| brand/action `--c-brand` | #1F3A5F | Sidebar, phone top bar, hero, primary button, links | white on it 11.48 |
| on-brand-muted | #C9D5EE | Inactive nav, hero sub-text on navy | 7.78 on navy |
| focus `--c-focus` | #2B50AA | Focus ring (white ring on navy surfaces) | 7.42 white, 6.85 canvas; white on navy 11.48 |
| gain `--c-gain` | #17703D | Positive text/icon | 6.14 white, 5.67 canvas, 5.49 on gain-bg |
| gain-bg | #EAF5EE | Profit pill, success callout | |
| loss `--c-loss` | #B42318 | Negative text, errors, danger button | 6.57 white, 6.07 canvas, 5.70 on loss-bg, 6.40 on invalid field bg; white on it 6.57 |
| loss-bg | #FCEBE9 | Error callout, bad-row tint | |
| warn ink `--c-warn` | #8A4A05 | Warning text/icon on tint | 6.00 on warn-bg, 6.86 white |
| warn-bg | #FBEEDC | Warning callout, duplicate-row tint | ink on it 14.53 |
| info `--c-info` | #2B50AA | Info callout icon/text | 6.38 on info-bg #E9EEF9 |
| chart 1-6 | #1F3A5F #2F6DA3 #B45F06 #0B6E5F #6B4E9B #5F6B7A | Donut slices, sparkline | 11.48, 5.47, 4.58, 6.16, 6.59, 5.43 vs white (need 3 for graphics) |
| chart track | #E9EEF4 + 1 px #B6C0CC outline | Bullet bar "earned" track | outline 1.84, decorative; value is also in text |
| disabled text | #6B7787 on sunken | Disabled button | 3.90 (disabled controls are exempt) |

Semantic rule: profit and loss are never colour alone. Loss = minus sign + down triangle + VISIBLE word "Loss" (12 px caps, in the same line as the figure) ; profit = plus + up triangle + visible "Profit". Deltas such as "less than October" carry the triangle and the word "less"/"more", not Profit/Loss. Amber is warning only, never "loss".
Adjacent donut slices (navy vs blue is 2.1) are separated by white gaps and every slice has a legend row with amount and percent, so no slice depends on colour alone. Not measured: dark-theme values.

## Typography
| Role | Font | Size / line | Weight |
|---|---|---|---|
| UI, headings, labels | Manrope (fallback system-ui) | | 500 body, 700 labels, 800 titles |
| Figures only | IBM Plex Mono, `tabular-nums` | | 500-600 |
| Display figure (hero) | Plex Mono | 52/56 laptop, 40/46 phone | 600 |
| H1 | Manrope | 28/34 (24/30 phone) | 800 |
| H2 | Manrope | 20/28 | 700 |
| H3 | Manrope | 16/24 | 700 |
| Body | Manrope | 16/24 | 500 |
| Small | Manrope | 14/20 | 500-600 |
| Micro label | Manrope uppercase, +0.07em | 12/16 | 700 |
| KPI value | Plex Mono | 26/32 (20/26 phone) | 600 |
| Table figures | Plex Mono | 14 | 500 |
Rule: Plex Mono is used for numbers (money, units, dates in tables) and never for sentences. Money format `₹1,23,456` (Indian grouping), dates dd/mm/yyyy. Money policy (2026-12-03): amounts of transactions, holdings and KPIs use the `inr2` filter (always 2 decimals, `₹1,899.50`, `₹40,000.00`); the profile's annual inputs (monthly salary, CTC) use `inr` (whole rupees unless paise were typed, `₹85,000`). Fonts load from Google Fonts in the prototype only; production must self-host (privacy: no third-party requests).

## Spacing, radius, elevation, motion, breakpoints
- Spacing (4 px base): 4, 8, 12, 16, 24, 32, 48, 64. Card padding 24 (20 phone). Grid gap 16. Page max width 1200, form pages 720-880.
- Radius: card 12 (fixed by Owner), control 8, pill 999. No other radii.
- Elevation: cards are flat (1 px border, no shadow). One shadow only, for floating layers (dialog, toast, prototype menu): `0 8px 24px rgba(15,31,51,.16)`.
- Motion: skeleton shimmer 1.4 s; no other animation. `prefers-reduced-motion` removes all. No count-up numbers.
- Breakpoints: phone <= 719 (bottom tab bar, single column, tables become 2-line rows, secondary columns hidden), tablet 720-1023 (single-column dashboard, sidebar forced to icon-only 72 px), laptop >= 1024 (12-column dashboard).
- Targets: buttons, inputs, nav, tab items >= 44 px. On phone ALL buttons incl. small ones, the segmented control, Sign out, brand link and the "See SIPs" link are >= 44 px (checked by script, 0 under 44). On laptop small buttons stay 36 px and the segmented control 40 px (known tradeoff, spaced 8 px apart).

## Chart rules
1. One chart style per dataset. Category split = donut + legend only. Month-over-month earnings vs spending = bullet bars only (track = earned, hatched fill = spent, text label "saved ₹X"). Sparkline = spending by week inside the selected month only (a different dataset from the monthly bullets). Investments = table, no chart in MVP.
2. Every chart has a text equivalent: `role="img"` with an aria-label summary, plus visible numbers (legend values, "saved" labels, table).
3. Encoding is never colour alone: hatch pattern for spent, outline on the track, labels on every slice row.
4. Spent uses navy hatch, never red; red is reserved for loss/error.
5. Sparklines have no axis; the last point has a dot; the label states the unit ("By week").
6. Never show zero as a fact: no-data months show an empty state, not empty bars.
7. Net savings and investment profit/loss are separate and never summed (RQ-6); the dashboard says so in a footnote.

## Focus and states
Focus ring: 3 px #2B50AA, 2 px offset, on every interactive element (white on navy). Invalid field: 2 px loss border + icon + message linked by `aria-describedby`; error summary with `role=alert` and links to fields. Disabled continue buttons use `aria-disabled` and still explain what is missing.

## Sidebar navigation (laptop and tablet) - Owner decision
- Items, in order: Dashboard, Expenses, Investments, Imports (upload; route `#/import/bank`), Account. Each = 22 px icon + 15/700 text label. Footer group: signed-in email (ellipsised, `title` shows full), Sign out, Collapse sidebar.
- Expanded 232 px, collapsed 72 px (icons only). Below 1024 px it is always collapsed and the collapse button is hidden. The collapse choice is kept while the prototype runs; collapsing does not re-render, so focus stays on the button.
- Collapsed: labels stay in the DOM as visually hidden text (accessible name unchanged) and each link has a `title` tooltip. Toggle has `aria-expanded` and a label that flips between "Collapse sidebar" and "Expand sidebar".
- Item height 44 px. Hover: white 10% overlay. Active (`aria-current="page"`): white 16% fill plus a 4 px white bar at the left edge (shape + fill, not colour alone). Focus: 3 px white ring, inset (white on navy 11.48:1).
- Sticky, full height, scrolls on its own if the window is short. Sign out and Collapse sit under the nav list (not pinned to the bottom) so they are visible at 800 px height with the prototype strip above.
- Phone (<= 719): sidebar hidden; slim top bar (brand + Sign out, 44 px target) and a fixed bottom tab bar of 5 tabs (same five items, 11.5 px labels). Pre-dashboard flat pages (consent, step 1, step 2 hub) keep the plain top bar without nav.

## Large numbers and long text (stress rules, shown in screens 28, 29, 32 at 390 px)
| Thing | Rule |
|---|---|
| Money figures | Never truncated, never ellipsised, never wrapped mid-number. Font steps down by formatted length (incl. sign and rupee symbol): 1-10 chars normal; 11-12 chars `l1`; 13+ chars `l2`. Hero 52 / 44 / 36 px (laptop), 40 / 34 / 28 px (phone). KPI value 26 / 22 / 18 px (laptop), 20 / 17 / 15 px (phone). Last resort: `overflow-wrap:anywhere` on the hero figure. |
| Profit/loss KPI value | Triangle + word + amount may wrap onto 2 lines (word first); the amount never splits. 20 px, 17 px at 11+ chars, 14 px on phone. |
| Donut centre | SVG text size by length: <=9 chars 4.2, 10-11 chars 3.4, 12+ chars 2.7 (stays inside the hole). |
| Trend rows | Saved figure never wraps (`nowrap`, column is `auto`); the track shrinks (min 40 px). Earned/spent text under the track is visible on laptop only; it wraps. |
| Fund, stock, expense names | Wrap in full (`overflow-wrap:anywhere`), never truncated, no line clamp: a name is identity, so cutting it hides information. 60 characters take 2 lines at 390 px. |
| File names (chips) | Single line, ellipsis at the end, full name in `title`. |
| Signed-in email in sidebar | Single line, ellipsis, full in `title`. |
| Phone holdings row | Line 1 name (full width, wraps). Line 2 left: triangle, word, amount, then % ; line 2 right: "VALUE" label + value. Invested column omitted on phone (shown on laptop). |
| Table semantics | Phone rows are CSS grids, so `role` attributes are set on table parts to keep them readable as tables. |

## Negative and loss states
- Net savings below 0: hero shows a true minus ("-" U+2212) figure, a white pill "Overspent" with the down triangle (loss red on white 6.57:1) and the sentence "You spent more than you earned". The delta line says "less than <previous month>" with a triangle. Meter: empty (0 width) with a hatched track and aria-label "You kept nothing: spending was N percent above earnings"; text line says "Kept -7.4% of earnings".
- Trend row for a deficit month: fill clamps to 100% of the track with a 4 px red end cap, the key explains it, the right-hand text reads "overspent" in loss red with a triangle and a minus figure.
- Investment loss: hero/KPI value reads "triangle LOSS -Rs.X" with the % line below. Never summed with net savings.

## Trend track contrast
Track outline `--ch-track-edge` #7A8797 (computed 3.66:1 on white, 3.14:1 against the track fill #E9EEF4). Both meet 3:1 for non-text UI (WCAG 1.4.11). Fill is hatched navy with a navy outline.

## Prototype controls (prototype only, not product)
An in-flow strip at the very top of the page (`position:relative`, never fixed). Opening it pushes the page down; it cannot cover content. Offers sign-in jumps, dashboard states, and three data scenarios: deficit month + investment loss, stress (crore values, 60-char name), back to normal.
