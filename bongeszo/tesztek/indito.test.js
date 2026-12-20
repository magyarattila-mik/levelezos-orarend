// Indító: a teljes optimalizálás és az alapos újratervezés indítása a böngészőből (program/indito.py, orarend.bat)
// A kicsomagolt minta-csomagon fut (dist/helyi_optimalizalo): előbb készít egy minta-futást, azt nyitja meg az indítón át.
const { launch, sleep, ok, vege, kep } = require('./kozos');
const { spawn, spawnSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os'), http = require('http');
const PKG = path.resolve(process.env.ORAREND_CSOMAG || path.join(__dirname, '..', '..', 'dist', 'helyi_optimalizalo'));
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const keres = (kapu, ut, fej, test) => new Promise(res => { const r = http.request({ host: '127.0.0.1', port: kapu, path: ut, method: test ? 'POST' : 'GET', headers: fej },
  v => { let s = ''; v.on('data', d => s += d); v.on('end', () => res({ kod: v.statusCode, test: s, fej: v.headers })); }); r.on('error', e => res({ kod: 0, test: String(e) })); r.end(test || undefined); });

(async () => {
  if (!fs.existsSync(path.join(PKG, 'program', 'indito.py'))) { console.error('Nincs meg a kicsomagolt csomag: ' + PKG + '\nElőbb: python eszkozok/csomag.py'); process.exit(2); }
  const sajat = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_indito_teszt_'));
  const env = Object.assign({}, process.env, { LOCALAPPDATA: sajat, PYTHONUTF8: '1', ORAREND_NEM_NYIT: '1' });
  // kiinduló minta-órarend, amelyet az indító megnyithat
  if (!fs.readdirSync(path.join(PKG, 'eredmeny')).some(f => f.startsWith('MINTA_'))) {
    const r = spawnSync(PY, [path.join(PKG, 'program', 'run.py'), '--minta', '--perc', '0.15', '--nem-nyit'], { env, encoding: 'utf8' });
    if (r.status !== 0) { console.error('A kiinduló minta-futás nem sikerült:\n' + r.stdout + r.stderr); process.exit(2); }
  }
  const ind = spawn(PY, ['-u', path.join(PKG, 'program', 'indito.py'), 'minta', '--nem-nyit'], { env });
  let ki = ''; ind.stdout.on('data', d => ki += d); ind.stderr.on('data', d => ki += d);
  for (let i = 0; i < 100 && !/^CIM (.+)$/m.test(ki); i++) await sleep(100);
  const cim = (/^CIM (.+)$/m.exec(ki) || [])[1];
  ok('az indító elindul, és megadja a megnyitandó lap címét', !!cim, cim ? cim.replace(/ind=\d+\.[\w-]+/, 'ind=…') : ki.slice(-400));
  if (!cim) { ind.kill(); process.exit(1); }
  const [, kapu, kulcs] = /ind=(\d+)\.([\w-]+)/.exec(cim);

  // védelem: kulcs nélkül, rossz kulccsal és weboldalról nem érhető el
  let r = await keres(kapu, '/allapot', {});
  ok('kulcs nélkül nincs válasz az állapotra (401)', r.kod === 401, r.kod);
  r = await keres(kapu, '/indit', { 'X-Orarend-Kulcs': 'rossz-kulcs', 'Content-Type': 'application/json' }, JSON.stringify({ mod: 'teljes', perc: 1 }));
  ok('rossz kulccsal nem indítható futás (401)', r.kod === 401, r.kod);
  r = await keres(kapu, '/allapot', { 'X-Orarend-Kulcs': kulcs, Origin: 'https://pelda.example' });
  ok('weboldalról érkező kérés a jó kulccsal is elutasítva (403), olvasási engedély nélkül', r.kod === 403 && !r.fej['access-control-allow-origin'], r.kod);
  r = await keres(kapu, '/indit', { 'X-Orarend-Kulcs': kulcs, 'Content-Type': 'application/json' }, JSON.stringify({ mod: 'torol', perc: 1 }));
  ok('ismeretlen mód elutasítva (400)', r.kod === 400, r.test);
  r = await keres(kapu, '/allapot', { 'X-Orarend-Kulcs': kulcs });
  ok('a jó kulccsal az állapot lekérdezhető, nem fut semmi', r.kod === 200 && JSON.parse(r.test).fut === false);

  const b = await launch();
  const errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1100 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));

  // kapcsolat nélkül: a lap megmondja, mit kell tenni, az alapos gombok nem nyomhatók
  await p.goto(cim.replace(/\?ind=[^#]+/, ''), { waitUntil: 'load' }); await p.evaluate(() => localStorage.removeItem('lev-orarend-indito-v1')); await p.reload({ waitUntil: 'load' });
  await p.waitForFunction(() => IND.state === 'no', { timeout: 10000 });
  let a = await p.evaluate(() => ({ st: document.querySelector('[data-ind=status]').textContent, tilt: [...document.querySelectorAll('[data-act=indrun]')].map(x => x.disabled),
    gombok: ['runmin', 'runopt'].map(x => document.querySelector(`#main [data-act=${x}]`).textContent), utm: !!document.querySelector('table.guide'), ikon: !!document.querySelector('link[rel=icon]') }));
  ok('kapcsolat nélkül: jelzi, hogy az orarend.bat kell, a két alapos gomb tiltva', /Nincs kapcsolat/.test(a.st) && /orarend\.bat/.test(a.st) && a.tilt.length === 2 && a.tilt.every(Boolean), a.st.slice(0, 60));
  ok('a gyors gombok neve egyértelmű, van „Melyiket válasszam?” útmutató és lapikon', /Gyors újratervezés/.test(a.gombok[0]) && /Gyors rendrakás/.test(a.gombok[1]) && a.utm && a.ikon, a.gombok);
  await kep(p, 'indito-kapcsolat-nelkul');

  // az indító által megnyitott lap kapcsolódik
  await p.goto(cim, { waitUntil: 'load' }); await p.waitForFunction(() => IND.state === 'ok', { timeout: 10000 });
  a = await p.evaluate(() => ({ st: document.querySelector('[data-ind=status]').textContent, tilt: [...document.querySelectorAll('[data-act=indrun]')].map(x => x.disabled), kulcs: !!localStorage.getItem('lev-orarend-indito-v1'), made: D.made, minta: D.minta }));
  ok('az indítóval megnyitva: Kapcsolódva, a két alapos gomb él, a kulcs a helyi tárolóban van', /Kapcsolódva/.test(a.st) && a.tilt.length === 2 && !a.tilt.some(Boolean) && a.kulcs, a.st.slice(0, 50));

  // teljes optimalizálás a böngészőből: kézi módosítással és rögzítéssel együtt megy át
  const kezi = await p.evaluate(() => { S.opt.lock = true; const L = D.versions.opt;
    for (const s of L) { if (s.fx) continue; for (let d = 0; d < D.dates.length; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { moveTo(s, d, t); return { c: s.c, o: s.o, k: s.k, row: s.row, d: s.d, t: s.t }; } } });
  await p.evaluate(() => { S.opt.percFull = 0.2; document.querySelector('[data-act=indrun][data-mode=full]').click(); });
  await p.waitForFunction(() => IND.st && IND.st.fut, { timeout: 10000 });
  await p.waitForFunction(() => /Fut a saját gépen/.test(document.querySelector('[data-ind=full]').textContent) && document.querySelector('[data-ind=min] [data-act=indrun]').disabled, { timeout: 10000 });
  ok('futás közben látszik az állás és a Megszakítás gomb, a másik alapos gomb vár', await p.evaluate(() => !!document.querySelector('[data-ind=full] [data-act=indstop]') && !!document.querySelector('[data-ind=full] progress')));
  await kep(p, 'indito-fut');
  r = await keres(kapu, '/indit', { 'X-Orarend-Kulcs': kulcs, 'Content-Type': 'application/json' }, JSON.stringify({ mod: 'teljes', perc: 1, minta: true }));
  ok('futás közben második futás nem indítható (409)', r.kod === 409, r.kod);
  await p.waitForFunction(() => IND.st && !IND.st.fut && IND.st.veg, { timeout: 180000 });
  a = await p.evaluate(() => ({ veg: IND.st.veg, szoveg: document.querySelector('[data-ind=full]').textContent, gomb: !!document.querySelector('[data-ind=full] [data-act=indopen]') }));
  ok('a futás sikerrel zárul, kemény hiba nélkül', a.veg.ok === true && a.veg.osszegzes && a.veg.osszegzes.hibak.length === 0, a.veg.ok ? a.veg.osszegzes.evfolyam_nap + ' évfolyam-nap' : a.veg.hiba);
  ok('az eredmény a gomb alatt jelenik meg, megnyitható', /Kész/.test(a.szoveg) && a.gomb);
  await kep(p, 'indito-kesz');
  await Promise.all([p.waitForNavigation({ waitUntil: 'load' }), p.click('[data-ind=full] [data-act=indopen]')]);
  await p.waitForFunction(() => typeof IND !== 'undefined' && IND.state === 'ok', { timeout: 10000 });
  a = await p.evaluate(k => { const s = D.versions.opt.find(x => x.c === k.c && x.o === k.o && x.k === k.k && x.row === k.row); return { made: D.made, minta: D.minta, hard: analyze('opt').M.hard, hely: s && [s.d, s.t], szoveg: document.querySelector('[data-ind=full]').textContent }; }, kezi);
  ok('megnyílik az új órarend (másik futás, minta-jelzéssel, hibátlan)', /^helyi-MINTA_/.test(a.made) && a.minta && a.hard === 0, a.made);
  ok('a rögzített kézi módosítás az új órarendben is a helyén van', !!a.hely && a.hely[0] === kezi.d && a.hely[1] === kezi.t, [kezi, a.hely]);
  ok('az új lap is kapcsolódik, és jelzi, hogy ez az új órarend', /Ez az új órarend/.test(a.szoveg), a.szoveg.slice(0, 40));
  ok('a minta-futás beállításai nem kerültek a valódi beállítások közé', !fs.existsSync(path.join(PKG, 'beallitasok', 'orarend-beallitasok-bongeszobol.json')));

  // alapos újratervezés, megszakítással
  await p.evaluate(() => { S.opt.percMin = 3; document.querySelector('[data-act=indrun][data-mode=min]').click(); });
  await p.waitForFunction(() => IND.st && IND.st.fut && IND.st.mod === 'ujraterv' && !!document.querySelector('[data-ind=min] [data-act=indstop]'), { timeout: 10000 });
  await sleep(1500); await p.click('[data-ind=min] [data-act=indstop]');
  await p.waitForFunction(() => IND.st && !IND.st.fut && IND.st.veg, { timeout: 30000 });
  a = await p.evaluate(() => ({ veg: IND.st.veg, szoveg: document.querySelector('[data-ind=min]').textContent }));
  ok('a megszakított futás után: Megszakítva, a gomb újra indítható', a.veg.megszakitva === true && /Megszakítva/.test(a.szoveg) && await p.evaluate(() => !document.querySelector('[data-ind=min] [data-act=indrun]').disabled), a.veg);

  // ha az indító ablaka bezárul, a lap ezt észreveszi
  ind.kill(); await sleep(500); await p.evaluate(() => indCheck()); await p.waitForFunction(() => IND.state === 'no', { timeout: 10000 });
  ok('az indító leállítása után a lap újra „Nincs kapcsolat” állapotban van', /Nincs kapcsolat/.test(await p.evaluate(() => document.querySelector('[data-ind=status]').textContent)));
  fs.rmSync(sajat, { recursive: true, force: true });
  await vege(b, errs.filter(e => !/Failed to fetch/.test(e)));
})();
