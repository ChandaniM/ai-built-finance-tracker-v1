// QA S4 flow. Usage: NODE_PATH=.tools/node_modules PUPPETEER_CACHE_DIR=.tools/browsers node flow.js <width> <tag>
const puppeteer = require('puppeteer');
const R = '/Users/chandanim/Development/Claude/finance-tracker/';
const OUT = R + 'docs/qa/sprint4-screens/';
const FX = R + 'docs/qa/sprint4-screens/fixtures/';
const TF = R + 'tests/fixtures/';
const B = 'http://localhost:8000';
const W = parseInt(process.argv[2] || '1280', 10);
const TAG = process.argv[3] || String(Date.now());
const PW = 'correct horse battery staple';
const wait = ms => new Promise(r => setTimeout(r, ms));
const log = (...a) => console.log(...a);
const shot = (pg, n) => pg.screenshot({ path: `${OUT}${W}-${n}.png`, fullPage: true });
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
async function upload(pg, file) {
  await pg.goto(B + '/imports/');
  const inp = await pg.$('#statement');
  await inp.uploadFile(file);
  await Promise.all([pg.waitForNavigation(), pg.click('form[enctype] button[type=submit]')]);
}
const text = pg => pg.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
(async () => {
  const b = await puppeteer.launch({ headless: true });
  const pg = await b.newPage();
  await pg.setViewport({ width: W, height: 900 });
  const email = `qa-s4-${TAG}-a@example.test`;
  await signup(pg, email);
  log('USER', email);

  // ---- Flow 1: wrong guess -> mapping -> preview -> tags -> confirm
  await upload(pg, FX + 'wrong_guess.csv');
  log('after upload url', pg.url());
  await shot(pg, '01-mapping-guess');
  const guess = await pg.evaluate(() => [...document.querySelectorAll('select[name^=col_]')].map(s => [s.closest('tr').querySelector('th').innerText.trim(), s.value]));
  log('GUESS', JSON.stringify(guess));
  log('overflow-x', await pg.evaluate(() => document.documentElement.scrollWidth - innerWidth));
  // fix: Txn Date -> date, Value Date -> ignore
  const sel = await pg.evaluate(() => [...document.querySelectorAll('select[name^=col_]')].map(s => [s.name, s.closest('tr').querySelector('th').innerText.trim()]));
  for (const [n, h] of sel) {
    if (h === 'Txn Date') await pg.select(`select[name=${n}]`, 'date');
    if (h === 'Value Date') await pg.select(`select[name=${n}]`, '-');
  }
  await shot(pg, '02-mapping-corrected');
  await Promise.all([pg.waitForNavigation(), pg.click('main form:not([action]) button.btn[type=submit]')]);
  log('after mapping url', pg.url());
  await shot(pg, '03-preview');
  log('PREVIEW', (await text(pg)).slice(0, 700));
  // tag row 5 transfer, row 6 investment
  const tagopts = await pg.evaluate(() => [...document.querySelectorAll('select[name=tag_5] option')].map(o => o.value + '=' + o.textContent));
  log('tag options', JSON.stringify(tagopts));
  await pg.select('select[name=tag_5]', 'transfer');
  await pg.select('select[name=tag_6]', 'investment');
  await Promise.all([pg.waitForNavigation(), pg.click('#tag-form button[type=submit]')]);
  await shot(pg, '04-preview-tagged');
  log('COUNTED', await pg.evaluate(() => document.getElementById('tag-totals').innerText.replace(/\s+/g, ' ')));
  log('row5 desc', await pg.evaluate(() => [...document.querySelectorAll('td.nm')].map(e => e.innerText).filter(t => /TRANSFER|SIP/.test(t)).join(' | ')));
  log('has ack checkbox', !!(await pg.$('#ack')));
  const batchUrl = pg.url();
  await Promise.all([pg.waitForNavigation(), pg.click('form[action*=bank-confirm] button.btn')]);
  log('after confirm url', pg.url());
  log('CONFIRM MSG', (await text(pg)).slice(0, 400));
  await shot(pg, '05-after-confirm');
  await pg.goto(B + '/expenses/');
  await shot(pg, '06-expenses');
  log('EXPENSES', (await text(pg)).slice(0, 900));
  await pg.goto(B + '/dashboard/');
  log('DASH', (await text(pg)).slice(0, 700));
  await shot(pg, '07-dashboard');

  // ---- Flow 2: bad rows, acknowledgement
  await upload(pg, TF + 'bank_bad_rows.csv');
  log('bad rows after upload', pg.url());
  await Promise.all([pg.waitForNavigation(), pg.click('main form:not([action]) button.btn[type=submit]')]);
  log('bad rows preview url', pg.url());
  await shot(pg, '10-preview-skips');
  log('BADPREVIEW', (await text(pg)).slice(0, 1400));
  const ackUrl = pg.url();
  const batchId = ackUrl.match(/imports\/([0-9a-f-]+)\//)[1];
  // bypass attempts: POST without ack to both routes (removing "required")
  for (const route of ['bank-confirm', 'confirm']) {
    const r = await pg.evaluate(async (route, id) => {
      const tok = document.querySelector('input[name=csrfmiddlewaretoken]').value;
      const fd = new URLSearchParams(); fd.append('csrfmiddlewaretoken', tok);
      const res = await fetch(`/imports/${id}/${route}/`, { method: 'POST', body: fd, redirect: 'follow' });
      return { status: res.status, url: res.url, snippet: (await res.text()).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').match(/(would be skipped|Imported \d+ rows?)[^.]*\./)?.[0] };
    }, route, batchId);
    log('BYPASS', route, JSON.stringify(r));
  }
  log('still pending? ', (await (async () => { await pg.goto(ackUrl); return !!(await pg.$('#ack')); })()));
  // keyboard: tab to ack, space, enter
  await pg.focus('#ack');
  await pg.keyboard.press('Space');
  log('ack checked via Space', await pg.evaluate(() => document.getElementById('ack').checked));
  await shot(pg, '11-ack-ticked');
  log('btn text', await pg.evaluate(() => document.querySelector('form[action*=bank-confirm] button.btn').innerText));
  await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Tab').then(() => pg.keyboard.press('Enter'))]);
  log('CONFIRM2 url', pg.url());
  log('CONFIRM2 MSG', (await text(pg)).slice(0, 500));
  await shot(pg, '12-after-confirm-skips');

  // ---- Flow 3: unknown columns -> mapping
  await upload(pg, TF + 'bank_unknown_columns.csv');
  log('UNKNOWN url', pg.url());
  await shot(pg, '20-mapping-unknown');
  log('UNKNOWN', (await text(pg)).slice(0, 600));
  // submit with nothing chosen
  await Promise.all([pg.waitForNavigation(), pg.click('main form:not([action]) button.btn[type=submit]')]);
  log('UNKNOWN submit none ->', pg.url(), (await text(pg)).slice(0, 300));
  await shot(pg, '21-mapping-unknown-error');
  await pg.goto(pg.url());
  // cancel that batch
  await pg.goto(B + '/imports/');
  log('INDEX with pending', (await text(pg)).slice(0, 500));

  // ---- Flow 4: PDF
  await upload(pg, FX + 'fake.pdf');
  log('PDF url', pg.url());
  log('PDF', (await text(pg)).slice(0, 500));
  await shot(pg, '30-pdf');

  // ---- Flow 5: template
  await pg.goto(B + '/imports/template/');
  await shot(pg, '31-template');
  const tpl = await pg.evaluate(async () => { const r = await fetch('/imports/template.csv'); return { s: r.status, ct: r.headers.get('content-type'), cd: r.headers.get('content-disposition'), body: await r.text() }; });
  log('TEMPLATE', JSON.stringify(tpl));

  // ---- Flow 6: user isolation (second user probes first user's batch)
  const ctx = await b.createBrowserContext();
  const p2 = await ctx.newPage();
  await p2.setViewport({ width: W, height: 900 });
  await signup(p2, `qa-s4-${TAG}-b@example.test`);
  for (const s of ['mapping/', 'preview/']) {
    const r = await p2.goto(`${B}/imports/${batchId}/${s}`);
    log('ISOLATION GET', s, r.status());
  }
  await p2.goto(B + '/imports/');
  for (const route of ['bank-confirm', 'confirm', 'cancel']) {
    const r = await p2.evaluate(async (route, id) => {
      const tok = document.querySelector('input[name=csrfmiddlewaretoken]').value;
      const fd = new URLSearchParams(); fd.append('csrfmiddlewaretoken', tok); fd.append('acknowledge_skip', 'on');
      const res = await fetch(`/imports/${id}/${route}/`, { method: 'POST', body: fd, redirect: 'manual' });
      return res.status + ' ' + res.type;
    }, route, batchId);
    log('ISOLATION POST', route, r);
  }
  const r3 = await p2.goto(`${B}/imports/${batchId}/preview/tags/`);
  log('ISOLATION tags GET', r3.status());
  await b.close();
})().catch(e => { console.error('FAIL', e); process.exit(1); });
