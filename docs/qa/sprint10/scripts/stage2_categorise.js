'use strict';
// Stage 2: T-104 and T-103 category totals. Dashboard before, recategorise imported rows through the UI, dashboard after.
const C = require('./common');
const MAP = [[/RENT/, 'Housing'], [/GROCERY|CAFE|RESTAURANT/, 'Food'], [/TAXI|CAB RIDE/, 'Transport'], [/ELECTRICITY/, 'Utilities'], [/SHOP|ONLINE ORDER/, 'Shopping']];
const MONTHS = ['2026-08', '2026-09', '2026-10', '2026-11', '2026-12'];

// Words that are split across two lines (mid-word break) in the expenses list.
async function midWordBreaks(page) {
  return page.evaluate(() => {
    const bad = [];
    for (const el of document.querySelectorAll('.exp-row')) {
      const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = w.nextNode())) {
        if (!n.parentElement.checkVisibility() || n.parentElement.closest('.sr, option, select, label')) continue;
        const re = /\S+/g; let m;
        while ((m = re.exec(n.textContent))) {
          const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length);
          const lines = new Set([...r.getClientRects()].map((q) => Math.round(q.top)));
          if (lines.size > 1) bad.push({ word: m[0].slice(0, 40), len: m[0].length, cls: n.parentElement.className });
        }
      }
    }
    return { bad, overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth };
  });
}

(async () => {
  const browser = await C.lib.launch();
  const run = await C.session(browser, 'userA', 1280);
  await run.go('/dashboard/?month=2026-11', 'dash nov before');
  console.log('BEFORE donut table:', C.norm(await run.page.$eval('#cat-h', (h) => h.closest('section').innerText)));
  await C.shot(run, 'T103-donut-before-recategorise-1280');
  for (const m of MONTHS) {
    for (let guard = 0; guard < 30; guard++) {
      await run.go(`/expenses/?month=${m}`, 'expenses ' + m);
      const todo = await run.page.evaluate((map) => {
        for (const li of document.querySelectorAll('li.exp-row')) {
          const sel = li.querySelector('select'); if (!sel) continue;
          const note = li.querySelector('.exp-note').textContent;
          for (const [src, cat] of map) {
            if (new RegExp(src).test(note)) {
              const opt = [...sel.options].find((o) => o.text === cat);
              if (opt && sel.value !== opt.value) { sel.value = opt.value; li.setAttribute('data-qa-todo', '1'); return note.slice(0, 30) + ' -> ' + cat; }
            }
          }
        }
        return null;
      }, MAP.map(([r, c]) => [r.source, c]));
      if (!todo) break;
      console.log(m, todo);
      await Promise.all([run.page.waitForNavigation({ waitUntil: 'networkidle0' }), run.page.click('li[data-qa-todo] button')]);
      await run.assertClean('after change category');
    }
  }
  const msg = C.norm(await run.bodyText());
  console.log('last page flash:', msg.slice(msg.indexOf('Expenses'), msg.indexOf('Expenses') + 200));
  for (const w of [1280, 390]) {
    await run.page.setViewport({ width: w, height: w > 1000 ? 800 : 844 });
    await run.go('/expenses/?month=2026-11', 'expenses nov ' + w);
    const r = await midWordBreaks(run.page);
    console.log(`MIDWORD @${w}:`, JSON.stringify(r));
    console.log('shot', await C.shot(run, `T104-expenses-nov-${w}`));
    await run.go('/expenses/?month=2026-10', 'expenses oct ' + w);
    console.log(`MIDWORD oct @${w}:`, JSON.stringify(await midWordBreaks(run.page)));
    console.log('shot', await C.shot(run, `T104-expenses-oct-${w}`));
  }
  await run.page.setViewport({ width: 1280, height: 800 });
  await run.go('/dashboard/?month=2026-11', 'dash nov after');
  console.log('AFTER donut table:', C.norm(await run.page.$eval('#cat-h', (h) => h.closest('section').innerText)));
  await C.shot(run, 'T103-donut-after-recategorise-1280');
  console.log('FAILS', run.results.filter((r) => !r.ok));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
