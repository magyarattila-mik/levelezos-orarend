// Oktatói igénybekérő űrlap: a bekérés szabályai kitöltés közben, a válasz mentése, és hogy a begyűjtő program elfogadja.
// A vizsgált fájl: dist/igenyurlap-minta/igenyurlap.html (eszkozok/csomag.py készíti a minta-munkafüzetből); ORAREND_URLAP-pal más is megadható.
const { launch, ok, vege, kep } = require('./kozos'), fs = require('fs'), path = require('path'), os = require('os'), { pathToFileURL } = require('url'), { spawnSync } = require('child_process');
const REPO = path.join(__dirname, '..', '..'), DIST = path.join(REPO, 'dist');
const URLAP = path.resolve(process.env.ORAREND_URLAP || path.join(DIST, 'igenyurlap-minta', 'igenyurlap.html'));
(async () => {
  if (!fs.existsSync(URLAP)) { console.error('Nincs meg az űrlap: ' + URLAP + '\nElőbb: python eszkozok/csomag.py'); process.exit(2); }
  const b = await launch(), p = await b.newPage(), errs = []; await p.setViewport({ width: 1100, height: 1300 });
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto(pathToFileURL(URLAP).href);
  const ev = f => p.evaluate(f), hibak = () => ev(() => URLAP.hibak().n), menthet = () => ev(() => document.getElementById('ment').getAttribute('aria-disabled') !== 'true');
  ok('névválasztás előtt nem menthető', !(await menthet()));

  // olyan oktató, akinek van nem kötött napú veszprémi tárgya; a kiinduló hibákat (minta: indoklás nélküli személyes forma) előbb rendbe tesszük
  const ki = await ev(() => { const q = D.people.find(q => q.courses.some(c => !c.lock && c.site === 'Veszprém' && c.total >= 10)); return { m: q.m, ci: q.courses.findIndex(c => !c.lock && c.site === 'Veszprém' && c.total >= 10) }; });
  await p.select('#ki', ki.m);
  await ev(() => { for (const k in URLAP.st.c) { const t = URLAP.st.c[k]; if (t.form === 'személyes') t.form = 'mindegy'; } URLAP.st.busy = []; URLAP.rajz(); });
  ok('rendezett kiinduló állapot menthető', (await hibak()) === 0 && await menthet());
  const C = '#c' + ki.ci;

  // legfeljebb 3 elfoglalt nap
  for (let i = 0; i < 5; i++) await p.click(`.napok .het:nth-child(${i + 1}) .nap`);
  const busy = await ev(() => URLAP.st.busy.slice());
  ok('legfeljebb 3 elfoglalt nap jelölhető', busy.length === 3 && (await ev(() => document.querySelectorAll('.nap[aria-disabled="true"]').length)) > 0, busy);

  // órabontás: az összegnek egyeznie kell az óraszámmal
  const len0 = await p.$eval(C + '-len-0', e => e.value);
  await p.select(C + '-len-0', String(len0 === '1' ? 2 : +len0 - 1));
  ok('hibás összegű órabontás nem menthető', (await hibak()) === 1 && !(await menthet()) && await p.$eval(C + '-sum', e => e.classList.contains('rossz')), await p.$eval(C + '-err', e => e.textContent));
  await p.click(C + '-add');
  ok('az új alkalom a hiányzó órákat kapja, és rendbe teszi az összeget', (await hibak()) === 0);
  const n = await ev(() => 0) || await p.$$eval(C + ' table.alk tbody tr', r => r.length);
  await p.click(`${C}-zh-${n - 1}`);
  ok('ZH jelölhető az utolsó alkalomra', await ev(() => true) && (await p.$eval(`${C}-zh-${n - 1}`, e => e.checked)));

  // csak személyes forma: indoklás kell; gépelés közben a mező nem veszti el a fókuszt
  await p.select(C + '-form', 'személyes');
  ok('csak személyes forma indoklás nélkül hiba', (await hibak()) === 1 && !(await menthet()));
  await p.type(C + '-why', 'Kitalált indoklás: műszeres mérés.');
  ok('indoklással rendben, a fókusz a mezőben maradt', (await hibak()) === 0 && await menthet() && (await ev(() => document.activeElement.dataset.f)) === 'why');

  // rögzített nap: elfoglalt napot és a napigénytől eltérő napot nem kínál; utólag elfoglalttá tett nap hibát ad
  await p.select(C + '-day', 'szombat');
  const fixek = await p.$$eval(C + '-fix-0 option', o => o.map(x => x.value).filter(Boolean));
  const jo = await ev(() => D.dates.filter((d, i) => i % 2 === 1 && !URLAP.st.busy.includes(d)));
  ok('rögzített napnak csak szabad szombat választható', JSON.stringify(fixek) === JSON.stringify(jo), fixek.length);
  await p.select(C + '-fix-0', fixek[2]);
  await p.select(C + '-day', 'péntek');
  ok('a napigénnyel ütköző rögzített nap hiba', (await hibak()) === 1, await p.$eval(C + '-err', e => e.textContent));
  await p.select(C + '-day', 'szombat');
  await p.select(C + '-note', '').catch(() => {}); await p.type(C + '-note', 'Kitalált megjegyzés.');
  await p.select(C + '-co', await ev(() => D.teachers.find(t => t.m !== URLAP.st.mono).m));
  ok('a kitöltött tárgy rendben', (await hibak()) === 0 && await menthet());
  await kep(p, 'igenyurlap');

  // mesterképzés kötelező tárgya: a nap kötött; zalaegerszegi tárgyhoz csak ottani terem
  const spec = await ev(() => { const out = {}; for (const q of D.people) q.courses.forEach((c, i) => { if (c.lock === 'szombat' && !out.lock) out.lock = { m: q.m, i }; if (c.site === 'Zalaegerszeg' && !out.zeg) out.zeg = { m: q.m, i }; }); return out; });
  const mentett = await ev(() => JSON.stringify(URLAP.valasz()));
  await p.select('#ki', spec.lock.m);
  ok('MSc kötelező tárgy: a napigény szombat és nem állítható', await p.$eval(`#c${spec.lock.i}-day`, e => e.disabled && e.value === 'szombat'));
  await p.select('#ki', spec.zeg.m);
  const termek = await p.$$eval(`#c${spec.zeg.i}-room option`, o => o.map(x => x.value));
  ok('zalaegerszegi tárgyhoz csak zalaegerszegi terem kérhető', termek.includes('Z1') && termek.includes('ZG1') && !termek.includes('E1') && termek.includes('előadó'), termek);

  // szakfelelős: a szaktájékoztató formája választható, és az első hétvége két napja közül legalább az egyik szabad kell legyen
  const szf = await ev(() => { const q = D.people.find(q => (q.taj || []).length); return q ? { m: q.m, coh: q.taj[0].coh } : null; });
  ok('a mintában van szakfelelős szaktájékoztatóval', !!szf, szf);
  await p.select('#ki', szf.m);
  await ev(() => { for (const k in URLAP.st.c) { const t = URLAP.st.c[k]; if (t.form === 'személyes') t.form = 'mindegy'; } URLAP.st.busy = []; URLAP.rajz(); });
  ok('a szaktájékoztató külön blokkban látszik', await ev(() => !!document.getElementById('taj') && !!document.getElementById('taj-0')) && (await hibak()) === 0);
  await p.select('#taj-0', 'online');
  ok('a választott forma a válaszba kerül', await p.evaluate(c => { const t = URLAP.valasz().taj; return t.length === 1 && t[0].coh === c && t[0].form === 'online'; }, szf.coh));
  await p.click('.napok .het:nth-child(1) .nap:nth-child(1)'); ok('az első hétvége egyik napja lehet elfoglalt', (await hibak()) === 0);
  await p.click('.napok .het:nth-child(1) .nap:nth-child(2)');
  ok('az első hétvége mindkét napja nem lehet elfoglalt', (await hibak()) === 1 && !(await menthet()), await p.$eval('#taj-err', e => e.textContent));
  await p.click('.napok .het:nth-child(1) .nap:nth-child(2)'); ok('egy nap felszabadítása után menthető', (await hibak()) === 0 && await menthet());

  // a mentett válasz visszatölthető, és a begyűjtő program (igeny.py) elfogadja
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_urlap_')), val = path.join(tmp, 'igenyek', 'valaszok'); fs.mkdirSync(val, { recursive: true });
  const fajl = path.join(val, `igeny_${ki.m}.json`); fs.writeFileSync(fajl, mentett);
  await (await p.$('#fajl')).uploadFile(fajl);
  await p.waitForFunction(m => URLAP.st && URLAP.st.mono === m, {}, ki.m);
  const vissza = await ev(() => JSON.stringify(URLAP.valasz())), A = JSON.parse(mentett), B = JSON.parse(vissza); delete A.saved; delete B.saved;
  ok('korábbi válasz betöltése ugyanazt az állapotot adja', JSON.stringify(A) === JSON.stringify(B) && A.busy.length === 3 && A.courses[ki.ci].note === 'Kitalált megjegyzés.');
  const wb = path.join(DIST, 'helyi_optimalizalo', 'minta', 'felev_adatok_minta.xlsx');
  if (fs.existsSync(wb)) {
    fs.copyFileSync(wb, path.join(tmp, 'felev_adatok.xlsx'));
    const py = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
    const r = spawnSync(py, [path.join(REPO, 'optimalizalo', 'program', 'igeny.py'), 'begyujt', val, path.join(tmp, 'felev_adatok.xlsx')], { encoding: 'utf-8', env: { ...process.env, PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' } });
    ok('a begyűjtő program elfogadja az űrlap válaszát', r.status === 0 && /Érvényes válasz: 1 \//.test(r.stdout) && !/HIBÁS VÁLASZ/.test(r.stdout), r.status === 0 ? undefined : (r.stdout + r.stderr).slice(-600));
  } else console.log('  (kihagyva: nincs minta-munkafüzet a dist mappában, a begyűjtés próbája elmarad)');
  fs.rmSync(tmp, { recursive: true, force: true });
  await vege(b, errs);
})();
