'use strict';
// Stage 4: T-103 / T-107 / T-102 hand-check against expected values computed from the CSV files by hand.
const C = require('./common');
const EXPECT = { // earnings, spending, net (from docs/qa/sprint10/data/qa_months.csv and tests/fixtures/bank_statement.csv)
  '2026-08': [40000.0, 45000.5, -5000.5], '2026-09': [60000.0, 34000.1, 25999.9], '2026-10': [85620.0, 31400.5, 54219.5],
  '2026-11': [85150.0, 29521.15, 55628.85], '2026-12': [85000.0, 26999.99, 58000.01],
};
const num = (s) => { const m = /(-?)\s*₹?\s*(-?)([\d,]+\.\d\d)/.exec(s.replace(/−/g, '-')); return m ? (m[1] || m[2] ? -1 : 1) * parseFloat(m[3].replace(/,/g, '')) : NaN; };
const cents = (x) => Math.round(x * 100);

(async () => {
  const browser = await C.lib.launch();
  const run = await C.session(browser, 'userA', 1280);
  const bad = [];
  let checks = 0;
  for (const month of Object.keys(EXPECT)) {
    await run.go(`/dashboard/?month=${month}`, 'dash ' + month);
    const d = await run.page.evaluate(() => {
      const t = (s) => (document.querySelector(s) ? document.querySelector(s).innerText.replace(/\s+/g, ' ') : null);
      const links = [...document.querySelectorAll('a[href*="/dashboard/rows/"]')].map((a) => {
        const tr = a.closest('tr'); const sec = a.closest('section');
        let figure = null; let what = '';
        if (tr && tr.closest('section').id !== 'x' && tr.querySelectorAll('td').length >= 2 && a.closest('th')) { figure = tr.querySelectorAll('td')[0].innerText; what = 'donut:' + a.innerText.replace(/\s+/g, ' ').replace(', see the rows', ''); }
        else if (tr) { figure = a.innerText; what = 'trend:' + (a.href.includes('kind=earn') ? 'earn ' : 'spend ') + a.href.split('month=')[1]; }
        else if (sec && sec.querySelector('.kpi__v')) { figure = sec.querySelector('.kpi__v').innerText; what = 'kpi:' + a.href.split('kind=')[1]; }
        else { figure = document.querySelector('.dash-hero__fig').innerText; what = 'hero:net'; }
        return { href: a.getAttribute('href'), figure, what };
      });
      return { hero: t('.dash-hero__fig'), earn: t('section[aria-labelledby=earn-h] .kpi__v'), spend: t('section[aria-labelledby=spend-h] .kpi__v'), links, donut: t('#cat-h') ? document.querySelector('#cat-h').closest('section').innerText.replace(/\s+/g, ' ') : null };
    });
    const [e, s, n] = EXPECT[month];
    for (const [name, got, exp] of [['earnings', num(d.earn), e], ['spending', num(d.spend), s], ['net', num(d.hero), n]]) {
      checks++;
      if (cents(got) !== cents(exp)) bad.push(`${month} ${name} shows ${got} expected ${exp}`);
    }
    console.log(month, 'hero', d.hero, 'earn', d.earn, 'spend', d.spend, '| links', d.links.length);
    console.log('  donut:', d.donut);
    // click through every link
    const seen = new Set();
    for (const l of d.links) {
      if (seen.has(l.href + l.what)) continue; seen.add(l.href + l.what);
      await run.go(l.href, 'rows ' + l.href);
      const r = await run.page.evaluate(() => {
        const rows = [...document.querySelectorAll('tbody tr')].map((tr) => ({ cells: [...tr.children].map((c) => c.innerText.replace(/\s+/g, ' ').trim()) }));
        const foot = [...document.querySelectorAll('tfoot tr')].map((tr) => [...tr.children].map((c) => c.innerText.replace(/\s+/g, ' ').trim()));
        const kind = new URL(location.href).searchParams.get('kind');
        return { rows, foot, kind, h1: document.querySelector('h1').innerText };
      });
      let sum = 0;
      for (const row of r.rows) {
        const a = num(row.cells[row.cells.length - 1]);
        sum += a; // net page shows spending with a leading minus already
      }
      const footTotal = num(r.foot[r.foot.length - 1][r.foot[r.foot.length - 1].length - 1]);
      const fig = num(l.figure);
      checks += 2;
      const okFoot = cents(sum) === cents(footTotal);
      const okFig = cents(sum) === cents(fig);
      if (!okFoot) bad.push(`${month} ${l.what}: rows sum ${sum.toFixed(2)} != footer ${footTotal}`);
      if (!okFig) bad.push(`${month} ${l.what}: rows sum ${sum.toFixed(2)} != dashboard figure ${fig} (${l.figure})`);
      console.log(`  ${okFig && okFoot ? 'OK ' : 'BAD'} ${l.what} [${r.rows.length} rows] sum=${sum.toFixed(2)} figure=${fig} footer=${footTotal}`);
    }
  }
  console.log('CHECKS', checks, 'BAD', bad);
  console.log('FAILS', run.results.filter((r) => !r.ok));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
