// Új tárgy új oktatóval és új évfolyammal, oktatócsere, tárgy törlése és visszaállítása.
// A végén a mentett beállításfájlt kiírja (ORAREND_BEALLITAS_KI), hogy a helyi optimalizáló tesztje beolvashassa.
const { url, launch, sleep, kep, ok, vege } = require('./kozos'), fs = require('fs');
(async () => {
  const b = await launch(); const errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto(url('igenyek'), { waitUntil: 'load' }); await p.evaluate(() => { localStorage.clear(); localStorage.setItem('lev-orarend-intro-v1', '1') }); await p.reload({ waitUntil: 'load' });
  const st = () => p.evaluate(() => ({ n: D.versions.opt.length, hrs: D.versions.opt.reduce((a, s) => a + s.l, 0), hard: analyze('opt').M.hard, cohs: COHS.length, teas: entities('tea').length, prefs: Object.keys(E.prefs).length }));
  const base = await st(); const coh = await p.evaluate(() => COHS[0]);
  await p.click('button[data-act="pnew"]'); await kep(p, 'ujtargy-urlap');
  await p.type('#pe-c', 'MINTAUJ1'); await p.type('#pe-n', 'Próbatárgy az új félévre'); await p.type('#pe-s', 'PRÓBA');
  await p.select('#pe-o', '+'); await p.type('#pe-mono', 'XY'); await p.type('#pe-tn', 'Dr. Próba Oktató');
  await p.click(`[data-pcoh="${coh}"]`); await p.type('#pe-nc', 'Új BSc 8'); await p.type('#pe-ns', '12');
  await p.click('button[data-act="padd"]'); await p.evaluate(() => { document.getElementById('pe-z1').checked = true; document.getElementById('pe-rm').value = '1'; document.getElementById('pe-need').value = 'P'; });
  await p.click('button[data-act="psave"]');
  const a = await st(); ok('új tárgy: két új alkalom, új oktató és új évfolyam', a.n === base.n + 2 && a.cohs === base.cohs + 1 && a.teas === base.teas + 1, a);
  const uj = await p.evaluate(() => D.versions.opt.filter(s => s.newRow).map(s => [s.n, s.o, tname(s.o), s.h, s.l, s.z]));
  ok('az új alkalmak adatai az űrlap szerint', uj.length === 2 && uj[0][1] === 'XY' && uj[0][2] === 'Dr. Próba Oktató' && uj[0][3].includes('Új BSc 8') && uj[1][5] === 1, uj);
  const row = await p.evaluate(() => prefRows().find(r => !r.f.newRow && r.v.length === 2).f.row); await p.click(`button[data-act="pedit"][data-row="${row}"]`); await p.select('#pe-o', 'XY'); await p.click('button[data-act="psave"]');
  ok('oktatócsere meglévő tárgynál', (await p.evaluate(r => D.versions.opt.filter(s => s.row === r).map(s => s.o), row)).every(o => o === 'XY'));
  const row2 = await p.evaluate(() => prefRows().find(r => !r.f.newRow && r.v.length === 3).f.row); await p.evaluate(r => editAct('prowdel', { row: String(r) }), row2);
  const d = await st(); ok('tárgy törlése: három alkalommal kevesebb', d.n === a.n - 3, d);
  await p.evaluate(() => { S.opt.secs = 5; editAct('runmin', {}) }); await sleep(500); await p.waitForFunction(() => !optRun, { timeout: 90000 });
  const rp = await p.evaluate(() => lastRun.error ? { error: lastRun.error } : { moved: lastRun.moved, hard: lastRun.after.hard });
  ok('újratervezés az új tárggyal: nincs kemény hiba', !rp.error && rp.hard === 0, rp);
  const snap = () => p.evaluate(() => JSON.stringify(D.versions.opt.map(s => [s.u, s.d, s.t, s.m, s.r, s.l, s.o]))); const s1 = await snap();
  const j = await p.evaluate(() => { let out; window.saveFile = (n, t) => { out = t }; editAct('saveopt', {}); return out; });
  const cfg = JSON.parse(j); ok('a beállításfájlban ott az új tárgy és az új évfolyam', cfg.igenyek.some(g => g.sor) && cfg.uj_evfolyamok && cfg.uj_evfolyamok['Új BSc 8'] == 12);
  if (process.env.ORAREND_BEALLITAS_KI) fs.writeFileSync(process.env.ORAREND_BEALLITAS_KI, j);
  await p.reload({ waitUntil: 'load' }); ok('újratöltés után ugyanaz az órarend', s1 === await snap());
  await p.evaluate(r => editAct('preset', { row: String(r) }), row2); ok('törölt tárgy visszaállítása', (await st()).n === a.n);
  await vege(b, errs);
})();
