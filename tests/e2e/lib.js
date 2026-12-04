'use strict';
// Shared helpers for the end-to-end suite (T-062). Plain Node + puppeteer, no test framework.
// puppeteer is the one already installed in .tools/ (nothing is downloaded by this suite).
const fs = require('fs');
const path = require('path');

const puppeteer = require('../../.tools/node_modules/puppeteer');

const ROOT = path.resolve(__dirname, '..', '..');
const BASE = process.env.E2E_BASE || 'http://localhost:8000';
const MAILPIT = process.env.E2E_MAILPIT || 'http://localhost:8025';
const ARTIFACTS = path.join(__dirname, 'artifacts');
const FIXTURES = path.join(ROOT, 'tests', 'fixtures');
// Generated per process, so no password literal lives in the repo (secret scan, T-060).
const makeSecret = () => 'e2e-' + require('crypto').randomBytes(12).toString('hex');
const PASSWORD = makeSecret();

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function findChrome() {
  if (process.env.E2E_CHROME) return process.env.E2E_CHROME;
  const base = path.join(ROOT, '.tools', 'browsers', 'chrome');
  for (const ver of fs.existsSync(base) ? fs.readdirSync(base) : []) {
    const exe = path.join(base, ver, 'chrome-mac-arm64', 'Google Chrome for Testing.app',
      'Contents', 'MacOS', 'Google Chrome for Testing');
    if (fs.existsSync(exe)) return exe;
  }
  return undefined; // let puppeteer find its own
}

async function launch() {
  fs.mkdirSync(ARTIFACTS, { recursive: true });
  return puppeteer.launch({ headless: true, executablePath: findChrome() });
}

// A 1x1 PNG used as the salary slip. Written at run time into the git-ignored artifacts folder.
function slipFile() {
  const p = path.join(ARTIFACTS, 'e2e-slip.png');
  const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
  fs.writeFileSync(p, Buffer.from(png, 'base64'));
  return p;
}

// Collects results and console problems for one run at one viewport.
class Run {
  constructor(browser, vpName, width, height) {
    this.browser = browser;
    this.vp = `${vpName}-${width}`;
    this.width = width;
    this.height = height;
    this.results = []; // {journey, check, ok, detail}
    this.journey = '-';
    this.consoleErrors = []; // errors seen on the app page since last assertClean
    this.shots = 0;
    this.email = `e2e-${Date.now()}-${width}@example.test`;
    this.deleted = false;
  }

  async open() {
    this.page = await this.browser.newPage();
    await this.page.setViewport({ width: this.width, height: this.height });
    this.page.setDefaultTimeout(30000);
    this.page.setDefaultNavigationTimeout(30000);
    this.page.on('console', (m) => {
      if (m.type() === 'error') this.consoleErrors.push(`console.error: ${m.text()} (${m.location().url || ''})`);
    });
    this.page.on('pageerror', (e) => this.consoleErrors.push(`pageerror: ${e.message}`));
    await this.page.evaluateOnNewDocument(() => {
      document.addEventListener('securitypolicyviolation', (e) => {
        console.error(`CSP violation: ${e.violatedDirective} blocked ${e.blockedURI}`);
      });
    });
  }

  rec(check, ok, detail = '') {
    this.results.push({ journey: this.journey, check, ok, detail });
    console.log(`  [${this.vp}] ${ok ? 'PASS' : 'FAIL'} ${this.journey} :: ${check}${detail ? ' :: ' + detail : ''}`);
  }

  async shot(name) {
    const file = path.join(ARTIFACTS, `${this.vp}-${this.journey}-${name}-${Date.now()}.png`.replace(/[^\w.-]/g, '_'));
    try { await this.page.screenshot({ path: file, fullPage: true }); } catch (e) { return ''; }
    return path.relative(ROOT, file);
  }

  // Soft assertion: records and screenshots on failure, run continues.
  async expect(check, cond, detail = '') {
    if (cond) { this.rec(check, true); return true; }
    const shot = await this.shot(check);
    this.rec(check, false, `${detail} screenshot=${shot}`);
    return false;
  }

  // Every page: no console errors (including CSP violations) since the last call.
  async assertClean(label) {
    await sleep(150);
    let errs = this.consoleErrors.splice(0);
    // favicon.ico 404 is reported once per run as its own finding (see favicon check) so that it
    // does not hide other errors on every page.
    const fav = errs.filter((e) => /favicon\.ico/.test(e));
    errs = errs.filter((e) => !/favicon\.ico/.test(e));
    if (fav.length && !this.faviconReported) {
      this.faviconReported = true;
      await this.expect('favicon.ico is served (no 404 console error)', false,
        `FINDING: ${fav[0]} (seen on first page; filtered from later pages)`);
    }
    if (this.allowed) { // an error the journey provokes on purpose, for example a reused link (410)
      const re = this.allowed; this.allowed = null;
      const hit = errs.filter((e) => re.test(e));
      errs = errs.filter((e) => !re.test(e));
      this.rec(`expected console message seen: ${label}`, hit.length > 0, hit.join(' | '));
    }
    await this.expect(`no console errors: ${label}`, errs.length === 0, errs.join(' | '));
  }

  async go(p, label) {
    await this.page.goto(BASE + p, { waitUntil: 'networkidle0' });
    await this.assertClean(label || p);
  }

  async text(sel) {
    return this.page.$eval(sel, (e) => e.textContent.replace(/\s+/g, ' ').trim());
  }

  async bodyText() {
    return this.page.evaluate(() => document.body.innerText.replace(/\s+/g, ' '));
  }

  path() { return new URL(this.page.url()).pathname; }

  async clickAndWait(sel, label) {
    await Promise.all([
      this.page.waitForNavigation({ waitUntil: 'networkidle0' }),
      this.page.click(sel),
    ]);
    await this.assertClean(label || `after click ${sel}`);
  }

  // Read the newest mail for `to` from mailpit's HTTP API. The fetch runs INSIDE a browser page
  // on the mailpit origin (same origin, so no CORS); the host never calls it directly.
  async mailpit(fn, arg) {
    // A second tab left open in the background made later navigations on the app tab hang
    // (seen in the first runs), so the mailpit tab is opened per call and closed again.
    const mp = await this.browser.newPage();
    try {
      await mp.goto(MAILPIT + '/', { waitUntil: 'domcontentloaded' });
      return await mp.evaluate(fn, arg);
    } finally {
      await mp.close();
      await this.page.bringToFront();
    }
  }

  async verificationLink(to) {
    for (let i = 0; i < 20; i++) {
      const msg = await this.mailpit(async (addr) => {
        const s = await (await fetch('/api/v1/search?query=' + encodeURIComponent('to:' + addr))).json();
        if (!s.messages || !s.messages.length) return null;
        const m = await (await fetch('/api/v1/message/' + s.messages[0].ID)).json();
        return { subject: m.Subject, text: m.Text };
      }, to);
      if (msg) {
        const hit = /https?:\/\/[^\s]+\/accounts\/verify\/[^\s]+/.exec(msg.text);
        if (hit) return { link: hit[0], subject: msg.subject };
      }
      await sleep(500);
    }
    return null;
  }

  async deleteMail(to) {
    try {
      await this.mailpit(async (addr) => {
        await fetch('/api/v1/search?query=' + encodeURIComponent('to:' + addr), { method: 'DELETE' });
      }, to);
    } catch (e) { /* best effort */ }
  }

  async close() {
    await this.page.close();
  }
}

module.exports = { BASE, MAILPIT, ARTIFACTS, FIXTURES, PASSWORD, sleep, launch, slipFile, Run };
