'use strict';
// Sprint 10b stage 1: create users A and B through the UI, import data. QA_STATE_DIR (outside the repo) holds sessions.
const path = require('path');
const C = require('../../sprint10/scripts/common');
const J = require(path.join(C.ROOT, 'tests', 'e2e', 'journeys'));
const { PASSWORD, launch, Run } = C.lib;
const GEN = path.join(C.ROOT, 'tests', 'fixtures', 'generated');

async function makeUser(browser, tag) {
  const run = new Run(browser, 'laptop', 1280, 800);
  run.email = `qa-s10b-${tag}-${Date.now()}@example.test`;
  await run.open();
  await run.page.deleteCookie(...(await run.page.cookies(C.BASE)));
  await J.j1(run);
  await C.submitAndWait(run, 'button[type=submit]', 'Skip for now', 'skip step 2');
  C.saveState('user' + tag, { email: run.email, password: PASSWORD, cookies: await run.page.cookies() });
  return run;
}

async function importBank(run, file) {
  await C.upload(run, 'bank', file);
  await C.submitAndWait(run, 'button[type=submit]', 'Continue to review', 'after mapping');
  const ack = await run.page.$('#ack');
  if (ack) await run.page.click('#ack');
  await C.submitAndWait(run, 'button[name=import_now]', 'Import', 'after confirm');
  const body = C.norm(await run.bodyText());
  console.log('IMPORT RESULT:', path.basename(file), body.match(/Imported[^.]*\./)?.[0] || body.slice(0, 300));
}

(async () => {
  const browser = await launch();
  const a = await makeUser(browser, 'A');
  await importBank(a, path.join(C.DATA, 'qa_months.csv'));
  C.saveState('userA', { ...C.loadState('userA'), cookies: await a.page.cookies() });
  console.log('A fails:', a.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  const b = await makeUser(browser, 'B');
  console.log('B fails:', b.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
