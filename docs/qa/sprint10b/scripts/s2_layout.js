'use strict';
// Sprint 10b stage 2: T-102 / T-107 round 2. Layout at 390, 768, 1280: overflow, SVG text px, visibility of
// Net savings / Result, axe, click-through sums. Run with QA_STATE_DIR set.
const fs = require('fs');
const path = require('path');
const C = require('../../sprint10/scripts/common');
const AXE = fs.readFileSync(path.join(C.ROOT, '.tools', 'node_modules', 'axe-core', 'axe.min.js'), 'utf8');
const OUT = path.join(C.ROOT, 'docs', 'qa', 'sprint10b');
const num = (s) => { const m = /(-?)\s*₹?\s*(-?)([\d,]+\.\d\d)/.exec(s.replace(/−/g, '-')); return m ? (m[1] || m[2] ? -1 : 1) * parseFloat(m[3].replace(/,/g, '')) : NaN; };
const cents = (x) => Math.round(x * 100);
const MONTHS = ['2026-08', '2026-11', '2026-12'];
const summary = { overflow: [], smallText: [], hidden: [], axe: [], sums: { checks: 0, bad: [] }, pages: 0, minText: {}, nonFocusScroll: [] };

async function shot(run, name) { await run.page.screenshot({ path: path.join(OUT, name + '.png'), fullPage: true }); }

async function measure(run, label, w) {
  summary.pages++;
  return run.page.evaluate((w) => {
    const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
    const doc = document.documentElement;
    const wraps = [...document.querySelectorAll('.table-wrap,[class*=scroll],table')].filter(vis).map((t) => ({ c: t.className.toString().slice(0, 30), sw: t.scrollWidth, cw: t.clientWidth, tab: t.getAttribute('tabindex') })).filter((t) => t.sw > t.cw + 1);
    const out = [];
    for (const e of document.querySelectorAll('body *')) {
      if (!vis(e) || e.closest('svg') && e.tagName !== 'svg') continue;
      const r = e.getBoundingClientRect();
      if (r.right > innerWidth + 1 && !e.closest('.sr') && !e.classList.contains('sr') && !e.closest('[hidden]')) out.push(e.tagName + '.' + e.className.toString().slice(0, 25) + ' right=' + Math.round(r.right));
    }
    const texts = [];
    for (const s of document.querySelectorAll('svg')) {
      if (!vis(s) || !s.viewBox.baseVal || !s.viewBox.baseVal.width) continue;
      const k = s.getBoundingClientRect().width / s.viewBox.baseVal.width;
      for (const t of s.querySelectorAll('text')) texts.push({ svg: (s.id || s.getAttribute('class') || '').slice(0, 20), px: +(parseFloat(getComputedStyle(t).fontSize) * k).toFixed(2), t: t.textContent.trim().slice(0, 12) });
    }
    const cells = {};
    for (const name of ['Net savings', 'Result']) {
      const found = [...document.querySelectorAll('th,td')].filter((c) => (c.tagName === 'TH' && c.textContent.trim() === name) || c.getAttribute('data-label') === name);
      cells[name] = found.map((c) => { const r = c.getBoundingClientRect(); return { vis: vis(c), right: Math.round(r.right), tag: c.tagName }; });
    }
    return { docOverflow: doc.scrollWidth > doc.clientWidth, sw: doc.scrollWidth, cw: doc.clientWidth, wraps, out: out.slice(0, 5), texts, cells };
  }, w);
}

async function axe(run) {
  await run.page.evaluate(AXE);
  return run.page.evaluate(async () => {
    const x = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] } });
    return { v: x.violations.map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, t: v.nodes.slice(0, 2).map((n) => n.target.join(' ')) })), inc: x.incomplete.map((v) => v.id) };
  });
}

async function check(run, p, label, w, doShot) {
  await run.go(p, label);
  const m = await measure(run, label, w);
  if (m.docOverflow || m.wraps.length || m.out.length) summary.overflow.push({ label, sw: m.sw, cw: m.cw, wraps: m.wraps, out: m.out });
  const small = m.texts.filter((t) => t.px < 12);
  const min = m.texts.length ? Math.min(...m.texts.map((t) => t.px)) : null;
  summary.minText[label] = { n: m.texts.length, min };
  if (small.length) summary.smallText.push({ label, n: small.length, ex: small.slice(0, 4) });
  for (const [k, arr] of Object.entries(m.cells)) {
    if (/dashboard\/\?/.test(p)) {
      const okv = arr.length > 0 && arr.some((c) => c.vis && c.right <= w + 1);
      if (!okv) summary.hidden.push({ label, k, arr });
    }
  }
  const a = await axe(run);
  const bad = a.v;
  if (bad.length) summary.axe.push({ label, v: bad });
  if (doShot) await shot(run, doShot);
  console.log(`${label}: overflow=${m.docOverflow} (sw ${m.sw} cw ${m.cw}) wraps=${m.wraps.length} out=${m.out.length} svgText n=${m.texts.length} min=${min}px cells=${JSON.stringify(m.cells)} axe=${bad.map((v) => v.id).join(',') || 'none'}`);
}

