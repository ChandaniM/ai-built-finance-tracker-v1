// Run: cd finance-tracker && NODE_PATH=.tools/node_modules PUPPETEER_CACHE_DIR=.tools/browsers node docs/qa/sprint7-screens/live.js
const puppeteer = require('puppeteer');
const { execSync } = require('child_process');
const ROOT = '/Users/chandanim/Development/Claude/finance-tracker';
const OUT = ROOT + '/docs/qa/sprint7-screens/';
const PDF = ROOT + '/.tools/qa/slip.pdf';
const CSV = ROOT + '/.tools/qa/good.csv';
const B = 'http://localhost:8000';
const PW = 'correct horse battery staple';
const log = (...a) => console.log(...a);
const tag = Date.now();

function py(file, env) {
  const e = Object.entries(env).map(([k, v]) => `-e ${k}=${v}`).join(' ');
  return execSync(`docker compose exec -T ${e} app python manage.py shell < ${OUT}${file}`, { cwd: ROOT }).toString();
}
function count(email, mark, label) {
  const o = py('count.py', { QA_EMAIL: email, QA_MARK: mark });
  log(`--- COUNT ${label} ---\n` + o.trim());
  return o;
}

async function signup(pg, email) {
  await pg.goto(B + '/accounts/signup/');
  await pg.type('input[type=email]', email);
  await pg.type('input[type=password]', PW);
  await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
  if (pg.url().includes('/consent')) {
    await pg.click('#consent');
    await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button.btn[type=submit]')]);
  }
}
async function seed(pg, mark) {
  await pg.goto(B + '/onboarding/step-1/');
  await pg.type('#name', 'Asha Verma'); await pg.type('#age', '28');
  await pg.type('#salary', '85,000'); await pg.type('#ctc', '13,20,000');
  await (await pg.$('#slip')).uploadFile(PDF);
  await Promise.all([pg.waitForNavigation(), pg.click('form.card button[type=submit]')]);
  for (const [amt, n] of [['250', 'tea'], ['1,200', 'groceries']]) {
    await pg.goto(B + '/expenses/');
    await pg.$eval('#amount', e => e.value = '');
    await pg.type('#amount', amt);
    await pg.$eval('#note', e => e.value = '');
    await pg.type('#note', `${mark}-${n}`);
    await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button[type=submit]')]);
  }
  await pg.goto(B + '/imports/');
  await (await pg.$('#statement')).uploadFile(CSV);
  await Promise.all([pg.waitForNavigation(), pg.click('form[enctype] button[type=submit]')]);
  log('staged upload page h2s', await pg.$$eval('h2', h => h.map(x => x.textContent.trim())));
}

async function deleteAllViaDialog(pg, ctxBrowser, W, t, email) {
  await pg.goto(B + '/account/');
  const cookies = await pg.cookies();
  await pg.screenshot({ path: `${OUT}${t}-01-account.png`, fullPage: true });
  await pg.click('[data-open-delete]');
  await new Promise(r => setTimeout(r, 400));
  const dlg = await pg.evaluate(() => { const d = document.getElementById('dlg'); const r = d.getBoundingClientRect(); return { open: d.open, w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), vw: innerWidth, overflowX: document.documentElement.scrollWidth > innerWidth, focus: document.activeElement.name, heading: d.querySelector('h2').textContent }; });
  log(t, 'DIALOG', JSON.stringify(dlg));
  await pg.screenshot({ path: `${OUT}${t}-02-dialog.png` });
  // wrong word
  await pg.type('dialog input[name=confirm]', 'delete');
  await Promise.all([pg.waitForNavigation(), pg.click('dialog button.danger')]);
  log(t, 'WRONG WORD ->', pg.url(), 'err', await pg.$$eval('.err', e => e.map(x => x.textContent.trim())), 'h1/h2', await pg.$$eval('h2', e => e.map(x => x.textContent.trim())));
  await pg.screenshot({ path: `${OUT}${t}-03-wrong-word.png`, fullPage: true });
  // empty
  await pg.goto(B + '/account/'); await pg.click('[data-open-delete]');
  await Promise.all([pg.waitForNavigation(), pg.click('dialog button.danger')]);
  log(t, 'EMPTY ->', pg.url(), 'status err', await pg.$$eval('.err', e => e.map(x => x.textContent.trim())));
  // Verify nothing deleted yet
  // correct
  await pg.goto(B + '/account/'); await pg.click('[data-open-delete]');
  await pg.type('dialog input[name=confirm]', 'DELETE');
  await Promise.all([pg.waitForNavigation(), pg.click('dialog button.danger')]);
  log(t, 'DELETED ->', pg.url().replace(/r=.*/, 'r=<signed>'));
  log(t, 'RECEIPT', (await pg.$eval('.callout', e => e.textContent.replace(/\s+/g, ' ').trim())));
  log(t, 'h1', await pg.$eval('h1', e => e.textContent), 'overflowX', await pg.evaluate(() => document.documentElement.scrollWidth > innerWidth));
  await pg.screenshot({ path: `${OUT}${t}-04-deleted.png`, fullPage: true });
  const receiptUrl = pg.url();
  // session ended: reuse the old cookie in a fresh context
  const c2 = await ctxBrowser.createBrowserContext(); const p2 = await c2.newPage();
  await p2.setCookie(...cookies.map(c => ({ name: c.name, value: c.value, domain: 'localhost', path: '/' })));
  await p2.goto(B + '/account/'); log(t, 'OLD COOKIE /account/ ->', p2.url());
  await p2.goto(B + '/expenses/'); log(t, 'OLD COOKIE /expenses/ ->', p2.url());
  // login fails
  const c3 = await ctxBrowser.createBrowserContext(); const p3 = await c3.newPage(); await p3.setViewport({ width: W, height: 800 });
  await p3.goto(B + '/accounts/login/');
  await p3.type('input[type=email]', email); await p3.type('input[type=password]', PW);
  await Promise.all([p3.waitForNavigation(), p3.keyboard.press('Enter')]);
  log(t, 'LOGIN AFTER DELETE ->', p3.url(), 'msg', await p3.$$eval('.err,[role=alert],.callout', e => e.map(x => x.textContent.replace(/\s+/g, ' ').trim())));
  await p3.screenshot({ path: `${OUT}${t}-05-login-fails.png`, fullPage: true });
  // replay of receipt URL
  await p3.goto(receiptUrl); log(t, 'RECEIPT REPLAY ->', p3.url().replace(/r=.*/, 'r=<signed>'));
  await p3.goto(B + '/account/deleted/?r=forged'); log(t, 'FORGED RECEIPT ->', p3.url());
}

