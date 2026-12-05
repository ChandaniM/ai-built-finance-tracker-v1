'use strict';
// Sprint 10b stage 3: T-119 live. Users A and B exist (s1_setup.js). QA_STATE_DIR outside the repo.
const fs = require('fs');
const path = require('path');
const C = require('../../sprint10/scripts/common');
const AXE = fs.readFileSync(path.join(C.ROOT, '.tools', 'node_modules', 'axe-core', 'axe.min.js'), 'utf8');
const OUT = path.join(C.ROOT, 'docs', 'qa', 'sprint10b');
const GEN = path.join(C.ROOT, 'tests', 'fixtures', 'generated');
const shot = async (run, n) => run.page.screenshot({ path: path.join(OUT, n + '.png'), fullPage: true });
const card = async (run) => { const el = await run.page.$('#salary-card'); return el ? C.norm(await run.page.evaluate((e) => e.innerText, el)) : '(no card)'; };
const kpi = (run) => run.page.evaluate(() => { const s = document.querySelector('section[aria-labelledby=earn-h] .kpi__v'); return s ? s.innerText.replace(/\s+/g, ' ') : '(none)'; });
async function setVal(run, sel, v) { await run.page.click(sel, { clickCount: 3 }); await run.page.keyboard.press('Backspace'); if (v) await run.page.type(sel, v); }
async function axe(run, label) {
  await run.page.evaluate(AXE);
  const r = await run.page.evaluate(async () => { const x = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] } }); return { v: x.violations.map((v) => ({ id: v.id, impact: v.impact, n: v.nodes.length, t: v.nodes.slice(0, 2).map((n) => n.target.join(' ')) })), inc: x.incomplete.map((v) => v.id) }; });
  console.log(`AXE ${label}: violations=${JSON.stringify(r.v)} incomplete=${JSON.stringify(r.inc)}`);
}
async function importBank(run, file) {
  await C.upload(run, 'bank', file);
  await C.submitAndWait(run, 'button[type=submit]', 'Continue to review', 'after mapping');
  const ack = await run.page.$('#ack'); if (ack) await run.page.click('#ack');
  await C.submitAndWait(run, 'button[name=import_now]', 'Import', 'after confirm');
  console.log('IMPORT', path.basename(file), C.norm(await run.bodyText()).match(/Imported[^.]*\./)?.[0]);
}
async function saveEdit(run, label) { await C.submitAndWait(run, 'button[type=submit]', 'Save changes', label); console.log(label, '->', run.path()); }
async function dash(run, m, tag, doShot) { await run.go(`/dashboard/?month=${m}`, 'dash ' + m); const t = await card(run); console.log(`CARD ${m} [${tag}]: ${t} || EARNINGS ${await kpi(run)}`); if (doShot) await shot(run, doShot); return t; }
async function salaryPage(run, tag, doShot) { await run.go('/salary/', 'salary page'); console.log(`SALARY PAGE [${tag}]:`, C.norm(await run.page.evaluate(() => document.querySelector('main, body').innerText)).slice(0, 900)); if (doShot) await shot(run, doShot); }
async function clickBtn(run, selector, text) {
  const h = await run.page.evaluateHandle((s, t) => [...document.querySelectorAll(s)].find((e) => e.textContent.trim().startsWith(t)) || null, selector, text);
  const el = h.asElement(); if (!el) throw new Error('no button ' + text);
  await Promise.all([run.page.waitForNavigation({ waitUntil: 'networkidle0' }), el.click()]);
}

