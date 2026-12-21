// Bevezető, oktatóválasztó, Ellenőrzés nézet, böngészős optimalizálás és visszavonása, Súgó, keskeny képernyő
const { url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1366, height: 680 });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()) });
  await p.goto(url('oktato'), { waitUntil: 'load' }); await p.evaluate(() => localStorage.clear()); await p.reload({ waitUntil: 'load' });
  await sleep(200);
  ok('első indításkor megjelenik a bevezető', (await p.$eval('#intro', e => e.innerText)).trim().length > 20);
  await kep(p, 'feluletek-bevezeto');
  for (let i = 0; i < 5; i++) await p.click('#intro .pbtn');
  ok('a bevezető 5 lépés után bezárul és nem jön újra', await p.$('#intro') === null && await p.evaluate(() => localStorage.getItem('lev-orarend-intro-v1')) === '1');
  const tea = await p.evaluate(() => { const o = D.versions.opt[D.versions.opt.length - 1].o; return [o, tname(o)] });
  await p.select('#entsel', tea[0]); ok('oktató kiválasztása a listából', (await p.$eval('.vh h1', e => e.textContent)).includes(tea[1]), tea[1]);
  await p.type('#entq', tea[1].split(' ').pop().slice(0, 4).toLowerCase());
  const lat = await p.$$eval('#entlist .ent:not([hidden])', x => x.length), mind = await p.$$eval('#entlist .ent', x => x.length);
  ok('a kereső szűkíti az oktatólistát', lat >= 1 && lat < mind, [lat, mind]);
  const ms = await p.evaluate(() => [D.minta === true, document.getElementById('mintasav').hidden, document.title]);
  ok('minta-adatnál jelzősáv és címjelzés látszik, valódi adatnál nem', ms[0] ? (!ms[1] && ms[2].startsWith('MINTA')) : (ms[1] && !ms[2].startsWith('MINTA')), ms);
  await p.goto(url('ellenorzes')); await p.reload({ waitUntil: 'load' });
  ok('Ellenőrzés nézet megjelenik', (await p.$eval('#main', e => e.innerText)).length > 50);
  await p.goto(url('beallitasok')); await p.reload({ waitUntil: 'load' });
  await p.$eval('#opt-secs', e => { e.value = 6; e.dispatchEvent(new Event('change', { bubbles: true })) });
  await p.click('[data-act=runopt]'); await sleep(500); await p.waitForFunction(() => !optRun, { timeout: 60000 });
  const r = await p.evaluate(() => ({ err: lastRun.error, hard: analyze('opt').M.hard, undo: undo.length }));
  ok('böngészős optimalizálás kemény hiba nélkül fut le', !r.err && r.hard === 0, r);
  await kep(p, 'feluletek-optimalizalas');
  await p.evaluate(() => { while (undo.length) undoLast() }); ok('az optimalizálás visszavonható', await p.evaluate(() => nEdits()) === 0);
  for (const v of ['attekintes', 'evfolyam', 'oktato', 'terem', 'hetvege', 'lista', 'ellenorzes', 'modositasok', 'igenyek', 'beallitasok', 'sugo']) { await p.evaluate(v => { location.hash = v }, v); await sleep(150); ok('nézet: ' + v, (await p.$eval('#main', e => e.innerText)).trim().length > 20); }
  const ver = await p.evaluate(() => { location.hash = 'sugo'; return [D.ver || '', (document.getElementById('progver') || {}).textContent || '', (document.getElementById('verzio-sor') || {}).textContent || '', (IND.st = { verzio: 'v99.0.0' }, indPaint(), document.getElementById('verzio-sor').textContent)] });
  ok('a programváltozat látszik a fejlécben és a Súgóban, és az indító eltérő változatát is kiírja', ver[0] ? (ver[1].endsWith(ver[0]) && ver[2].includes(ver[0]) && ver[3].includes(ver[0]) && ver[3].includes('v99.0.0')) : ver[3].includes('v99.0.0'), ver);
  await p.setViewport({ width: 420, height: 800 }); await p.goto(url('oktato')); await p.reload({ waitUntil: 'load' }); await kep(p, 'feluletek-keskeny');
  ok('keskeny képernyőn nincs vízszintes túlcsordulás a törzsön', await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 2), await p.evaluate(() => [document.documentElement.scrollWidth, window.innerWidth]));
  await vege(b, errs);
})();
