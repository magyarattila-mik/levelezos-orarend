// Változatok egymás mellett (más-más céllal készült órarendek összevetése és választás), „Kiesett egy oktató” varázsló, oktatói naptárfájl (.ics)
const { url, launch, sleep, ok, vege, kep } = require('./kozos');
(async () => {
  const b = await launch(), errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1500, height: 1800 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto(url('beallitasok'), { waitUntil: 'load' }); await p.waitForSelector('[data-act=vargoals]');
  const hely = () => p.evaluate(() => JSON.stringify(D.versions.opt.map(s => [s.d, s.t, s.m, s.r])));
  const kesz = () => p.waitForFunction(() => VAR && !VAR.fut, { timeout: 120000 });

  // ---- 1. változatok más-más céllal
  const elotte = await hely();
  await p.evaluate(() => { S.varSecs = 5; save(); document.querySelector('[data-act=vargoals]').click(); }); await sleep(600);
  let a = await p.evaluate(() => ({ fut: VAR && VAR.fut, n: VAR.runs.length, pres: PRESETS.length, gomb: document.querySelector('[data-act=runopt]').disabled && document.querySelector('[data-act=runmin]').disabled, sor: document.querySelectorAll('.vartab tbody tr').length }));
  ok('a gomb előbeállításonként egy keresést indít, és közben a többi futtatógomb nem nyomható', a.fut && a.n === a.pres && a.n >= 4 && a.gomb && a.sor === a.n + 1, a);
  await kesz();
  a = await p.evaluate(() => ({ all: VAR.runs.map(r => r.all), hard: VAR.runs.map(r => r.M && r.M.hard), moved: VAR.runs.map(r => r.moved), nap: VAR.runs.map(r => r.M && r.M.cohDays), base: VAR.base, valaszt: document.querySelectorAll('[data-act=varapply]:not([disabled])').length, szoveg: document.getElementById('var-cel').textContent, ed: nEdits() }));
  ok('minden változat elkészül, kemény hiba nélkül', a.all.every(x => x === 'kesz') && a.hard.every(x => x === 0), a.hard);
  ok('a megnyitott órarend a keresés alatt és után sem változik', await hely() === elotte && a.ed === 0);
  ok('a táblázat a mostani órarendet és a változatokat mutatja a fő mutatókkal, mindegyik választható', a.valaszt === a.all.length && /Mostani órarend/.test(a.szoveg) && /Szabad hétvége/.test(a.szoveg) && /Évfolyam-nap/.test(a.szoveg) && Number.isInteger(a.base.szabad), a.nap);
  ok('a változatok tényleg átrendeznek (van áthelyezett alkalom)', a.moved.some(x => x > 0), a.moved);
  await kep(p, 'valtozatok-tablazat');
  await p.click('[data-act=varopen][data-id=nap]'); await sleep(150);
  ok('a „Mi mozdul?” megmutatja a változat áthelyezéseit', await p.evaluate(() => /Minél kevesebb tanítási nap: áthelyezett alkalom/.test(document.getElementById('var-cel').textContent)));
  await p.click('[data-act=varapply][data-id=nap]'); await sleep(300);
  a = await p.evaluate(() => { const r = VAR.runs.find(x => x.id === 'nap'), M = analyze('opt').M; return { nap: [r.M.cohDays, M.cohDays], hard: M.hard, moved: r.moved, ed: nEdits(), jel: /Ez lépett életbe/.test(document.getElementById('var-cel').textContent) }; });
  ok('a kiválasztott változat életbe lép: az órarend mutatói megegyeznek a táblázatban látottal', a.nap[0] === a.nap[1] && a.hard === 0 && a.jel && (a.moved === 0 || a.ed > 0), a);
  await p.click('[data-act=varapply][data-id=rovid]'); await sleep(300);
  a = await p.evaluate(() => { const r = VAR.runs.find(x => x.id === 'rovid'), M = analyze('opt').M; return [r.M.cohDays, M.cohDays, r.M.long8, M.long8, VAR.applied]; });
  ok('utána másik változatra is át lehet váltani', a[0] === a[1] && a[2] === a[3] && a[4] === 'rovid', a);
  await p.evaluate(() => { undoLast(); undoLast(); }); await sleep(200);
  ok('a választás visszavonható: az órarend a kiinduló állapotba kerül', await hely() === elotte);
  ok('ha az órarend közben módosult, az eredményekből már nem lehet választani', await p.evaluate(() => /Elavult/.test(document.getElementById('var-cel').textContent) && [...document.querySelectorAll('[data-act=varapply]')].every(x => x.disabled)));

  // ---- 2. kiesett egy oktató
  const ki = await p.evaluate(() => { const L = D.versions.opt, by = {}; for (const s of L) if (!s.fx) (by[s.o + '|' + s.d] = by[s.o + '|' + s.d] || []).push(s.i);
    const k = Object.keys(by).filter(x => +x.split('|')[1] >= 4 && +x.split('|')[1] < D.dates.length - 6).sort((x, y) => by[y].length - by[x].length)[0].split('|'); return { o: k[0], d: +k[1], ids: by[k.join('|')] }; });
  await p.select('#kies-who', ki.o); await sleep(120); await p.select('#kies-from', '2'); await sleep(120);
  ok('az oktató kiválasztása után a tanítási napjai jelölhetők, a keresés nap nélkül nem indítható', await p.evaluate(d => !!document.querySelector(`[data-kiesday="${d}"]`) && document.querySelector('[data-act=kiesrun]').disabled, ki.d));
  await p.click(`[data-kiesday="${ki.d}"]`); await sleep(150); await kep(p, 'kiesett-oktato-urlap');
  await p.click('[data-act=kiesrun]'); await kesz();
  a = await p.evaluate((ki) => ({ runs: VAR.runs.map(r => [r.id, r.all, r.moved, r.M && r.M.hard, r.hiba || '']), cons: E.cons.length, hely: ki.ids.every(i => D.versions.opt[i].d === ki.d), korabb: VAR.runs.filter(r => r.snap).every(r => r.snap.every((x, i) => x[0] === D.versions.opt[i].d || x[0] >= 2)), mult: VAR.runs.filter(r => r.snap).every(r => r.snap.every((x, i) => D.versions.opt[i].d >= 2 || (x[0] === D.versions.opt[i].d && x[1] === D.versions.opt[i].t))) }), ki);
  const jo = a.runs.filter(r => r[1] === 'kesz');
  ok('három megoldás készül, és legalább kettő megoldást ad kemény hiba nélkül', a.runs.length === 3 && jo.length >= 2 && jo.every(r => r[3] === 0), a.runs);
  ok('a keresés a megnyitott órarendhez és a korlátozásokhoz nem nyúl', a.cons === 0 && a.hely);
  ok('a megadott napnál korábbra semmi sem kerül, és a korábbi napok órái a helyükön maradnak', a.korabb && a.mult);
  const csak = a.runs.find(r => r[0] === 'csak');
  ok('a „csak a kiesett órák mozdulnak” megoldásban pontosan a kiesett órák mozdulnak (vagy jelzi, hogy így nincs megoldás)', csak[1] === 'kesz' ? csak[2] === ki.ids.length : csak[1] === 'hiba', csak);
  ok('a többi megoldás is áthelyezi az összes kiesett órát', jo.every(r => r[2] >= ki.ids.length), a.runs);
  await kep(p, 'kiesett-oktato-megoldasok');
  const val = jo[0][0];
  await p.click(`[data-act=varapply][data-id=${val}]`); await sleep(300);
  a = await p.evaluate((ki) => ({ maradt: D.versions.opt.filter(s => s.o === ki.o && s.d === ki.d).length, cons: E.cons.map(c => [c.type, c.who, c.d, c.t0, c.t1]), hard: analyze('opt').M.hard, gombok: [...document.querySelectorAll('[data-act=vargo]')].map(x => x.dataset.tab) }), ki);
  ok('a választás után az oktatónak nincs órája a kiesett napon, és a kiesés eseti korlátozásként megmarad', a.maradt === 0 && a.cons.length === 1 && a.cons[0].join() === ['tea', ki.o, ki.d, 0, 12].join() && a.hard === 0, a);
  ok('a választás után az értesítők és a Neptun-lista egy kattintásra vannak', a.gombok.join() === 'hallg,okt,neptun');
  await p.click('[data-act=vargo][data-tab=okt]'); await sleep(300);
  a = await p.evaluate((o) => ({ view: S.view, tab: S.vtab, szoveg: document.getElementById('main').textContent.includes(tname(o)), n: document.querySelectorAll('.vmsg').length }), ki.o);
  ok('az oktatói értesítők között ott van a kiesett oktatónak szóló', a.view === 'valtozasok' && a.tab === 'okt' && a.szoveg && a.n >= 1, a);
  await p.evaluate(() => { S.vtab = 'neptun'; render(); }); await sleep(150);
  ok('a Neptun-lista tartalmazza az átírandó sorokat', await p.evaluate(() => document.querySelectorAll('#vnep tbody tr').length) >= 1);
  await p.evaluate(() => go('beallitasok')); await p.waitForSelector('[data-act=varundo]'); await p.click('[data-act=varundo]'); await sleep(300);
  ok('a megoldás egy kattintással visszavonható, a korlátozással együtt', await hely() === elotte && await p.evaluate(() => E.cons.length) === 0);

  // ---- 4. oktatói naptárfájl
  await p.evaluate((o) => { S.tea = o; go('oktato'); }, ki.o); await p.waitForSelector('[data-act=icssave]');
  a = await p.evaluate((o) => { const L = D.versions.opt.filter(s => s.o === o), t = icsText(L, 'Próba', new Date(Date.UTC(2030, 0, 2, 3, 4, 5))), sor = t.split('\r\n'), s = L.slice().sort((x, y) => x.d - y.d || x.t - y.t)[0];
    return { n: L.length, ev: (t.match(/BEGIN:VEVENT/g) || []).length, eleje: sor[0], vege: sor[sor.length - 2], hossz: Math.max(...sor.map(x => new TextEncoder().encode(x).length)), csaklf: /[^\r]\n/.test(t), tz: /BEGIN:VTIMEZONE/.test(t) && /TZID:Europe\/Budapest/.test(t),
      start: t.includes('DTSTART;TZID=Europe/Budapest:' + D.dates[s.d].replace(/-/g, '') + 'T' + D.slots[s.t].replace(':', '') + '00'), veg: t.includes('DTEND;TZID=Europe/Budapest:' + D.dates[s.d].replace(/-/g, '') + 'T' + endT(s.t + s.l - 1).replace(':', '') + '00'),
      uid: new Set(sor.filter(x => x.startsWith('UID:'))).size, stamp: t.includes('DTSTAMP:20300102T030405Z'), ugyanaz: icsText(L, 'Próba', new Date(0)) === icsText(L, 'Próba', new Date(0)), gomb: document.querySelector('[data-act=icssave]').dataset.o === o }; }, ki.o);
  ok('az Oktató nézetben van Naptárfájl gomb a kiválasztott oktatóhoz', a.gomb);
  ok('a naptárfájl szabályos: alkalmanként egy esemény, egyedi azonosítóval, CRLF sorvégekkel, legfeljebb 75 bájtos sorokkal', a.ev === a.n && a.uid === a.n && a.eleje === 'BEGIN:VCALENDAR' && a.vege === 'END:VCALENDAR' && a.hossz <= 75 && !a.csaklf && a.stamp, a);
  ok('az időpontok budapesti idő szerint, időzóna-leírással szerepelnek', a.tz && a.start && a.veg);
  await vege(b, errs);
})();
