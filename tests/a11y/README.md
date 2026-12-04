# Accessibility checks (T-061)

Local only. Needs the stack up (`docker compose up -d`), and `.tools/` with puppeteer and
axe-core 4.10.2 (`npm install --prefix .tools axe-core@4.10.2`; `.tools/` is git-ignored).

```
PUPPETEER_CACHE_DIR=.tools/browsers NODE_PATH=.tools/node_modules node tests/a11y/run_axe.js
```

What it does
- Creates a throwaway user `a11y-<timestamp>@example.test`. The verify link is read from
  mailpit's API with `fetch` inside a browser page (no host curl).
- Walks onboarding, imports (bank, SIP, stock) and every main screen; runs axe (WCAG 2.0/2.1 A and AA
  plus best-practice) at 1280 and 390 wide, including the delete-all dialog and the 413 page.
- Keyboard-only walks (Tab until focus wraps or leaves): count of stops vs focusable elements,
  visible focus ring, no trap; delete-all dialog: focus stays inside, Escape and "Keep my data"
  return focus to the trigger.
- Checks every loss element has a word and a minus sign, not only colour.
- Deletes the user through the app's delete-all.

Output goes to `docs/qa/a11y/`: `axe-<screen>-<width>.json`, `summary.json`, `keyboard.json`,
`loss-not-colour-only.json`.

Limits: axe finds roughly a third of WCAG problems; screen-reader behaviour and zoom/reflow beyond
390 px are not checked here. Axe "incomplete" items (usually contrast on gradients or overlaps) are listed
in each JSON and need a human look.
