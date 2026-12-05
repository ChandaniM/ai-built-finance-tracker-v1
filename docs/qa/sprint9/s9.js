'use strict';
// Sprint 9 tester script (T-118, T-101, T-104, Profit/Loss wording). Run from the project root:
//   PUPPETEER_CACHE_DIR=.tools/browsers node docs/qa/sprint9/s9.js
// Uses the e2e helpers (lib.js, journeys.js). DB/disk state is read through `docker compose exec app`.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { BASE, FIXTURES, PASSWORD, sleep, launch, slipFile, Run } = require('../../../tests/e2e/lib');
const J = require('../../../tests/e2e/journeys');

const ROOT = path.resolve(__dirname, '..', '..', '..');
const OUT = __dirname;
const GEN = path.join(FIXTURES, 'generated');
fs.mkdirSync(GEN, { recursive: true });
const norm = (s) => s.replace(/[\s ]+/g, ' ');

function dj(code) {
  const out = execFileSync('docker', ['compose', 'exec', '-T', 'app', 'python', 'manage.py', 'shell', '-c', code],
    { cwd: ROOT, encoding: 'utf8' }).trim().split('\n');
  return out[out.length - 1];
}
const HEAD = `import json,os
from django.contrib.auth import get_user_model
from apps.profiles.models import Profile
from apps.documents.models import Document
from apps.documents.services import slip_path
from apps.privacy.models import AuditEvent
from apps.ledger.models import Transaction, Category
`;
function profileState(email) {
  return JSON.parse(dj(HEAD + `
u=get_user_model().objects.get(email=${JSON.stringify(email)})
p=Profile.objects.unscoped().get(user=u)
docs=[{'key':d.storage_key,'exists':slip_path(d.storage_key).exists(),'deleted':d.deleted_at is not None} for d in Document.objects.unscoped().filter(user=u)]
ev=[{'action':a.action,'obj':a.object_type,'oid':a.object_id,'ip_len':len(a.ip_hash)} for a in AuditEvent.objects.filter(user_id=u.pk).order_by('at')]
print(json.dumps({'uid':u.pk,'name':p.name,'age':p.age,'salary':str(p.monthly_take_home),'ctc':str(p.annual_ctc),'docs':docs,'audit':ev}))`));
}
function txState(email) {
  return JSON.parse(dj(HEAD + `
u=get_user_model().objects.get(email=${JSON.stringify(email)})
t=Transaction.objects.unscoped().filter(user=u)
print(json.dumps({'n':t.count(),'imp':t.filter(source='import').count(),'rows':[[str(x.txn_date),str(x.amount),x.note,x.source,x.category.name if x.category else None] for x in t.order_by('txn_date','note','amount')]}))`));
}

async function fill(page, sel, value) {
  await page.click(sel, { clickCount: 3 });
  await page.keyboard.press('Backspace');
  if (value !== '') await page.type(sel, value);
}
// click a submit-ish element and wait; returns the main response (status)
async function submit(page, sel) {
  if (sel === 'button[type=submit]') sel = 'main button[type=submit]'; // the sidebar has a Sign out submit button
  const [resp] = await Promise.all([page.waitForNavigation({ waitUntil: 'networkidle0' }), page.click(sel)]);
  return resp;
}
async function bodyText(page) { return norm(await page.evaluate(() => document.body.innerText)); }
const px = (page) => page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth }));

