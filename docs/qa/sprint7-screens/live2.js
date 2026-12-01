// Adversarial checks: declined consent, IDOR, CSRF, admin 404. Run like live.js.
const puppeteer = require('puppeteer');
const { execSync } = require('child_process');
const ROOT = '/Users/chandanim/Development/Claude/finance-tracker';
const OUT = ROOT + '/docs/qa/sprint7-screens/';
const PDF = ROOT + '/.tools/qa/slip.pdf';
const B = 'http://localhost:8000';
const PW = 'correct horse battery staple';
const log = (...a) => console.log(...a);
const tag = Date.now();
function py(file, env) {
  const e = Object.entries(env).map(([k, v]) => `-e ${k}=${v}`).join(' ');
  return execSync(`docker compose exec -T ${e} app python manage.py shell < ${OUT}${file}`, { cwd: ROOT }).toString();
}
function sh(code) { return execSync(`docker compose exec -T app python manage.py shell -c "${code}"`, { cwd: ROOT }).toString().split('\n').filter(l => !l.includes('imported automatically') && l.trim()).join(' | '); }
async function signup(pg, email, consent) {
  await pg.goto(B + '/accounts/signup/');
  await pg.type('input[type=email]', email); await pg.type('input[type=password]', PW);
  await Promise.all([pg.waitForNavigation(), pg.keyboard.press('Enter')]);
  if (consent) {
    await pg.click('#consent');
    await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button.btn[type=submit]')]);
  }
}
(async () => {
  const browser = await puppeteer.launch({ headless: true });
  const mk = async (W = 1280) => { const c = await browser.createBrowserContext(); const p = await c.newPage(); await p.setViewport({ width: W, height: 800 }); return p; };

  // ---- A victim with a slip and a staged upload
  const A = await mk(); const emailA = `qa-s7-a-${tag}@example.test`;
  await signup(A, emailA, true);
  await A.goto(B + '/onboarding/step-1/');
  await A.type('#name', 'Victim Vee'); await A.type('#age', '30'); await A.type('#salary', '90,000'); await A.type('#ctc', '12,00,000');
  await (await A.$('#slip')).uploadFile(PDF);
  await Promise.all([A.waitForNavigation(), A.click('form.card button[type=submit]')]);
  await A.goto(B + '/account/');
  const slipHref = await A.$eval('.slip-row a', a => a.getAttribute('href'));
  const slipId = slipHref.match(/documents\/([0-9a-f-]+)/)[1];
  log('A slip id', slipId);
  const countA = () => sh(`from apps.documents.models import Document as D; from django.contrib.auth import get_user_model as g; u=g().objects.get(email='${emailA}'); print('A_USER', True, 'A_SLIPS', D._base_manager.filter(user=u).count(), 'A_PROFILE', u.profile.name if hasattr(u,'profile') else 'n/a')`);
  log(countA());

  // ---- B attacker
  const Bp = await mk(); const emailB = `qa-s7-b-${tag}@example.test`;
  await signup(Bp, emailB, true);
  await Bp.goto(B + '/account/');
  const csrfB = await Bp.$eval('input[name=csrfmiddlewaretoken]', e => e.value);
  const post = (pg, url, body, headers = {}) => pg.evaluate(async (url, body, headers) => {
    const r = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', ...headers }, body, redirect: 'manual', credentials: 'same-origin' });
    return { status: r.status, type: r.type };
  }, url, body, headers);
  // IDOR: B deletes A's slip with valid CSRF
  log('IDOR slip delete (B->A slip, valid csrf)', JSON.stringify(await post(Bp, `/account/slip/${slipId}/delete/`, `csrfmiddlewaretoken=${csrfB}`)));
  log('IDOR slip download (B GET A slip)', await Bp.evaluate(async id => (await fetch(`/documents/${id}/`)).status, slipId));
  log(countA());
  // IDOR: B delete-all with A's identifiers smuggled in
  log('B delete-all with user_id=A smuggled', JSON.stringify(await post(Bp, '/account/delete-all/', `csrfmiddlewaretoken=${csrfB}&confirm=DELETE&user_id=1&user=1&id=${slipId}`)));
  log(countA(), '(B should be gone, A intact)');
  log('B user exists?', sh(`from django.contrib.auth import get_user_model as g; print(g().objects.filter(email='${emailB}').exists())`));

  // ---- CSRF on A: no token / bad token / cross-site style
  log('CSRF slip delete no token', JSON.stringify(await post(A, `/account/slip/${slipId}/delete/`, '')));
  log('CSRF slip delete bad token', JSON.stringify(await post(A, `/account/slip/${slipId}/delete/`, 'csrfmiddlewaretoken=bad')));
  log('CSRF delete-all no token + confirm', JSON.stringify(await post(A, '/account/delete-all/', 'confirm=DELETE')));
  log('GET delete slip', await A.evaluate(async id => (await fetch(`/account/slip/${id}/delete/`)).status, slipId));
  log('GET delete-all does not delete (page only)', await A.evaluate(async () => (await fetch('/account/delete-all/')).status));
  log(countA(), '(A must still be intact)');

  // ---- anonymous
  const anon = await mk(); await anon.goto(B + '/accounts/login/');
  for (const u of ['/account/', '/account/delete-all/', `/account/slip/${slipId}/delete/`, '/admin/', '/admin/login/', '/support/users/1/', '/account/support/users/1/'])
    log('ANON', u, await anon.evaluate(async u => { const r = await fetch(u, { redirect: 'manual' }); return r.status + ' ' + r.type; }, u));
  await anon.goto(B + '/admin/'); log('anon /admin/ page status text', await anon.evaluate(() => document.title));

  // ---- staff user, flag unset: support view 404 and no audit
  const S = await mk(); const emailS = `qa-s7-s-${tag}@example.test`;
  await signup(S, emailS, true);
  log(sh(`from django.contrib.auth import get_user_model as g; u=g().objects.get(email='${emailS}'); u.is_staff=True; u.is_superuser=True; u.save(); print('staff set', u.pk)`));
  const aId = sh(`from django.contrib.auth import get_user_model as g; print(g().objects.get(email='${emailA}').pk)`).trim();
  for (const u of ['/admin/', `/support/users/${aId}/`, `/account/support/users/${aId}/`])
    log('STAFF', u, await S.evaluate(async u => (await fetch(u)).status, u));
  log('admin_view audit rows for A (expect 0):', sh(`from apps.privacy.models import AuditEvent as E; print(E.objects.filter(action='admin_view').count())`));
  log('PRIVACY_SUPPORT_VIEW_ENABLED in running app:', sh(`from django.conf import settings as s; print(getattr(s,'PRIVACY_SUPPORT_VIEW_ENABLED','<unset>'), 'admin app installed:', 'django.contrib.admin' in s.INSTALLED_APPS)`));

  // ---- C declined consent can delete the account
  const C = await mk(390); const emailC = `qa-s7-c-${tag}@example.test`;
  await signup(C, emailC, false);
  log('C after signup', C.url());
  await Promise.all([C.waitForNavigation(), C.click('a[href*="declined"]')]);
  log('C declined page', C.url(), await C.$eval('h1', e => e.textContent));
  await C.screenshot({ path: OUT + 'c-01-declined-390.png', fullPage: true });
  for (const u of ['/expenses/', '/dashboard/', '/imports/', '/account/']) { await C.goto(B + u); log('C data page', u, '->', C.url().replace(B, '')); }
  await C.goto(B + '/account/delete-all/');
  log('C delete page h1 count', await C.$$eval('h1', e => e.length), 'h2', await C.$eval('h2', e => e.textContent), 'text has data?', await C.evaluate(() => /Asha|Victim|₹/.test(document.body.innerText)));
  await C.screenshot({ path: OUT + 'c-02-delete-page-390.png', fullPage: true });
  await C.type('input[name=confirm]', 'DELETE');
  await Promise.all([C.waitForNavigation(), C.click('form[novalidate] button.danger')]);
  log('C result', C.url().replace(/r=.*/, 'r=<signed>'), await C.$eval('h1', e => e.textContent));  log('C user exists?', sh(`from django.contrib.auth import get_user_model as g; print(g().objects.filter(email='${emailC}').exists())`));
  await C.screenshot({ path: OUT + 'c-03-deleted-390.png', fullPage: true });

  // ---- cleanup A and S through the UI-equivalent service, verify zero
  for (const [pg, e] of [[A, emailA], [S, emailS]]) {
    await pg.goto(B + '/account/delete-all/'); await pg.type('input[name=confirm]', 'DELETE');
    await Promise.all([pg.waitForNavigation(), pg.click('form[novalidate] button.danger')]);
    log('cleanup', e, pg.url().includes('deleted'));
  }
  await browser.close();
})().catch(e => { console.error('FAIL', e); process.exit(1); });
