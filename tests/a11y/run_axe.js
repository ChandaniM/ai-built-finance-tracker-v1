/* T-061 accessibility pass. Local only. Run from the finance-tracker folder:
     PUPPETEER_CACHE_DIR=.tools/browsers NODE_PATH=.tools/node_modules node tests/a11y/run_axe.js
   See tests/a11y/README.md. Creates one throwaway user, scans every screen with axe-core at
   1280 and 390 wide, walks the main journeys with the keyboard only, checks that loss is not shown
   by colour alone, then deletes the user with the app's own delete-all. */
const fs = require("fs");
const path = require("path");
const puppeteer = require("puppeteer");

const ROOT = path.resolve(__dirname, "..", "..");
const APP = process.env.APP_URL || "http://localhost:8000";
const MAIL = process.env.MAIL_URL || "http://localhost:8025";
const OUT = path.join(ROOT, "docs", "qa", "a11y");
const FIX = path.join(ROOT, "tests", "fixtures");
const SLIP = path.join(__dirname, "fixtures", "slip.pdf");
// Over MAX_UPLOAD_BYTES + UPLOAD_FORM_OVERHEAD_BYTES (10 MB + 512 KB) so the 413 page is returned.
const BIG = path.join(ROOT, ".tools", "a11y-big.csv");
const AXE = fs.readFileSync(path.join(ROOT, ".tools", "node_modules", "axe-core", "axe.min.js"), "utf8");
const AXE_VERSION = require(path.join(ROOT, ".tools", "node_modules", "axe-core", "package.json")).version;
const PW = "correct horse battery staple";
const SIZES = [
  [1280, 800],
  [390, 844],
];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const keyboard = [];
const lossChecks = [];

fs.mkdirSync(OUT, { recursive: true });

const contrastRows = new Map();
/* Axe cannot judge text on a background image (select chevron) or icon-only glyphs, so compute the
   ratio of the real colours for the elements it reports as "incomplete" plus the gain/loss text. */
async function manualContrast(page, name) {
  const rows = await page.evaluate(() => {
    const lum = (c) => {
      const [r, g, b] = c.map((v) => {
        v /= 255;
        return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
      });
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const parse = (s) => (s.match(/[\d.]+/g) || []).map(Number);
    const bgOf = (e) => {
      for (let n = e; n; n = n.parentElement) {
        const c = parse(getComputedStyle(n).backgroundColor);
        if (c.length >= 3 && (c.length === 3 || c[3] > 0.99)) return c.slice(0, 3);
      }
      return [255, 255, 255];
    };
    const out = [];
    for (const sel of ["select.input", ".gl.gain", ".gl.loss", ".gl.flat", ".pill--gain", ".pill--loss", ".pill--warn", ".pill--neutral", ".muted", ".hint", ".micro"]) {
      const e = document.querySelector(sel);
      if (!e) continue;
      const fg = parse(getComputedStyle(e).color).slice(0, 3);
      const bg = bgOf(e);
      const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x);
      const fs = parseFloat(getComputedStyle(e).fontSize);
      const bold = parseInt(getComputedStyle(e).fontWeight, 10) >= 700;
      const large = fs >= 24 || (fs >= 18.66 && bold);
      out.push({ sel, fg: fg.join(","), bg: bg.join(","), ratio: Math.round(((a + 0.05) / (b + 0.05)) * 100) / 100, need: large ? 3 : 4.5 });
    }
    return out;
  });
  for (const r of rows) {
    const k = `${r.sel}|${r.fg}|${r.bg}`;
    if (!contrastRows.has(k)) contrastRows.set(k, { screen: name, ...r, pass: r.ratio >= r.need });
  }
}

