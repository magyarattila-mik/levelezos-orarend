// Változások nézet: két változat összevetése, hallgatói és oktatói értesítő, Neptun-lista, közzétett állapot rögzítése és betöltése;
// összenyitható terem (pl. G2+G3) az ellenőrzésben, a szabad terem keresésében és a böngészős optimalizálóban
const { url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1000 });
  await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message)); p.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()) });
  await p.goto(url('valtozasok'), { waitUntil: 'load' });
  await p.evaluate(() => { localStorage.removeItem('lev-orarend-edits-v1'); localStorage.removeItem('lev-orarend-kozzetett-v1') }); await p.reload({ waitUntil: 'load' });
  // a fájlmentés és a vágólap helyett rögzítjük, mi került volna ki
  await p.evaluate(() => { window.KI = { f: [], c: [] }; window.saveFile = (n, t) => { KI.f.push([n, t]) }; vCopy = (t) => { KI.c.push(t) } });
  ok('kiinduláskor nincs eltérés', await p.evaluate(() => vDiff(vBaseList(), vCur()).length) === 0 && /Nincs eltérés/.test(await p.$eval('#main', e => e.innerText)));

  // 1. egy alkalom másik napra kerül, egy másik csak termet cserél
  const m = await p.evaluate(() => {
    const L = D.versions.opt; let a = null, to = null;
    for (const s of L) { for (let d = 0; d < D.dates.length && !to; d++) for (let t = 0; t + s.l <= 12 && !to; t++) if (d !== s.d && probe(s, d, t).sev === 0) to = [d, t]; if (to) { a = s; break; } }
    const o = { n: a.n, c: a.c, h: a.h, tea: tname(a.o), d0: D.dates[a.d], d1: D.dates[to[0]] }; moveTo(a, to[0], to[1]);
    const r = L.find(s => s !== a && s.m === 1 && s.r && roomsFor(s).some(x => x !== s.r && roomFree(x, s, s.d, s.t)));
    const nr = roomsFor(r).find(x => x !== r.r && roomFree(x, r, r.d, r.t)); o.r = { n: r.n, r0: r.r, r1: nr, h: r.h }; applyChange(r, { d: r.d, t: r.t, m: 1, r: nr }); S.sel = null; render();
    o.X = vDiff(vBaseList(), vCur()).map(x => ({ k: x.kind, w: x.what, c: (x.b || x.a).c })); return o;
  });
  ok('az áthelyezés egyetlen változás, „nap” jelzéssel', m.X.length === 2 && m.X.some(x => x.c === m.c && x.w.includes('nap')), m.X);
  ok('a teremcsere „terem” változás', m.X.some(x => x.w.length === 1 && x.w[0] === 'terem'), m.X);
  const txt = await p.$eval('#main', e => e.innerText);
  ok('az összevetés mutatja a tárgyat és az érintetteket', txt.includes(m.n) && txt.includes(m.tea) && m.h.every(c => txt.includes(c)) && txt.includes(m.r.r1));
  await kep(p, 'valtozasok-osszevetes');

  // 2. hallgatói értesítő évfolyamonként
  await p.click('.seg[data-f="vtab"] button[data-v="hallg"]');
  const cohs = [...new Set([...m.h, ...m.r.h])];
  ok('évfolyamonként egy értesítő', await p.$$eval('.vmsg', x => x.length) === cohs.length, cohs);
  const ht = await p.evaluate(c => { const A = vAffected(vDiff(vBaseList(), vCur())); const e = A.coh.find(x => x[0] === c); return vMsgCoh(e[0], e[1]) }, m.h[0]);
  ok('a hallgatói értesítőben benne van a tárgy, a régi és az új időpont', ht.includes('Tisztelt Hallgatók!') && ht.includes(m.n) && ht.includes(m.c) && ht.includes('Eddig: ' + m.d0.replace(/-/g, '. ')) && ht.includes('Új: ' + m.d1.replace(/-/g, '. ')) && /\((péntek|szombat)\)/.test(ht), ht.slice(0, 400));
  await p.type('#v-alair', 'Minta Tanulmányi Csoport'); await p.keyboard.press('Tab'); await sleep(100);
  await p.click('.vmsg button[data-act="vcopy"]');
  ok('a Másolás gomb az értesítőt adja, a megadott aláírással', await p.evaluate(() => KI.c.length === 1 && KI.c[0].startsWith('Tárgy: Órarendváltozás') && KI.c[0].trim().endsWith('Minta Tanulmányi Csoport')));
  await kep(p, 'valtozasok-hallgatoi');

  // 3. oktatói értesítő és Neptun-lista
  await p.click('.seg[data-f="vtab"] button[data-v="okt"]');
  const ot = await p.$eval('#main', e => e.innerText);
  ok('oktatói értesítő megszólítással és évfolyammal', ot.includes('Tisztelt ' + m.tea + '!') && ot.includes('évfolyam: ' + m.h.join(', ')));
  await p.click('.seg[data-f="vtab"] button[data-v="neptun"]');
  const nep = await p.evaluate(() => vNeptun(vDiff(vBaseList(), vCur())));
  ok('Neptun-lista: változásonként egy sor, régi és új hellyel', nep.length === 2 && await p.$$eval('#vnep tbody tr', x => x.length) === 2 && nep.every(r => r['Tárgykód'] && r['Régi dátum'] && r['Új dátum'] && r['Művelet'] === 'Módosítás') && nep.some(r => r['Régi terem'] === m.r.r0 && r['Új terem'] === m.r.r1), nep);
  await p.click('button[data-act="vcopynep"]'); await p.click('button[data-act="vcsvnep"]');
  ok('a Neptun-lista másolható és CSV-be menthető', await p.evaluate(() => KI.c[1].split('\n').length === 3 && KI.c[1].startsWith('Művelet\tTárgykód') && KI.f.some(f => f[0] === 'neptun-atirando-sorok.csv' && f[1].split('\r\n').length === 3)));
  await kep(p, 'valtozasok-neptun');

  // 4. közzétett állapot rögzítése: innentől ehhez képest látszanak a változások; a mentett fájl és a HTML is visszatölthető
  await p.click('button[data-act="vsnap"]');
  const sn = await p.evaluate(() => ({ n: vDiff(vBaseList(), vCur()).length, f: KI.f.find(f => /^orarend-kozzetett-/.test(f[0])), all: D.versions.opt.length, st: !!localStorage.getItem('lev-orarend-kozzetett-v1') }));
  ok('rögzítés után nincs eltérés, és a pillanatkép fájlba került', sn.n === 0 && !!sn.f && sn.st);
  ok('a pillanatkép-fájl visszaolvasható', await p.evaluate(t => { const x = vParse(t); return x && x.alkalmak.length }, sn.f[1]) === sn.all);
  ok('az órarend HTML-fájljából is kiolvasható a változat', await p.evaluate(() => { const x = vParse('<html><script type="application/json" id="data">' + document.getElementById('data').textContent + '</' + 'script></html>'); return x && x.alkalmak.length }) === sn.all);
  ok('más fájlt nem fogad el', await p.evaluate(() => vParse('{"opt":{}}') === null && vParse('nem json') === null));
  await p.evaluate(() => { const s = D.versions.opt.find(s => !isMod(s) && s.m === 0); applyChange(s, { d: s.d, t: s.t, m: 1, r: freeRoom(s, s.d, s.t) || D.rooms[0][0] }); render(true) });
  ok('a rögzítés után csak az új változás látszik (forma)', await p.evaluate(() => { const X = vDiff(vBaseList(), vCur()); return X.length === 1 && X[0].what.join() === 'forma' }));
  await p.click('button[data-act="vreset"]');
  ok('visszaállítva a kiinduló állapothoz mindhárom változás látszik', await p.evaluate(() => vDiff(vBaseList(), vCur()).length) === 3);

  // 5. új, törölt alkalom és oktatócsere felismerése
  const dx = await p.evaluate(() => {
    const cur = vCur(), base = vCur(), one = base.shift(), X1 = vDiff(base, cur), X2 = vDiff(cur, base);
    const c2 = vCur().map(r => r.c === cur[0].c && r.o === cur[0].o ? Object.assign(r, { o: 'ZZ', on: 'Dr. Másik Oktató' }) : r), X3 = vDiff(cur, c2), k = cur.filter(r => r.c === cur[0].c && r.o === cur[0].o).length;
    const A = vAffected(X3), t = A.tea.map(e => vMsgTea(e[0], e[2], e[1])).join('\n');
    return { x1: X1.map(x => x.kind), x2: X2.map(x => x.kind), x3: X3.map(x => x.what.join()), k, tea: A.tea.length, t, del: vMsgCoh(one.h[0], X2), uj: vNeptun(X1)[0] };
  });
  ok('új alkalom és törölt alkalom', dx.x1.join() === 'new' && dx.x2.join() === 'del' && dx.del.includes('Az alkalom elmarad') && dx.uj['Művelet'] === 'Új alkalom felvétele' && dx.uj['Régi dátum'] === '', [dx.x1, dx.x2]);
  ok('oktatócsere: alkalmanként egy „oktató” változás, mindkét oktató értesítőt kap', dx.x3.length === dx.k && dx.x3.every(w => w === 'oktató') && dx.tea === 2 && dx.t.includes('a továbbiakban Dr. Másik Oktató tartja') && dx.t.includes('Új alkalom Önnek'), dx.x3);

  // 6. összenyitható terem: a részeivel ütközik az ellenőrzésben, a szabad terem keresésében, az eseti korlátozásban és az optimalizálóban
  const ot2 = await p.evaluate(() => {
    editAct('revertall', { sure: '' });
    const P0 = D.rooms.filter(r => r[2] === 'P').map(r => r[0]), X = P0[1] + '+' + P0[2]; D.rooms.push([X, 60, 'P']); ROOMCAP[X] = 60;
    const L = D.versions.opt; let a = null, c = null;
    for (const x of L) { if (x.m !== 1) continue; c = L.find(y => y !== x && y.m === 1 && y.c !== x.c && y.o !== x.o && !y.h.some(h => x.h.includes(h)) && overlap(x, y)); if (c) { a = x; break; } }
    if (!a) return { nincs: 1 };
    const free0 = roomFree(P0[1], c, c.d, c.t) || c.r === P0[1];
    applyChange(a, { d: a.d, t: a.t, m: 1, r: X });
    const o = { foglalt: !roomFree(P0[1], c, c.d, c.t) && !roomFree(P0[2], c, c.d, c.t) };
    applyChange(c, { d: c.d, t: c.t, m: 1, r: P0[1] });
    o.hiba = analyze('opt').C.some(k => k.kind === 'Teremütközés' && k.ids.includes(a.i) && k.ids.includes(c.i));
    E.cons.push({ id: 'kt', type: 'room', who: P0[2], d: a.d, t0: 0, t1: 12, note: '' }); o.kor = consHits(a).length === 1 && buildProblem('min').rblk[(D.rooms.length - 1) * D.dates.length + a.d] !== 0; E.cons.pop();
    // a böngészős kereső (itt a fő szálon): a minimális újratervezés után nem maradhat ütközés a rész és az összenyitott terem között
    // a két alkalmat a teszt kézzel tette a helyére; rögzítés nélkül kell futnia, különben a kereső egyikhez sem nyúlhat
    S.opt.lock = false;
    const P = buildProblem('min'), O = makeOptimizer(P), err = O.start(); if (err) return Object.assign(o, { err });
    O.run(400, 1); const R = O.result(); let hit = 0;
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const x = R[i], y = R[j]; if (x[2] !== 1 || y[2] !== 1 || x[3] < 0 || y[3] < 0 || x[0] !== y[0]) continue;
      if (x[1] < y[1] + L[j].l && y[1] < x[1] + L[i].l && roomHit(D.rooms[x[3]][0], D.rooms[y[3]][0])) hit++; }
    o.hit = hit; o.free0 = free0; return o;
  });
  ok('összenyitható terem: a részei is foglaltak, az ütközést az ellenőrzés jelzi', !ot2.nincs && ot2.foglalt && ot2.hiba, ot2);
  ok('összenyitható terem: a részére felvett eseti korlátozás az egészre is érvényes', ot2.kor === true, ot2);
  ok('összenyitható terem: a böngészős újratervezés feloldja az ütközést', !ot2.err && ot2.hit === 0, ot2);
  await vege(b, errs);
})();
