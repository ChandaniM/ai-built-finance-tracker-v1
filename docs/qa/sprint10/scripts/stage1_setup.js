'use strict';
// Stage 1: create users A and B through the UI, import data, save sessions. Run with QA_STATE_DIR set.
const path = require('path');
const C = require('./common');
const J = require(path.join(C.ROOT, 'tests', 'e2e', 'journeys'));
const { FIXTURES, PASSWORD, launch, Run } = C.lib;

async function makeUser(browser, tag) {
  const run = new Run(browser, 'laptop', 1280, 800);
  run.email = `qa-s10-${tag}-${Date.now()}@example.test`;
  await run.open();
  await run.page.deleteCookie(...(await run.page.cookies(C.BASE)));
  await J.j1(run);
  await C.submitAndWait(run, 'button[type=submit]', 'Skip for now', 'skip step 2');
  C.saveState('user' + tag, { email: run.email, password: PASSWORD, cookies: await run.page.cookies() });
  return run;
}

async function importBank(run, file, tags) {
  await C.upload(run, 'bank', file);
  await C.submitAndWait(run, 'button[type=submit]', 'Continue to review', 'after mapping');
  if (tags) {
    const ids = await run.page.evaluate(() => {
      const out = {};
      for (const tr of document.querySelectorAll('tbody tr')) {
        const n = tr.querySelector('td')?.textContent.trim();
        const sel = tr.querySelector('select');
        if (sel) out[n] = sel.id;
      }
      return out;
    });
    for (const [n, v] of Object.entries(tags)) await run.page.select('#' + ids[n], v);
    await C.submitAndWait(run, 'button', 'Save tags', 'after save tags');
  }
  const ack = await run.page.$('#ack');
  if (ack) await run.page.click('#ack');
  await C.submitAndWait(run, 'button[name=import_now]', 'Import', 'after confirm');
  const body = C.norm(await run.bodyText());
  console.log('IMPORT RESULT:', body.match(/Imported[^.]*\./)?.[0] || body.slice(0, 300));
}

(async () => {
  const browser = await launch();
  if (!process.env.ONLY_B) {
  const a = await makeUser(browser, 'A');
  await importBank(a, path.join(FIXTURES, 'bank_statement.csv'), { 5: 'transfer', 6: 'investment' });
  await importBank(a, path.join(C.DATA, 'qa_months.csv'), null);
  await C.upload(a, 'sip', path.join(FIXTURES, 'sip_holdings.csv'));
  await C.submitAndWait(a, 'button[type=submit]', 'Import 3 holdings', 'after SIP confirm');
  console.log('A results fails:', a.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  C.saveState('userA', { ...C.loadState('userA'), cookies: await a.page.cookies() });
  await a.page.close();
  }

  const b = await makeUser(browser, 'B');
  await importBank(b, path.join(C.DATA, 'qa_userB.csv'), null);
  console.log('B results fails:', b.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  C.saveState('userB', { ...C.loadState('userB'), cookies: await b.page.cookies() });
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
