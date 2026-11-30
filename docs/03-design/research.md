# Design research (Phase 1, small and targeted)

Date: 2026-11-30. Fetch tool returns page text only (no CSS or images), so visual claims below come from copy and asset names and are marked "inferred". Nothing here is a pixel-level study.

## Needs extracted from docs
- Users: salaried Indian adults (Asha 28, SIPs and stocks; Rahul 35, many accounts, spending by category). Phone and laptop, server-rendered Django + HTMX, Chart.js optional.
- Tasks: 2-step onboarding with uploads, map columns, preview and confirm import, manual expense, read dashboard (earnings, spending, investments, two separate figures: investment P/L and net savings), delete all data.
- Constraints: WCAG 2.1 AA, loss never by colour alone, INR with lakh/crore grouping (1,00,000), dd/mm/yyyy, account numbers masked to last 4, privacy-first tone.

## References actually opened
| # | URL | Opened | Good | Avoid | Borrow (principle) |
|---|---|---|---|---|---|
| 1 | https://www.indmoney.com/ | Yes (text only) | India-native framing: "Cr+", "L+", net worth, family view | No visible portfolio figures to study | Use Indian units and grouping as first-class, not an afterthought |
| 2 | https://groww.in/ | Yes (text only) | Rs. amounts, explicit "Top Gainers/Losers" labels, P&L wording | Very large link-heavy nav; hundreds of links; gain/loss colour cannot be confirmed | Name gain/loss in words; keep nav tiny |
| 3 | https://zerodha.com/varsity/ | Yes (text only) | Plain, educational, "no signup, no pay-wall, no ads" tone; short blocks | Palette not determinable | Calm, non-salesy copy as a trust signal |
| 4 | https://www.copilot.money/ | Yes (inferred) | One idea per block; minimal line charts with light gridlines; short sentence-case headlines | Emoji as category icons (banned by our brief); glow halos | Quiet charts, few gridlines |
| 5 | https://www.ynab.com/ | Yes (inferred) | Warm, reassuring, non-shaming tone ("Being bad at money isn't a character flaw") | Playful illustration may feel unserious for loss figures | Human tone in empty/error states |
| 6 | https://www.monarch.com/ (monarchmoney.com redirects here) | Yes (inferred) | Clear feature split: Net Worth, Transactions, Recurring, Reports | Page gave no styling detail | Keep a few named sections, not a widget wall |
| 7 | https://design-system.service.gov.uk/components/error-summary/ | Yes | Error summary at top, focus moved to it, each item links to field, "Error:" in page title, same wording inline | Plain look is not our visual goal | Adopt the pattern verbatim in principle for upload and age validation |
| 8 | https://www.w3.org/WAI/WCAG21/Understanding/use-of-color.html | Yes | SC 1.4.1: colour not the only cue; pair with text, icon, shape, pattern | n/a | Loss = minus sign + word "Loss" + down glyph + hatched bar, plus colour |
| 9 | https://fonts.google.com/specimen/Fraunces | Opened, no useful detail returned | Name/source only | Cannot confirm licence from the page; treat Fraunces licence as unverified (it is on Google Fonts, normally OFL) | Candidate display face; self-host, no CDN |

Not opened: https://www.getmonarchmoney.com/ (DNS failure), https://www.wealthica.com/ (empty content), https://mint.intuit.com/ (redirect not followed). Dribbble, Behance, Mobbin, Awwwards, Pinterest, Land-book were not opened in this phase; no shot from them is cited. Marked unverified.

## Competitors and user complaints (from one search)
Source: web search results only; mostly vendor blogs, so weak evidence. Links: https://getfinny.app/blog/sms-expense-tracking-app, https://www.teamblind.com/post/best-free-expense-tracker-app-kqt0fxjh, https://getfinny.app/blog/best-expense-tracker-apps-india-2026 (search snippets, pages themselves not opened, unverified).
- Privacy worry about SMS-reading trackers (Walnut, Money View named in snippets); a Blind thread asks for a tracker without broad permissions or bank logins. Our upload-only model is an advantage; say it plainly in the UI.
- Ads and upsell of credit products in free apps (Money Manager ads; Money View credit push). Our UI: no ads, no product pushes.
- Walnut accuracy complaint (snippet). Our UI: always preview before import.
- No independent review data on prevalence found.

## Takeaways for design
1. Money figures are the hero; everything else is quiet.
2. Never colour-only for loss (WCAG 1.4.1); also use a word and a glyph.
3. Indian grouping and dd/mm/yyyy visible in every sample.
4. Trust cues: "files deleted after import", masked accounts, no ads.
5. Error pattern: summary + inline + focus move.
6. Fonts must be self-hosted (privacy: no third-party requests).

## Round 2 addendum (minimal professional finance UI), 2026-11-30
Method limit: WebFetch returns page text only (no CSS or screenshots), so visual claims below are inference from copy and structure, not observed pixels. Treat all as weak evidence. Dribbble, Behance, Mobbin, Awwwards, Pinterest, Land-book not opened; no shot cited.

| # | URL | Opened | Finding | Borrow (principle) |
|---|---|---|---|---|
| 10 | https://docs.stripe.com/dashboard/basics | Yes | Home = analytics and charts plus notifications; user-customisable widgets; keyboard shortcuts; sidebar with a short primary group | Small primary nav; Home is charts first; widgets stay optional (Direction C) |
| 11 | https://www.notion.com/ | Yes (text only) | Mostly neutral, colour used sparingly, generous vertical space, simple blocks (inferred) | Neutral page, accent as exception (Direction A) |
| 12 | https://linear.app/ | Yes (text only) | Restrained base, colour reserved for status labels, dense product views vs sparse marketing (inferred) | Colour = meaning, not decoration (all) |
| 13 | https://mercury.com/ | Yes (text only) | Copy implies one consolidated overview ("snapshot" of money in and out), card-centric | One hero number plus supporting cards (Direction B) |

Not usable: https://demo.mercury.com/dashboard (returned only a title), https://m3.material.io/styles/color/roles (title only). Dark-mode guidance therefore comes from our own approach: all colours as role tokens (bg, surface, text, muted, line, accent, pos, neg), never hard-coded in components; all three showcase pages already use such CSS variables.

Round 2 takeaways: (1) Owner wants "bank or Notion" calm, so no ornament, no serif. (2) Show real charts and full layout; swatches are not a design. (3) Colour is reserved for meaning; gain/loss always carry sign, glyph and word. (4) Variants differ on accent strategy, density and surface style, not on mood gimmicks.