async function axeScan(page, name, width) {
  await manualContrast(page, name);
  await page.evaluate(AXE);
  const r = await page.evaluate(async () =>
    // eslint-disable-next-line no-undef
    axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "best-practice"] } })
  );
  const slim = (list) =>
    list.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.map((n) => ({ target: n.target, html: n.html.slice(0, 200), summary: n.failureSummary })),
    }));
  const rec = {
    screen: name,
    width,
    // tokens in one-time links are redacted so result files never hold token-like strings
    url: page.url().replace(APP, "").replace(/(\/verify\/)[\w-]+/, "$1<token>").replace(/\?r=.*/, "?r=<redacted>"),
    axe: AXE_VERSION,
    violations: slim(r.violations),
    incomplete: slim(r.incomplete),
    passes: r.passes.length,
  };
  fs.writeFileSync(path.join(OUT, `axe-${name}-${width}.json`), JSON.stringify(rec, null, 2));
  const blocking = rec.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  results.push({
    screen: name,
    width,
    violations: rec.violations.length,
    serious_critical: blocking.length,
    ids: rec.violations.map((v) => `${v.id}(${v.impact})`),
    incomplete: rec.incomplete.map((v) => v.id),
  });
  console.log(`${name}@${width}: ${rec.violations.length} violations, ${blocking.length} serious/critical ${rec.violations.map((v) => v.id).join(",")}`);
}

/* Scan a GET-able page at both widths (reloads at each width). */
async function scanBoth(page, name, opts = {}) {
  for (const [w, h] of SIZES) {
    await page.setViewport({ width: w, height: h });
    if (opts.reload !== false) await page.reload({ waitUntil: "networkidle0" });
    await wait(250);
    if (opts.before) await opts.before(page);
    await axeScan(page, name, w);
  }
  await page.setViewport({ width: 1280, height: 800 });
}

async function go(page, p) {
  await page.goto(APP + p, { waitUntil: "networkidle0" });
}

async function submit(page, selector) {
  try {
    await Promise.all([page.waitForNavigation({ waitUntil: "networkidle0" }), page.click(selector)]);
  } catch (e) {
    const t = await page.evaluate(
      () =>
        [...document.querySelectorAll("input")].map((i) => `${i.name}=${i.type == "password" ? "***" : i.value}`).join(";") +
        "\n" +
        document.body.innerText.slice(300, 900)
    );
    throw new Error(`submit ${selector} failed at ${page.url()}: ${e.message}\n${t}`);
  }
}

async function mailLink(mailPage, email, kind) {
  for (let i = 0; i < 20; i++) {
    const text = await mailPage.evaluate(async (e) => {
      const s = await (await fetch(`/api/v1/search?query=to:${encodeURIComponent(e)}`)).json();
      if (!s.messages.length) return null;
      const m = await (await fetch(`/api/v1/message/${s.messages[0].ID}`)).json();
      return m.Text;
    }, email);
    if (text) {
      const m = text.match(new RegExp(`https?://[^/\\s]+(/accounts/${kind}/[\\w-]+/)`));
      if (m) return m[1];
    }
    await wait(500);
  }
  throw new Error("verification mail not found for " + email);
}

/* ---------- keyboard walk ---------- */
async function describeFocus(page) {
  return page.evaluate(() => {
    const e = document.activeElement;
    if (!e || e === document.body) return { body: true };
    const cs = getComputedStyle(e);
    const bs = cs.boxShadow;
    const visible =
      (cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0) || (bs && bs !== "none");
    const r = e.getBoundingClientRect();
    return {
      tag: e.tagName.toLowerCase(),
      name: (e.getAttribute("aria-label") || e.innerText || e.value || e.id || e.name || "").trim().slice(0, 40),
      id: e.id || "",
      focusVisible: !!visible,
      onScreen: r.width > 0 && r.height > 0,
      inDialog: !!e.closest("dialog[open]"),
      posTabindex: e.tabIndex > 0,
    };
  });
}

