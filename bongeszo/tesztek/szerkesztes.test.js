// Kézi szerkesztés: húzás, részletpanel, javaslat, visszavonás, mentés újratöltés után, Módosítások nézet, export
const { url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()) });
  await p.goto(url('evfolyam'), { waitUntil: 'load' }); await p.evaluate(() => { localStorage.removeItem('lev-orarend-edits-v1') }); await p.reload({ waitUntil: 'load' });
  await p.click('#editbtn');
  ok('szerkesztősáv látszik', (await p.$eval('#editbar', e => e.innerText)).trim().length > 0);
  // valódi egérhúzás: az első alkalom egy másik nap oszlopába
  const src = (await p.$$('.chip'))[0]; const sb = await src.boundingBox();
  const info = await p.evaluate(() => { const c = document.querySelector('.chip'); const s = D.versions[S.ver][+c.dataset.s]; return { i: s.i, d: s.d, t: s.t, l: s.l, n: s.s } });
  const dbs = await p.$$('.db[data-d]'); const tb = await dbs[3].boundingBox();
  await p.mouse.move(sb.x + 10, sb.y + 5); await p.mouse.down(); await p.mouse.move(sb.x + 30, sb.y + 20, { steps: 3 }); await p.mouse.move(tb.x + 20, tb.y + 28 * 3 + 10, { steps: 6 });
  await sleep(200);
  ok('húzás közben a célhelyek ki vannak emelve', await p.$$eval('.ov', x => x.length) > 0);
  ok('húzás közben látszik az árnyékkártya', await p.$$eval('.ghost', x => x.length) === 1);
  await kep(p, 'szerkesztes-huzas');
  await p.mouse.up(); await sleep(300);
  const after = await p.evaluate(i => { const s = D.versions[S.ver][i]; return { d: s.d, t: s.t, r: s.r, m: s.m, mods: nEdits(), drawer: document.getElementById('drawer').classList.contains('open') } }, info.i);
  ok('a húzás áthelyezte az alkalmat', (after.d !== info.d || after.t !== info.t) && after.mods === 1, { elotte: info, utana: after });
  await kep(p, 'szerkesztes-utan');
  await p.select('#ed-t', '0'); ok('részletpanel: kezdés átállítása', await p.evaluate(i => D.versions[S.ver][i].t, info.i) === 0);
  const sug = await p.$('.sugg .pchip');
  if (sug) { await sug.click(); const r = await p.evaluate(i => { const s = D.versions[S.ver][i]; return [probe(s, s.d, s.t).sev, undo.length] }, info.i); ok('javasolt szabad hely alkalmazása', r[0] === 0 && r[1] >= 2, r); }
  const u0 = await p.evaluate(() => undo.length);
  await p.keyboard.down('Control'); await p.keyboard.press('z'); await p.keyboard.up('Control');
  ok('Ctrl+Z visszavon egy lépést', await p.evaluate(() => undo.length) === u0 - 1);
  const n0 = await p.evaluate(() => nEdits());
  // A böngésző a helyi tárolót késleltetve adja át a háttérfolyamatnak: azonnali újratöltés ritkán még a régi állapotot olvasná.
  // A felhasználó nem tölt újra ezredmásodpercen belül, ezért itt is várunk egy keveset az újratöltés előtt.
  await sleep(1500);
  await p.reload({ waitUntil: 'load' });
  ok('újratöltés után megmaradnak a módosítások', await p.evaluate(() => nEdits()) === n0 && n0 > 0, n0);
  await p.goto(url('modositasok')); await p.reload({ waitUntil: 'load' });
  ok('Módosítások nézet megjelenik', (await p.$eval('#main', e => e.innerText)).length > 50);
  ok('export olvasható listával', await p.evaluate(() => { const o = exportEdits().olvashato; return Array.isArray(o) && o.length > 0 }));
  const base = await p.evaluate(() => BASE.opt.cohDays);
  await p.evaluate(() => editAct('revertall', { sure: '' }));
  ok('minden visszaállítása', await p.evaluate(() => nEdits()) === 0 && await p.evaluate(() => analyze('opt').M.cohDays) === base);
  await p.evaluate(() => { S.ver = 'bea'; S.view = 'oktato'; render() });
  ok('az eredeti változat nem szerkeszthető', await p.$$eval('.chip[data-drag]', x => x.length) === 0);
  await vege(b, errs);
})();