(async () => {
  const browser = await C.lib.launch();
  const a = await C.session(browser, 'userA', 1280);
  // 1. no employer name
  await dash(a, '2026-11', 'no employer', 'T119-card-no-employer-1280');
  await salaryPage(a, 'no employer', 'T119-salary-page-no-employer-1280');
  // 2. set employer
  await a.go('/account/details/edit/', 'edit');
  console.log('take-home field:', await a.page.$eval('#salary', (e) => e.value), 'employer field before:', JSON.stringify(await a.page.$eval('#employer_name', (e) => e.value)));
  await setVal(a, '#employer_name', 'Acme Technologies Pvt Ltd');
  await saveEdit(a, 'save employer');
  await dash(a, '2026-11', 'employer set, only other-company credits (SALARY ACME TEST LTD)');
  // 3. import
  await importBank(a, path.join(GEN, 's10b_salary.csv'));
  // 4. months
  await dash(a, '2026-01', 'exact 85,000.00', 'T119-card-verified-1280');
  await dash(a, '2026-03', 'other company Globex 85,000.00', 'T119-card-othercompany-1280');
  await dash(a, '2026-02', 'differs 83,000.00', 'T119-card-differs-1280');
  await axe(a, 'dashboard Feb (differs card) @1280');
  await salaryPage(a, 'before decisions', 'T119-salary-page-1280');
  await axe(a, '/salary/ @1280');
  const ids = await a.page.$$eval('button[formaction]', (bs) => bs.map((b) => b.getAttribute('formaction')));
  console.log('FORMACTIONS', JSON.stringify(ids));
  fs.writeFileSync(path.join(C.STATE_DIR, 'ids.json'), JSON.stringify(ids));
  // 5. accept then reject Feb on the card / review page
  await dash(a, '2026-02', 'before accept');
  await clickBtn(a, '#salary-card button', 'Accept');
  console.log('after Accept ->', a.path());
  await dash(a, '2026-02', 'after accept', 'T119-card-accepted-1280');
  await salaryPage(a, 'after accept Feb');
  const rows = await a.page.$$eval('tbody tr', (trs) => trs.map((t) => t.innerText.replace(/\s+/g, ' ')));
  console.log('ROWS', JSON.stringify(rows));
  // reject Feb from the review page (row containing 01/02)
  const hf = await a.page.evaluateHandle(() => { const tr = [...document.querySelectorAll('tbody tr')].find((t) => t.innerText.includes('01/02/2026')); return tr ? [...tr.querySelectorAll('button')].find((b) => b.textContent.trim().startsWith('Reject')) : null; });
  await Promise.all([a.page.waitForNavigation({ waitUntil: 'networkidle0' }), hf.asElement().click()]);
  console.log('after Reject (review page) ->', a.path());
  await salaryPage(a, 'after reject Feb', 'T119-salary-page-after-reject-1280');
  await dash(a, '2026-02', 'after reject Feb', 'T119-card-rejected-1280');
  // Apr: reject from card
  await dash(a, '2026-04', 'differs Apr');
  await clickBtn(a, '#salary-card button', 'Reject');
  await dash(a, '2026-04', 'after reject Apr');
  // earnings behaviour: month with no credits
  await dash(a, '2026-06', 'month with no data');
  // change take-home to 83,000 -> Feb should become verified, Jan differs
  // (re-evaluation rule from the decisions row)
  await a.go('/account/details/edit/', 'edit2');
  await setVal(a, '#salary', '83000');
  await saveEdit(a, 'save take-home 83000');
  await dash(a, '2026-02', 'take-home now 83,000');
  await dash(a, '2026-01', 'take-home now 83,000');
  await a.go('/account/details/edit/', 'edit3');
  await setVal(a, '#salary', '85000');
  await saveEdit(a, 'restore take-home 85000');
  // phone
  const ap = await C.session(browser, 'userA', 390);
  await dash(ap, '2026-02', 'phone', 'T119-card-differs-390');
  await axe(ap, 'dashboard Feb @390');
  await salaryPage(ap, 'phone', 'T119-salary-page-390');
  await axe(ap, '/salary/ @390');
  const ov = await ap.page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  console.log('OVERFLOW /salary/ @390', ov);
  await ap.close();
  console.log('A console fails:', a.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  await a.close();

  // B: isolation
  const b = await C.session(browser, 'userB', 1280);
  await dash(b, '2026-02', 'B no employer');
  await salaryPage(b, 'B no employer');
  await importBank(b, path.join(GEN, 's10b_userB.csv'));
  await b.go('/account/details/edit/', 'B edit');
  await setVal(b, '#employer_name', 'Acme Technologies');
  await saveEdit(b, 'B save employer Acme');
  await dash(b, '2026-02', 'B employer Acme, only own data');
  await salaryPage(b, 'B employer Acme');
  const probe = await b.page.evaluate(async (list) => {
    const tok = document.cookie.split('; ').find((c) => c.startsWith('csrftoken='))?.split('=')[1] || '';
    const out = [];
    for (const f of list) {
      const post = await fetch(f, { method: 'POST', headers: { 'X-CSRFToken': tok }, credentials: 'same-origin' });
      const get = await fetch(f, { credentials: 'same-origin' });
      out.push({ f: f.replace(/[0-9a-f-]{36}/, '<A-id>'), post: post.status, get: get.status });
    }
    return out;
  }, JSON.parse(fs.readFileSync(path.join(C.STATE_DIR, 'ids.json'), 'utf8')));
  console.log('ISOLATION B -> A ids:', JSON.stringify(probe));
  await b.go('/account/details/edit/', 'B edit2');
  await setVal(b, '#employer_name', 'Userb Payroll');
  await saveEdit(b, 'B save employer Userb Payroll');
  await salaryPage(b, 'B own credit');
  console.log('B console fails:', b.results.filter((r) => !r.ok).map((r) => r.check + ' ' + r.detail));
  await b.close();

  // export for A
  const dir = path.join(C.STATE_DIR, 'dl-A');
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const e = await C.session(browser, 'userA', 1280);
  const cdp = await e.page.createCDPSession();
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: dir, eventsEnabled: true });
  await e.go('/account/', 'account');
  const btn = await e.page.evaluateHandle(() => [...document.querySelectorAll('button')].find((x) => /Export my data/.test(x.textContent)));
  await btn.asElement().click();
  for (let i = 0; i < 40 && !fs.readdirSync(dir).some((f) => f.endsWith('.zip')); i++) await C.sleep(250);
  await C.sleep(500);
  console.log('EXPORT downloaded:', fs.readdirSync(dir));
  await e.close();
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
