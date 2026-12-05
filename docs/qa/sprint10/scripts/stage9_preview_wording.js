'use strict';
// Stage 9: holdings preview page wording ("Gain" must not appear); the batch is left unconfirmed (cancelled by the next upload).
const path = require('path');
const C = require('./common');
(async () => {
  const browser = await C.lib.launch();
  const run = await C.session(browser, 'userA', 1280);
  for (const [kind, f] of [['sip', 'sip_holdings.csv'], ['stock', 'stock_holdings.csv']]) {
    await C.upload(run, kind, path.join(C.ROOT, 'tests', 'fixtures', f));
    const text = C.norm(await run.bodyText());
    const html = await run.page.evaluate(() => { const c = document.body.cloneNode(true); for (const e of c.querySelectorAll('*')) for (const a of [...e.attributes]) if (/^(class|id|href|for|data-.*|name|type|form|action)$/.test(a.name)) e.removeAttribute(a.name); return c.outerHTML; });
    const hits = (html.match(/.{0,30}gain.{0,30}/gi) || []).filter((h) => !/again|against/i.test(h));
    console.log(kind, run.path(), 'headers:', await run.page.$$eval('thead th', (t) => t.map((x) => x.textContent.trim()).join(' | ')), '| gain hits:', JSON.stringify(hits));
    console.log('shot', await C.shot(run, `S10-holdings-preview-${kind}-1280`));
  }
  console.log('FAILS', JSON.stringify(run.results.filter((r) => !r.ok)));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
