// Háttérben futó indító: az indító ablaka bezárulhat, a program fut tovább; leállítás a felületről és tétlenség után
const { launch, sleep, ok, vege } = require('./kozos');
const { spawnSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os');
const FORRAS = path.resolve(process.env.ORAREND_CSOMAG || path.join(__dirname, '..', '..', 'dist', 'helyi_optimalizalo'));
const PY = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');

(async () => {
  if (!fs.existsSync(path.join(FORRAS, 'program', 'indito.py'))) { console.error('Nincs meg a kicsomagolt csomag: ' + FORRAS + '\nElőbb: python eszkozok/csomag.py'); process.exit(2); }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'orarend_hatter_teszt_')), PKG = path.join(tmp, 'helyi_optimalizalo'), sajat = path.join(tmp, 'sajat');
  fs.cpSync(FORRAS, PKG, { recursive: true }); fs.mkdirSync(sajat);
  const jelzo = path.join(sajat, 'levelezos_orarend', 'indito.json'), naplo = path.join(sajat, 'levelezos_orarend', 'indito_naplo.txt');
  const indit = extra => spawnSync(PY, ['-u', path.join(PKG, 'program', 'indito.py'), 'minta', '--hatterben', '--nem-nyit'], { env: Object.assign({}, process.env, { LOCALAPPDATA: sajat, PYTHONUTF8: '1', ORAREND_NEM_NYIT: '1' }, extra || {}), encoding: 'utf8', timeout: 60000 });
  const cimebol = ki => (/^CIM (.+)$/m.exec(ki) || [])[1];

  let r = indit(); const cim = cimebol(r.stdout);
  ok('az indító visszatér (az ablaka bezárulhat), a program a háttérben fut tovább', r.status === 0 && !!cim && /háttérben fut/.test(r.stdout) && fs.existsSync(jelzo), (r.stdout + r.stderr).slice(-300));
  if (!cim) process.exit(1);
  r = indit();
  ok('második indítás nem indít második példányt: ugyanazt a programot használja', r.status === 0 && /már fut/.test(r.stdout) && (/ind=(\d+)\./.exec(cimebol(r.stdout) || '') || [])[1] === /ind=(\d+)\./.exec(cim)[1], r.stdout.slice(-200));

  const b = await launch(), errs = [];
  const p = await b.newPage(); await p.setViewport({ width: 1300, height: 900 }); await p.evaluateOnNewDocument(() => { try { localStorage.setItem('lev-orarend-intro-v1', '1') } catch (e) { } });
  p.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  await p.goto(cim, { waitUntil: 'load' }); await p.waitForFunction(() => IND.state === 'ok', { timeout: 10000 });
  let a = await p.evaluate(() => ({ hatter: IND.st.hatter, gomb: !!document.querySelector('#main [data-act=indquit]'), st: document.querySelector('#main [data-ind$=status]').textContent }));
  ok('a lap kapcsolódik a háttérprogramhoz, és van „A program leállítása” gomb', a.hatter === true && a.gomb && /Kapcsolódva/.test(a.st), a.st.slice(0, 60));
  await p.evaluate(() => go('muveletek')); await p.waitForSelector('[data-ind="muv-status"] [data-act=indquit]');
  ok('a Műveletek nézetben is ott a leállítás', true);

  // futó feladat közben nem állítható le
  await p.evaluate(() => { go('beallitasok'); S.opt.percFull = 0.3; }); await p.waitForSelector('[data-act=indrun][data-mode=full]:not([disabled])');
  await p.click('[data-act=indrun][data-mode=full]'); await p.waitForFunction(() => IND.st && IND.st.fut, { timeout: 10000 });
  a = await p.evaluate(() => indCall('/kilep', {}).then(() => 'leállt', e => e.status));
  ok('futó feladat közben a leállítás elutasítva (409), a gomb tiltva', a === 409 && await p.evaluate(() => { indPaint(); return document.querySelector('#main [data-act=indquit]').disabled; }), a);
  await p.waitForFunction(() => IND.st && !IND.st.fut && IND.st.veg, { timeout: 180000 });
  ok('a háttérprogramból indított teljes optimalizálás sikerrel lefut', await p.evaluate(() => IND.st.veg.ok === true), await p.evaluate(() => IND.st.veg.hiba));

  // leállítás a felületről
  await p.evaluate(() => indPaint()); await p.click('#main [data-act=indquit]');
  await p.waitForFunction(() => IND.state === 'no', { timeout: 10000 });
  for (let i = 0; i < 50 && fs.existsSync(jelzo); i++) await sleep(100);
  ok('a leállítás után a lap „Nincs kapcsolat” állapotban van, a program kilépett', !fs.existsSync(jelzo) && /Nincs kapcsolat/.test(await p.evaluate(() => document.querySelector('#main [data-ind$=status]').textContent)));
  ok('a háttérprogram naplót vezet', fs.existsSync(naplo) && /indul/.test(fs.readFileSync(naplo, 'utf8')) && /leállt/.test(fs.readFileSync(naplo, 'utf8')));
  await p.close();

  // tétlenség: ha egyetlen megnyitott órarend sem jelentkezik, magától leáll
  r = indit({ ORAREND_TETLEN_MP: '2' });
  ok('újraindítható', r.status === 0 && fs.existsSync(jelzo), r.stdout.slice(-200));
  for (let i = 0; i < 200 && fs.existsSync(jelzo); i++) await sleep(100);
  ok('tétlenség után magától leáll', !fs.existsSync(jelzo) && /egyetlen megnyitott órarend sem jelentkezett/.test(fs.readFileSync(naplo, 'utf8')));
  try { fs.rmSync(tmp, { recursive: true, force: true }); } catch (e) { }
  await vege(b, errs.filter(e => !/Failed to fetch/.test(e)));
})();
