'use strict';
// Stage 10: delete both test users with the app's own delete-all dialog.
const C = require('./common');
(async () => {
  const browser = await C.lib.launch();
  for (const who of ['userA', 'userB']) {
    const run = await C.session(browser, who, 1280);
    await C.deleteAccount(run);
    await run.close();
  }
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
