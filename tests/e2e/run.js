'use strict';
// Runner for the end-to-end suite (T-062): node tests/e2e/run.js
// Env: E2E_VIEWPORTS=1280,390 (default both), E2E_BASE, E2E_MAILPIT, E2E_CHROME.
const fs = require('fs');
const path = require('path');
const { ARTIFACTS, BASE, launch, Run } = require('./lib');
const J = require('./journeys');

const VIEWPORTS = { 1280: ['laptop', 800], 390: ['phone', 844] };

(async () => {
  const widths = (process.env.E2E_VIEWPORTS || '1280,390').split(',').map((s) => s.trim());
  const browser = await launch();
  const all = [];
  let fatal = false;
  for (const w of widths) {
    const [name, h] = VIEWPORTS[w];
    console.log(`\n=== viewport ${w}x${h} (${name}) against ${BASE} ===`);
    const run = new Run(browser, name, Number(w), h);
    await run.open();
    // Order matters: J5 (empty dashboard) needs the user straight after J1, before any data.
    const plan = [['J1', J.j1], ['J5', J.j5], ['J2', J.j2], ['J3', J.j3], ['J4', J.j4], ['J6', J.j6]];
    let j1ok = true;
    for (const [id, fn] of plan) {
      if (!j1ok) { run.journey = id; run.rec('skipped because J1 failed', false); continue; }
      try {
        await fn(run);
      } catch (e) {
        const shot = await run.shot('exception');
        run.rec(`journey aborted: ${e.message.split('\n')[0]}`, false, `screenshot=${shot}`);
        if (id === 'J1') j1ok = false;
      }
    }
    await run.assertClean('end of run');
    await J.cleanup(run);
    all.push(...run.results.map((r) => ({ vp: run.vp, ...r })));
    await run.close();
  }
  await browser.close();

  const fails = all.filter((r) => !r.ok);
  console.log(`\nSUMMARY: ${all.length - fails.length} passed, ${fails.length} failed, ${all.length} checks`);
  for (const f of fails) console.log(`  FAIL [${f.vp}] ${f.journey} :: ${f.check} :: ${f.detail}`);
  fs.writeFileSync(path.join(ARTIFACTS, `results-${Date.now()}.json`), JSON.stringify(all, null, 1));
  fatal = fails.length > 0;
  process.exit(fatal ? 1 : 0);
})().catch((e) => { console.error('RUNNER ERROR', e); process.exit(2); });