async function walk(page, name, width, max = 120) {
  await page.evaluate(() => document.activeElement && document.activeElement.blur());
  const expected = await page.evaluate(() => {
    const sel = 'a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';
    return [...document.querySelectorAll(sel)]
      .filter((e) => {
        const r = e.getBoundingClientRect();
        const cs = getComputedStyle(e);
        return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && !e.closest("[hidden],dialog:not([open])");
      })
      .map((e) => e.id || e.getAttribute("href") || e.name || e.tagName);
  });
  const stops = [];
  let leftPage = false;
  for (let i = 0; i < max; i++) {
    await page.keyboard.press("Tab");
    const d = await describeFocus(page);
    if (d.body) {
      leftPage = true; // focus left the document (browser chrome): no trap
      break;
    }
    if (stops.length && `${d.tag}|${d.id}|${d.name}` === `${stops[0].tag}|${stops[0].id}|${stops[0].name}`) {
      leftPage = true; // wrapped to the first stop: no trap
      break;
    }
    stops.push(d);
  }
  const rec = {
    screen: name,
    width,
    focusables: expected.length,
    stops: stops.length,
    exitedOrWrapped: leftPage,
    noFocusRing: stops.filter((s) => !s.focusVisible).map((s) => `${s.tag}:${s.name}`),
    offscreen: stops.filter((s) => !s.onScreen).map((s) => `${s.tag}:${s.name}`),
    positiveTabindex: stops.filter((s) => s.posTabindex).length,
  };
  keyboard.push(rec);
  console.log(`keyboard ${name}@${width}: focusables ${rec.focusables}, stops ${rec.stops}, exit/wrap ${leftPage}, no-ring ${rec.noFocusRing.length}`);
  return stops;
}

async function dialogCheck(page, width) {
  await go(page, "/account/");
  await page.evaluate(() => document.activeElement && document.activeElement.blur());
  await page.focus("[data-open-delete]");
  await page.keyboard.press("Enter");
  await wait(300);
  const opened = await page.evaluate(() => !!document.querySelector("dialog#dlg[open]"));
  const first = await describeFocus(page);
  const seen = [];
  let trapped = true;
  for (let i = 0; i < 8; i++) {
    await page.keyboard.press("Tab");
    const d = await describeFocus(page);
    seen.push(d.body ? "(browser UI / document)" : `${d.tag}:${d.name}`);
    // Focus may pass through the browser's own UI (native modal dialog behaviour); it must never
    // land on page content behind the dialog.
    if (!d.body && !d.inDialog) trapped = false;
  }
  for (let i = 0; i < 3; i++) {
    await page.keyboard.down("Shift");
    await page.keyboard.press("Tab");
    await page.keyboard.up("Shift");
    const d = await describeFocus(page);
    if (!d.body && !d.inDialog) trapped = false;
  }
  await page.keyboard.press("Escape");
  await wait(300);
  const closed = await page.evaluate(() => !document.querySelector("dialog#dlg[open]"));
  const back = await page.evaluate(() => document.activeElement && document.activeElement.hasAttribute("data-open-delete"));
  // second path: close with the Keep my data button
  await page.focus("[data-open-delete]");
  await page.keyboard.press("Enter");
  await wait(300);
  await page.focus("[data-close-delete]");
  await page.keyboard.press("Enter");
  await wait(300);
  const backViaButton = await page.evaluate(() => document.activeElement && document.activeElement.hasAttribute("data-open-delete"));
  const rec = {
    screen: "delete-all dialog",
    width,
    opened,
    initialFocus: `${first.tag}:${first.name} (${first.id})`,
    focusStayedInDialogOrBrowserUi: trapped,
    tabbed: seen,
    escapeClosed: closed,
    focusReturnedAfterEscape: !!back,
    focusReturnedAfterKeepButton: !!backViaButton,
  };
  keyboard.push(rec);
  console.log("dialog keyboard", JSON.stringify(rec));
}

async function lossCheck(page, name) {
  const r = await page.evaluate(() => {
    const els = [...document.querySelectorAll(".gl.loss, .pill--loss, .loss")];
    return els.map((e) => ({
      text: e.innerText.replace(/\s+/g, " ").trim(),
      hasWord: /loss/i.test(e.innerText) || /loss/i.test(e.getAttribute("aria-label") || ""),
      hasMinus: /[-−–]/.test(e.innerText),
      hasGlyph: !!e.querySelector("[aria-hidden=true]") || /[▲▼↓↑]/.test(e.innerText),
    }));
  });
  lossChecks.push({ screen: name, count: r.length, items: r.slice(0, 20) });
  console.log(`loss-not-colour-only ${name}: ${r.length} loss elements, all have word+sign: ${r.every((x) => x.hasWord && x.hasMinus)}`);
}

