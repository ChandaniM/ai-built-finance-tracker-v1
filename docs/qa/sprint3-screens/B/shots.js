// Tester 2 browser checks: /imports/ at 1280 and 390. Run: PUPPETEER_CACHE_DIR=.tools/browsers node (from .tools)
const p = require('/Users/chandanim/Development/Claude/finance-tracker/.tools/node_modules/puppeteer');
const OUT = '/Users/chandanim/Development/Claude/finance-tracker/docs/qa/sprint3-screens/B/';
const FX = '/Users/chandanim/Development/Claude/finance-tracker/tests/fixtures/';
const B = 'http://localhost:8000';
const wait = ms => new Promise(r => setTimeout(r, ms));
(async () => {
  const b = await p.launch({ headless: true });
  for (const [w, h] of [[1280, 800], [390, 844]]) {
    const pg = await b.newPage(); await pg.setViewport({ width: w, height: h });
    await pg.goto(B + '/accounts/login/');
    if (await pg.$('input[type=email]')) {
      await pg.type('input[type=email]', 'qa-b-throwaway@example.com');
      await pg.type('input[type=password]', 'correct horse battery staple');
      await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
    }
    await pg.goto(B + '/imports/');
    console.log(w, 'url', pg.url());
    await pg.screenshot({ path: `${OUT}b-01-upload-${w}.png`, fullPage: true });
    const up = async (f) => { const i = await pg.$('#statement'); await i.uploadFile(FX + f); await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button[type=submit]')]); };
    await up('wrong_type_fake.exe');
    await pg.screenshot({ path: `${OUT}b-02-rejected-exe-${w}.png`, fullPage: true });
    await up('bank_bad_rows.csv');
    await pg.screenshot({ path: `${OUT}b-03-error-list-${w}.png`, fullPage: true });
    const m = await pg.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, tbl: !!document.querySelector('table'), btns: [...document.querySelectorAll('button')].map(x => { const r = x.getBoundingClientRect(); return x.textContent.trim() + ':' + Math.round(r.width) + 'x' + Math.round(r.height); }), caption: document.querySelector('caption') && document.querySelector('caption').textContent }));
    console.log(w, JSON.stringify(m));
    if (w === 1280) {
      await pg.keyboard.press('Tab'); await pg.focus('button[type=submit]');
      await pg.screenshot({ path: `${OUT}b-04-focus-${w}.png` });
      const [cf] = await Promise.all([pg.waitForNavigation(), pg.click('form[action*=confirm] button')]);
      await pg.screenshot({ path: `${OUT}b-05-confirmed-${w}.png`, fullPage: true });
    } else {
      await pg.click('form[action*=cancel] button'); await wait(800);
      await pg.screenshot({ path: `${OUT}b-05-cancelled-${w}.png`, fullPage: true });
    }
    await pg.close();
  }
  await b.close();
})();
