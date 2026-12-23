// Böngészős optimalizáló: sima futás, kézzel elrontott órarend javítása, rögzített kézi módosítás megtartása
const { url, launch, sleep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto(url('beallitasok'), { waitUntil: 'load' }); await p.evaluate(() => { localStorage.removeItem(EKEY); localStorage.removeItem('lev-orarend-v1') }); await p.reload({ waitUntil: 'load' });
  const base = await p.evaluate(() => analyze('opt').M);
  ok('a kiinduló minta-órarend hibátlan', base.hard === 0, base);
  const run = async secs => { await p.evaluate(s => { S.opt.secs = s; runOpt() }, secs); await sleep(500); await p.waitForFunction(() => !optRun, { timeout: secs * 1000 + 60000 });
    return p.evaluate(() => lastRun && (lastRun.error ? { error: lastRun.error } : { init: Math.round(lastRun.init), best: Math.round(lastRun.best), moved: lastRun.moved, hard: lastRun.after.hard })); };
  // hétvége-szempont: a célfüggvényben minden évfolyam minden használt hétvégéje a súlyát éri (ugyanaz, mint a solve.py-ban)
  const wk = await p.evaluate(() => { const init = w => { const o = S.opt.wkend; S.opt.wkend = w; const z = makeOptimizer(buildProblem('full')); const e = z.start(); S.opt.wkend = o; return e ? null : z.info().init };
    return { d: init(40) - init(0), n: analyze('opt').M.cohWk, def: OPTDEF.wkend, day: OPTDEF.day } });
  ok('hétvége-szempont: a célérték évfolyam-hétvégénként a súllyal nő', wk.n > 0 && Math.abs(wk.d - 40 * wk.n) < 1e-6, wk);
  ok('a hétvége súlya alapból be van kapcsolva, és kisebb a tanítási napénál', wk.def > 0 && wk.def < wk.day, wk);
  let r = await run(8);
  ok('sima futás: nem romlik a célérték, nincs kemény hiba', !r.error && r.best <= r.init && r.hard === 0, r);
  await p.evaluate(() => undoLast());
  // kézzel elrontjuk: néhány ütköző áthelyezés, rögzítés nélkül -> az optimalizálónak ki kell javítania
  await p.evaluate(() => { const L = D.versions.opt, ND = D.dates.length; let n = 0; const rows = new Set();
    for (const s of L) { if (n >= 4) break; if (rows.has(s.row) || s.fx || s.i % 5) continue; let done = false;
      for (let d = 0; d < ND && !done; d++) for (let t = 0; t + s.l <= 12 && !done; t++) { if (d === s.d) continue; const pr = probe(s, d, t);
        if (pr.sev === 2 && pr.why.some(w => /ütközés|kevert/.test(w)) && !pr.why.some(w => /kizárt|sorrend/.test(w))) { applyChange(s, { d, t, m: s.m, r: s.r }); rows.add(s.row); n++; done = true; } } }
    S.opt.lock = false; });
  const broken = await p.evaluate(() => analyze('opt').M.hard);
  ok('a kézi rontás kemény hibát okoz', broken > 0, broken);
  r = await run(8); ok('javító futás után nincs kemény hiba', !r.error && await p.evaluate(() => analyze('opt').M.hard) === 0, r);
  // a rögzített kézi módosítás megmarad
  await p.evaluate(() => { resetAll(); S.opt.lock = true; const L = D.versions.opt, ND = D.dates.length;
    for (const s of L) { if (s.fx) continue; for (let d = 0; d < ND; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { moveTo(s, d, t); window.__k = [s.i, s.d, s.t]; return; } } });
  r = await run(6);
  ok('a rögzített kézi módosítás a helyén marad', await p.evaluate(() => { const s = D.versions.opt[__k[0]]; return s.d === __k[1] && s.t === __k[2] && analyze('opt').M.hard === 0 }), r);
  await vege(b, errs);
})();
