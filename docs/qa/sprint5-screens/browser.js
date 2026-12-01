// QA S5 browser run. NODE_PATH=.tools/node_modules PUPPETEER_CACHE_DIR=.tools/browsers node this.js
const p = require('puppeteer');
const OUT = '/Users/chandanim/Development/Claude/finance-tracker/docs/qa/sprint5-screens/';
const BASE = 'http://localhost:8000';
const PW = 'qa-s5-correct-horse-battery';
const wait = ms => new Promise(r => setTimeout(r, ms));

async function login(pg, email) {
  await pg.goto(BASE + '/accounts/login/', { waitUntil: 'networkidle0' });
  await pg.type('#email', email);
  await pg.type('#password', PW);
  await Promise.all([pg.waitForNavigation({ waitUntil: 'networkidle0' }), pg.keyboard.press('Enter')]);
}
const text = pg => pg.evaluate(() => document.querySelector('main') ? document.querySelector('main').innerText : document.body.innerText);

(async () => {
  const b = await p.launch({ headless: true });
  for (const [vn, W, H] of [['1280', 1280, 800], ['390', 390, 844]]) {
    const pg = await (await b.createBrowserContext()).newPage();
    await pg.setViewport({ width: W, height: H });
    await login(pg, 'qa.s5.main@example.com');
    console.log('== viewport', vn, 'after login url', pg.url());
    for (const [label, q] of [['default', '/'], ['2026-12', '/dashboard/?month=2026-12'], ['2026-11', '/dashboard/?month=2026-11'],
      ['2026-10', '/dashboard/?month=2026-10'], ['2026-09-nodata', '/dashboard/?month=2026-09'], ['future', '/dashboard/?month=2030-01'], ['garbage', '/dashboard/?month=abc']]) {
      await pg.goto(BASE + q, { waitUntil: 'networkidle0' });
      const t = await text(pg);
      const over = await pg.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      console.log('--', label, 'overflowX=', over);
      console.log(t.replace(/\n+/g, ' | ').slice(0, 1400));
      await pg.screenshot({ path: `${OUT}main-${label}-${vn}.png`, fullPage: true });
    }
    // keyboard: tab through the Nov page, record focus visibility
    await pg.goto(BASE + '/dashboard/?month=2026-11', { waitUntil: 'networkidle0' });
    await pg.mouse.click(1, 1);
    const order = [];
    for (let i = 0; i < 30; i++) {
      await pg.keyboard.press('Tab');
      order.push(await pg.evaluate(() => {
        const e = document.activeElement; const c = getComputedStyle(e); const r = e.getBoundingClientRect();
        return { t: (e.getAttribute('aria-label') || e.textContent || e.tagName).trim().replace(/\s+/g, ' ').slice(0, 28), href: e.getAttribute('href'),
          outline: c.outlineStyle + ' ' + c.outlineWidth + ' ' + c.outlineColor, shadow: c.boxShadow.slice(0, 40), w: Math.round(r.width), h: Math.round(r.height) };
      }));
    }
    console.log('TAB', vn, JSON.stringify(order));
    // focus screenshot on the month "previous" link
    await pg.goto(BASE + '/dashboard/?month=2026-11', { waitUntil: 'networkidle0' });
    await pg.focus('a[aria-label="Previous month"]');
    await pg.keyboard.press('Shift'); await wait(150);
    await pg.screenshot({ path: `${OUT}focus-prev-month-${vn}.png` });
    // keyboard use: activate Previous month with Enter
    await pg.keyboard.press('Enter'); await pg.waitForNavigation({ waitUntil: 'networkidle0' });
    console.log('ENTER on prev ->', pg.url());
    // click a trend row via keyboard
    await pg.focus('.trend-row:not(.cur) a.trend-name'); await pg.keyboard.press('Enter');
    await pg.waitForNavigation({ waitUntil: 'networkidle0' }); console.log('ENTER on trend ->', pg.url());
    // colours in deficit
    await pg.goto(BASE + '/dashboard/?month=2026-10', { waitUntil: 'networkidle0' });
    console.log('DEFICIT styles', JSON.stringify(await pg.evaluate(() => {
      const f = s => { const e = document.querySelector(s); if (!e) return null; const c = getComputedStyle(e); return { color: c.color, bg: c.backgroundColor, fs: c.fontSize }; };
      const hero = document.querySelector('.hero'); return { hero: f('.hero'), fig: f('.hero-fig'), tag: f('.hero-tag'), heroBg: getComputedStyle(hero).backgroundColor, kpi: f('.kpi-fig'), small: f('.kpi .small') };
    })));
    await pg.close();
  }
  // empty user
  for (const [vn, W, H] of [['1280', 1280, 800], ['390', 390, 844]]) {
    const pg = await (await b.createBrowserContext()).newPage(); await pg.setViewport({ width: W, height: H });
    await login(pg, 'qa.s5.empty@example.com');
    await pg.goto(BASE + '/', { waitUntil: 'networkidle0' });
    const t = await text(pg);
    console.log('== EMPTY', vn, t.replace(/\n+/g, ' | '), 'contains rupee-zero:', /₹\s*0/.test(t));
    await pg.screenshot({ path: `${OUT}empty-${vn}.png`, fullPage: true });
    await pg.goto(BASE + '/dashboard/?month=2026-10', { waitUntil: 'networkidle0' });
    console.log('EMPTY with month param:', (await text(pg)).replace(/\n+/g, ' | ').slice(0, 300));
    await pg.close();
  }
  // perf user: browser timing
  {
    const pg = await (await b.createBrowserContext()).newPage(); await pg.setViewport({ width: 1280, height: 800 });
    await login(pg, 'qa.s5.perf@example.com');
    const times = [];
    for (let i = 0; i < 5; i++) {
      const t0 = Date.now();
      await pg.goto(BASE + '/dashboard/?month=' + (i % 2 ? '2026-06' : '2026-12'), { waitUntil: 'load' });
      times.push({ wall: Date.now() - t0, nav: await pg.evaluate(() => { const n = performance.getEntriesByType('navigation')[0]; return { ttfb: Math.round(n.responseStart), done: Math.round(n.loadEventEnd) }; }) });
    }
    console.log('PERF 5000 rows', JSON.stringify(times));
    console.log('PERF page', (await text(pg)).replace(/\n+/g, ' | ').slice(0, 500));
    await pg.screenshot({ path: OUT + 'perf-user-1280.png', fullPage: true });
    await pg.close();
  }
  await b.close();
})();
