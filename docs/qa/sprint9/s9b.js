'use strict';
// Part 2 of the Sprint 9 tester script: T-104, Profit/Loss wording, 390 px pass, cleanup.
const fs = require('fs');
const path = require('path');
const { FIXTURES, sleep } = require('../../../tests/e2e/lib');
const J = require('../../../tests/e2e/journeys');

const OUT = __dirname;
const norm = (s) => s.replace(/[\s ]+/g, ' ');

exports.run = async (S) => {
  const { browser, A, B, shot, ok, phase, fill, submit, bodyText, profileState, txState, dj, HEAD } = S;
  const p = A.page;
  const catRows = async (page) => page.evaluate(() => [...document.querySelectorAll('section[aria-labelledby=cat-h] li.exp-row')].map((li) => ({
    name: li.querySelector('.exp-note').textContent.trim(),
    n: li.querySelector('.muted').textContent.trim(),
    rename: li.querySelector('a[href$="/rename/"]').getAttribute('href'),
    del: li.querySelector('a[href$="/delete/"]').getAttribute('href'),
  })));
  const addCat = async (page, name) => {
    await fill(page, '#name', name);
    return submit(page, 'form[action$="/categories/"] button[type=submit]');
  };
  const importedRows = (page) => page.evaluate(() => [...document.querySelectorAll('li.exp-row')].filter((li) => li.querySelector('select')).map((li) => ({
    sel: li.querySelector('select').id, pk: li.querySelector('select').id.replace('cat-', ''),
    action: li.querySelector('form').getAttribute('action'), text: li.textContent.replace(/\s+/g, ' ').trim(),
    inputs: li.querySelectorAll('input:not([type=hidden])').length,
  })));

  A.journey = 'T-104';
  let rowPk, catUrls = {};
  await phase('t104-add-rename', async () => {
    await A.go('/categories/', 'categories');
    await shot(A, '104-categories-1280');
    let rows = await catRows(p);
    console.log('  default categories:', rows.map((r) => r.name + '(' + r.n + ')').join(', '));
    await ok(A, 'categories page lists defaults incl. Other with counts', rows.length >= 2 && rows.some((r) => r.name === 'Other'), JSON.stringify(rows));
    await addCat(p, '  Travel   Cab  ');
    rows = await catRows(p);
    const t = await bodyText(p);
    await ok(A, 'add: "Travel Cab" (trimmed, spaces collapsed) appears, before Other, with success message', rows.some((r) => r.name === 'Travel Cab') && rows[rows.length - 1].name === 'Other' && /Category added/.test(t), JSON.stringify(rows.map((r) => r.name)));
    // errors
    const long51 = await p.evaluate(async () => {
      const fd = new FormData(); fd.append('csrfmiddlewaretoken', document.querySelector('input[name=csrfmiddlewaretoken]').value); fd.append('name', 'y'.repeat(51));
      const r = await fetch('/categories/', { method: 'POST', body: fd, credentials: 'same-origin' }); const t = await r.text();
      return { status: r.status, msg: /50 characters/.test(t) };
    });
    await ok(A, 'add 51 chars (server side, bypassing maxlength): 400 "50 characters at most"', long51.status === 400 && long51.msg, JSON.stringify(long51));
    for (const [val, re, label] of [['', /Enter a category name/, 'empty'], ['travel cab', /already have a category/, 'duplicate ignoring case'], ['   ', /Enter a category name/, 'spaces only']]) {
      const resp = await addCat(p, val);
      const tt = await bodyText(p);
      await ok(A, `add ${label}: refused with message (400)`, resp.status() === 400 && re.test(tt), `${resp.status()} ${tt.slice(0, 200)}`);
    }
    // markup in a name is escaped
    await addCat(p, '<b>Bold</b>');
    const html = await p.content();
    await ok(A, 'name with markup is escaped (no live <b> tag in the list)', !/<b>Bold<\/b>/.test(html.replace(/<h1[\s\S]*?<\/h1>/, '')) && /&lt;b&gt;Bold/.test(html), 'checked page html');
    // rename it to something sane
    rows = await catRows(p);
    const bold = rows.find((r) => /Bold/.test(r.name));
    await p.goto(require('../../../tests/e2e/lib').BASE + bold.rename, { waitUntil: 'networkidle0' });
    await fill(p, '#name', 'Temp');
    await submit(p, 'button[type=submit]');
    rows = await catRows(p);
    await ok(A, 'rename works (list shows Temp, not the old name)', rows.some((r) => r.name === 'Temp') && !rows.some((r) => /Bold/.test(r.name)));
    // rename to existing name refused
    const temp = rows.find((r) => r.name === 'Temp');
    await p.goto(require('../../../tests/e2e/lib').BASE + temp.rename, { waitUntil: 'networkidle0' });
    await fill(p, '#name', 'OTHER');
    const rr = await submit(p, 'button[type=submit]');
    await ok(A, 'rename to an existing name (case-insensitive) refused', rr.status() === 400 && /already have a category/.test(await bodyText(p)));
    rows = await catRows(p);
    catUrls = Object.fromEntries(rows.map((r) => [r.name, r]));
  });

  await phase('t104-recategorise', async () => {
    await A.go('/expenses/?month=2026-10', 'expenses Oct');
    await shot(A, '104-expenses-imported-1280');
    const imp = await importedRows(p);
    await ok(A, 'imported rows have a category select + button and NO amount/date inputs', imp.length > 0 && imp.every((r) => r.inputs === 0), JSON.stringify(imp.slice(0, 2)));
    const target = imp.find((r) => /GROCERY|RENT/i.test(r.text)) || imp[0];
    rowPk = target.pk;
    const before = txState(A.email);
    const optVal = await p.$eval(`#${target.sel}`, (s) => [...s.options].find((o) => o.textContent.trim() === 'Travel Cab').value);
    await p.select(`#${target.sel}`, optVal);
    await submit(p, `#${target.sel} ~ button`);
    const t = await bodyText(p);
    await ok(A, 'imported row category changed (message + list shows Travel Cab on that row)', /Category changed/.test(t) && new RegExp('Travel Cab').test(t), t.slice(0, 300));
    const after = txState(A.email);
    const diff = before.rows.map((r, i) => (JSON.stringify(r) === JSON.stringify(after.rows[i]) ? null : [r, after.rows[i]])).filter(Boolean);
    console.log('  rows changed by recategorise:', JSON.stringify(diff));
    await ok(A, 'only the category column changed (date, amount, note identical), one row', diff.length === 1 && diff[0][0].slice(0, 4).join('|') === diff[0][1].slice(0, 4).join('|') && diff[0][1][4] === 'Travel Cab', JSON.stringify(diff));
    // tamper: extra fields
    const res = await p.evaluate(async (info) => {
      const tok = document.querySelector('input[name=csrfmiddlewaretoken]').value;
      const fd = new FormData();
      fd.append('csrfmiddlewaretoken', tok); fd.append('category', info.cat);
      fd.append('amount', '1.00'); fd.append('txn_date', '2020-01-01'); fd.append('note', 'TAMPERED'); fd.append('type', 'income'); fd.append('user', '1');
      const r = await fetch(info.action, { method: 'POST', body: fd, credentials: 'same-origin' });
      const e = await fetch(info.action.replace('/category/', '/edit/'), { method: 'GET', credentials: 'same-origin' });
      const fd2 = new FormData(); fd2.append('csrfmiddlewaretoken', tok); fd2.append('amount', '1.00'); fd2.append('txn_date', '01/01/2020'); fd2.append('note', 'TAMPERED'); fd2.append('category', info.cat);
      const e2 = await fetch(info.action.replace('/category/', '/edit/'), { method: 'POST', body: fd2, credentials: 'same-origin' });
      const fd3 = new FormData(); fd3.append('csrfmiddlewaretoken', tok);
      const d = await fetch(info.action.replace('/category/', '/delete/'), { method: 'POST', body: fd3, credentials: 'same-origin' });
      const nt = new FormData(); nt.append('category', info.cat);
      const csrf = await fetch(info.action, { method: 'POST', body: nt, credentials: 'same-origin' });
      return { recat: r.status, editGet: e.status, editPost: e2.status, delPost: d.status, noCsrf: csrf.status };
    }, { action: target.action, cat: optVal });
    const s2 = txState(A.email);
    console.log('  tamper statuses', JSON.stringify(res));
    await ok(A, 'amount/date/note cannot be changed on an imported row (extra POST fields ignored; edit/delete URLs 404)', JSON.stringify(s2.rows) === JSON.stringify(after.rows) && res.editGet === 404 && res.editPost === 404 && res.delPost === 404, JSON.stringify(res));
    await ok(A, 'recategorise POST without CSRF token -> 403', res.noCsrf === 403, String(res.noCsrf));
    await ok(A, 'a bad category id is refused', await p.evaluate(async (info) => {
      const fd = new FormData(); fd.append('csrfmiddlewaretoken', document.querySelector('input[name=csrfmiddlewaretoken]').value); fd.append('category', 'not-a-uuid');
      const r = await fetch(info.action, { method: 'POST', body: fd, credentials: 'same-origin' }); return r.status === 400;
    }, { action: target.action }));
    // totals: the category does not change spending; confirm dashboard still ok
    await A.go('/dashboard/?month=2026-10', 'dashboard');
    const spend = norm(await A.text('section[aria-labelledby=spend-h] .kpi__v'));
    await ok(A, 'dashboard spending unchanged by re-categorising (34,601.01)', /34,601\.01/.test(spend), spend);
    const dashT = await bodyText(p);
    console.log('  dashboard mentions category?', /categor/i.test(dashT));
  });

  await phase('t104-rename-everywhere', async () => {
    await A.go('/categories/', 'categories');
    let rows = await catRows(p);
    const tc = rows.find((r) => r.name === 'Travel Cab');
    await p.goto(require('../../../tests/e2e/lib').BASE + tc.rename, { waitUntil: 'networkidle0' });
    await fill(p, '#name', 'Cab Rides');
    await submit(p, 'button[type=submit]');
    const where = {};
    await A.go('/expenses/?month=2026-10', 'expenses Oct');
    const t = await bodyText(p);
    where.list = /Cab Rides/.test(t) && !/Travel Cab/.test(t);
    where.addFormSelect = await p.evaluate(() => [...document.querySelectorAll('select#category option, select[name=category] option')].some((o) => o.textContent.trim() === 'Cab Rides'));
    where.rowSelect = await p.evaluate(() => [...document.querySelectorAll('li.exp-row select')].some((s) => [...s.options].some((o) => o.textContent.trim() === 'Cab Rides')));
    const row = await p.evaluate(() => { const li = [...document.querySelectorAll('li.exp-row')].find((l) => /Cab Rides/.test(l.textContent)); return !!li; });
    where.rowShowsNew = row;
    await shot(A, '104-after-rename-expenses-1280');
    await ok(A, 'rename shows everywhere: expenses list, add-expense dropdown, per-row dropdowns', where.list && where.addFormSelect && where.rowSelect, JSON.stringify(where));
    // manual expense with the renamed category + edit form
    await fill(p, '#date', '07/10/2026'); await fill(p, '#amount', '99'); await fill(p, '#note', 'S9 manual');
    const opt = await p.$eval('select#category', (s) => [...s.options].find((o) => o.textContent.trim() === 'Cab Rides').value).catch(() => null);
    if (opt) await p.select('select#category', opt);
    await submit(p, 'main form:has(#amount) button[type=submit]');
    const t2 = await bodyText(p);
    await ok(A, 'manual expense created in the renamed category shows it', /S9 manual/.test(t2) && /Cab Rides/.test(t2), t2.slice(0, 200));
  });

  await phase('t104-delete', async () => {
    await A.go('/categories/', 'categories');
    let rows = await catRows(p);
    // unused: Temp
    const temp = rows.find((r) => r.name === 'Temp');
    await p.goto(require('../../../tests/e2e/lib').BASE + temp.del, { waitUntil: 'networkidle0' });
    const t = await bodyText(p);
    await shot(A, '104-delete-unused-1280');
    await ok(A, 'delete unused: confirm page says no expenses use it', /No expenses use this category/.test(t), t.slice(0, 200));
    await submit(p, 'button.btn--danger');
    rows = await catRows(p);
    await ok(A, 'unused category deleted', !rows.some((r) => r.name === 'Temp') && /Category deleted/.test(await bodyText(p)));
    // used: Cab Rides has 2 rows
    const cr = rows.find((r) => r.name === 'Cab Rides');
    await ok(A, 'Cab Rides is listed as used (2 transactions)', /2 transactions/.test(cr.n), cr.n);
    const before = txState(A.email);
    await p.goto(require('../../../tests/e2e/lib').BASE + cr.del, { waitUntil: 'networkidle0' });
    await shot(A, '104-delete-used-1280');
    const t2 = await bodyText(p);
    await ok(A, 'delete used: page says 2 transactions will move to Other, has a tick box', /2 transactions use this category/.test(t2) && /move them to Other/.test(t2) && await p.$('#move') !== null, t2.slice(0, 300));
    const r1 = await submit(p, 'button.btn--danger');
    const afterNoTick = txState(A.email);
    rows = null;
    await ok(A, 'delete used WITHOUT the tick: refused, category and rows kept', r1.status() === 400 && JSON.stringify(afterNoTick.rows) === JSON.stringify(before.rows) && /Confirm to move them to Other/.test(await bodyText(p)), String(r1.status()));
    await p.click('#move');
    await submit(p, 'button.btn--danger');
    const after = txState(A.email);
    const cats = (await catRows(p)).map((r) => r.name);
    const moved = after.rows.filter((r) => r[4] === 'Other').length - before.rows.filter((r) => r[4] === 'Other').length;
    await ok(A, 'delete used WITH the tick: category gone, its 2 rows now in Other, nothing lost', !cats.includes('Cab Rides') && moved === 2 && after.n === before.n, JSON.stringify({ cats, moved, n: [before.n, after.n] }));
    // Other cannot be deleted
    const other = (await catRows(p)).find((r) => r.name === 'Other');
    const resp = await p.goto(require('../../../tests/e2e/lib').BASE + other.del, { waitUntil: 'networkidle0' });
    const t3 = await bodyText(p);
    await ok(A, '"Other" cannot be deleted (explained, no delete button)', /Other is where moved expenses go/.test(t3) && await p.$('button.btn--danger') === null, t3.slice(0, 200));
    const fb = await p.evaluate(async () => 0);
    // direct POST delete on Other
    const dr = await p.evaluate(async (u) => { const fd = new FormData(); const r0 = await fetch(u); const h = await r0.text(); const m = /name="csrfmiddlewaretoken" value="([^"]+)"/.exec(document.cookie ? h : h); return 0; }, other.del);
    const csrf = await p.evaluate(() => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || '');
    const dres = await p.evaluate(async (a) => { const fd = new FormData(); fd.append('csrfmiddlewaretoken', a.t); fd.append('move', 'yes'); const r = await fetch(a.u, { method: 'POST', body: fd, credentials: 'same-origin' }); return r.status; }, { u: other.del, t: csrf });
    const stillOther = (await (async () => { await A.go('/categories/', 'categories'); return catRows(p); })()).some((r) => r.name === 'Other');
    await ok(A, 'direct POST delete of "Other" is refused and Other remains', dres === 400 && stillOther, String(dres));
  });

  await phase('t104-isolation', async () => {
    await B.page.bringToFront();
    await B.go('/expenses/', 'B expenses');
    await B.go('/categories/', 'B categories');
    const brows = await catRows(B.page);
    await ok(B, 'user B sees only own category list (no Temp / Cab Rides / A names)', !brows.some((r) => /Temp|Cab Rides|Travel/.test(r.name)), JSON.stringify(brows.map((r) => r.name)));
    // A's category pk and A's expense pk
    await A.page.bringToFront();
    await A.go('/categories/', 'A categories');
    const arows = await catRows(p);
    const a1 = arows.find((r) => r.name !== 'Other');
    await A.go('/expenses/?month=2026-10', 'A expenses');
    const imp = await importedRows(p);
    const aAction = imp[0].action;
    const bpage = B.page;
    await bpage.bringToFront();
    const results = await bpage.evaluate(async (a) => {
      const tok = (document.cookie.match(/csrftoken=([^;]+)/) || [])[1];
      const f = async (url, method, extra) => { const fd = new FormData(); fd.append('csrfmiddlewaretoken', tok); for (const [k, v] of Object.entries(extra || {})) fd.append(k, v); const r = await fetch(url, { method, body: method === 'POST' ? fd : undefined, credentials: 'same-origin' }); return r.status; };
      return {
        renameGet: await f(a.rename, 'GET'), renamePost: await f(a.rename, 'POST', { name: 'Pwned' }),
        deleteGet: await f(a.del, 'GET'), deletePost: await f(a.del, 'POST', { move: 'yes' }),
        recatGet: await f(a.action, 'GET'), recatPost: await f(a.action, 'POST', { category: a.cat }),
      };
    }, { rename: a1.rename, del: a1.del, action: aAction, cat: a1.rename.split('/')[2] });
    console.log('  B vs A statuses', JSON.stringify(results));
    await ok(B, 'isolation: B gets 404 on A\'s category rename/delete and expense recategorise (GET and POST)', Object.values(results).every((x) => x === 404), JSON.stringify(results));
    await A.page.bringToFront();
    const names = (await (async () => { await A.go('/categories/', 'A categories'); return catRows(p); })()).map((r) => r.name);
    await ok(A, 'A\'s categories unaffected by B', names.includes(a1.name) && !names.includes('Pwned'));
    // B recategorising B's own row into A's category
    const bimp = await (async () => { await B.go('/imports/', 'x'); return null; })();
    // (B has no imported rows; manual-row recategorise into A's category id)
    await bpage.bringToFront();
    await B.go('/expenses/', 'B expenses');
    await fill(bpage, '#amount', '12'); await fill(bpage, '#note', 'B own');
    await submit(bpage, 'button[type=submit]');
    const bs = txState(B.email);
    const bpk = dj(HEAD + `u=get_user_model().objects.get(email=${JSON.stringify(B.email)})
print(Transaction.objects.unscoped().filter(user=u).first().pk)`);
    const acat = dj(HEAD + `u=get_user_model().objects.get(email=${JSON.stringify(A.email)})
print(Category.objects.unscoped().filter(user=u).exclude(name='Other').first().pk)`);
    const x = await bpage.evaluate(async (a) => { const fd = new FormData(); fd.append('csrfmiddlewaretoken', (document.cookie.match(/csrftoken=([^;]+)/) || [])[1]); fd.append('category', a.cat); const r = await fetch(`/expenses/${a.pk}/category/`, { method: 'POST', body: fd, credentials: 'same-origin' }); return r.status; }, { pk: bpk, cat: acat });
    const bs2 = txState(B.email);
    await A.page.bringToFront();
    await ok(B, 'B cannot move own expense into A\'s category (refused, unchanged)', x === 400 && JSON.stringify(bs2.rows) === JSON.stringify(bs.rows), String(x));
  });

  await phase('t104-nojs', async () => {
    await p.setJavaScriptEnabled(false);
    await A.go('/categories/', 'categories no JS');
    await addCat(p, 'NoJS Cat');
    let rows = await catRows(p);
    await ok(A, 'JS off: add category works', rows.some((r) => r.name === 'NoJS Cat'));
    await A.go('/expenses/?month=2026-10', 'expenses no JS');
    const imp = await importedRows(p);
    const t = imp.find((r) => /ELECTRICITY|GROCERY/i.test(r.text)) || imp[1];
    const optVal = await p.$eval(`#${t.sel}`, (s) => [...s.options].find((o) => o.textContent.trim() === 'NoJS Cat').value);
    await p.select(`#${t.sel}`, optVal);
    await submit(p, `#${t.sel} ~ button`);
    await ok(A, 'JS off: re-categorise an imported row works', /Category changed/.test(await bodyText(p)) && /NoJS Cat/.test(await bodyText(p)));
    await shot(A, '104-nojs-expenses-1280');
    await A.go('/categories/', 'categories no JS');
    rows = await catRows(p);
    const nj = rows.find((r) => r.name === 'NoJS Cat');
    await p.goto(require('../../../tests/e2e/lib').BASE + nj.rename, { waitUntil: 'networkidle0' });
    await fill(p, '#name', 'NoJS Renamed');
    await submit(p, 'button[type=submit]');
    rows = await catRows(p);
    await ok(A, 'JS off: rename works', rows.some((r) => r.name === 'NoJS Renamed'));
    const nr = rows.find((r) => r.name === 'NoJS Renamed');
    await p.goto(require('../../../tests/e2e/lib').BASE + nr.del, { waitUntil: 'networkidle0' });
    await p.click('#move');
    await submit(p, 'button.btn--danger');
    rows = await catRows(p);
    await ok(A, 'JS off: delete used category after tick moves rows to Other', !rows.some((r) => r.name === 'NoJS Renamed') && /Category deleted/.test(await bodyText(p)));
    await p.setJavaScriptEnabled(true);
  });

  // ---------------- Wording ----------------
  A.journey = 'Wording';
  await phase('wording', async () => {
    const pages = [];
    const scan = async (label) => {
      const r = await p.evaluate(() => {
        const html = document.documentElement.outerHTML;
        const visible = document.body.innerText;
        const attrs = [...document.querySelectorAll('[aria-label],[title],[alt]')].map((e) => (e.getAttribute('aria-label') || '') + ' ' + (e.title || '') + ' ' + (e.alt || '')).join(' | ');
        const gain = /\bgains?\b/i;
        const ctx = (s) => { const m = gain.exec(s); return m ? s.slice(Math.max(0, m.index - 40), m.index + 40).replace(/\s+/g, ' ') : null; };
        return { visibleGain: ctx(visible), attrGain: ctx(attrs), srGain: ctx([...document.querySelectorAll('.sr, .sr-only')].map((e) => e.textContent).join(' | ')), profit: /\bProfit\b/.test(visible), loss: /\bLoss\b/.test(visible) };
      });
      pages.push({ label, ...r });
      console.log('  wording scan', label, JSON.stringify(r));
      return r;
    };
    // SIP import: holdings preview
    await A.go('/imports/', 'imports');
    await p.click('label:has(input[name=kind][value=sip])');
    await (await p.$('#statement')).uploadFile(path.join(FIXTURES, 'sip_holdings.csv'));
    await submit(p, 'button[type=submit]');
    await shot(A, 'wording-holdings-preview-1280');
    const pv = await scan('holdings preview');
    await ok(A, 'import preview (holdings) shows no "Gain" anywhere', !pv.visibleGain && !pv.attrGain && !pv.srGain, JSON.stringify(pv));
    await ok(A, 'import preview shows Profit and Loss words', pv.profit && pv.loss);
    const btn = await p.evaluateHandle(() => [...document.querySelectorAll('main button')].find((b) => /^Import \d+ holdings/.test(b.textContent.trim())) || null);
    if (!btn.asElement()) throw new Error('no Import N holdings button');
    await Promise.all([p.waitForNavigation({ waitUntil: 'networkidle0' }), btn.asElement().click()]);
    await sleep(300);
    if (!/dashboard|imports\/?$/.test(A.path())) console.log('  after SIP confirm at', A.path());
    // dashboard KPI with holdings
    await A.go('/dashboard/?month=2026-10&scope=all', 'dashboard scope all');
    await shot(A, 'wording-dashboard-1280');
    const d = await scan('dashboard');
    const gl = norm(await A.text('section[aria-labelledby=gl-h]'));
    await ok(A, 'dashboard investments KPI says Profit (no Gain)', /Profit/.test(gl) && !d.visibleGain && !d.attrGain && !d.srGain, gl.slice(0, 300));
    await A.go('/investments/', 'investments');
    await shot(A, 'wording-investments-1280');
    const inv = await scan('investments page');
    const invT = await bodyText(p);
    await ok(A, 'investments/holdings page says Profit and Loss, no Gain', /Profit/.test(invT) && /Loss/.test(invT) && !inv.visibleGain && !inv.attrGain && !inv.srGain, JSON.stringify(inv));
    // losses: word, glyph, minus
    const loss = await p.evaluate(() => {
      const els = [...document.querySelectorAll('.gl.loss')];
      return els.map((e) => ({ text: e.textContent.replace(/\s+/g, ' ').trim(), glyph: /▼/.test(e.textContent) }));
    });
    console.log('  loss cells (investments)', JSON.stringify(loss));
    await ok(A, 'losses show the word Loss, the glyph and a minus sign', loss.length > 0 && loss.every((l) => /Loss/.test(l.text) && l.glyph && /[-−–]\s?₹/.test(l.text)), JSON.stringify(loss));
    const profits = await p.evaluate(() => [...document.querySelectorAll('.gl.gain')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()));
    await ok(A, 'profits show the word Profit, the glyph and a plus sign', profits.length > 0 && profits.every((x) => /Profit/.test(x) && /▲/.test(x) && /\+\s?₹/.test(x)), JSON.stringify(profits));
    // dashboard loss
    await A.go('/dashboard/?month=2026-10&scope=all', 'dashboard');
    const dl = await p.evaluate(() => [...document.querySelectorAll('section[aria-labelledby=gl-h] .gl, section[aria-labelledby=gl-h] [class*=loss], section[aria-labelledby=gl-h] [class*=gain]')].map((e) => e.textContent.replace(/\s+/g, ' ').trim()));
    console.log('  dashboard gl cells', JSON.stringify(dl));
    for (const [u, l] of [['/expenses/', 'expenses'], ['/account/', 'account'], ['/imports/', 'imports index'], ['/categories/', 'categories'], ['/dashboard/', 'dashboard default'], ['/account/details/edit/', 'edit details']]) {
      await A.go(u, l); const r = await scan(l);
      await ok(A, `no "Gain" on ${l}`, !r.visibleGain && !r.attrGain && !r.srGain, JSON.stringify(r));
    }
    // wording in the privacy export?
    const exp = await p.evaluate(async () => { try { const r = await fetch('/account/export/', { credentials: 'same-origin' }); return { status: r.status, gain: /\bgain\b/i.test(await r.text()) }; } catch (e) { return { err: String(e) }; } });
    console.log('  export check', JSON.stringify(exp));
  });

  // ---------------- 390 px pass ----------------
  await phase('mobile', async () => {
    A.journey = 'S9-390';
    await p.setViewport({ width: 390, height: 844 });
    const overflow = [];
    for (const [u, name] of [['/account/', '118-account-390'], ['/account/details/edit/', '118-edit-390'], ['/categories/', '104-categories-390'], ['/expenses/?month=2026-10', '104-expenses-390'], ['/dashboard/?month=2026-10&scope=all', 'wording-dashboard-390'], ['/investments/', 'wording-investments-390']]) {
      await A.go(u, name); await shot(A, name);
      const m = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth }));
      overflow.push([name, m.sw, m.iw]);
      await ok(A, `no horizontal scroll at 390 on ${name}`, m.sw <= m.iw, JSON.stringify(m));
    }
    // age 17 refusal + warning at 390
    await A.go('/account/details/edit/', 'edit 390');
    await fill(p, '#age', '17');
    await submit(p, 'button[type=submit]');
    await shot(A, '118-age17-390');
    await ok(A, '390: age 17 refused', /You must be 18 or older/.test(await bodyText(p)));
    await A.go('/account/details/edit/', 'edit 390');
    await fill(p, '#salary', '2,00,000'); await fill(p, '#ctc', '5,00,000'); await p.keyboard.press('Tab'); await sleep(300);
    await shot(A, '118-ctc-warning-390');
    await ok(A, '390: CTC warning visible', await p.$eval('#ctc-warning', (e) => !e.hidden));
    // touch targets on the new controls
    const small = await p.evaluate(() => [...document.querySelectorAll('main button, main a.btn, main input, main select')].map((e) => { const r = e.getBoundingClientRect(); return { t: (e.id || e.textContent || e.tagName).trim().slice(0, 20), h: Math.round(r.height), w: Math.round(r.width), vis: r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden' && !e.classList.contains('native') }; }).filter((x) => x.vis && x.h < 44));
    console.log('  edit page controls under 44px high at 390:', JSON.stringify(small));
    await A.go('/expenses/?month=2026-10', 'expenses 390');
    const small2 = await p.evaluate(() => [...document.querySelectorAll('li.exp-row select, li.exp-row button, li.exp-row a')].map((e) => { const r = e.getBoundingClientRect(); return { t: (e.textContent || e.tagName).trim().slice(0, 25), h: Math.round(r.height), w: Math.round(r.width) }; }).filter((x) => x.h < 44).slice(0, 6));
    console.log('  expense-row controls under 44px at 390:', JSON.stringify(small2));
    // same-file warning at 390
    await A.go('/imports/', 'imports 390');
    await p.click('label:has(input[name=kind][value=bank])');
    await (await p.$('#statement')).uploadFile(path.join(FIXTURES, 'bank_statement.csv'));
    await submit(p, 'button[type=submit]');
    if (/\/mapping\/$/.test(A.path())) await submit(p, 'button[type=submit]');
    await shot(A, '101-same-file-preview-390');
    const m = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth, warn: !!document.getElementById('same-file-warning'), al: !!document.getElementById('already-imported') }));
    await ok(A, '390: same-file warning and "already imported" note visible, no overflow', m.warn && m.al && m.sw <= m.iw, JSON.stringify(m));
    await p.setViewport({ width: 1280, height: 800 });
  });

  // ---------------- cleanup: delete-all through the UI ----------------
  await phase('cleanup', async () => {
    for (const R of [A, B]) {
      R.journey = 'cleanup';
      try {
        await R.page.bringToFront();
        await R.page.goto(require('../../../tests/e2e/lib').BASE + '/account/', { waitUntil: 'networkidle0' });
        await R.page.click('[data-open-delete]');
        await R.page.waitForSelector('dialog[open]', { visible: true });
        await R.page.type('dialog input[name=confirm]', 'DELETE');
        await Promise.all([R.page.waitForNavigation({ waitUntil: 'networkidle0' }), R.page.click('dialog button.btn--danger')]);
        R.rec('throwaway user deleted via the app delete-all', R.path() === '/account/deleted/', R.path());
        R.deleted = true;
        await R.deleteMail(R.email);
      } catch (e) { R.rec('cleanup failed', false, e.message); }
    }
    const left = dj(`from django.contrib.auth import get_user_model
print(get_user_model().objects.filter(email__startswith='qa-s9-').count())`);
    console.log('  qa-s9 users left:', left);
  });

  const all = [...A.results, ...B.results];
  // "no console errors" fails whose only content is a 4xx the test provoked on purpose are not product defects
  const provoked = (r) => /^no console errors/.test(r.check) && /(status of 4\d\d)/.test(r.detail || '') && !/pageerror|CSP|status of 5\d\d/.test(r.detail || '');
  const fails = all.filter((r) => !r.ok && !provoked(r));
  const noise = all.filter((r) => !r.ok && provoked(r)).length;
  console.log(`provoked-4xx console notices (expected, from negative tests): ${noise}`);
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(all, null, 1));
  console.log(`\nTOTAL ${all.length} checks, ${all.length - fails.length} pass, ${fails.length} FAIL`);
  for (const f of fails) console.log('FAIL', f.journey, '::', f.check, '::', String(f.detail).slice(0, 300));
  await browser.close();
};
