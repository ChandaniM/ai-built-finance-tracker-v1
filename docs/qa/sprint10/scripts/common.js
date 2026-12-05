'use strict';
// QA helpers for the Sprint 9 fix / Sprint 10 verification (tester). State (cookies, one-off password)
// is kept OUTSIDE the repo, in the scratchpad passed as QA_STATE_DIR; nothing secret goes in docs.
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..', '..', '..', '..');
const lib = require(path.join(ROOT, 'tests', 'e2e', 'lib'));
const SHOTS = path.join(ROOT, 'docs', 'qa', 'sprint10');
const DATA = path.join(SHOTS, 'data');
const STATE_DIR = process.env.QA_STATE_DIR;
if (!STATE_DIR) throw new Error('set QA_STATE_DIR');
const { sleep, BASE } = lib;
fs.mkdirSync(SHOTS, { recursive: true });

const norm = (s) => s.replace(/[\s ]+/g, ' ').trim();
const saveState = (n, o) => fs.writeFileSync(path.join(STATE_DIR, n + '.json'), JSON.stringify(o));
const loadState = (n) => JSON.parse(fs.readFileSync(path.join(STATE_DIR, n + '.json'), 'utf8'));

async function submitAndWait(run, selector, text, label) {
  const h = await run.page.evaluateHandle((s, t) => [...document.querySelectorAll(s)].find((e) => e.textContent.trim().startsWith(t)) || null, selector, text);
  const el = h.asElement();
  if (!el) throw new Error(`no ${selector} with text "${text}"`);
  await Promise.all([run.page.waitForNavigation({ waitUntil: 'networkidle0' }), el.click()]);
  await run.assertClean(label);
}

async function shot(run, name) {
  const f = path.join(SHOTS, `${name}.png`);
  await run.page.screenshot({ path: f, fullPage: true });
  return path.relative(ROOT, f);
}

// New Run with the saved session cookies of user `who`.
async function session(browser, who, width) {
  const st = loadState(who);
  const run = new lib.Run(browser, width >= 1000 ? 'laptop' : 'phone', width, width >= 1000 ? 800 : 844);
  run.email = st.email;
  await run.open();
  await run.page.setCookie(...st.cookies);
  return run;
}

async function login(run, password) {
  await run.go('/accounts/login/', 'login');
  await run.page.type('#email', run.email);
  await run.page.type('#password', password);
  await submitAndWait(run, 'button[type=submit]', 'Sign in', 'sign in');
}

// Delete the account with the app's own delete-all dialog.
async function deleteAccount(run) {
  await run.page.goto(BASE + '/account/', { waitUntil: 'networkidle0' });
  const dz = await run.page.$('[data-open-delete]');
  if (!dz) { run.rec('delete: no delete button (not signed in?) path=' + run.path(), false); return false; }
  await dz.click();
  await run.page.waitForSelector('dialog[open]', { visible: true });
  await run.page.type('dialog input[name=confirm]', 'DELETE');
  await Promise.all([run.page.waitForNavigation({ waitUntil: 'networkidle0' }), run.page.click('dialog button.btn--danger')]);
  const ok = run.path() === '/account/deleted/';
  run.rec('user deleted through delete-all dialog', ok, run.path());
  await run.deleteMail(run.email);
  return ok;
}

// Upload a file in the imports page; returns after landing on the next screen.
async function upload(run, kind, file) {
  await run.go('/imports/', 'imports page');
  await run.page.click(`label:has(input[name=kind][value=${kind}])`);
  const f = await run.page.$('#statement');
  await f.uploadFile(file);
  await submitAndWait(run, 'button[type=submit]', 'Check file', 'after upload');
}

module.exports = { lib, ROOT, SHOTS, DATA, STATE_DIR, sleep, BASE, norm, saveState, loadState, submitAndWait, shot, session, login, deleteAccount, upload };