async function main() {
  const email = `a11y-${Date.now()}@example.test`;
  const browser = await puppeteer.launch({ headless: true });
  const page = await browser.newPage();
  const mailPage = await browser.newPage();
  await mailPage.goto(MAIL + "/", { waitUntil: "domcontentloaded" });
  await page.bringToFront(); // a background tab does not receive clicks reliably
  let favicon404 = 0;
  page.on("response", (r) => {
    if (/favicon/.test(r.url()) && r.status() === 404) favicon404++;
  });
  let deleted = false;
  try {
    await page.setViewport({ width: 1280, height: 800 });
    // logged-out screens
    await go(page, "/accounts/login/");
    await scanBoth(page, "login");
    await walk(page, "login", 1280);
    await go(page, "/accounts/signup/");
    await scanBoth(page, "signup");
    await walk(page, "signup", 1280);
    await page.type("#email", email);
    await page.type("#password", PW);
    await submit(page, "form button[type=submit]");
    await scanBoth(page, "check-email");
    const link = await mailLink(mailPage, email, "verify");
    await go(page, link);
    await scanBoth(page, "verify-result");
    await go(page, "/accounts/login/");
    await page.type("input[name=username]", email);
    await page.type("input[name=password]", PW);
    await submit(page, "form button[type=submit]");
    // consent
    await scanBoth(page, "consent");
    // visual pass B-1: brand and Sign out each on one line at 390
    await page.setViewport({ width: 390, height: 844 });
    const hdr = await page.evaluate(() => {
      const lh = (e) => Math.round(e.getBoundingClientRect().height);
      const b = document.querySelector(".topbar .brand");
      const s = document.querySelector(".topbar .signout");
      return { header: lh(document.querySelector(".topbar")), brand: b && lh(b), signout: s && lh(s) };
    });
    console.log("header at 390:", JSON.stringify(hdr));
    await page.setViewport({ width: 1280, height: 800 });
    await walk(page, "consent", 1280);
    await page.click("#consent");
    await submit(page, "#main form button[type=submit]");
    // step 1
    await scanBoth(page, "onboarding-step1");
    await walk(page, "onboarding-step1", 1280);
    await page.type("#name", "A11y Tester");
    await page.type("#age", "28");
    await page.type("#salary", "85,000");
    await page.type("#ctc", "13,20,000");
    await (await page.$("#slip")).uploadFile(SLIP);
    await submit(page, "#main form button[type=submit]");
    // step 2
    await scanBoth(page, "onboarding-step2");
    await walk(page, "onboarding-step2", 1280);
    await submit(page, "button[value=finish]");
    // dashboard empty
    await scanBoth(page, "dashboard-empty");
    await walk(page, "dashboard-empty", 1280);
    await go(page, "/investments/");
    await scanBoth(page, "investments-empty");
    // imports
    await go(page, "/imports/");
    await scanBoth(page, "imports-upload");
    await walk(page, "imports-upload", 1280);
    await (await page.$("#statement")).uploadFile(path.join(FIX, "bank_statement.csv"));
    await submit(page, "form[enctype] button[type=submit]");
    await scanBoth(page, "imports-mapping");
    await walk(page, "imports-mapping", 1280);
    await submit(page, "#main form button[type=submit]");
    await scanBoth(page, "imports-preview");
    await walk(page, "imports-preview", 1280);
    await submit(page, "button[name=import_now]");
    // holdings (SIP then stock)
    await go(page, "/imports/");
    await page.click("input[name=kind][value=sip]");
    await (await page.$("#statement")).uploadFile(path.join(FIX, "sip_holdings.csv"));
    await submit(page, "form[enctype] button[type=submit]");
    await scanBoth(page, "imports-holdings-preview");
    await walk(page, "imports-holdings-preview", 1280);
    await lossCheck(page, "imports-holdings-preview");
    await submit(page, "form[action$='/holdings/confirm/'] button[type=submit]");
    await go(page, "/imports/");
    await page.click("input[name=kind][value=stock]");
    await (await page.$("#statement")).uploadFile(path.join(FIX, "stock_holdings.csv"));
    await submit(page, "form[enctype] button[type=submit]");
    await submit(page, "form[action$='/holdings/confirm/'] button[type=submit]");
    await go(page, "/imports/template/");
    await scanBoth(page, "imports-template");
    // with data
    await go(page, "/dashboard/");
    await scanBoth(page, "dashboard-data");
    await walk(page, "dashboard-data", 1280);
    await walk(page, "dashboard-data", 390).catch(() => {});
    await lossCheck(page, "dashboard-data");
    await go(page, "/expenses/");
    await scanBoth(page, "expenses");
    await walk(page, "expenses", 1280);
    await go(page, "/investments/");
    await scanBoth(page, "investments");
    await walk(page, "investments", 1280);
    await lossCheck(page, "investments");
    await go(page, "/account/");
    await scanBoth(page, "account");
    await walk(page, "account", 1280);
    await scanBoth(page, "delete-all-dialog", {
      before: async (p) => {
        await p.click("[data-open-delete]");
        await wait(300);
      },
    });
    await page.keyboard.press("Escape");
    await go(page, "/account/delete-all/");
    await scanBoth(page, "delete-all-page");
    for (const [w, h] of SIZES) {
      await page.setViewport({ width: w, height: h });
      await dialogCheck(page, w);
    }
    // 413 page: oversized upload (response of a POST, so submit once per width)
    fs.writeFileSync(BIG, "Date,Description,Debit,Credit\n" + "x".repeat(11 * 1024 * 1024));
    for (const [w, h] of SIZES) {
      await page.setViewport({ width: w, height: h });
      await go(page, "/imports/");
      await (await page.$("#statement")).uploadFile(BIG);
      const [resp] = await Promise.all([
        page.waitForNavigation({ waitUntil: "networkidle0" }),
        page.click("form[enctype] button[type=submit]"),
      ]);
      console.log("413 status", resp && resp.status());
      if (!resp || resp.status() !== 413) console.log("WARNING: expected 413");
      await axeScan(page, "page-413", w);
    }
    await page.setViewport({ width: 1280, height: 800 });
    // delete the throwaway user with the app's own delete-all
    await go(page, "/account/");
    await page.click("[data-open-delete]");
    await wait(300);
    await page.type("dialog#dlg input[name=confirm]", "DELETE");
    await submit(page, "dialog#dlg button[type=submit]");
    deleted = /\/account\/deleted\//.test(page.url());
    console.log("throwaway user deleted via delete-all:", deleted, page.url());
    await scanBoth(page, "account-deleted");
    // signed-out 404: minimal shell, no tab bar or sidebar (visual pass B-2)
    for (const [w, h] of SIZES) {
      await page.setViewport({ width: w, height: h });
      const resp = await page.goto(APP + "/no-such-page-a11y/", { waitUntil: "networkidle0" });
      const shell = await page.evaluate(() => ({ tabbar: !!document.querySelector(".tabbar"), side: !!document.querySelector("aside.side") }));
      console.log(`404 anon @${w}: status ${resp.status()} tabbar=${shell.tabbar} sidebar=${shell.side}`);
      await axeScan(page, "page-404-anon", w);
    }
    console.log("favicon 404s seen:", favicon404);
  } finally {
    const summary = {
      axe: AXE_VERSION,
      user: email,
      userDeleted: deleted,
      screens: results.length,
      totalViolations: results.reduce((a, r) => a + r.violations, 0),
      seriousCritical: results.reduce((a, r) => a + r.serious_critical, 0),
      results,
    };
    fs.writeFileSync(path.join(OUT, "summary.json"), JSON.stringify(summary, null, 2));
    fs.writeFileSync(path.join(OUT, "keyboard.json"), JSON.stringify(keyboard, null, 2));
    fs.writeFileSync(path.join(OUT, "loss-not-colour-only.json"), JSON.stringify(lossChecks, null, 2));
    fs.writeFileSync(path.join(OUT, "contrast-manual.json"), JSON.stringify([...contrastRows.values()], null, 2));
    console.log("manual contrast failures:", [...contrastRows.values()].filter((r) => !r.pass).map((r) => `${r.sel} ${r.ratio}<${r.need}`).join("; ") || "none");
    fs.rmSync(BIG, { force: true });
    console.log(`SUMMARY screens=${summary.screens} violations=${summary.totalViolations} serious_critical=${summary.seriousCritical}`);
    await browser.close();
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
