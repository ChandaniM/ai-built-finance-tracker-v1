const { BASE, launch } = require('../../../tests/e2e/lib');
(async () => {
  const b = await launch();
  const p = await b.newPage();
  p.on('console', (m) => console.log('console', m.type(), m.text()));
  p.on('response', (r) => { if (r.url().startsWith(BASE) && !/static/.test(r.url())) console.log('resp', r.status(), r.url()); });
  await p.goto(BASE + '/accounts/signup/', { waitUntil: 'networkidle0' });
  await p.type('#email', `qa-s9-dbg-${Date.now()}@example.test`);
  await p.type('#password', 'dbg-' + Date.now() + 'abcdefgh');
  const t0 = Date.now();
  await p.click('button[type=submit]');
  await new Promise((r) => setTimeout(r, 8000));
  console.log('after 8s', p.url(), Date.now() - t0);
  console.log((await p.evaluate(() => document.body.innerText)).slice(0, 400));
  await b.close();
})();