async function main() {
  const browser = await launch();
  const ctxA = await browser.createBrowserContext();
  const ctxB = await browser.createBrowserContext();
  const A = new Run(ctxA, 'desk', 1280, 800);
  const B = new Run(ctxB, 'desk', 1280, 800);
  A.email = `qa-s9-a-${Date.now()}@example.test`;
  B.email = `qa-s9-b-${Date.now()}@example.test`;
  await A.open(); await B.open();
  const shot = async (run, name) => run.page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: true });
  const ok = (run, name, cond, detail = '') => run.expect(name, !!cond, detail);
  const phase = async (name, fn) => {
    try { await fn(); } catch (e) { console.log(`  PHASE ERROR ${name}: ${e.stack || e}`); A.rec(`phase ${name} crashed`, false, e.message); }
  };

  // ---------------- setup: two users ----------------
  await phase('setup', async () => {
    await A.page.bringToFront(); await J.j1(A); await J.j5(A);
    await B.page.bringToFront(); await J.j1(B); await J.j5(B);
    await A.page.bringToFront();
  });
  A.journey = 'S9'; B.journey = 'S9';
  const p = A.page;

  // ---------------- T-118 ----------------
  A.journey = 'T-118';
  let before, K1;
  await phase('t118-open', async () => {
    await A.go('/account/', 'account');
    await shot(A, '118-account-1280');
    const t = await bodyText(p);
    await ok(A, 'account shows Edit details link', /Edit details/.test(t), t.slice(0, 300));
    await ok(A, 'account shows Age row', /Age/.test(t));
    const href = await p.$eval('a[href*="details/edit"]', (a) => a.getAttribute('href'));
    await ok(A, 'Edit details link target', href === '/account/details/edit/', href);
    await A.go(href, 'edit page');
    await shot(A, '118-edit-1280');
    const v = await p.evaluate(() => ({ n: document.querySelector('#name').value, a: document.querySelector('#age').value, s: document.querySelector('#salary').value, c: document.querySelector('#ctc').value }));
    await ok(A, 'edit form prefilled with stored values', v.n === 'E2E Tester' && v.a === '30' && v.s === '85000' && v.c === '1200000', JSON.stringify(v));
    before = profileState(A.email);
    K1 = before.docs.find((d) => !d.deleted);
    await ok(A, 'one slip stored and on disk before replace', before.docs.length === 1 && K1 && K1.exists, JSON.stringify(before.docs));
    console.log('  BEFORE', JSON.stringify({ ...before, docs: before.docs.length, audit: before.audit.map((a) => a.action) }));
  });

  await phase('t118-age17', async () => {
    await A.go('/account/details/edit/', 'edit page');
    await fill(p, '#name', 'Changed Seventeen'); await fill(p, '#age', '17');
    await fill(p, '#salary', '1,50,000'); await fill(p, '#ctc', '20,00,000');
    const resp = await submit(p, 'button[type=submit]');
    const t = await bodyText(p);
    await shot(A, '118-age17-1280');
    await ok(A, 'age 17 refused: HTTP 400', resp.status() === 400, String(resp.status()));
    await ok(A, 'age 17 refused: says "You must be 18 or older"', /You must be 18 or older/.test(t), t.slice(0, 300));
    await ok(A, 'age 17 page does not echo the typed salary/name', !/1,50,000|Changed Seventeen/.test(t));
    const s = profileState(A.email);
    await ok(A, 'age 17: nothing changed in DB', s.name === before.name && s.age === before.age && s.salary === before.salary && s.ctc === before.ctc, JSON.stringify(s));
    await ok(A, 'age 17: no audit row added', s.audit.length === before.audit.length, JSON.stringify(s.audit));
    await ok(A, 'age 17: slip untouched', s.docs.length === 1 && s.docs[0].key === K1.key && s.docs[0].exists);
    await A.assertClean('age17');
  });

  await phase('t118-invalid', async () => {
    await A.go('/account/details/edit/', 'edit page');
    await fill(p, '#name', 'Should Not Save'); await fill(p, '#age', '31');
    await fill(p, '#salary', '0'); await fill(p, '#ctc', 'abc');
    p.once('dialog', (d) => d.dismiss());
    const resp = await submit(p, 'button[type=submit]');
    const t = await bodyText(p);
    await shot(A, '118-invalid-1280');
    await ok(A, 'salary 0 and CTC "abc": 400 with field errors', resp.status() === 400 && /to fix before you save/.test(t), `${resp.status()} ${t.slice(0, 250)}`);
    const keep = await p.evaluate(() => document.querySelector('#name').value);
    await ok(A, 'typed name kept in the form after error', keep === 'Should Not Save', keep);
    const s = profileState(A.email);
    await ok(A, 'invalid: nothing saved', s.name === before.name && s.age === before.age && s.salary === before.salary && s.audit.length === before.audit.length, JSON.stringify(s));
    // negative, via the form
    await fill(p, '#salary', '-5'); await fill(p, '#ctc', '12,00,000');
    const r2 = await submit(p, 'button[type=submit]');
    await ok(A, 'negative salary refused (400)', r2.status() === 400, String(r2.status()));
  });

  await phase('t118-ctc-warning-and-save', async () => {
    await A.go('/account/details/edit/', 'edit page');
    await fill(p, '#name', 'Asha Verma'); await fill(p, '#age', '31');
    await fill(p, '#salary', '1,25,000'); await fill(p, '#ctc', '10,00,000');
    await p.keyboard.press('Tab');
    await sleep(300);
    const live = await p.evaluate(() => { const w = document.getElementById('ctc-warning'); return { hidden: w.hidden, text: w.textContent.replace(/\s+/g, ' ') }; });
    await shot(A, '118-ctc-warning-live-1280');
    await ok(A, 'CTC warning appears live (JS) while typing', live.hidden === false && /CTC looks low/.test(live.text), JSON.stringify(live));
    const resp = await submit(p, 'button[type=submit]');
    const t = await bodyText(p);
    await shot(A, '118-saved-with-warning-1280');
    await ok(A, 'saved: lands on Account', A.path() === '/account/', A.path());
    await ok(A, 'saved message shown', /Your details are saved/.test(t), t.slice(0, 300));
    await ok(A, 'CTC warning shown after save (warn, not block)', /(CTC|ctc)[^.]*(low|check)/i.test(t), t.slice(0, 600));
    await ok(A, 'account shows new name, age, Indian-comma amounts', /Asha Verma/.test(t) && /\b31\b/.test(t) && /1,25,000/.test(t) && /10,00,000/.test(t), t.slice(0, 700));
    const s = profileState(A.email);
    await ok(A, 'DB has new values (name, 31, 125000, 1000000)', s.name === 'Asha Verma' && s.age === 31 && /^125000(\.00)?$/.test(s.salary) && /^1000000(\.00)?$/.test(s.ctc), JSON.stringify(s));
    await ok(A, 'one profile_edit audit row added', s.audit.length === before.audit.length + 1 && s.audit[s.audit.length - 1].action === 'profile_edit', JSON.stringify(s.audit));
    await A.assertClean('save');
    // second save, no warning
    await A.go('/account/details/edit/', 'edit page');
    await fill(p, '#ctc', '18,00,000');
    await submit(p, 'button[type=submit]');
    const t2 = await bodyText(p);
    await ok(A, 'no CTC warning when CTC >= 12 x salary', /Your details are saved/.test(t2) && !/CTC looks low/.test(t2), t2.slice(0, 300));
  });

  await phase('t118-boundaries', async () => {
    await A.go('/account/details/edit/', 'edit page');
    // POST through fetch from the page so the real CSRF cookie/token is used
    const post = (fields) => p.evaluate(async (f) => {
      const fd = new FormData();
      fd.append('csrfmiddlewaretoken', document.querySelector('input[name=csrfmiddlewaretoken]').value);
      for (const [k, v] of Object.entries(f)) fd.append(k, v);
      const r = await fetch('/account/details/edit/', { method: 'POST', body: fd, credentials: 'same-origin' });
      return { status: r.status, url: new URL(r.url).pathname };
    }, fields);
    const base = { name: 'Asha Verma', salary: '1,25,000', ctc: '18,00,000' };
    for (const [age, expectSave] of [['18', true], ['100', true], ['101', false], ['0', false], ['-3', false], ['17.5', false], ['abc', false], ['', false]]) {
      const r = await post({ ...base, age });
      const saved = r.url === '/account/';
      await ok(A, `age "${age}" ${expectSave ? 'accepted' : 'refused'}`, saved === expectSave, JSON.stringify(r));
    }
    for (const [field, val, name] of [['salary', '1e5', 'exponent'], ['salary', '99,99,99,99,99,99,999', 'huge'], ['name', '', 'empty name'], ['name', 'x'.repeat(300), '300-char name']]) {
      const r = await post({ ...base, age: '30', [field]: val });
      await ok(A, `edge ${name}: either refused or saved sanely (no 500)`, r.status < 500, JSON.stringify(r));
    }
    // restore sane values
    await post({ ...base, age: '31' });
  });

  await phase('t118-slip', async () => {
    const png = fs.readFileSync(slipFile());
    const slip2 = path.join(GEN, 's9-slip2.png');
    fs.writeFileSync(slip2, Buffer.concat([png, Buffer.from('s9-second-slip')]));
    const exe = path.join(GEN, 's9-bad.exe');
    fs.writeFileSync(exe, Buffer.concat([Buffer.from('MZ'), Buffer.alloc(2000, 1)]));
    const big = path.join(GEN, 's9-big25.pdf');
    fs.writeFileSync(big, Buffer.concat([Buffer.from('%PDF-1.4\n'), Buffer.alloc(25 * 1024 * 1024, 0x20)]));
    const pre = profileState(A.email);
    // 1. bad files first (JS on): old slip and other fields must stay
    for (const [file, label] of [[exe, '.exe'], [big, '25 MB pdf']]) {
      await A.go('/account/details/edit/', 'edit page');
      await fill(p, '#name', 'JsOnName ' + label.replace(/\W+/g, ''));
      await (await p.$('#slip')).uploadFile(file);
      await sleep(400);
      const clientMsg = await p.evaluate(() => { const e = document.getElementById('slip-ce'); return e && !e.hidden ? e.textContent.trim() : ''; });
      await shot(A, `118-slip-${label.replace(/\W+/g, '')}-js-1280`);
      console.log(`  ${label}: client-side message "${clientMsg}"`);
      let t = '';
      if (await p.$('main button[type=submit]')) {
        const [resp] = await Promise.all([p.waitForNavigation({ waitUntil: 'networkidle0' }).catch(() => null), p.click('main button[type=submit]')]);
        t = await bodyText(p);
        console.log(`  ${label}: submit status ${resp && resp.status()}`);
      }
      const s = profileState(A.email);
      console.log(`  OBSERVATION ${label} (JS on): after Save, name in DB = "${s.name}", page says: ${t.slice(150, 330)}`);
      await ok(A, `slip ${label} (JS on): bad file never stored, old slip kept`, s.docs.length === 1 && s.docs[0].key === pre.docs[0].key && s.docs[0].exists, JSON.stringify(s.docs) + ' ' + t.slice(0, 200));
      await ok(A, `slip ${label} (JS on): a reason is shown`, clientMsg.length > 0 || /(PDF|JPG|PNG|MB|file)/i.test(t), clientMsg || t.slice(0, 200));
    }
    // 2. JS off server-side check
    await p.setJavaScriptEnabled(false);
    for (const [file, label] of [[exe, '.exe'], [big, '25 MB pdf']]) {
      await A.go('/account/details/edit/', 'edit page (no JS)');
      const nameBefore = profileState(A.email).name;
      await fill(p, '#name', 'NoJsMustNotSave ' + label.replace(/\W+/g, ''));
      await (await p.$('#slip')).uploadFile(file);
      const [resp] = await Promise.all([p.waitForNavigation({ waitUntil: 'networkidle0' }), p.click('main button[type=submit]')]);
      const t = await bodyText(p);
      await shot(A, `118-slip-${label.replace(/\W+/g, '')}-nojs-1280`);
      const s = profileState(A.email);
      await ok(A, `slip ${label} (JS off, server side): refused with reason, nothing saved, old slip kept`,
        resp.status() >= 400 && resp.status() < 500 && s.name === nameBefore && /(not a PDF|limit is 10 MB)/.test(t) && s.docs.length === 1 && s.docs[0].key === pre.docs[0].key && s.docs[0].exists,
        `${resp.status()} ${JSON.stringify(s.docs)} ${t.slice(0, 200)}`);
    }
    await p.setJavaScriptEnabled(true);
    // 3. valid replace
    await A.go('/account/details/edit/', 'edit page');
    await (await p.$('#slip')).uploadFile(slip2);
    await sleep(300);
    await submit(p, 'button[type=submit]');
    const t = await bodyText(p);
    const post = profileState(A.email);
    const active = post.docs.filter((d) => !d.deleted);
    await ok(A, 'valid PNG replace: saved', /Your details are saved/.test(t), t.slice(0, 200));
    await ok(A, 'exactly one slip row, with a NEW key, file present', post.docs.length === 1 && active.length === 1 && active[0].key !== pre.docs[0].key && active[0].exists, JSON.stringify(post.docs));
    const oldGone = dj(HEAD + `print(slip_path(${JSON.stringify(pre.docs[0].key)}).exists())`);
    await ok(A, 'OLD slip file is deleted from the media volume', oldGone === 'False', 'old file exists? ' + oldGone);
    const ls = execFileSync('docker', ['compose', 'exec', '-T', 'app', 'sh', '-c', 'ls -la /app/media/*/ | head -20; ls /app/media/*/ | wc -l'], { cwd: ROOT, encoding: 'utf8' });
    console.log('  media listing:\n' + ls);
    const pub = dj(HEAD + `from django.conf import settings
print(str(slip_path('x').parent).startswith(str(settings.MEDIA_ROOT)), settings.MEDIA_URL=='' or settings.MEDIA_URL is None, settings.MEDIA_ROOT)`);
    console.log('  storage:', pub);
    await A.go('/account/', 'account');
    const dl = await p.evaluate(async () => {
      const a = [...document.querySelectorAll('a')].find((x) => /Download your slip/.test(x.textContent)); if (!a) return { err: 'no link' };
      const r = await fetch(a.href, { credentials: 'same-origin' }); const b = await r.arrayBuffer();
      return { status: r.status, bytes: b.byteLength, ct: r.headers.get('content-type') };
    });
    console.log('  slip download', JSON.stringify(dl));
    await ok(A, 'new slip downloadable by owner via Account (HTTP 200, the NEW bytes)', dl.status === 200 && dl.bytes === png.length + 'second-slip'.length + 3, JSON.stringify(dl) + ' expected ' + (png.length + 14));
  });

  await phase('t118-audit-logs', async () => {
    const s = profileState(A.email);
    const edits = s.audit.filter((a) => a.action === 'profile_edit');
    console.log('  AUDIT rows', JSON.stringify(s.audit));
    await ok(A, 'profile_edit audit rows exist and hold only action/object ids/ip hash (no amounts)', edits.length >= 3 && edits.every((e) => e.obj === 'Profile' && /^[0-9a-f-]{36}$/.test(e.oid) && e.ip_len === 64), JSON.stringify(edits));
    const fields = dj(HEAD + `print([f.name for f in AuditEvent._meta.get_fields()])`);
    console.log('  AuditEvent fields:', fields);
    const logs = execFileSync('docker', ['compose', 'logs', 'app', '--no-color', '--since', '30m'], { cwd: ROOT, encoding: 'utf8', maxBuffer: 1 << 26 });
    const leaks = ['125000', '1,25,000', '1800000', '18,00,000', '1000000', '10,00,000', 'Asha Verma', 'ShouldNotSave', 'Changed Seventeen', '150000'].filter((x) => logs.includes(x));
    await ok(A, 'app log (last 30 min) contains no salary/CTC/name values from this test', leaks.length === 0, 'found: ' + leaks.join(','));
  });

  await phase('t118-security', async () => {
    const pre = profileState(A.email);
    await A.go('/account/details/edit/', 'edit page');
    const res = await p.evaluate(async () => {
      const mk = (tok) => { const fd = new FormData(); if (tok !== null) fd.append('csrfmiddlewaretoken', tok); fd.append('name', 'CSRF Name'); fd.append('age', '40'); fd.append('salary', '1000'); fd.append('ctc', '99999'); return fd; };
      const a = await fetch('/account/details/edit/', { method: 'POST', body: mk(null), credentials: 'same-origin' });
      const b = await fetch('/account/details/edit/', { method: 'POST', body: mk('wrongtoken'), credentials: 'same-origin' });
      const c = await fetch('/account/details/edit/', { method: 'POST', body: mk(null), credentials: 'omit' });
      return [a.status, b.status, c.status];
    });
    const s = profileState(A.email);
    await ok(A, 'CSRF: POST with no token / wrong token / no cookie -> 403', res.every((x) => x === 403), JSON.stringify(res));
    await ok(A, 'CSRF: nothing changed', s.name === pre.name && s.age === pre.age && s.salary === pre.salary && s.audit.length === pre.audit.length);
    // anonymous
    const ctx = await browser.createBrowserContext();
    const anon = await ctx.newPage();
    const r = await anon.goto(BASE + '/account/details/edit/', { waitUntil: 'networkidle0' });
    await ok(A, 'anonymous GET edit page redirects to sign in', /\/accounts\/login\//.test(anon.url()), anon.url());
    await ctx.close();
    // B: sees own data, edits own, A unchanged
    B.journey = 'T-118';
    await B.page.bringToFront();
    await B.go('/account/details/edit/', 'B edit page');
    const bv = await B.page.evaluate(() => ({ n: document.querySelector('#name').value, a: document.querySelector('#age').value }));
    await ok(B, 'isolation: user B sees B data (not A)', bv.n === 'E2E Tester' && bv.a === '30', JSON.stringify(bv));
    await fill(B.page, '#salary', '55,000'); await fill(B.page, '#ctc', '9,00,000');
    await submit(B.page, 'button[type=submit]');
    const sa = profileState(A.email), sb = profileState(B.email);
    await ok(B, 'isolation: B edit changed B only; A unchanged', /^55000/.test(sb.salary) && sa.salary === pre.salary && sa.name === pre.name && sa.audit.length === pre.audit.length, JSON.stringify({ a: sa.salary, b: sb.salary }));
    await ok(B, 'B audit row belongs to B', sb.audit.filter((x) => x.action === 'profile_edit').length === 1 && sb.audit.find((x) => x.action === 'profile_edit').oid !== '' );
    // try to smuggle a user/profile id
    await B.go('/account/details/edit/', 'B edit');
    const idor = await B.page.evaluate(async (uid) => {
      const fd = new FormData();
      fd.append('csrfmiddlewaretoken', document.querySelector('input[name=csrfmiddlewaretoken]').value);
      for (const [k, v] of Object.entries({ name: 'IDOR Name', age: '40', salary: '1000', ctc: '99999', user: uid, user_id: uid, id: uid, pk: uid })) fd.append(k, v);
      const r = await fetch('/account/details/edit/', { method: 'POST', body: fd, credentials: 'same-origin' });
      return r.status;
    }, String(sa.uid));
    const sa2 = profileState(A.email);
    await A.page.bringToFront();
    await ok(B, 'IDOR: extra user/id fields do not touch user A', sa2.name === pre.name && sa2.salary === pre.salary && sa2.age === pre.age, `status ${idor} ${JSON.stringify({ n: sa2.name })}`);
  });

  await phase('t118-visual', async () => {
    await A.go('/account/details/edit/', 'edit page');
    const css = await p.evaluate(() => ({
      sheets: [...document.querySelectorAll('link[rel=stylesheet]')].map((l) => new URL(l.href).pathname),
      inlineStyleAttrs: document.querySelectorAll('[style]').length,
      inlineStyleTags: document.querySelectorAll('style').length,
      btn: (() => { const b = document.querySelector('button.btn[type=submit]'); const c = getComputedStyle(b); return { bg: c.backgroundColor, font: c.fontFamily.slice(0, 30), h: Math.round(b.getBoundingClientRect().height) }; })(),
      h1: getComputedStyle(document.querySelector('h1')).fontSize,
    }));
    console.log('  edit css', JSON.stringify(css));
    await A.go('/onboarding/step-1/', 'step1 (reference)').catch(() => {});
    await A.go('/expenses/', 'expenses (reference)');
    const ref = await p.evaluate(() => { const b = document.querySelector('button.btn[type=submit]'); const c = getComputedStyle(b); return { bg: c.backgroundColor, font: c.fontFamily.slice(0, 30), h: Math.round(b.getBoundingClientRect().height), h1: getComputedStyle(document.querySelector('h1')).fontSize }; });
    await ok(A, 'edit page uses only the shared app.css, no inline styles', css.sheets.every((s) => /\/static\/css\/(fonts|tokens|app)\.css$/.test(s)) && css.sheets.some((s) => /app\.css/.test(s)) && css.inlineStyleAttrs === 0 && css.inlineStyleTags === 0, JSON.stringify(css));
    await ok(A, 'primary button and h1 match another page (computed style)', css.btn.bg === ref.bg && css.btn.font === ref.font && css.h1 === ref.h1, JSON.stringify({ edit: css.btn, ref }));
  });

  // ---------------- T-101 ----------------
  A.journey = 'T-101';
  const uploadBank = async (file, label) => {
    await A.go('/imports/', 'imports');
    await p.click('label:has(input[name=kind][value=bank])');
    await (await p.$('#statement')).uploadFile(file);
    await submit(p, 'button[type=submit]');
    const t1 = await bodyText(p);
    if (/\/mapping\/$/.test(A.path())) await submit(p, 'button[type=submit]');
    return t1;
  };
  let base;
  await phase('t101-first', async () => {
    await J.j2(A);
    base = txState(A.email);
    await ok(A, 'first import: 10 rows in ledger', base.imp === 10, String(base.imp));
  });
  await phase('t101-same-file', async () => {
    await uploadBank(path.join(FIXTURES, 'bank_statement.csv'), 'same');
    const t = await bodyText(p);
    await shot(A, '101-same-file-preview-1280');
    await ok(A, 'same file again: warning "You already imported this exact file" shown', await p.$('#same-file-warning') !== null && /You already imported this exact file/.test(t), t.slice(0, 400));
    await ok(A, 'same file again: "10 rows already imported" shown', /10 rows already imported/.test(t), t.slice(0, 400));
    const resp = await submit(p, 'button[name=import_now]');
    const t2 = await bodyText(p);
    await shot(A, '101-same-file-after-confirm-1280');
    await ok(A, 'confirm: message says 0 rows imported, 10 skipped as duplicate', /Imported 0 rows/.test(t2) && /Skipped 10 already imported/.test(t2), t2.slice(0, 300));
    const s = txState(A.email);
    await ok(A, 'confirm added 0 new rows (DB count unchanged)', s.n === base.n && s.imp === 10, `${s.n} vs ${base.n}`);
    await A.go('/dashboard/?month=2026-10', 'dashboard');
    const earn = norm(await A.text('section[aria-labelledby=earn-h] .kpi__v'));
    const spend = norm(await A.text('section[aria-labelledby=spend-h] .kpi__v'));
    const net = norm(await A.text('.dash-hero__fig'));
    await shot(A, '101-dashboard-after-same-file-1280');
    await ok(A, 'dashboard totals unchanged 85,620.00 / 31,400.50 / 54,219.50', /85,620\.00/.test(earn) && /31,400\.50/.test(spend) && /54,219\.50/.test(net), `${earn} | ${spend} | ${net}`);
  });
  await phase('t101-overlap', async () => {
    // manual twin first
    await A.go('/expenses/?month=2026-11', 'expenses Nov');
    await fill(p, '#date', '04/11/2026'); await fill(p, '#amount', '777'); await fill(p, '#note', 'MANUAL TWIN');
    await submit(p, 'button[type=submit]');
    const csv = [
      'Date,Description,Debit,Credit,Balance',
      '01/10/2026,SALARY FAKECORP PVT LTD,,85000.00,135000.00',
      '02/10/2026,RENT TO MR TESTLANDLORD,25000.00,,110000.00',
      '03/10/2026,  grocery   madeup MART ,3200.50,,106799.50',
      '05/10/2026,ELECTRICITY BILL FAKEPOWER,1450.75,,105348.75',
      '03/10/2026,GROCERY MADEUP MART,3200.51,,100000.00',
      '10/11/2026,TWIN COFFEE,120.00,,99880.00',
      '10/11/2026,TWIN COFFEE,120.00,,99760.00',
      '04/11/2026,MANUAL TWIN,777.00,,98983.00',
      '06/11/2026,NEW CREDIT,,1000.00,99983.00',
    ].join('\n') + '\n';
    const f = path.join(GEN, 's9-overlap.csv');
    fs.writeFileSync(f, csv);
    await uploadBank(f, 'overlap');
    const t = await bodyText(p);
    await shot(A, '101-overlap-preview-1280');
    await ok(A, 'overlap preview: NO same-file warning (different file)', await p.$('#same-file-warning') === null);
    await ok(A, 'overlap preview: "4 rows already imported" (3 old + 1 case/space variant of old row)', /4 rows already imported/.test(t), t.slice(0, 500));
    await submit(p, 'button[name=import_now]');
    const t2 = await bodyText(p);
    await ok(A, 'overlap confirm message: Imported 5 rows, Skipped 4', /Imported 5 rows/.test(t2) && /Skipped 4 already imported/.test(t2), t2.slice(0, 300));
    const s = txState(A.email);
    console.log('  ledger rows after overlap:', JSON.stringify(s.rows));
    await ok(A, 'ledger = 10 old + 1 manual + 5 new = 16', s.n === 16 && s.imp === 15, `${s.n}/${s.imp}`);
    const twins = s.rows.filter((r) => r[2] === 'MANUAL TWIN');
    await ok(A, 'manual expense identical to an imported row is NOT a duplicate (both kept)', twins.length === 2 && twins.some((r) => r[3] === 'manual') && twins.some((r) => r[3] === 'import'), JSON.stringify(twins));
    await ok(A, 'two genuinely identical new rows in one file both added', s.rows.filter((r) => r[2] === 'TWIN COFFEE').length === 2);
    await A.go('/dashboard/?month=2026-11', 'dashboard Nov');
    const spend = norm(await A.text('section[aria-labelledby=spend-h] .kpi__v'));
    const earn = norm(await A.text('section[aria-labelledby=earn-h] .kpi__v'));
    await ok(A, 'Nov spending 1,794.00 and earnings 1,000.00', /1,794\.00/.test(spend) && /1,000\.00/.test(earn), `${spend} | ${earn}`);
    await A.go('/dashboard/?month=2026-10', 'dashboard Oct');
    const sp10 = norm(await A.text('section[aria-labelledby=spend-h] .kpi__v'));
    await ok(A, 'Oct spending = 31,400.50 + 3,200.51 = 34,601.01', /34,601\.01/.test(sp10), sp10);
  });

  fs.writeFileSync(path.join(OUT, 'results-part1.json'), JSON.stringify({ A: A.results, B: B.results }, null, 1));
  global.__S9 = { browser, A, B, shot, ok, phase, fill, submit, bodyText, profileState, txState, dj, HEAD };
  return global.__S9;
}

module.exports = { main };
if (require.main === module) {
  main().then(async (s) => {
    const part2 = require('./s9b');
    await part2.run(s);
  }).catch((e) => { console.error('CRASH', e); process.exit(2); });
}
