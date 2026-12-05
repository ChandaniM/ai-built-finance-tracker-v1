'use strict';
// Stage 8: T-101 race follow-up. Findings: the app finishes an earlier preview when a new upload starts, so two
// overlapping previews cannot be held open from the UI. What can be raced is a double confirm of the same batch,
// and a confirm of a file whose rows another import has just added. Both are fired as parallel POSTs.
const fs = require('fs');
const path = require('path');
const C = require('./common');

async function toPreview(run, file) {
  await C.upload(run, 'bank', file);
  await C.submitAndWait(run, 'button[type=submit]', 'Continue to review', 'mapping');
  return new URL(run.page.url()).pathname;
}
const hdr = 'Date,Description,Debit,Credit,Balance\n';

(async () => {
  const browser = await C.lib.launch();
  const run = await C.session(browser, 'userB', 1280);
  const out = [];
  for (let round = 1; round <= 4; round++) {
    const tag = `RACE${round}${Date.now() % 100000}`;
    const row = (d, n, amt) => `${d}/09/2026,${tag} ${n},${amt},,100.00\n`;
    const f1 = path.join(C.STATE_DIR, `race${round}a.csv`);
    fs.writeFileSync(f1, hdr + row('01', 'ONE', '11.11') + row('02', 'TWO', '22.22') + row('03', 'THREE', '33.33'));
    const u1 = await toPreview(run, f1);
    const res = await run.page.evaluate(async (u) => {
      const d = new DOMParser().parseFromString(await (await fetch(u)).text(), 'text/html');
      const btn = d.querySelector('button[name=import_now]');
      const form = d.getElementById(btn.getAttribute('form'));
      const mk = () => { const fd = new FormData(form); fd.append(btn.name, btn.value || '1'); return fd; };
      const go = async () => {
        const r = await fetch(form.getAttribute('action'), { method: 'POST', body: mk(), redirect: 'follow' });
        const dd = new DOMParser().parseFromString(await r.text(), 'text/html');
        const msg = [...dd.querySelectorAll('.alert, [role=status], [role=alert]')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()).join(' | ');
        return { status: r.status, url: new URL(r.url).pathname.replace(/[0-9a-f-]{36}/, '<id>'), msg: msg.slice(0, 200) };
      };
      return Promise.all([go(), go(), go()]);
    }, u1);
    res.forEach((r, i) => console.log(`ROUND ${round} POST ${i + 1}:`, JSON.stringify(r)));
    out.push(...res.map((r) => r.status));
  }
  console.log('STATUSES', out.join(','), out.some((s) => s >= 500) ? 'HAS 5xx' : 'no 5xx');
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
