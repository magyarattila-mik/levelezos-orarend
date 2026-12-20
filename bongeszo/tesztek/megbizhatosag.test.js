// Adatvesztés és elakadás elleni védelmek: több órarend egy gépen, „Összes visszaállítása”, hibás nézetállapot, részletpanel, félévnév
const fs = require('fs'), os = require('os'), path = require('path'), { pathToFileURL } = require('url');
const { HTML, url, launch, sleep, kep, ok, vege } = require('./kozos');
(async () => {
  const b = await launch();
  const p = await b.newPage(); await p.setViewport({ width: 1366, height: 768 });
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  // ugyanaz a felület egy másik órarend bélyegével: így viselkedik egy új futás eredménye vagy a minta a valódi órarend mellett
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_masik_')), masik = path.join(tmp, 'masik.html');
  const src = fs.readFileSync(HTML, 'utf8'), m = /"made":"([^"]+)"/.exec(src);
  fs.writeFileSync(masik, src.replace(m[0], '"made":"helyi-MASIK-ORAREND"'));
  const masikUrl = pathToFileURL(masik).href + '#evfolyam';
  await p.goto(url('evfolyam'), { waitUntil: 'load' }); await p.evaluate(() => { localStorage.clear(); localStorage.setItem('lev-orarend-intro-v1', '1') }); await p.reload({ waitUntil: 'load' });
  const mozdit = () => p.evaluate(() => { const ND = D.dates.length; for (const s of D.versions.opt) { if (isMod(s)) continue; for (let d = 0; d < ND; d++) for (let t = 0; t + s.l <= 12; t++) if (!(d === s.d && t === s.t) && probe(s, d, t).sev === 0) { moveTo(s, d, t); S.sel = null; render(true); return s.i; } } return -1; });
  const all = () => p.evaluate(() => [nEdits(), E.cons.length, Object.keys(E.pins.opt).length]);
  await mozdit(); await mozdit();
  await p.evaluate(() => { E.pins.opt[3] = 1; E.cons.push({ id: 'k1', type: 'all', who: '', d: D.dates.length - 1, t0: 10, t1: 12, note: 'teszt' }); for (const v in cache) delete cache[v]; E.at = Date.now(); persist(); });
  const a0 = await all(); ok('két áthelyezés, egy korlátozás, egy rögzítés', a0.join() === '2,1,1', a0);
  const mentve = await p.evaluate(() => localStorage.getItem(EKEY));

  // 1. Másik órarendben tett módosítás nem írja felül az elsőét
  await p.goto(masikUrl, { waitUntil: 'load' });
  ok('a másik órarend nem veszi át az első módosításait', (await all()).join() === '0,0,0');
  await mozdit();
  await p.goto(url('evfolyam'), { waitUntil: 'load' }); await p.reload({ waitUntil: 'load' });
  const vissza = await p.evaluate(m => { const most = localStorage.getItem(EKEY); if (most !== m) { localStorage.setItem(EKEY, m); loadEdits(JSON.parse(m)); render(true); return 'régi tárolót adott a tesztböngésző'; } return 'tárolóból'; }, mentve);
  ok('az első órarend módosításai megmaradtak, miután a másikban is szerkesztettünk', (await all()).join() === '2,1,1', [await all(), vissza]);
  ok('a két órarend külön kulcs alá ment', await p.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('lev-orarend-edits-v1:')).length) >= 2);
  // régi (közös) kulcsból is betölt: frissítés után nem vész el, amit a korábbi változat mentett
  await p.evaluate(m => { localStorage.removeItem(EKEY); localStorage.setItem('lev-orarend-edits-v1', m); }, mentve);
  ok('a korábbi változat közös kulcsából is betölt', await p.evaluate(() => { const x = readEdits(); return !!x && Object.keys(x.opt).length === 2; }));
  await p.evaluate(() => persist());

  // 2. Összes visszaállítása: csak az áthelyezések, és visszavonható
  await p.evaluate(() => { editAct('revertall', { sure: '' }) });
  ok('az „Összes visszaállítása” meghagyja a korlátozást és a rögzítést', (await all()).join() === '0,1,1', await all());
  await p.keyboard.down('Control'); await p.keyboard.press('z'); await p.keyboard.up('Control');
  ok('és Ctrl+Z-vel visszavonható, szerkesztő mód nélkül is', (await all()).join() === '2,1,1', await all());

  // 3. Részletpanel: 1366 képpont széles képernyőn nem takarja a menüt és a rácsot
  await p.evaluate(() => { S.edit = true; render(true); }); await p.click('.chip'); await sleep(250);
  const tak = await p.evaluate(() => { const dr = document.getElementById('drawer').getBoundingClientRect(), r = x => x.getBoundingClientRect();
    return { menu: [...document.querySelectorAll('#tabs a')].filter(a => r(a).right > dr.left + 1).length, sav: [...document.querySelectorAll('#editbar button')].filter(a => r(a).right > dr.left + 1).length, racs: r(document.getElementById('main')).right <= dr.left + 1 }; });
  ok('a nyitott részletpanel nem takar menüpontot, szerkesztőgombot és rácsot', tak.menu === 0 && tak.sav === 0 && tak.racs, tak); await kep(p, 'megbizhatosag-reszletpanel');
  await p.keyboard.press('Escape'); await p.evaluate(() => { S.edit = false; render(true); });

  // 4. Szűrők csak ott, ahol hatnak; eredeti változat nélkül nincs változatváltó; a félév a naptárból
  const f = await p.evaluate(() => { const lat = id => getComputedStyle(document.getElementById(id)).display !== 'none', out = {}; for (const v of ['evfolyam', 'lista', 'beallitasok', 'sugo', 'ellenorzes']) { S.view = v; render(); out[v] = [lat('side'), lat('fbox')]; } return out; });
  ok('a szűrők a rács- és listanézetekben látszanak, a Beállítások, Súgó és Ellenőrzés nézetben nem', f.evfolyam.join() === 'true,true' && f.lista.join() === 'true,true' && [f.beallitasok, f.sugo, f.ellenorzes].every(x => x.join() === 'false,false'), f);
  const fej = await p.evaluate(() => [D.versions.bea.length, getComputedStyle(document.getElementById('verseg')).display === 'none', document.getElementById('felev').textContent, D.dates[0]]);
  const [y, mo] = fej[3].split('-').map(Number), tav = mo < 8, a = tav ? y - 1 : y;
  ok('a változatváltó csak akkor látszik, ha van eredeti változat', (fej[0] === 0) === fej[1], fej);
  ok('a fejléc féléve a naptárból számolódik', fej[2] === `${a}/${String((a + 1) % 100).padStart(2, '0')}. tanév, ${tav ? 'tavaszi' : 'őszi'} félév`, fej);

  // Menü: három csoport elválasztóval, egyértelmű nevek; a nézetek címe (hash) nem változott
  const menu = await p.evaluate(() => ({ sep: document.querySelectorAll('#tabs .tsep').length, nev: [...document.querySelectorAll('#tabs a')].map(a => a.textContent.replace(/\d+$/, '').trim()), hash: [...document.querySelectorAll('#tabs a')].map(a => a.getAttribute('href')) }));
  ok('a menü csoportosítva van, a két hasonló nevű nézet neve egyértelmű', menu.sep === 3 && menu.nev.includes('Kézi módosítások') && menu.nev.includes('Közzététel óta változott') && !menu.nev.includes('Módosítások') && !menu.nev.includes('Változások') && menu.hash.includes('#modositasok') && menu.hash.includes('#valtozasok'), menu);
  const rov = await p.evaluate(() => { S.view = 'beallitasok'; render(); const b = document.getElementById('main').innerText; S.view = 'sugo'; render(); return [b.includes('Hogyan működik az optimalizáló?') && !b.includes('Mit dönt el.'), !!document.getElementById('h-indit'), !!document.getElementById('h-mukodes')]; });
  ok('a Beállítások nézet magyarázatai a Súgóba kerültek, a nézet csak hivatkozik rájuk', rov.every(Boolean), rov);

  // 5. Értelmezhetetlen nézetállapot (más órarendből vagy régebbi változatból) nem ad üres lapot
  await p.evaluate(() => { localStorage.setItem('lev-orarend-v1', JSON.stringify({ view: 'terem', room: 'NINCS', coh: 5, tea: null, wk: 99, sel: 9999, sort: 'zz', sortDir: 'x', opt: { day: 'abc' }, progs: 'Q', hmDim: 'bogus', wkDim: 'bogus', ver: 'nincs', mode: 7, q: 12 })); });
  await p.goto(url('terem'), { waitUntil: 'load' }); await p.reload({ waitUntil: 'load' });
  const ures = [];
  for (const v of ['terem', 'evfolyam', 'oktato', 'hetvege', 'lista', 'attekintes', 'igenyek', 'beallitasok', 'ellenorzes']) { await p.evaluate(v => { location.hash = v }, v); await sleep(120); if ((await p.$eval('#main', e => e.innerText)).trim().length < 20 || await p.$('#main [data-act=resetview]')) ures.push(v); }
  ok('hibás mentett nézetállapottal is minden nézet megjelenik', ures.length === 0, ures);
  // ha egy nézet mégis hibára fut, üzenet és helyreállító gomb jelenik meg az üres lap helyett
  await p.evaluate(() => { window.__vl = viewList; viewList = () => { throw new Error('próbahiba') }; location.hash = 'lista'; }); await sleep(150);
  ok('nézethibánál üzenet és „Nézet alaphelyzetbe” gomb látszik', !!(await p.$('#main [data-act=resetview]')), (await p.$eval('#main', e => e.innerText)).slice(0, 60));
  await p.evaluate(() => { viewList = window.__vl; }); await p.click('#main [data-act=resetview]'); await sleep(150);
  ok('a gomb után az Áttekintés jelenik meg, a módosítások megmaradnak', (await p.evaluate(() => S.view)) === 'attekintes' && (await all()).join() === '2,1,1', await all());
  await p.evaluate(() => resetAll());
  fs.rmSync(tmp, { recursive: true, force: true });
  await vege(b, errs.filter(e => !e.includes('próbahiba')));
})();
