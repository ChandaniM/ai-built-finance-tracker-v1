# Design directions, round 2 (minimal professional, light theme)

Owner brief: white, lots of space, very simple (modern bank or Notion); light theme for MVP, dark mode possible later. Showcase: `docs/showcase/directions-v2.html` (index) with `direction-1.html`, `direction-2.html`, `direction-3.html`, each laptop plus phone, same fictional INR data. All colours are CSS role variables so a dark set can be added later without touching components.

| | 1 Paper | 2 Harbour | 3 Signal |
|---|---|---|---|
| Concept | Calm document: no boxes, hairline rules, white space does the grouping. | Friendly neobank: pale canvas, white cards, one big Net savings hero. | Compact analytics console: small type, dense table, sparklines. |
| Accent strategy | One teal, only on the single biggest category bar and focus | Navy brand, blue family plus amber for second series | Single blue ramp; data carries colour |
| Density | Airy (row 14 px, KPI strip) | Medium (cards, 16 px radius) | Compact (row 8 px, 13 px text) |
| Nav | Left sidebar | Top bar, pill active state (Owner later changed the chosen blend to a labelled left sidebar) | Slim dark icon rail |
| Charts | Line chart (solid vs dashed), ranked bars | Donut with legend, grouped bars (hatched spending) | Stacked share bar, bullet bars with "saved" label |
| Type | Geist (numbers with tabular figures) | Manrope | IBM Plex Sans and IBM Plex Mono for figures |

## 1 Paper
- Concept: The dashboard reads like a well-set page; structure comes from rules and space, never boxes.
- Palette: bg #FFFFFF; subtle #F7F6F3 (sidebar); text #1A1A1A; muted #5F5E5B; lines #ECEAE5/#D9D7D0; accent teal #0B6E5F; gain #1B7A43; loss #B3261E; neutral bars #77756F. Warm greys avoid a cold bank feel; green-teal accent is distinct from the gain green by being used only for brand and focus.
- Type: Geist 400/500/600.
- Fits: the Owner's Notion reference; least visual noise for a first-time salaried user.
- Risk: very quiet; may feel generic. Fewer cues for scanning a long holdings list.

## 2 Harbour
- Concept: Net savings (the user's real question) is the hero; everything else sits in tidy white cards.
- Palette: canvas #F4F6F8; card #FFFFFF; text #0F1F33; muted #4B5B6E; navy #1F3A5F; blue #2F6DA3; amber #B45F06; gain #17703D; loss #B42318. Navy signals trust (bank); amber gives a second series that survives colour-blindness better than green/red.
- Type: Manrope 400-800.
- Fits: matches "modern bank"; cards map to the five required KPIs; most phone-friendly.
- Risk: closest to common fintech look; cards plus borders add weight; donut is harder to compare than bars.

## 3 Signal
- Concept: Everything visible at once, for the user who checks numbers often.
- Palette: canvas #F6F7F9; panel #FFFFFF; ink #111827; muted #5B6472; blue #2B50AA with tint ramp; gain #0E7A3D; loss #B42318; rail #111827.
- Type: IBM Plex Sans with IBM Plex Mono for all figures (aligned digits).
- Fits: investments table and 6-month trend suit a dense view; sparklines show direction without a chart page.
- Risk: densest, least "lots of space"; small text (12.5-13 px) needs care for readability; mono digits look technical.

## Recommendation
Harbour for general appeal, or Paper if the Owner values calm above all. Owner chooses.

## Accessibility (computed with WCAG relative luminance script, 2026-11-30)
Text on its background: Paper text 17.4, muted 6.48, accent 6.16, gain 5.37, loss 6.54, neutral bar 4.61. Harbour text 16.61, muted 6.95 (on canvas 6.42), white on navy 11.48, gain 6.14, loss 6.57, amber 4.58. Signal text 17.74, muted 5.98 (canvas 5.58), accent 7.42, gain 5.43, loss 6.57. Harbour donut segment colours were checked and chosen at >=3.8 against white. Not measured: the light tint ramp in Signal's stacked bar (decorative; list below gives values), focus ring colours, disabled next-month button, mobile tab bar text on dark rail (#B8C0CC on #111827, not measured). Loss is never colour alone: sign, triangle glyph and word "Loss". Charts have text labels, aria-label summaries, and non-colour encodings (dash/marker, hatch, width).

## Owner feedback on round 2
Paper (1) not preferred. Harbour (2) and Signal (3) liked. A mix is possible:
- From Harbour: Net savings hero card, (changed by Owner after review: labelled left sidebar on laptop, collapsible to icons; phone keeps bottom tab bar), rounded white cards on pale canvas, donut with legend, hatched spending bars, roomy phone layout, Manrope for headings and labels.
- From Signal: 5-up KPI strip with sparklines, bullet-style trend bars with "saved this month" labels, tabular IBM Plex Mono figures in the holdings table and KPI values, 8-12 px tighter table rows, uppercase micro-labels.
- Suggested blend ("Harbour Signal"): Harbour shell and hero, Signal's table and trend chart, one font family for UI (Manrope) plus Plex Mono for figures only, 12 px card radius. Watch-outs: do not stack two chart styles for the same data; keep Harbour's spacing on phone.

## Round 1 (rejected)
Khata (ledger, serif), Haldi (warm poster) and Graphite (dark/serif) were rejected by the Owner as too plain, old-fashioned and not real dashboards. Lesson: no serif, no ledger style, show full dashboards. Old showcase: docs/showcase/directions.html (kept, superseded).

## Open Questions
1. Which direction (default: Harbour, with Paper's generous spacing)?
2. Is "Good evening" greeting by time of day OK? (default yes)
3. Show an "All time" toggle only for investments (default yes, per FR-25)?


## Update after design review
Owner decision: the chosen Harbour x Signal blend now uses a LABELLED LEFT SIDEBAR on laptop (icon + text, collapsible to icons, visible focus and active state); phone keeps the bottom tab bar. Every loss and gain row shows the word "Loss"/"Gain" visibly, as this document always said.
