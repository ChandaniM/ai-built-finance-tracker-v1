// Phase 'stage': signup, upload unknown_valid.csv, map by hand, print ids. Phase 'confirm': login, select tag WITHOUT saving, confirm.
const puppeteer = require('puppeteer');
const R = '/Users/chandanim/Development/Claude/finance-tracker/';
const OUT = R + 'docs/qa/sprint4-screens/';
const B = 'http://localhost:8000';
const phase = process.argv[2], email = process.argv[3], W = parseInt(process.argv[4] || '1280', 10);
const PW = 'correct horse battery staple';
const text = pg => pg.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
(async () => {
  const b = await puppeteer.launch({ headless: true });
  const pg = await b.newPage(); await pg.setViewport({ width: W, height: 900 });
  if (phase === 'stage') {
    await pg.goto(B + '/accounts/signup/');
    await pg.type('input[type=email]', email); await pg.type('input[type=password]', PW);
    await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
    await pg.click('#consent');
    await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button.btn[type=submit]')]);
    await pg.goto(B + '/imports/');
    await (await pg.$('#statement')).uploadFile(OUT + 'fixtures/unknown_valid.csv');
    await Promise.all([pg.waitForNavigation(), pg.click('form[enctype] button[type=submit]')]);
    console.log('url', pg.url());
    const sels = await pg.evaluate(() => [...document.querySelectorAll('select[name^=col_]')].map(s => [s.name, s.closest('tr').querySelector('th').innerText.trim(), s.value]));
    console.log('GUESS', JSON.stringify(sels));
    await pg.screenshot({ path: `${OUT}${W}-40-mapping-allunknown.png`, fullPage: true });
    // keyboard-only: focus first select and use keyboard to choose values
    const map = { Posted: 'date', Details: 'description', Out: 'debit', In: 'credit', Closing: '-' };
    await pg.focus(`select[name=${sels[0][0]}]`);
    const order = [];
    for (let i = 0; i < sels.length; i++) {
      const [n, h] = sels[i];
      const want = map[h];
      await pg.focus(`select[name=${n}]`);
      // type-ahead via keyboard on the focused select
      const label = { date: 'Date', description: 'Description', debit: 'Debit', credit: 'Credit', '-': 'Ignore' }[want];
      await pg.keyboard.type(label);
      order.push(await pg.evaluate(() => { const e = document.activeElement; return e.name + '=' + e.value + ' focusOutline=' + getComputedStyle(e).outlineStyle + ' ' + getComputedStyle(e).outlineWidth; }));
    }
    console.log('KEYBOARD select', JSON.stringify(order));
    await pg.screenshot({ path: `${OUT}${W}-41-mapping-kbd.png`, fullPage: true });
    // Tab through to the submit and press Enter
    let seen = [];
    for (let i = 0; i < 6; i++) { await pg.keyboard.press('Tab'); seen.push(await pg.evaluate(() => document.activeElement.tagName + ':' + (document.activeElement.innerText || document.activeElement.name || '').slice(0, 25))); if (/Continue|Next|Preview|Review|Save/i.test(seen[seen.length - 1])) break; }
    console.log('TAB after selects', JSON.stringify(seen));
    await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
    console.log('after mapping', pg.url());
    console.log((await text(pg)).slice(0, 300));
    // keyboard tab order on preview
    const tabs = [];
    await pg.evaluate(() => document.activeElement.blur());
    for (let i = 0; i < 40; i++) { await pg.keyboard.press('Tab'); tabs.push(await pg.evaluate(() => { const e = document.activeElement; const c = getComputedStyle(e); return e.tagName + (e.name ? '[' + e.name + ']' : '') + '|' + (e.innerText || '').slice(0, 18) + '|' + c.outlineStyle + c.outlineWidth; })); }
    console.log('PREVIEW TAB', JSON.stringify(tabs.slice(8, 40)));
    console.log('IDS', pg.url());
  } else {
    await pg.goto(B + '/accounts/login/');
    await pg.type('input[type=email]', email); await pg.type('input[type=password]', PW);
    await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
    await pg.goto(B + '/imports/');
    const href = await pg.evaluate(() => [...document.querySelectorAll('a')].map(a => a.href).find(h => /preview/.test(h)));
    console.log('preview link', href);
    await pg.goto(href);
    await pg.select('select[name=tag_5]', 'transfer');   // chosen but NOT saved
    await pg.select('select[name=tag_6]', 'investment');
    await Promise.all([pg.waitForNavigation(), pg.click('form[action*=bank-confirm] button.btn')]);
    console.log('MSG', (await text(pg)).slice(0, 200));
  }
  await b.close();
})().catch(e => { console.error('FAIL', e); process.exit(1); });
