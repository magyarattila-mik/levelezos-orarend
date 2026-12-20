// Szaktájékoztató: az induló évfolyam 1 tanórás alkalma a szakfelelőssel. Jelölve van, csak az első hétvégén lehet
// (kézi áthelyezésnél kemény hiba, a beépített optimalizáló nem viszi el onnan), és a Neptun-listába nem kerül be.
const { launch, url, ok, vege, kep, sleep } = require('./kozos');
(async () => {
  const b = await launch(), p = await b.newPage(), errs = []; await p.setViewport({ width: 1500, height: 1000 });
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto(url('evfolyam')); await p.evaluate(() => { localStorage.clear(); }); await p.reload();
  const ev = (f, ...a) => p.evaluate(f, ...a);
  const T = await ev(() => D.versions.opt.filter(isTaj).map(s => ({ i: s.i, d: s.d, l: s.l, h: s.h, o: s.o, m: s.m })));
  ok('a mintában két szaktájékoztató van, 1 tanórásak, az első hétvégén', T.length === 2 && T.every(s => s.l === 1 && s.d < 2 && s.h.length === 1), T);
  ok('a kiinduló órarendben nincs kemény ütközés', (await ev(() => analyze('opt').M.hard)) === 0);
  await ev(c => { S.ver = 'opt'; S.coh = c; S.view = 'evfolyam'; render(); }, T[0].h[0]);
  ok('a rácsban jelölve van', (await ev(i => { const e = document.querySelector(`.chip[data-s="${i}"]`); return !!e && e.classList.contains('taj') && !!e.querySelector('.tj'); }, T[0].i)));
  await kep(p, 'szaktajekoztato');
  const pr = await ev(i => { const s = D.versions.opt[i]; return { kesobb: probe(s, 4, 0), most: probe(s, s.d, s.t).sev }; }, T[0].i);
  ok('később nem tartható: az áthelyezés próbája kemény hibát jelez', pr.kesobb.sev === 2 && pr.kesobb.why.some(w => w.includes('szaktájékoztató')) && pr.most < 2, pr.kesobb.why);
  const allow = await ev(() => buildProblem('full').sessions.filter((s, i) => isTaj(D.versions.opt[i])).map(s => [s.allow, s.lr]));
  ok('az optimalizálónak csak az első két nap megengedett, és az online arányba nem számít', allow.every(a => a[0] > 0 && (a[0] & ~3) === 0 && a[1] === 0), allow);
  await ev(i => { const s = D.versions.opt[i]; applyChange(s, { d: 4, t: 11, m: s.m, r: s.r }); render(); }, T[0].i);
  const hiba = await ev(() => analyze('opt').C.filter(c => c.kind.startsWith('Szaktájékoztató')).length);
  ok('kézzel későbbre téve az ellenőrzés kemény hibát mutat', hiba === 1);
  const nep = await ev(() => vNeptun(vDiff(vBaseList(), vCur())).length);
  ok('a változás nem kerül a Neptun-listába', nep === 0, nep);
  await ev(() => { undoLast(); render(); });
  ok('visszavonás után újra rendben', (await ev(() => analyze('opt').C.filter(c => c.kind.startsWith('Szaktájékoztató')).length)) === 0);
  await vege(b, errs);
})();
