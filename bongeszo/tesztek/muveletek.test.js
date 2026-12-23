// Műveletek nézet: a félév lépései a böngészőből indítva (munkafüzet, igényűrlap, begyűjtés, betöltés, közzététel)
// A kicsomagolt minta-csomag egy másolatán fut, vadonatúj telepítésként (még nincs sem munkafüzet, sem órarend).
const { launch, sleep, ok, vege, kep } = require('./kozos');
const { spawn, spawnSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os'), http = require('http');
const FORRAS = path.resolve(process.env.ORAREND_CSOMAG || path.join(__dirname, '..', '..', 'dist', 'helyi_optimalizalo'));
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const keres = (kapu, ut, kulcs, test) => new Promise(res => { const r = http.request({ host: '127.0.0.1', port: kapu, path: ut, method: test ? 'POST' : 'GET', headers: { 'X-Orarend-Kulcs': kulcs, 'Content-Type': 'application/json' } },
  v => { let s = ''; v.on('data', d => s += d); v.on('end', () => res({ kod: v.statusCode, test: s })); }); r.on('error', e => res({ kod: 0, test: String(e) })); r.end(test ? JSON.stringify(test) : undefined); });

(async () => {
  if (!fs.existsSync(path.join(FORRAS, 'program', 'indito.py'))) { console.error('Nincs meg a kicsomagolt csomag: ' + FORRAS + '\nElőbb: python eszkozok/csomag.py'); process.exit(2); }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_muveletek_teszt_')), PKG = path.join(tmp, 'helyi_optimalizalo'), sajat = path.join(tmp, 'sajat');
  fs.cpSync(FORRAS, PKG, { recursive: true }); fs.mkdirSync(sajat);
  for (const d of ['eredmeny', 'kozzetetel', 'igenyek', 'beallitasok']) fs.rmSync(path.join(PKG, d), { recursive: true, force: true });
  for (const f of ['felev_adatok.xlsx', 'adatok/sessions.json', 'adatok/megoldas.json']) fs.rmSync(path.join(PKG, f), { force: true });
  const env = Object.assign({}, process.env, { LOCALAPPDATA: sajat, PYTHONUTF8: '1', ORAREND_NEM_NYIT: '1' });
  const ind = spawn(PY, ['-u', path.join(PKG, 'program', 'indito.py'), '--nem-nyit'], { env });
  let ki = ''; ind.stdout.on('data', d => ki += d); ind.stderr.on('data', d => ki += d);
  for (let i = 0; i < 150 && !/^CIM (.+)$/m.test(ki); i++) await sleep(100);
  const cim = (/^CIM (.+)$/m.exec(ki) || [])[1];
  ok('vadonatúj telepítésen is elindul: a minta-órarendet nyitja meg, a Műveletek nézeten', !!cim && /MINTA_indulo/.test(cim) && /#muveletek$/.test(cim), cim ? cim.replace(/ind=\d+\.[\w-]+/, 'ind=…') : ki.slice(-400));
  if (!cim) { ind.kill(); process.exit(1); }
  const [, kapu, kulcs] = /ind=(\d+)\.([\w-]+)/.exec(cim);

  // a kiszolgáló csak névvel azonosított feladatot és helyet fogad el
  let r = await keres(kapu, '/indit', kulcs, { mod: 'betolt' });
  ok('munkafüzet nélkül a betöltés nem indítható (400)', r.kod === 400 && /munkafüzet/.test(r.test), r.test);
  r = await keres(kapu, '/megnyit', kulcs, { mit: '..\\..\\Windows' });
  ok('ismeretlen hely nem nyitható meg', r.kod === 200 && JSON.parse(r.test).ok === false && JSON.parse(r.test).hely === null, r.test);
  r = await keres(kapu, '/indit', kulcs, { mod: 'kozzetesz', orarend: { tipus: 'valami' } });
  ok('közzététel órarend nélkül elutasítva (400)', r.kod === 400, r.test);

  const b = await launch(), errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1400, height: 1500 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  const szoveg = k => p.evaluate(k => document.querySelector(`[data-ind="muv-${k}"]`).textContent, k);
  const gomb = k => p.evaluate(k => { const g = document.querySelector(`[data-ind="muv-${k}"] [data-act=muvrun]`); return g ? !g.disabled : null; }, k);
  // egy feladat indítása a gombjával, és az eredmény megvárása (az indító sorszáma nő, így a korábbi eredmény nem téveszt meg)
  let elozo = 0;
  const indul = async sel => { elozo = await p.evaluate(() => IND.st.id); await p.click(sel); };
  const kesz = (mod, ms = 60000) => p.waitForFunction((m, i) => IND.st && IND.st.id > i && !IND.st.fut && IND.st.veg && IND.st.veg.mod === m, { timeout: ms }, mod, elozo).then(() => p.evaluate(() => { indPaint(); return IND.st.veg; }));

  // kapcsolat nélkül: minden gomb tiltva, és a lap megmondja, mit kell tenni
  await p.goto(cim.replace(/\?ind=[^#]+/, ''), { waitUntil: 'load' }); await p.evaluate(() => localStorage.removeItem('lev-orarend-indito-v1')); await p.reload({ waitUntil: 'load' });
  await p.waitForFunction(() => IND.state === 'no', { timeout: 10000 });
  let a = await p.evaluate(() => ({ st: document.querySelector('[data-ind="muv-status"]').textContent, tilt: [...document.querySelectorAll('#main [data-act=muvrun]')].map(x => x.disabled), lepes: document.querySelectorAll('#main .stepno').length, ful: !!document.querySelector('#tabs a[href="#muveletek"]') }));
  ok('kapcsolat nélkül: jelzi, hogy az indító kell, mind a négy indítógomb tiltva', /Nincs kapcsolat/.test(a.st) && /orarend\.bat/.test(a.st) && a.tilt.length === 4 && a.tilt.every(Boolean), a.tilt);
  ok('a nézet hat lépést mutat, és a menüben is ott van', a.lepes === 6 && a.ful);

  await p.goto(cim, { waitUntil: 'load' }); await p.waitForFunction(() => IND.state === 'ok' && S.view === 'muveletek', { timeout: 10000 });
  ok('az indítóval megnyitva: Kapcsolódva, a minta-jelzés látszik', /Kapcsolódva/.test(await szoveg('status')) && await p.evaluate(() => D.minta && !document.getElementById('mintasav').hidden));
  ok('munkafüzet még nincs: létrehozható a mintából, az igényűrlap és a betöltés addig vár', /Még nincs/.test(await szoveg('mf')) && await gomb('igeny_urlap') === false && await gomb('betolt') === false && await gomb('kozzetesz') === true);
  await kep(p, 'muveletek-ures');

  // 1. munkafüzet a mintából
  await p.click('[data-act=muvnewwb]'); await p.waitForFunction(() => /Megvan/.test(document.querySelector('[data-ind="muv-mf"]').textContent), { timeout: 10000 });
  ok('a munkafüzet elkészült a mintából, és megnyitható', fs.existsSync(path.join(PKG, 'felev_adatok.xlsx')) && await p.evaluate(() => !!document.querySelector('[data-ind="muv-mf"] [data-act=muvopen][data-mit=munkafuzet]')));
  r = await keres(kapu, '/uj_munkafuzet', kulcs, {});
  ok('meglévő munkafüzetet nem ír felül (400)', r.kod === 400, r.test);

  // 2. igényűrlap a megadott határidővel
  await p.type('#mv-hatarido', '2030. január 15.'); await p.type('#mv-kapcsolat', 'tanulmanyi@pelda.example');
  await indul('[data-ind="muv-igeny_urlap"] [data-act=muvrun]'); let v = await kesz('igeny_urlap');
  const urlap = path.join(PKG, 'igenyek', 'kikuldes', 'igenyurlap.html');
  ok('az igényűrlap elkészül, benne a határidő és a visszaküldési cím', v.ok === true && fs.existsSync(urlap) && /2030\. január 15\./.test(fs.readFileSync(urlap, 'utf8')) && /tanulmanyi@pelda\.example/.test(fs.readFileSync(urlap, 'utf8')), v.hiba);
  ok('az eredmény a lépés alatt látszik, a mappa megnyitható', /Kész/.test(await szoveg('igeny_urlap')) && await p.evaluate(() => !!document.querySelector('[data-ind="muv-igeny_urlap"] [data-mit=kikuldes]')));
  r = await keres(kapu, '/indit', kulcs, { mod: 'igeny_urlap', hatarido: 'x\n--ki C:\\' });
  ok('vezérlőkaraktert tartalmazó mező elutasítva (400)', r.kod === 400, r.test);

  // 3. begyűjtés: válaszfájl nélkül vár, utána jelentést ad
  ok('válaszfájl nélkül a begyűjtés gombja vár', await gomb('igeny_begyujt') === false && /0 fájl/.test(await szoveg('igeny_begyujt')));
  fs.writeFileSync(path.join(PKG, 'igenyek', 'valaszok', 'nem_valasz.json'), '{"valami": 1}');
  await p.evaluate(() => indCheck()); await p.waitForFunction(() => { const g = document.querySelector('[data-ind="muv-igeny_begyujt"] [data-act=muvrun]'); return g && !g.disabled; }, { timeout: 10000 });
  await indul('[data-ind="muv-igeny_begyujt"] [data-act=muvrun]'); v = await kesz('igeny_begyujt');
  ok('a begyűjtés lefut, a jelentés a lépés alatt olvasható', v.ok === true && /MÉG NEM VÁLASZOLT/.test(await szoveg('igeny_begyujt')) && /KIHAGYVA/.test(await szoveg('igeny_begyujt')), v.hiba);

  // 4. első betöltés: nincs mit megerősíteni, rögtön elkészül az első órarend
  await p.evaluate(() => { S.opt.percFull = 0.2; S.opt.percMin = 0.2; });
  await indul('[data-ind="muv-betolt"] [data-act=muvrun]');
  await p.waitForFunction(() => IND.st && IND.st.fut && IND.st.mod === 'betolt' && !!document.querySelector('[data-ind="muv-betolt"] [data-act=indstop]'), { timeout: 10000 });
  ok('futás közben a többi lépés gombja vár', await gomb('kozzetesz') === false && await gomb('igeny_urlap') === false);
  await kep(p, 'muveletek-fut');
  v = await kesz('betolt', 240000);
  ok('az első betöltés után elkészül az órarend, kemény hiba nélkül', v.ok === true && !!v.cim && v.osszegzes && v.osszegzes.hibak.length === 0 && fs.existsSync(path.join(PKG, 'adatok', 'sessions.json')), v.hiba || v.szoveg);
  await kep(p, 'muveletek-betoltve');
  await Promise.all([p.waitForNavigation({ waitUntil: 'load' }), p.click('[data-ind="muv-betolt"] [data-act=indopen]')]);
  await p.waitForFunction(() => typeof IND !== 'undefined' && IND.state === 'ok', { timeout: 10000 });
  a = await p.evaluate(() => ({ made: D.made, minta: !!D.minta, hard: analyze('opt').M.hard, view: S.view }));
  ok('megnyílik a saját félév órarendje (nem minta, hibátlan)', /^helyi-\d{4}/.test(a.made) && !a.minta && a.hard === 0, a);

  // változatlan munkafüzet: nincs teendő
  await p.evaluate(() => { S.opt.percFull = 0.2; S.opt.percMin = 0.2; go('muveletek'); }); await p.waitForSelector('[data-ind="muv-betolt"] [data-act=muvrun]:not([disabled])');
  ok('a lépés jelzi, hogy van betöltött félév', /Van betöltött félév/.test(await szoveg('betolt')));
  await indul('[data-ind="muv-betolt"] [data-act=muvrun]'); v = await kesz('betolt');
  ok('változatlan munkafüzetnél: nincs teendő, semmi sem fut', v.ok === true && v.nincs_valtozas === true && /Nincs teendő/.test(await szoveg('betolt')), v);

  // megváltozott munkafüzet: előbb megerősítést kér, addig semmi sem változik
  const elotte = fs.readFileSync(path.join(PKG, 'adatok', 'sessions.json'), 'utf8');
  const m = spawnSync(PY, ['-c', "import sys, openpyxl\nwb = openpyxl.load_workbook(sys.argv[1]); ws = wb['Termek']; ws.cell(2, 2, int(ws.cell(2, 2).value) + 1); wb.save(sys.argv[1])", path.join(PKG, 'felev_adatok.xlsx')], { env, encoding: 'utf8' });
  if (m.status !== 0) console.log(m.stderr);
  await indul('[data-ind="muv-betolt"] [data-act=muvrun]'); v = await kesz('betolt');
  ok('megváltozott munkafüzetnél megerősítést kér, és leírja, mi történne', v.ok === false && v.kerdes === true && /Megerősítés kell/.test(await szoveg('betolt')) && /eltér a mostani adatkészlettől/.test(await szoveg('betolt')), v.szoveg);
  ok('a megerősítésig az adatkészlet változatlan', fs.readFileSync(path.join(PKG, 'adatok', 'sessions.json'), 'utf8') === elotte);
  await kep(p, 'muveletek-megerosites');
  await p.click('[data-act=muvcancel]');
  ok('a Mégsem után újra az indítógomb látszik', await p.evaluate(() => !document.querySelector('[data-ind="muv-betolt"] [data-igen]') && !!document.querySelector('[data-ind="muv-betolt"] [data-act=muvrun]')));
  await indul('[data-ind="muv-betolt"] [data-act=muvrun]'); await kesz('betolt'); await p.waitForSelector('[data-ind="muv-betolt"] [data-igen="1"]');
  await indul('[data-ind="muv-betolt"] [data-igen="1"]');
  v = await kesz('betolt', 240000);
  ok('megerősítés után betölt, a kész órarendet megtartva újratervez', v.ok === true && v.megtartva === true && fs.readFileSync(path.join(PKG, 'adatok', 'sessions.json'), 'utf8') !== elotte && fs.existsSync(path.join(PKG, 'adatok', 'archiv')), v.hiba || v.szoveg);

  // 6. közzététel egy kattintással, a kézi módosítással együtt
  const kezi = await p.evaluate(() => { const L = D.versions.opt;
    for (const s of L) { if (s.fx) continue; for (let d = 0; d < D.dates.length; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { moveTo(s, d, t); return { c: s.c, datum: D.dates[d] }; } } });
  await p.evaluate(() => go('muveletek')); await p.waitForSelector('[data-ind="muv-kozzetesz"] [data-act=muvrun]:not([disabled])');
  ok('a közzététel lépése jelzi a kézi módosítást', /1 kézi módosítással/.test(await szoveg('kozzetesz')));
  await indul('[data-ind="muv-kozzetesz"] [data-act=muvrun]'); v = await kesz('kozzetesz', 120000);
  const fajlok = v.ok ? fs.readdirSync(v.mappa) : [];
  ok('a közzétételi csomag elkészül: Excel-fájlok, oktatói órarend, Neptun-lista', v.ok === true && v.fajlok >= 4 && fajlok.includes('neptun_rogzites.xlsx') && fajlok.includes('oktatok_orarendje.xlsx') && fajlok.includes('OSSZEFOGLALO.txt'), v.hiba || fajlok);
  ok('a csomag a valódi félévhez tartozik, nem mintaként készült', v.ok && !/MINTA/.test(path.basename(v.mappa)) && fs.existsSync(path.join(PKG, 'beallitasok', 'orarend-kozzetetel-bongeszobol.json')));
  ok('az eredmény a lépés alatt látszik, a mappa megnyitható', /Kész/.test(await szoveg('kozzetesz')) && await p.evaluate(() => !!document.querySelector('[data-ind="muv-kozzetesz"] [data-mit=kozzetetel]')));
  r = await keres(kapu, '/megnyit', kulcs, { mit: 'kozzetetel' });
  ok('a megnyitás a most készült csomag mappájára mutat', JSON.parse(r.test).ok === true && path.resolve(JSON.parse(r.test).hely) === path.resolve(v.mappa), r.test);
  const nep = spawnSync(PY, ['-c', "import sys, openpyxl\nwb = openpyxl.load_workbook(sys.argv[1], read_only=True)\nprint(any(sys.argv[2] in str(c) and sys.argv[3] in ' '.join(str(x) for x in row) for ws in wb for row in ws.iter_rows(values_only=True) for c in row))", path.join(v.mappa || '', 'neptun_rogzites.xlsx'), kezi.c, kezi.datum.replace(/-/g, '.')], { env, encoding: 'utf8' });
  ok('a kézzel áthelyezett alkalom az új napjával szerepel a Neptun-listában', /True/.test(nep.stdout), (nep.stdout + nep.stderr).slice(-200));
  await kep(p, 'muveletek-kozzeteve');

  ind.kill(); await sleep(300); try { fs.rmSync(tmp, { recursive: true, force: true }); } catch (e) { }      // Windowson a most leállított program még foghat fájlt
  await vege(b, errs.filter(e => !/Failed to fetch/.test(e)));
})();
