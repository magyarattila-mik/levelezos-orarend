// Eseti korlátozások, minimális változtatású újratervezés, rögzítés, két ablak összehangolása
const { url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch(); const errs = [];
  const mk = async hash => { const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 }); p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
    await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } }); await p.goto(url(hash), { waitUntil: 'load' }); return p; };
  const p = await mk('beallitasok'); await p.evaluate(() => { localStorage.removeItem(EKEY); localStorage.removeItem('lev-orarend-v1') }); await p.reload({ waitUntil: 'load' });
  // A „kézi módosítások rögzítése” végig be van kapcsolva. Egy valódi kézi áthelyezésnek a helyén kell maradnia,
  // az optimalizáló által elmozdított alkalmaknak viszont a következő korlátozás elől ki kell tudniuk térni.
  const kezi = await p.evaluate(() => { S.opt.lock = true; const L = D.versions.opt, ND = D.dates.length;
    for (let i = L.length - 1; i >= 0; i--) { const s = L[i]; if (s.fx) continue; for (let d = ND - 1; d > 9; d--) for (let t = 0; t + s.l <= 12; t++) if (d !== s.d && probe(s, d, t).sev === 0) { moveTo(s, d, t); S.sel = null; return [s.i, s.d, s.t]; } } });
  // 1) a legforgalmasabb terem egy napra kiesik
  const c1 = await p.evaluate(() => { const L = D.versions.opt, cnt = {}; L.forEach(s => { if (s.r) { const k = s.r + '|' + s.d; cnt[k] = (cnt[k] || 0) + s.l; } }); const [k] = Object.entries(cnt).sort((a, b) => b[1] - a[1])[0]; const [r, d] = k.split('|');
    S.cd = { type: 'room', who: r, d: +d, t0: 0, t1: 12 }; editAct('consadd', {}); return [k, analyze('opt').M.hard, L.filter(s => consHits(s).length).length]; });
  ok('teremkorlátozás: az érintett alkalmak hibásak lesznek', c1[1] > 0 && c1[2] > 0, c1);
  const run = async (act, secs) => { await p.evaluate((a, s) => { S.opt.secs = s; editAct(a, {}) }, act, secs); await sleep(500); await p.waitForFunction(() => !optRun, { timeout: secs * 1000 + 60000 });
    return p.evaluate(() => lastRun && (lastRun.error ? { error: lastRun.error } : { mode: lastRun.mode, moved: lastRun.moved, rooms: lastRun.rooms, hard: lastRun.after.hard })); };
  let r = await run('runmin', 6);
  ok('újratervezés a teremkorlátozás után: nincs kemény hiba', !r.error && r.hard === 0, r);
  ok('az újratervezés csak keveset mozdít (az érintetteket és legfeljebb néhány kiszorítottat)', !r.error && r.moved <= c1[2] + 4, [r.moved, c1[2]]);
  const jel = await p.evaluate(k => { const L = D.versions.opt; return [L.filter(s => isMod(s) && s.a).length, L.filter(isManual).map(s => s.i), JSON.stringify(Object.values(E.opt).filter(c => c.a).length)]; }, kezi);
  ok('az optimalizáló lépései nem számítanak kézi módosításnak', jel[1].length === 1 && jel[1][0] === kezi[0] && jel[0] === +jel[2], jel);
  // 2) egy oktató egy napra kiesik, és egy szombat délután mindenkinek elmarad
  const c2 = await p.evaluate(() => { const L = D.versions.opt, s = L.find(x => !x.fx && x.l >= 4); S.cd = { type: 'tea', who: s.o, d: s.d, t0: 0, t1: 12 }; editAct('consadd', {}); S.cd = { type: 'all', who: '', d: 9, t0: 6, t1: 12 }; editAct('consadd', {});
    return [tname(s.o), dShort(s.d), analyze('opt').M.hard, L.filter(x => consHits(x).length).length]; });
  ok('oktatói és napi korlátozás felvéve', c2[3] > 0, c2);
  // a kereső véletlenszerű és időkorlátos: ha elsőre marad hiba, még egyszer futtatjuk (ahogy a felhasználó is tenné)
  const maradt = () => p.evaluate(() => [D.versions.opt.filter(s => consHits(s).length).length, analyze('opt').C.filter(c => c.sev === 'hiba').map(c => c.kind + ': ' + c.text)]);
  r = await run('runmin', 10); let m = await maradt();
  if (!r.error && (m[0] || m[1].length)) { console.log('  megj. első futás után maradt:', JSON.stringify(m)); r = await run('runmin', 20); m = await maradt(); }
  ok('második újratervezés: nem marad megsértett korlátozás', !r.error && m[0] === 0 && m[1].length === 0, [r, m]);
  await kep(p, 'ujratervezes');
  ok('a valódi kézi módosítás mindkét újratervezés után a helyén van', await p.evaluate(k => { const s = D.versions.opt[k[0]]; return s.d === k[1] && s.t === k[2] && isManual(s) }, kezi));
  // visszavonás: az újratervezés lépései egyben visszavonhatók, a kézi módosítás kézi marad
  // Nem a gép által mozdított alkalmak számát figyeljük: ha az utolsó futás egy korábban már elmozdított alkalmat tett odébb,
  // a visszavonás után a szám ugyanannyi marad. Azt nézzük, hogy a visszavonás tényleg változtat-e az órarenden.
  const n1 = await p.evaluate(() => { const jel = () => JSON.stringify(D.versions.opt.map(s => [s.d, s.t, s.m, s.r])); const a = jel(); undoLast(); return [a !== jel(), D.versions.opt.filter(isManual).length]; });
  ok('az újratervezés visszavonása után a kézi módosítás megmarad', (n1[0] || !r.moved) && n1[1] === 1, [n1, r.moved]);
  // a mentett állapot őrzi, mi kézi és mi nem: a tárolt szöveget visszatöltve ugyanazt kapjuk (ablakok közti szinkron és újranyitás is ezt az utat járja)
  const vissza = await p.evaluate(k => { const jel = () => JSON.stringify(D.versions.opt.map(s => [s.d, s.t, s.m, s.r, isMod(s) ? (s.a ? 'gép' : 'kézi') : ''])); const a = jel();
    loadEdits(JSON.parse(localStorage.getItem(EKEY))); const L = D.versions.opt; return [a === jel(), isManual(L[k[0]]), L.filter(isManual).length, L.filter(s => isMod(s) && s.a).length]; }, kezi);
  ok('mentés és visszatöltés után megmarad, mi kézi és mi nem', vissza[0] && vissza[1] && vissza[2] === 1 && vissza[3] > 0, vissza);
  // 3) a rögzített alkalom teljes futás után is a helyén marad
  const sid = await p.evaluate(() => Math.floor(D.versions.opt.length / 2));
  const pin = await p.evaluate(i => { const s = D.versions.opt[i]; editAct('pin', { sid: String(i) }); return [s.d, s.t]; }, sid);
  r = await run('runopt', 6);
  ok('rögzített alkalom megmarad teljes futásnál', !r.error && await p.evaluate((i, k) => { const s = D.versions.opt[i]; return s.d === k[0] && s.t === k[1] }, sid, pin), r);
  // 4) két ablak együtt mozog
  const q = await mk('oktato'); await sleep(300);
  const st = x => x.evaluate(() => JSON.stringify([nEdits(), E.cons.length, Object.keys(E.pins.opt).length]));
  // a mentés és az ablakok közti üzenet aszinkron: legfeljebb 5 mp-ig várunk az egyezésre
  const egyezik = async (f, g) => { for (let i = 0; i < 25; i++) { if (await f() === await g()) return true; await sleep(200); } return false; };
  ok('a második ablak ugyanazt az állapotot látja', await egyezik(() => st(q), () => st(p)), [await st(p), await st(q)]);
  await p.bringToFront(); await p.evaluate(() => { S.view = 'evfolyam'; S.edit = true; render(); }); await p.evaluate(() => document.querySelector('.chip').click()); await sleep(300);
  const sel = await p.evaluate(() => [S.sel, D.versions.opt[S.sel].o]);
  const qe = await q.evaluate(() => JSON.stringify([S.sel, S.tea, S.view])); await sleep(600);
  ok('a részletpanel csak abban az ablakban nyílik meg, ahol kattintottak: a másik ablak kijelölése és nézete nem változik', sel[0] != null && await p.$('#drawer.open, .drawer.open, body.drw') !== null && await q.evaluate(() => JSON.stringify([S.sel, S.tea, S.view])) === qe && JSON.parse(qe)[0] == null, [sel, qe]);
  await p.evaluate(() => { const s = D.versions.opt[S.sel], ND = D.dates.length; for (let d = 0; d < ND; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { moveTo(s, d, t); return; } }); await sleep(300);
  const hely = x => x.evaluate(i => { const s = D.versions.opt[i]; return JSON.stringify([s.d, s.t]) }, sel[0]);
  ok('a szerkesztés átmegy a másik ablakba', await egyezik(() => hely(p), () => hely(q)), [await hely(p), await hely(q)]);
  await vege(b, errs);
})();
