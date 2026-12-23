// Hallgatói HTML-órarend: a közzétételi csomag képzésenkénti fájlja megnyílik, a négy nézet és a félévváltó működik,
// az elmúlt alkalmak halványak, az időpont nélküli tárgy látszik, a tárgy elrejtése megmarad, telefonon nincs vízszintes görgetés.
// A fájlt a kiadási csomag kozzetesz.py programja készíti a minta-adatokból (előbb: python eszkozok/csomag.py).
const { launch, ok, vege, kep } = require('./kozos'), fs = require('fs'), path = require('path'), os = require('os'), { pathToFileURL } = require('url'), { spawnSync } = require('child_process');
const PKG = path.join(__dirname, '..', '..', 'dist', 'helyi_optimalizalo');
(async () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_hallg_')), ki = path.join(tmp, 'ki');
  let r = null;
  for (const py of [process.env.PYTHON, 'python3', 'python'].filter(Boolean)) { r = spawnSync(py, [path.join(PKG, 'program', 'kozzetesz.py'), '--minta', '--ki', ki, '--nem-nyit'], { encoding: 'utf8', env: Object.assign({}, process.env, { PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' }) }); if (!r.error) break; }
  const dir = path.join(ki, 'hallgatoi'), nevek = fs.existsSync(dir) ? fs.readdirSync(dir).sort() : [];
  ok('a közzétételi csomag képzésenként készít hallgatói HTML-t', r && r.status === 0 && nevek.length >= 3 && nevek.includes('Minta_BSc_2029_30_2.html'), r && r.status !== 0 ? (r.stderr || '').slice(-600) : nevek);
  if (!nevek.length) process.exit(1);
  const U = (hash, ma) => pathToFileURL(path.join(dir, 'Minta_BSc_2029_30_2.html')).href + (ma ? '?ma=' + ma : '') + '#' + hash;
  const b = await launch(), p = await b.newPage(), errs = []; await p.setViewport({ width: 1200, height: 900 });
  p.on('pageerror', e => errs.push(String(e)));
  const ev = f => p.evaluate(f), lathato = () => ev(() => [...document.querySelectorAll('main section')].filter(s => !s.hidden).map(s => s.id));

  // a félév előtt: semmi sem halvány, a következő alkalom az első tanítási nap
  await p.goto(U('alkalmak', '2030-01-10'));
  ok('minta-jelzés és a képzés neve a fejlécben', (await p.$eval('#h1', e => e.textContent)).startsWith('MINTA – '));
  ok('az Alkalmak nézet nyílik meg, naponként kártyával', (await lathato()).join() === 'v-alkalmak' && (await p.$$('.day')).length > 5);
  ok('a félév előtt nincs halvány elem', (await p.$$('.past')).length === 0);
  ok('következő alkalom kiemelve', (await p.$eval('.next b', e => e.textContent)).length > 5);
  const sor = await ev(() => { const s = document.querySelector('.ses'); return { t: s.querySelector('.time').textContent, n: s.querySelector('.name').textContent, w: s.querySelector('.who').textContent, m: s.querySelector('.meta').textContent }; });
  ok('egy alkalom: időpont, tárgynév, kód, oktató, helyszín, tárgytípus', /^\d{1,2}:\d\d–\d{1,2}:\d\d/.test(sor.t) && sor.n.length > 3 && /MINTA\d+ · \S/.test(sor.w) && /(Teams|[A-Z]\S*)/.test(sor.m) && /Kötelező/.test(sor.m), sor);
  ok('minden nap vagy online, vagy személyes jelzést kap', await ev(() => [...document.querySelectorAll('.day>header')].every(h => h.querySelectorAll('.pill.on,.pill.sz').length === 1)));

  // félévváltó és az időpont nélküli tárgy (a mintában a 6. félévnél)
  await ev(() => [...document.querySelectorAll('#cohs button')].find(x => x.textContent === '6. félév').click());
  ok('félévváltás után az időpont nélküli tárgy doboza megjelenik', await ev(() => { const d = document.querySelector('#v-alkalmak .nodate'); return !!d && /Önálló projektmunka/.test(d.textContent) && /MINTA900/.test(d.textContent) && /e-learning/.test(d.textContent); }));
  await kep(p, 'hallgatoi-alkalmak');

  // naptár
  await p.goto(U('naptar', '2030-01-10')); await p.reload({ waitUntil: 'load' });
  const cal = await ev(() => ({ het: document.querySelectorAll('#v-naptar .cw').length, ev: document.querySelectorAll('#v-naptar .ev').length, w: D.weeks.length, s: document.querySelectorAll('#v-alkalmak .ses').length - document.querySelectorAll('#v-alkalmak .nodate .ses').length,
    kilog: [...document.querySelectorAll('#v-naptar .ev')].filter(e => e.offsetTop < 0 || e.offsetTop + e.offsetHeight > e.parentElement.clientHeight + 1).length, nodate: !!document.querySelector('#v-naptar .nodate') }));
  ok('Naptár: minden hétvége oszlopa megvan, és minden alkalom egy blokk', (await lathato()).join() === 'v-naptar' && cal.het === cal.w && cal.ev === cal.s && cal.ev > 5, cal);
  ok('Naptár: a blokkok a napi rácson belül vannak, az időpont nélküli tárgy alatta', cal.kilog === 0 && cal.nodate, cal);
  ok('Naptár: az átfedő alkalmak nem takarják egymást', await ev(() => [...document.querySelectorAll('#v-naptar .dcb')].every(d => { const e = [...d.querySelectorAll('.ev')].map(x => x.getBoundingClientRect()); return e.every((a, i) => e.every((c, j) => i >= j || a.right <= c.left + 1 || c.right <= a.left + 1 || a.bottom <= c.top + 1 || c.bottom <= a.top + 1)); })));
  await kep(p, 'hallgatoi-naptar');

  // félév közepén: az elmúlt napok halványak mind a négy nézetben, a hátralévők nem
  const koz = await ev(() => D.dates[Math.floor(D.dates.length / 2)]);
  await p.goto(U('alkalmak', koz)); await p.reload({ waitUntil: 'load' });
  const h = await ev(() => { const t = new URLSearchParams(location.search).get('ma'), nap = [...document.querySelectorAll('.day')];
    return { rossz: nap.filter(d => (d.id.slice(4) < t) !== d.classList.contains('past')).length, mult: nap.filter(d => d.classList.contains('past')).length, jovo: nap.filter(d => !d.classList.contains('past')).length,
      op: nap.length ? getComputedStyle(nap.find(d => d.classList.contains('past')) || nap[0]).opacity : '', nap: document.querySelectorAll('#v-naptar .dc.past').length, fel: document.querySelectorAll('#v-felev .cal a.past').length, chip: document.querySelectorAll('#v-targyak .chip.past').length,
      kov: document.querySelector('.next a').getAttribute('href').slice(5) >= t }; });
  ok('a félév közepén az elmúlt napok halványak, a hátralévők nem', h.rossz === 0 && h.mult > 0 && h.jovo > 0 && +h.op < 0.7, h);
  ok('a halványítás a Naptár, a Félév és a Tárgyak nézetben is megvan', h.nap > 0 && h.fel > 0 && h.chip > 0, h);
  ok('a következő alkalom a mai napnál nem korábbi', h.kov);
  await kep(p, 'hallgatoi-felev-kozepen');

  // félév és tárgyak; egy tárgy elrejtése megmarad újratöltés után is
  await p.goto(U('felev', '2030-01-10')); await p.reload({ waitUntil: 'load' });
  ok('Félév: hetenként egy sor, a számlálók a napokkal egyeznek', await ev(() => document.querySelectorAll('#v-felev .wk').length === D.weeks.length && +document.querySelector('#v-felev .sum b').textContent === document.querySelectorAll('#v-felev .cal a').length));
  await p.goto(U('targyak', '2030-01-10')); await p.reload({ waitUntil: 'load' });
  const elott = await ev(() => ({ t: document.querySelectorAll('#v-targyak .subj').length, a: document.querySelectorAll('#v-alkalmak .ses').length }));
  await p.click('#v-targyak .subj input');
  const utana = await ev(() => ({ a: document.querySelectorAll('#v-alkalmak .ses').length, info: !!document.querySelector('.hiddeninfo'), off: document.querySelectorAll('#v-targyak .subj.offd').length }));
  ok('a pipa kivétele elrejti a tárgy alkalmait, a tárgy a listában halványan megmarad', elott.t > 3 && utana.a < elott.a && utana.info && utana.off === 1, [elott, utana]);
  await p.reload({ waitUntil: 'load' });
  ok('az elrejtés újratöltés után is megmarad', await ev(() => document.querySelectorAll('#v-targyak .subj.offd').length === 1));
  await p.goto(U('alkalmak', '2030-01-10')); await p.reload({ waitUntil: 'load' }); await p.click('#showall');
  ok('„Mind mutatása” visszahozza', (await ev(() => document.querySelectorAll('#v-alkalmak .ses').length)) === elott.a);

  // telefon: nincs vízszintes görgetés az oldalon, a naptár a saját sávjában görög
  await p.setViewport({ width: 390, height: 800 });
  for (const v of ['alkalmak', 'naptar', 'felev', 'targyak']) { await p.goto(U(v, koz)); await p.reload({ waitUntil: 'load' });
    ok('telefonon nincs vízszintes görgetés: ' + v, (await ev(() => document.documentElement.scrollWidth - window.innerWidth)) <= 0); }
  await p.goto(U('naptar', koz)); await p.reload({ waitUntil: 'load' });
  ok('a naptár a következő hétvégére görget', await ev(() => { const r = document.getElementById('calrow'); return r.scrollWidth > r.clientWidth && r.scrollLeft > 0; }));
  await kep(p, 'hallgatoi-telefon-naptar');
  fs.rmSync(tmp, { recursive: true, force: true });
  await vege(b, errs);
})();
