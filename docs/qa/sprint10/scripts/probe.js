'use strict';
// node probe.js <user> <width> <path> [shotname]  -> prints visible text, optionally screenshots
const C = require('./common');
(async () => {
  const [who, width, p, name] = process.argv.slice(2);
  const browser = await C.lib.launch();
  const run = await C.session(browser, who, Number(width));
  await run.go(p, p);
  console.log(run.path(), '\n' + (await run.bodyText()).slice(0, 6000));
  if (name) console.log('shot', await C.shot(run, name));
  await browser.close();
})().catch((e) => { console.error('ERR', e); process.exit(2); });
