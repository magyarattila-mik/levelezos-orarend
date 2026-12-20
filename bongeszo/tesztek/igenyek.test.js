// Igények szerkesztése: órabontás, ZH, tiltott nap, mentés, újratervezés, visszaállítás, két ablak, export
const { url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch(); const errs = [];
  const mk = async (hash, clear) => { const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    await p.goto(url(hash), { waitUntil: 'load' }); if (clear) { await p.evaluate(() => { localStorage.clear(); localStorage.setItem('lev-orarend-intro-v1', '1') }); await p.reload({ waitUntil: 'load' }); } return p; };
  const p = await mk('igenyek', true);
  const st = () => p.evaluate(() => ({ n: D.versions.opt.length, hrs: D.versions.opt.reduce((a, s) => a + s.l, 0), hard: analyze('opt').M.hard, edits: nEdits(), prefs: Object.keys(E.prefs).length }));
  const base = await st(); ok('kiindulás hibátlan', base.hard === 0 && base.prefs === 0, base);
  // előbb áthelyezünk egy alkalmat: a helymódosításnak túl kell élnie az igények változását
  // Az órarend futásonként más (a megoldó nem determinisztikus), ezért nem egy rögzített sorszámú alkalmat mozdítunk, hanem a lista 60%-ától az elsőt, amelynek van szabad helye.
  const mi = await p.evaluate(() => { const L = D.versions.opt, ND = D.dates.length, i0 = Math.floor(L.length * 0.6);
    for (let k = 0; k < L.length; k++) { const s = L[(i0 + k) % L.length]; for (let d = 0; d < ND; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { window.__mv = [s.u, d, t]; moveTo(s, d, t); S.sel = null; render(true); return s.i; } }
    return -1; });
  ok('van áthelyezhető alkalom', mi >= 0, mi);
  const row = await p.evaluate(i => { const r = prefRows().find(r => r.v.length >= 2 && new Set(r.v.map(x => x.d)).size === r.v.length && !r.fix.length && r.f.o !== D.versions.opt[i].o); /* más oktató, mint a kézzel áthelyezett (rögzített) alkalomé */ return [r.f.row, r.f.n, r.v.map(x => x.l), r.v.map(x => x.d)]; }, mi);
  await p.click(`button[data-act="pedit"][data-row="${row[0]}"]`); await kep(p, 'igenyek-urlap');
  await p.click('button[data-act="padd"]'); await p.evaluate(() => { document.getElementById('pe-l0').value = 2; document.getElementById('pe-z1').checked = true; });
  // a tiltott nap éppen az átírt hosszúságú első alkalom napja: az újratervezésnek rögzítés mellett is el kell tudnia vinni onnan
  await p.click(`button[data-act="pbusy"][data-day="${row[3][0]}"]`);
  await p.click('button[data-act="psave"]');
  const a = await st(); ok('mentés után eggyel több alkalom és egy szerkesztett igénysor', a.n === base.n + 1 && a.prefs === 1, a);
  const now = await p.evaluate(r => D.versions.opt.filter(s => s.row === r).map(s => [s.k, s.l, s.z]), row[0]);
  ok('az órabontás az űrlap szerint módosult', now.length === row[2].length + 1 && now[0][1] === 2 && now[1][2] === 1, now);
  ok('a korábban áthelyezett alkalom a helyén maradt', await p.evaluate(() => { const s = D.versions.opt.find(x => x.u === window.__mv[0]); return s.d === window.__mv[1] && s.t === window.__mv[2] && !!E.opt[s.i]; }));
  await p.evaluate(() => { S.opt.secs = 5; editAct('runmin', {}) }); await sleep(500); await p.waitForFunction(() => !optRun, { timeout: 90000 });
  const rp = await p.evaluate(() => lastRun.error ? { error: lastRun.error } : { moved: lastRun.moved, hard: lastRun.after.hard });
  ok('újratervezés az új igényekkel: nincs kemény hiba', !rp.error && rp.hard === 0, [rp, await p.evaluate(() => analyze('opt').C.filter(c => c.sev === 'hiba').map(c => c.kind + ': ' + c.text))]);
  const snapF = x => x.evaluate(() => JSON.stringify(D.versions.opt.map(s => [s.u, s.d, s.t, s.m, s.r, s.l]))); const snap = await snapF(p);
  await p.reload({ waitUntil: 'load' }); ok('újratöltés után ugyanaz az órarend', snap === await snapF(p));
  const q = await mk('igenyek'); let q1 = await snapF(q); for (let i = 0; i < 25 && q1 !== snap; i++) { await sleep(200); q1 = await snapF(q); } ok('a második ablak ugyanazt látja', snap === q1);
  const ex = await p.evaluate(() => { let out; window.saveFile = (n, t) => { out = JSON.parse(t) }; editAct('saveopt', {}); const g = out.igenyek; return [g.length, g.filter(x => x.uj).length, out.allapot.length]; });
  ok('a beállításfájl tartalmazza az igényeket és az állapotot', ex[0] === a.n && ex[1] >= 1 && ex[2] === a.n, ex);
  await p.bringToFront(); await p.evaluate(r => editAct('preset', { row: String(r) }), row[0]); await sleep(300);
  const z = await st(); ok('visszaállítás után az eredeti alkalomszám, a másik ablakban is', z.n === base.n && z.prefs === 0 && await q.evaluate(() => D.versions.opt.length) === base.n, z);
  await vege(b, errs);
})();