(async () => {
  const browser = await puppeteer.launch({ headless: true });
  const base = py('count.py', { QA_EMAIL: 'nobody@none.test', QA_MARK: 'zzzzzz' });
  const baseFiles = JSON.parse(base.match(/MEDIA_FILES (\[.*\])/)[1].replace(/'/g, '"'));
  log('BASELINE media files', baseFiles.length);

  for (const [W, H, t] of [[1280, 800, 'w1280'], [390, 844, 'w390']]) {
    const ctx = await browser.createBrowserContext(); const pg = await ctx.newPage(); await pg.setViewport({ width: W, height: H });
    const email = `qa-s7-${t}-${tag}@example.test`; const mark = `QAS7${t}${tag}`;
    await signup(pg, email);
    await seed(pg, mark);
    const before = count(email, mark, `${t} BEFORE`);
    const uid = before.match(/id (\d+)/)[1];
    const mine = JSON.parse(before.match(/MEDIA_FILES (\[.*\])/)[1].replace(/'/g, '"')).filter(f => !baseFiles.includes(f));
    log(t, 'MY MEDIA FILES', JSON.stringify(mine));
    if (t === 'w1280') {
      // delete one slip via UI
      await pg.goto(B + '/account/');
      log(t, 'slip rows', await pg.$$eval('.slip-row', r => r.length));
      await pg.screenshot({ path: `${OUT}${t}-00-slip-before.png`, fullPage: true });
      await Promise.all([pg.waitForNavigation(), pg.click('.slip-row button[type=submit]')]);
      log(t, 'after slip delete', pg.url(), 'flash', await pg.$$eval('[role=status]', e => e.map(x => x.textContent.trim())), 'slip rows', await pg.$$eval('.slip-row', r => r.length));
      await pg.screenshot({ path: `${OUT}${t}-00-slip-after.png`, fullPage: true });
      const mid = count(email, mark, `${t} AFTER SLIP DELETE`);
      log(t, 'files now', mid.match(/MEDIA_FILES (\[.*\])/)[1].split(',').filter(f => mine.some(m => f.includes(m))).length, 'of mine remain');
      log(py('audit.py', { QA_UID: uid }).trim());
    }
    await deleteAllViaDialog(pg, browser, W, t, email);
    const after = count(email, mark, `${t} AFTER DELETE-ALL`);
    const left = JSON.parse(after.match(/MEDIA_FILES (\[.*\])/)[1].replace(/'/g, '"')).filter(f => mine.includes(f));
    log(t, 'MY FILES LEFT', JSON.stringify(left));
    log(py('audit.py', { QA_UID: uid }).trim());
  }
  await browser.close();
})().catch(e => { console.error('FAIL', e); process.exit(1); });
