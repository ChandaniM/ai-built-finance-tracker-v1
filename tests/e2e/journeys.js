'use strict';
// The six end-to-end journeys (T-062). Each takes a Run (see lib.js) that owns one browser page
// and one throw-away user (e2e-<timestamp>-<width>@example.test). Users are created and deleted
// through the UI only.
const path = require('path');
const { BASE, FIXTURES, PASSWORD, slipFile } = require('./lib');

const norm = (s) => s.replace(/[\s ]+/g, ' ');

async function fill(run, sel, value) {
  await run.page.click(sel, { clickCount: 3 });
  await run.page.keyboard.press('Backspace');
  await run.page.type(sel, value);
}

async function clickByText(run, selector, text) {
  const handle = await run.page.evaluateHandle(
    (s, t) => [...document.querySelectorAll(s)].find((e) => e.textContent.trim().startsWith(t)) || null,
    selector, text);
  const el = handle.asElement();
  if (!el) throw new Error(`no ${selector} with text "${text}"`);
  await el.click();
}

async function submitAndWait(run, selector, text, label) {
  await Promise.all([
    run.page.waitForNavigation({ waitUntil: 'networkidle0' }),
    clickByText(run, selector, text),
  ]);
  await run.assertClean(label);
}

async function login(run) {
  await run.go('/accounts/login/', 'login page');
  await run.page.type('#email', run.email);
  await run.page.type('#password', PASSWORD);
  await submitAndWait(run, 'button[type=submit]', 'Sign in', 'after sign in');
}

// 1. Sign-up -> check email -> verify -> login -> consent -> onboarding step 1 (slip) -> step 2
async function j1(run) {
  run.journey = 'J1-signup-onboarding';
  await run.go('/accounts/signup/', 'signup page');
  await run.page.type('#email', run.email);
  await run.page.type('#password', PASSWORD);
  await submitAndWait(run, 'button[type=submit]', 'Create account', 'after sign up');
  const body = await run.bodyText();
  if (/Too many sign-up attempts/.test(body)) {
    await run.expect('sign-up not rate limited (5 per IP per hour)', false, 'BLOCKED by signup rate limit');
    throw new Error('sign-up rate limited');
  }
  await run.expect('lands on check-email page', run.path() === '/accounts/signup/check-email/', run.path());
  await run.expect('check-email heading', /Check your email to continue/.test(body));

  const mail = await run.verificationLink(run.email);
  await run.expect('verification email found via mailpit API (fetched from browser page)', !!mail);
  if (!mail) throw new Error('no verification email');
  await run.expect('email subject', /Confirm your email/.test(mail.subject), mail.subject);
  const verifyPath = new URL(mail.link).pathname;
  await run.go(verifyPath, 'verify link');
  await run.expect('email confirmed', /Email confirmed/.test(await run.bodyText()));
  run.allowed = /410/; // the app answers a used link with 410 Gone; Chrome logs that as a console error
  await run.go(verifyPath, 'verify link reused');
  await run.expect('verify link works once only', /no longer works/.test(await run.bodyText()));

  await login(run);
  await run.expect('after login: consent screen', run.path() === '/consent/', run.path());
  await run.expect('consent heading', /How we handle your data/.test(await run.bodyText()));
  await run.page.click('#consent');
  await submitAndWait(run, 'button[type=submit]', 'Agree and continue', 'after consent');
  await run.expect('after consent: onboarding step 1', run.path() === '/onboarding/step-1/', run.path());

  await run.page.type('#name', 'E2E Tester');
  await run.page.type('#age', '30');
  await run.page.type('#salary', '85000');
  await run.page.type('#ctc', '1200000');
  const input = await run.page.$('#slip');
  await input.uploadFile(slipFile());
  await run.page.waitForFunction(() => {
    const c = document.getElementById('slip-chip');
    return !c || !c.hidden;
  });
  await run.expect('slip chosen (name chip visible)', /e2e-slip\.png/.test(await run.bodyText()));
  await submitAndWait(run, 'button[type=submit]', 'Save and continue', 'after step 1');
  await run.expect('step 2 reached', run.path() === '/onboarding/step-2/', run.path());
  await run.expect('step 2 heading', /Add your data/.test(await run.bodyText()));
}

// 5. Empty-state dashboard for a brand new user (runs right after J1: skip step 2)
async function j5(run) {
  run.journey = 'J5-empty-dashboard';
  await submitAndWait(run, 'button[type=submit]', 'Skip for now', 'after skip step 2');
  await run.expect('dashboard reached', /^\/(dashboard\/)?$/.test(run.path()), run.path());
  const body = await run.bodyText();
  await run.expect('empty state message', /Nothing to show yet/.test(body));
  await run.expect('no zero figures shown as facts', !/₹\s*0(\.00)?\b/.test(body), 'found a zero rupee figure');
  await run.expect('no earnings or spending tiles', (await run.page.$('#earn-h')) === null && (await run.page.$('#spend-h')) === null);
  await run.expect('offers add expense and finish step 2', /Add an expense/.test(body) && /Finish step 2/.test(body));
}

