// Érthető paraméterezés: előbeállítások és fontossági csúszkák a Beállítások nézetben; a Haladó táblázat számai ugyanazok a súlyok
const { url, launch, sleep, ok, vege, kep } = require('./kozos');
(async () => {
  const b = await launch(), errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1400, height: 1600 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto(url('beallitasok'), { waitUntil: 'load' }); await p.waitForSelector('.goals');
  const all = () => p.evaluate(() => ({ opt: Object.assign({}, S.opt), akt: [...document.querySelectorAll('[data-act=goalpreset][aria-pressed=true]')].map(x => x.dataset.id), leir: document.getElementById('preset-desc').textContent,
    csuszka: Object.fromEntries([...document.querySelectorAll('[data-goal]')].map(x => [x.dataset.goal, [+x.value, document.getElementById(x.id + '-t').textContent]])), w: cfgObj().weights, stab: cfgObj().stab }));
  const huz = (k, v) => p.evaluate((k, v) => { const e = document.getElementById('goal-' + k); e.focus(); e.value = v; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }, k, v).then(() => sleep(80));

  let a = await all();
  ok('alaphelyzetben a Kiegyensúlyozott előbeállítás él, minden csúszka középen áll', a.akt.join() === 'bal' && Object.values(a.csuszka).every(x => x[0] === 2 && /alapérték/.test(x[1])), a.csuszka);
  ok('a fő szempontok csúszkát kaptak, érthető névvel', ['day', 'over8', 'span', 'tday', 'online'].every(k => k in a.csuszka) && /Kevesebb tanítási nap az évfolyamoknak/.test(await p.evaluate(() => document.querySelector('.goals').textContent)));
  await kep(p, 'parameterezes-alap');

  await p.click('[data-act=goalpreset][data-id=rovid]'); await sleep(80); a = await all();
  ok('a „Rövidebb napok” előbeállítás a napok hosszát emeli, a napok számát csökkenti', a.akt.join() === 'rovid' && a.opt.over8 === 20 && a.opt.over10 === 100 && a.opt.day === 50 && a.opt.span === 12 && a.opt.tday === 15, [a.opt.day, a.opt.over8, a.opt.over10, a.opt.span]);
  ok('a csúszkák és a megoldónak átadott súlyok követik', a.csuszka.over8[0] === 4 && /legfontosabb/.test(a.csuszka.over8[1]) && a.csuszka.day[0] === 1 && a.w.over8 === 20 && a.w.over10 === 100 && a.w.day === 50, a.w);

  await huz('day', 3); a = await all();
  ok('egy csúszka átállítása a súlyt írja, és a beállítás egyénivé válik', a.opt.day === 200 && /nagyon fontos/.test(a.csuszka.day[1]) && a.akt.length === 0 && /Egyéni beállítás/.test(a.leir), [a.opt.day, a.akt]);
  ok('a csúszka átállítása után a fókusz a csúszkán marad (billentyűzettel is használható)', await p.evaluate(() => document.activeElement && document.activeElement.id === 'goal-day'));
  await huz('tday', 0); a = await all();
  ok('a „nem számít” fokozat nullára állítja a súlyt', a.opt.tday === 0 && a.w.tday === 0 && /nem számít/.test(a.csuszka.tday[1]));

  // a Haladó táblázat ugyanazokat a számokat mutatja; egyéni szám a csúszkánál is látszik
  await p.evaluate(() => { document.querySelector('details.adv').open = true; });
  ok('a Haladó táblázat a csúszkával beállított számot mutatja', await p.evaluate(() => +document.getElementById('opt-day').value) === 200);
  await p.evaluate(() => { const e = document.getElementById('opt-span'); e.focus(); e.value = 9; e.dispatchEvent(new Event('change', { bubbles: true })); }); await sleep(80); a = await all();
  ok('a Haladó részben megadott közbülső érték a csúszkánál „egyéni érték”', a.opt.span === 9 && /egyéni érték \(9\)/.test(a.csuszka.span[1]), a.csuszka.span);

  await p.click('[data-act=goalpreset][data-id=bal]'); await sleep(80); a = await all();
  ok('a Kiegyensúlyozott gomb mindent visszaállít az alapértékre', a.akt.join() === 'bal' && a.opt.day === 100 && a.opt.span === 6 && a.opt.tday === 15 && a.opt.over8 === 5 && a.opt.over10 === 25, a.opt);

  // mennyire maradjon a mostani órarend
  ok('az áthelyezés ára szöveges választó, alapértéken áll', await p.evaluate(() => { const s = document.getElementById('opt-stab-sel'); return s.value === '300' && s.options.length === 3; }));
  await p.select('#opt-stab-sel', '1000'); await sleep(80); a = await all();
  ok('a „Ragaszkodjon a mostani órarendhez” az áthelyezés árát emeli, a megoldó is ezt kapja', a.opt.stab === 1000 && a.stab === 1000 && await p.evaluate(() => +document.getElementById('opt-stab').value) === 1000);
  await p.evaluate(() => { const e = document.getElementById('opt-stab'); e.value = 450; e.dispatchEvent(new Event('change', { bubbles: true })); }); await sleep(80);
  ok('egyéni áthelyezési ár a választóban is megjelenik', await p.evaluate(() => { const s = document.getElementById('opt-stab-sel'); return s.value === '450' && /Egyéni érték \(450\)/.test(s.selectedOptions[0].textContent); }));

  // a beállítás megmarad újratöltés után, és a gyors rendrakás lefut vele
  await p.click('[data-act=goalpreset][data-id=nap]'); await sleep(300);
  await p.evaluate(() => { S.opt.secs = 3; save(); document.querySelector('[data-act=runopt]').click(); });
  await p.waitForFunction(() => !optRun && lastRun, { timeout: 60000 });
  a = await p.evaluate(() => ({ hiba: lastRun.error || '', hard: analyze('opt').M.hard, tabla: /Előtte/.test(document.getElementById('main').textContent), akt: [...document.querySelectorAll('[data-act=goalpreset][aria-pressed=true]')].map(x => x.dataset.id) }));
  ok('a gyors rendrakás az előbeállítással lefut, kemény hiba nélkül, és megmutatja az Előtte / Utána táblázatot', !a.hiba && a.hard === 0 && a.tabla && a.akt.join() === 'nap', a);
  await kep(p, 'parameterezes-futas-utan');
  await vege(b, errs);
})();