async function sums(run, w, month, range) {
  await run.go(`/dashboard/?month=${month}&range=${range}`, 'sums dash');
  const d = await run.page.evaluate(() => [...document.querySelectorAll('a[href*="/dashboard/rows/"]')].map((a) => {
    const tr = a.closest('tr'); const sec = a.closest('section');
    let figure = null; let what = '';
    if (tr && tr.querySelectorAll('td').length >= 2 && a.closest('th')) { figure = tr.querySelectorAll('td')[0].innerText; what = 'donut:' + a.innerText.replace(/\s+/g, ' ').replace(', see the rows', ''); }
    else if (tr) { figure = a.innerText; what = 'trend:' + (a.href.includes('kind=earn') ? 'earn ' : 'spend ') + a.href.split('month=')[1]; }
    else if (sec && sec.querySelector('.kpi__v')) { figure = sec.querySelector('.kpi__v').innerText; what = 'kpi:' + a.href.split('kind=')[1]; }
    else { figure = document.querySelector('.dash-hero__fig').innerText; what = 'hero:net'; }
    return { href: a.getAttribute('href'), figure, what };
  }));
  const seen = new Set();
  let n = 0;
  for (const l of d) {
    if (seen.has(l.href + l.what)) continue; seen.add(l.href + l.what);
    await run.go(l.href, 'rows ' + l.href);
    await measureRows(run, w, l.href);
    const r = await run.page.evaluate(() => ({
      rows: [...document.querySelectorAll('tbody tr')].map((tr) => [...tr.children].map((c) => c.innerText.replace(/\s+/g, ' ').trim())),
      foot: [...document.querySelectorAll('tfoot tr')].map((tr) => [...tr.children].map((c) => c.innerText.replace(/\s+/g, ' ').trim())),
    }));
    let sum = 0;
    for (const row of r.rows) sum += num(row[row.length - 1]);
    const lastFoot = r.foot[r.foot.length - 1];
    const footTotal = num(lastFoot[lastFoot.length - 1]);
    const fig = num(l.figure);
    summary.sums.checks += 2; n++;
    if (cents(sum) !== cents(footTotal)) summary.sums.bad.push(`@${w} ${l.href}: rows ${sum} != footer ${footTotal}`);
    if (cents(sum) !== cents(fig) || Number.isNaN(fig)) summary.sums.bad.push(`@${w} ${l.what} ${l.href}: rows ${sum} != figure ${fig} (${l.figure})`);
  }
  return n;
}

async function measureRows(run, w, href) {
  const m = await measure(run, href, w);
  summary.pages++;
  if (m.docOverflow || m.wraps.length || m.out.length) summary.overflow.push({ label: `@${w} ${href}`, sw: m.sw, cw: m.cw, wraps: m.wraps, out: m.out });
  const a = await axe(run);
  if (a.v.length) summary.axe.push({ label: `@${w} ${href}`, v: a.v });
}

(async () => {
  const browser = await C.lib.launch();
  for (const w of (process.env.WIDTHS || '390,768,1280').split(',').map(Number)) {
    const run = await C.session(browser, 'userA', w);
    for (const month of MONTHS) for (const range of [6, 12]) {
      const shotName = (month === '2026-08' || (month === '2026-12' && range === 12)) ? `dash-${month}-r${range}-${w}` : null;
      await check(run, `/dashboard/?month=${month}&range=${range}`, `@${w} dash ${month} r${range}`, w, shotName);
    }
    for (const month of (process.env.NOSUMS ? [] : MONTHS)) {
      const n = await sums(run, w, month, 6);
      console.log(`@${w} ${month}: clicked ${n} distinct links`);
    }
    // representative rows pages: screenshot
    for (const [name, p] of [['net-aug', '/dashboard/rows/?kind=net&month=2026-08'], ['spend-nov', '/dashboard/rows/?kind=spending&month=2026-11'], ['earn-nov', '/dashboard/rows/?kind=earnings&month=2026-11']]) {
      await run.go(p, name);
      await shot(run, `rows-${name}-${w}`);
    }
    console.log(`@${w} console/CSP fails:`, run.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
    await run.close();
  }
  console.log('SUMMARY', JSON.stringify(summary, null, 1));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