// 2. Bank import
async function j2(run) {
  run.journey = 'J2-bank-import';
  await run.go('/imports/', 'imports page');
  await run.page.click('label:has(input[name=kind][value=bank])');
  const f = await run.page.$('#statement');
  await f.uploadFile(path.join(FIXTURES, 'bank_statement.csv'));
  await submitAndWait(run, 'button[type=submit]', 'Check file', 'after upload');
  await run.expect('mapping screen', /\/imports\/[0-9a-f-]+\/mapping\/$/.test(run.path()), run.path());
  await run.expect('all required fields matched', /All required fields are matched/.test(await run.bodyText()));
  await submitAndWait(run, 'button[type=submit]', 'Continue to review', 'after mapping');
  await run.expect('preview screen', /\/preview\/$/.test(run.path()), run.path());
  let body = norm(await run.bodyText());
  await run.expect('preview reads 10 rows', /Rows read 10 Ready to import 10 Rows with problems 0/i.test(body), body.slice(0, 400));

  // Tag rows 5 (transfer) and 6 (investment).
  const ids = await run.page.evaluate(() => {
    const out = {};
    for (const tr of document.querySelectorAll('tbody tr')) {
      const n = tr.querySelector('td')?.textContent.trim();
      const sel = tr.querySelector('select');
      if (sel && (n === '5' || n === '6')) out[n] = sel.id;
    }
    return out;
  });
  await run.expect('found tag selects for rows 5 and 6', !!ids['5'] && !!ids['6'], JSON.stringify(ids));
  await run.page.select('#' + ids['5'], 'transfer');
  await run.page.select('#' + ids['6'], 'investment');
  await submitAndWait(run, 'button', 'Save tags', 'after save tags');
  const totals = norm(await run.text('#tag-totals'));
  await run.expect('tag totals after tagging', /Spending\s*₹?31,400\.50/.test(totals) && /Income\s*₹?85,620\.00/.test(totals)
    && /Transfers \(not counted\)\s*₹?10,000\.00/.test(totals) && /Investments \(not counted as spending\)\s*₹?5,000\.00/.test(totals), totals);

  // Acknowledge: only shown when rows would be skipped. The fixture has no bad rows, so none is expected.
  const ack = await run.page.$('#ack');
  if (ack) await run.page.click('#ack');
  run.rec('acknowledge box', true, ack ? 'shown and ticked' : 'not shown (no rows skipped in this fixture)');
  await submitAndWait(run, 'button[name=import_now]', 'Import', 'after confirm');
  body = norm(await run.bodyText());
  await run.expect('import confirmed message', /Imported 10 rows/.test(body), body.slice(0, 300));

  await run.go('/dashboard/?month=2026-10', 'dashboard Oct 2026');
  const earn = norm(await run.text('section[aria-labelledby=earn-h] .kpi__v'));
  const spend = norm(await run.text('section[aria-labelledby=spend-h] .kpi__v'));
  const net = norm(await run.text('.dash-hero__fig'));
  await run.expect('earnings 85,620.00', /85,620\.00/.test(earn), earn);
  await run.expect('spending 31,400.50', /31,400\.50/.test(spend), spend);
  await run.expect('net savings 54,219.50', /54,219\.50/.test(net), net);
}

// 3. SIP import
async function j3(run) {
  run.journey = 'J3-sip-import';
  await run.go('/imports/', 'imports page');
  await run.page.click('label:has(input[name=kind][value=sip])');
  const f = await run.page.$('#statement');
  await f.uploadFile(path.join(FIXTURES, 'sip_holdings.csv'));
  await submitAndWait(run, 'button[type=submit]', 'Check file', 'after SIP upload');
  await run.expect('holdings preview', /\/holdings\/$/.test(run.path()), run.path());
  const body = norm(await run.bodyText());
  await run.expect('preview totals 40,000.00 and 42,500.00', /40,000\.00/.test(body) && /42,500\.00/.test(body), body.slice(0, 500));
  await submitAndWait(run, 'button[type=submit]', 'Import 3 holdings', 'after SIP confirm');
  await run.go('/dashboard/?month=2026-10&scope=all', 'dashboard with investments');
  const gl = norm(await run.text('section[aria-labelledby=gl-h]'));
  await run.expect('investments profit +2,500.00', /\+₹?2,500\.00/.test(gl), gl);
  await run.expect('investments +6.25%', /\+6\.25%/.test(gl), gl);
}

