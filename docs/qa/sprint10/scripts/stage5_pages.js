'use strict';
// Stage 5: edge input on /dashboard/rows/, screenshots at 1280 and 390, grayscale deficit check, wording, axe, CSP.
const fs = require('fs');
const path = require('path');
const C = require('./common');
const AXE = fs.readFileSync(path.join(C.ROOT, '.tools', 'node_modules', 'axe-core', 'axe.min.js'), 'utf8');
const B_CAT = process.env.B_CAT;

async function status(run, p) {
  const resp = await run.page.goto(C.BASE + p, { waitUntil: 'networkidle0' });
  run.consoleErrors.splice(0);
  const t = C.norm(await run.bodyText()).slice(0, 140);
  return `${resp.status()} ${p} :: ${t}`;
}

async function wording(run, label) {
  // strip class/id/href/data attributes: they are code, not what the user sees; then look for "gain".
  const html = await run.page.evaluate(() => {
    const c = document.documentElement.cloneNode(true);
    c.querySelectorAll('script,style').forEach((e) => e.remove());
    for (const e of c.querySelectorAll('*')) for (const a of [...e.attributes]) if (/^(class|id|href|src|for|data-.*|style|d|viewBox|fill|stroke.*|r|cx|cy|x|y|width|height|rx|ry|points|transform|name|type|value|action|method|role|focusable)$/.test(a.name) && !(a.name === 'value')) e.removeAttribute(a.name);
    return c.outerHTML;
  });
  const hits = (html.match(/.{0,40}gain.{0,40}/gi) || []).filter((h) => !/again|against/i.test(h));
  console.log(`WORDING ${label}: ${hits.length ? 'HITS ' + JSON.stringify(hits) : 'no "gain" in visible text, titles, aria or alt'}`);
  return hits.length;
}

async function axe(run, label) {
  await run.page.evaluate(AXE);
  const r = await run.page.evaluate(async () => {
    const x = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] } });
    return { v: x.violations.map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, t: v.nodes.slice(0, 2).map((n) => n.target.join(' ')) })), inc: x.incomplete.map((v) => ({ id: v.id, n: v.nodes.length, t: v.nodes.slice(0, 2).map((n) => n.target.join(' ')) })) };
  });
  console.log(`AXE ${label}: violations=${JSON.stringify(r.v)} incomplete=${JSON.stringify(r.inc)}`);
  return r;
}

(async () => {
  const browser = await C.lib.launch();
  for (const w of [1280, 390]) {
    const run = await C.session(browser, 'userA', w);
    const pages = [
      ['dash-nov', '/dashboard/?month=2026-11'], ['dash-aug-deficit', '/dashboard/?month=2026-08'],
      ['dash-dec-12m', '/dashboard/?month=2026-12&range=12'], ['rows-net-aug', '/dashboard/rows/?kind=net&month=2026-08'],
      ['rows-spend-nov', '/dashboard/rows/?kind=spending&month=2026-11'], ['investments', '/investments/'],
      ['account', '/account/'], ['categories', '/categories/'],
    ];
    for (const [name, p] of pages) {
      await run.go(p, name + '@' + w);
      console.log('shot', await C.shot(run, `S10-${name}-${w}`));
      const ov = await run.page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
      console.log(`OVERFLOW-X ${name}@${w}: ${ov}`);
      await wording(run, `${name}@${w}`);
      await axe(run, `${name}@${w}`);
    }
    if (w === 1280) {
      // grayscale: deficit readable without colour
      await run.go('/dashboard/?month=2026-08', 'aug');
      await run.page.evaluate(() => { document.documentElement.style.filter = 'grayscale(1)'; }); // CSSOM; addStyleTag is blocked by the CSP
      const el = await run.page.$('#tr-net');
      await el.scrollIntoView();
      await run.page.screenshot({ path: path.join(C.SHOTS, 'T107-net-chart-grayscale-1280.png'), clip: { ...(await el.boundingBox()), height: (await el.boundingBox()).height } });
      const tbl = await run.page.$eval('#trend-h', (h) => h.closest('section').querySelector('table').innerText.replace(/\s+/g, ' '));
      console.log('TREND TABLE (aug):', tbl);
      const labels = await run.page.$$eval('#tr-net text.chart__val', (ts) => ts.map((t) => t.textContent.trim()));
      console.log('NET CHART VALUE LABELS:', JSON.stringify(labels));
      await run.go('/dashboard/?month=2026-12&range=12', 'range12');
      console.log('12M table rows:', await run.page.$$eval('#trend-h', (h) => h[0].closest('section').querySelectorAll('tbody tr').length));
      console.log('12M h2:', await run.text('#trend-h'));
      console.log('12M chart labels:', JSON.stringify(await run.page.$$eval('#tr-net text.chart__mo', (ts) => ts.map((t) => t.textContent.trim()))));
      // edge parameters
      for (const p of ['/dashboard/rows/?kind=bogus&month=2026-11', '/dashboard/rows/?kind=spending&month=garbage', '/dashboard/rows/?kind=spending&month=2026-11&cat=notauuid',
        `/dashboard/rows/?kind=spending&month=2026-11&cat=${B_CAT}`, '/dashboard/rows/?kind=spending&month=2026-11&cat=none', "/dashboard/rows/?kind=spending&month=2026-11'%20OR%201=1--",
        '/dashboard/rows/', '/dashboard/rows/?kind=spending&month=1900-01', '/dashboard/rows/?kind=spending&month=2026-13', '/dashboard/?month=2026-11&range=abc', '/dashboard/?month=2026-11&range=99']) {
        console.log('EDGE', await status(run, p));
      }
    }
    console.log('FAILS', w, JSON.stringify(run.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail)));
    await run.close();
  }
  // signed-out pages: sign-in panel
  const anon = new C.lib.Run(browser, 'laptop', 1280, 800);
  await anon.open();
  for (const p of ['/accounts/login/', '/accounts/signup/']) {
    await anon.go(p, p);
    await wording(anon, p);
    console.log('shot', await C.shot(anon, 'S10-anon' + p.replace(/\//g, '-') + '1280'));
  }
  console.log('ANON FAILS', JSON.stringify(anon.results.filter((r) => !r.ok)));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
