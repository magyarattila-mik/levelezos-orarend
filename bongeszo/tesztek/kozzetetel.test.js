// Közzétételi csomag: a gomb a mostani (kézzel módosított) órarendet menti, és a helyi kozzetesz.py ebből el tudja készíteni a csomagot
const { url, launch, sleep, ok, vege } = require('./kozos');
const { spawnSync } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()) });
  await p.goto(url('evfolyam'), { waitUntil: 'load' }); await p.evaluate(() => { localStorage.removeItem('lev-orarend-edits-v1') }); await p.reload({ waitUntil: 'load' });
  await p.click('#editbtn');
  ok('a szerkesztősávon van Közzétételi csomag gomb', await p.$('#editbar [data-act=savepub]') !== null);
  // kézi módosítás: egy alkalom egy szabad helyre kerül; a mentésnek ezt kell tartalmaznia.
  // Az órarend futásonként más, ezért bármelyik alkalom megfelel, amelyiknek van ütközés nélküli (ha nincs, puha jelzésű) másik helye.
  const mod = await p.evaluate(() => {
    for (const max of [0, 1]) for (const s of D.versions.opt) for (let d = 0; d < D.dates.length; d++) for (let t = 0; t + s.l <= D.slots.length; t++) {
      if ((d !== s.d || t !== s.t) && probe(s, d, t).sev <= max) { moveTo(s, d, t); if (nEdits() === 1) return { i: s.i, d: s.d, t: s.t, m: s.m, r: s.r || '' }; }
    }
    return null;
  });
  ok('egy alkalom kézzel áthelyezve', mod !== null && await p.evaluate(() => nEdits()) === 1, mod);
  await p.evaluate(() => { window.__mentes = null; saveFile = (nev, szoveg) => { window.__mentes = { nev, szoveg } } });
  await p.click('#editbar [data-act=savepub]'); await sleep(100);
  const m = await p.evaluate(() => window.__mentes);
  ok('a gomb az orarend-kozzetetel.json fájlt menti', m && m.nev === 'orarend-kozzetetel.json');
  const X = JSON.parse(m.szoveg), n = await p.evaluate(() => D.versions.opt.length), e = mod ? X.sessions[mod.i] : {};
  ok('a mentés minden alkalmat tartalmaz, a naptárral és a tanárnevekkel', X.tipus === 'orarend-kozzetetel' && X.sessions.length === n && X.dates.length > 0 && Object.keys(X.teachers).length > 0, [X.sessions.length, n]);
  ok('a mentésben a kézi módosítás szerinti hely és terem áll', !!mod && e.d === mod.d && e.t === mod.t && e.m === mod.m && e.r === mod.r, [e, mod]);
  await p.goto(url('beallitasok')); await p.reload({ waitUntil: 'load' });
  ok('a Beállítások nézetben is van Közzétételi csomag gomb', await p.$('#main [data-act=savepub]') !== null);
  // a mentett fájlból a helyi program elkészíti a csomagot (a két oldal közti adatformátum ellenőrzése)
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_kozz_')), f = path.join(tmp, 'orarend-kozzetetel.json'), ki = path.join(tmp, 'ki');
  fs.writeFileSync(f, m.szoveg);
  const prog = path.join(__dirname, '..', '..', 'optimalizalo', 'program', 'kozzetesz.py');
  let r = null;
  for (const py of [process.env.PYTHON, 'python3', 'python'].filter(Boolean)) { r = spawnSync(py, [prog, '--forras', f, '--ki', ki, '--nem-nyit'], { encoding: 'utf8', env: Object.assign({}, process.env, { PYTHONUTF8: '1', PYTHONIOENCODING: 'utf-8' }) }); if (!r.error) break; }
  ok('a kozzetesz.py a böngészős mentésből lefut', r && r.status === 0, r && (r.error ? String(r.error) : (r.stderr || '').slice(-600)));
  const nevek = fs.existsSync(ki) ? fs.readdirSync(ki) : [];
  ok('elkészül a képzésenkénti Excel, az oktatói órarend és a Neptun-lista', nevek.filter(x => /_\d{4}_\d{2}_\d\.xlsx$/.test(x)).length >= 2 && nevek.includes('oktatok_orarendje.xlsx') && nevek.includes('neptun_rogzites.xlsx') && nevek.includes('OSSZEFOGLALO.txt'), nevek);
  fs.rmSync(tmp, { recursive: true, force: true });
  await vege(b, errs);
})();