// 4. Expenses: add, edit, delete 250
async function j4(run) {
  run.journey = 'J4-expenses';
  await run.go('/expenses/', 'expenses page');
  const note = `e2e coffee ${Date.now() % 100000}`;
  const date = await run.page.$eval('#date', (e) => e.value);
  if (!date) {
    const d = new Date();
    const dd = String(d.getDate()).padStart(2, '0'), mm = String(d.getMonth() + 1).padStart(2, '0');
    await run.page.type('#date', `${dd}/${mm}/${d.getFullYear()}`);
  }
  await fill(run, '#amount', '250');
  await fill(run, '#note', note);
  await submitAndWait(run, 'button[type=submit]', 'Add expense', 'after add expense');
  const rowSel = (n) => `xpath/.//li[contains(@class,"exp-row")][contains(., "${n}")]`;
  let row = await run.page.$(rowSel(note));
  await run.expect('added expense is listed', !!row);
  const rowText = row ? norm(await row.evaluate((e) => e.textContent)) : '';
  await run.expect('listed amount 250.00', /250\.00/.test(rowText), rowText);

  // Edit: change the note, keep 250.
  const editHref = await row.$eval('a[href$="/edit/"]', (a) => a.getAttribute('href'));
  await run.go(editHref, 'edit expense page');
  const note2 = note + ' edited';
  await fill(run, '#note', note2);
  await submitAndWait(run, 'button[type=submit]', 'Save changes', 'after edit');
  row = await run.page.$(rowSel(note2));
  await run.expect('edited note is listed', !!row);
  await run.expect('amount still 250.00', !!row && /250\.00/.test(norm(await row.evaluate((e) => e.textContent))));

  // Delete.
  const delHref = await row.$eval('a[href$="/delete/"]', (a) => a.getAttribute('href'));
  await run.go(delHref, 'delete expense page');
  await run.expect('delete confirm shows 250.00', /250\.00/.test(await run.bodyText()));
  await submitAndWait(run, 'button[type=submit]', 'Yes, delete expense', 'after delete');
  await run.expect('expense is gone', (await run.page.$(rowSel(note2))) === null);
}

// 6. Delete-all through the dialog, then login fails
async function j6(run) {
  run.journey = 'J6-delete-all';
  await run.go('/account/', 'account page');
  await run.expect('salary slip stored from step 1', /Download your slip/.test(await run.bodyText()));
  await run.page.click('[data-open-delete]');
  await run.page.waitForSelector('dialog[open]', { visible: true });
  await run.expect('opened as dialog on same page', run.path() === '/account/', run.path());
  await run.page.type('dialog input[name=confirm]', 'DELETE');
  await Promise.all([
    run.page.waitForNavigation({ waitUntil: 'networkidle0' }),
    run.page.click('dialog button.btn--danger'),
  ]);
  await run.assertClean('after delete-all');
  await run.expect('deleted receipt page', run.path() === '/account/deleted/', run.path());
  const body = norm(await run.bodyText());
  await run.expect('receipt says login no longer works', /Your data has been deleted/.test(body) && /Your login no longer works/.test(body), body.slice(0, 300));
  run.deleted = true;
  await run.deleteMail(run.email);

  await run.go('/accounts/login/', 'login page after deletion');
  await run.page.type('#email', run.email);
  await run.page.type('#password', PASSWORD);
  run.allowed = /400/; // a wrong login answers 400; Chrome logs that as a console error
  await submitAndWait(run, 'button[type=submit]', 'Sign in', 'failed login');
  await run.expect('login fails after delete-all (stays on sign in, error shown)',
    run.path() === '/accounts/login/' && (await run.page.$('.alert--error')) !== null, run.path());
  await run.go('/', 'home after failed login');
  await run.expect('still anonymous (redirected to sign in)', /\/accounts\/login\//.test(run.path()), run.path());
}

// Best effort: if a run died before J6, remove the user through the UI anyway.
async function cleanup(run) {
  if (run.deleted) return;
  try {
    run.journey = 'cleanup';
    await login(run);
    if (run.path() === '/consent/') { // the delete page needs consent first
      await run.page.click('#consent');
      await submitAndWait(run, 'button[type=submit]', 'Agree and continue', 'cleanup consent');
    }
    await run.page.goto(BASE + '/account/', { waitUntil: 'networkidle0' });
    const dz = await run.page.$('[data-open-delete]');
    if (!dz) { run.rec('cleanup: user could not be reached (never created or not verified)', true); return; }
    await dz.click();
    await run.page.waitForSelector('dialog[open]', { visible: true });
    await run.page.type('dialog input[name=confirm]', 'DELETE');
    await Promise.all([run.page.waitForNavigation({ waitUntil: 'networkidle0' }), run.page.click('dialog button.btn--danger')]);
    run.deleted = run.path() === '/account/deleted/';
    run.rec('cleanup: user deleted via UI', run.deleted);
    await run.deleteMail(run.email);
  } catch (e) {
    run.rec('cleanup: failed', false, e.message);
  }
}

module.exports = { j1, j2, j3, j4, j5, j6, cleanup };
