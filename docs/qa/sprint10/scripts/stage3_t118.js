'use strict';
// Stage 3: T-118 round 2: audit names changed fields; JS-on rejected-slip message.
const fs = require('fs');
const path = require('path');
const C = require('./common');
const BIG = path.join(C.STATE_DIR, 'big25.pdf');

async function setVal(run, sel, v) {
  await run.page.click(sel, { clickCount: 3 });
  await run.page.keyboard.press('Backspace');
  await run.page.type(sel, v);
}

(async () => {
  if (!fs.existsSync(BIG)) fs.writeFileSync(BIG, Buffer.concat([Buffer.from('%PDF-1.4\n'), Buffer.alloc(25 * 1024 * 1024, 0x20)]));
  const browser = await C.lib.launch();
  for (const w of [1280, 390]) {
    const run = await C.session(browser, 'userA', w);
    await run.go('/account/details/edit/', 'edit page ' + w);
    // JS-on rejected slips
    for (const [label, file] of [['exe', path.join(C.ROOT, 'tests', 'fixtures', 'wrong_type_fake.exe')], ['25MBpdf', BIG]]) {
      const input = await run.page.$('#slip');
      await input.uploadFile(file);
      await C.sleep(400);
      const vis = await run.page.$eval('#slip-ce', (e) => !e.hidden);
      const txt = await run.page.$eval('#slip-ce-text', (e) => e.textContent);
      console.log(`@${w} JS-on rejected ${label}: visible=${vis} text="${txt}"`);
      await C.shot(run, `T118-slip-${label}-js-${w}`);
    }
    await run.close();
  }
  // Real edits at 1280 for the audit names
  const run = await C.session(browser, 'userA', 1280);
  const slip = path.join(C.ROOT, 'tests', 'a11y', 'fixtures', 'slip.pdf');
  async function save(label) {
    await C.submitAndWait(run, 'button[type=submit]', 'Save changes', label);
    console.log(label, '->', run.path(), C.norm(await run.bodyText()).slice(180, 420));
  }
  await run.go('/account/details/edit/', 'edit');
  await setVal(run, '#name', 'QA Renamed Person');
  await setVal(run, '#salary', '90,000');
  await save('edit name+salary');
  await run.go('/account/details/edit/', 'edit');
  await (await run.page.$('#slip')).uploadFile(slip);
  await save('edit slip only');
  await run.go('/account/details/edit/', 'edit');
  await save('edit nothing');
  await run.go('/account/details/edit/', 'edit');
  await setVal(run, '#age', '17');
  await C.submitAndWait(run, 'button[type=submit]', 'Save changes', 'age 17');
  console.log('age17 ->', run.path(), C.norm(await run.bodyText()).slice(0, 300));
  await C.shot(run, 'T118-age17-1280');
  console.log('FAILS', run.results.filter((r) => !r.ok));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
