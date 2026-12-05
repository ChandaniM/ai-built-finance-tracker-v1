'use strict';
// Stage 6: measure clipped tables and rendered chart text size at 390 (and 1280 for comparison).
const C = require('./common');
(async () => {
  const browser = await C.lib.launch();
  for (const w of [390, 1280]) {
    const run = await C.session(browser, 'userA', w);
    for (const p of ['/dashboard/?month=2026-11', '/dashboard/rows/?kind=spending&month=2026-11', '/dashboard/rows/?kind=net&month=2026-11']) {
      await run.go(p, p);
      const r = await run.page.evaluate(() => ({
        wraps: [...document.querySelectorAll('.table-wrap')].map((t) => ({ sw: t.scrollWidth, cw: t.clientWidth, tab: t.getAttribute('tabindex'), cap: (t.querySelector('caption') || {}).textContent?.slice(0, 40) })),
        chartTickPx: [...document.querySelectorAll('svg.chart')].map((s) => { const t = s.querySelector('text'); const k = s.getBoundingClientRect().width / s.viewBox.baseVal.width; return { scale: +k.toFixed(2), px: t ? +(parseFloat(getComputedStyle(t).fontSize) * k).toFixed(1) : null }; }),
        lastColVisible: [...document.querySelectorAll('.table-wrap th:last-child, .table-wrap td:last-child')].slice(0, 1).map((c) => c.getBoundingClientRect().right <= innerWidth),
      }));
      console.log(`@${w} ${p}`, JSON.stringify(r));
    }
    await run.close();
  }
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
