'use strict';
// Stage 7: T-106 download the export ZIP through the browser for user A and B.
const fs = require('fs');
const path = require('path');
const C = require('./common');
(async () => {
  const browser = await C.lib.launch();
  for (const who of ['userA', 'userB']) {
    const dir = path.join(C.STATE_DIR, 'dl-' + who);
    fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
    const run = await C.session(browser, who, 1280);
    const cdp = await run.page.createCDPSession();
    await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: dir, eventsEnabled: true });
    await run.go('/account/', 'account');
    if (who === 'userA') console.log('shot', await C.shot(run, 'T106-account-1280'));
    const g = await run.page.evaluate(async () => (await fetch('/account/export/')).status);
    console.log(who, 'GET /account/export/ status', g);
    const btn = await run.page.evaluateHandle(() => [...document.querySelectorAll('button')].find((b) => /Export my data/.test(b.textContent)));
    await btn.asElement().click();
    for (let i = 0; i < 40 && !fs.readdirSync(dir).some((f) => f.endsWith('.zip')); i++) await C.sleep(250);
    console.log(who, 'downloaded:', fs.readdirSync(dir));
    await C.sleep(500);
    console.log(who, 'page after click:', run.path());
    await run.close();
  }
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
