"""A helyi optimalizáló csomag tesztjei a kitalált minta-adatkészlettel.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v

Egy ideiglenes mappában összeállítja a csomagot (eszkozok/csomag.py --perc 0 --teszt-adat), majd végigjárja:
munkafüzet körbejárása, hibás munkafüzet elutasítása, teljes optimalizálás, újratervezés eseti korlátozással, frissítés
(megadott csomagból, a kiadási oldalról letöltve és megosztott mappából),
és azt, hogy sem a zip kibontása, sem a minta-futás nem ír felül valódi adatot.
Az ORAREND_TESZT_PERC környezeti változóval a futások időkerete állítható (percben, alapérték 0.3).
"""
import datetime, glob, json, os, shutil, subprocess, sys, tempfile, time, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERC = os.environ.get('ORAREND_TESZT_PERC', '0.3')
ENV = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', ORAREND_NEM_NYIT='1')


def jbe(*p):
    with open(os.path.join(*p), encoding='utf-8') as f: return json.load(f)


def bajt(*p):
    with open(os.path.join(*p), 'rb') as f: return f.read()


def py(*args, check=True):
    r = subprocess.run([sys.executable, *args], capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
    if check and r.returncode: raise AssertionError(f'{args}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}')
    return r


class Csomag(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_teszt_')
        py(os.path.join(REPO, 'eszkozok', 'csomag.py'), '--perc', '0', '--teszt-adat', '--ki', cls.tmp)
        cls.pkg = os.path.join(cls.tmp, 'helyi_optimalizalo'); cls.adat = os.path.join(cls.pkg, 'adatok')
        sys.path.insert(0, os.path.join(cls.pkg, 'program'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def P(self): return jbe(self.adat, 'sessions.json')

    def futasok(self): return sorted(d for d in glob.glob(os.path.join(self.pkg, 'eredmeny', '*')) if os.path.isdir(d) and not os.path.basename(d).startswith('MINTA_'))

    def test_1_munkafuzet_korbejaras(self):
        """sessions.json -> felev_adatok.xlsx -> beolvasás: ugyanazok az alkalmak."""
        import felev
        P = self.P(); Q, err, warn = felev.beolvas(os.path.join(self.pkg, 'felev_adatok.xlsx'))
        self.assertEqual(err, [])
        kulcs = ('code', 'mono', 'k', 'len', 'zh', 'fix', 'ws', 'mode', 'need', 'size', 'daypref', 'busy', 'cohs', 'typ', 'name', 'teacher')
        sig = lambda X: sorted(json.dumps([s[k] for k in kulcs], ensure_ascii=False, sort_keys=True) for s in X['sessions'])
        self.assertEqual(sig(P), sig(Q))
        self.assertEqual(P['dates'], Q['dates']); self.assertEqual(P['size'], Q['size']); self.assertEqual([list(r) for r in P['rooms']], Q['rooms'])

    def test_2_hibas_munkafuzet(self):
        """Ismeretlen oktató és hibás órabontás: hibalista, az adatkészlet nem változik."""
        from openpyxl import load_workbook
        rossz = os.path.join(self.tmp, 'rossz.xlsx'); wb = load_workbook(os.path.join(self.pkg, 'felev_adatok.xlsx'))
        ws = wb['Tárgyak']; ws.cell(2, 4, 'NINCS'); ws.cell(3, 6, '6+hat'); wb.save(rossz)
        elotte = bajt(self.adat, 'sessions.json')
        r = py(os.path.join(self.pkg, 'program', 'felev.py'), 'betolt', rossz, '--igen', check=False)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn('ismeretlen oktató', r.stdout); self.assertIn('órabontás', r.stdout)
        self.assertEqual(elotte, bajt(self.adat, 'sessions.json'))

    def test_3_teljes_optimalizalas(self):
        """Teljes futás: nincs kemény hiba, elkészül a HTML és a két Excel, a megoldás lesz a következő kiindulás."""
        r = py(os.path.join(self.pkg, 'program', 'run.py'), '--mod', 'teljes', '--perc', PERC, '--nem-nyit')
        out = self.futasok()[-1]
        Z = jbe(out, 'osszegzes.json')
        self.assertEqual(Z['hibak'], [], r.stdout[-2000:])
        for f in ('orarend-bongeszo.html', 'orarendjavaslat.xlsx', 'oktatoi_orarendek_javaslat.xlsx', 'megoldas.json', 'sol.json'):
            self.assertTrue(os.path.getsize(os.path.join(out, f)) > 1000, f)
        with open(os.path.join(out, 'orarend-bongeszo.html'), encoding='utf-8') as f: html = f.read()
        self.assertNotIn('/*DATA*/', html); self.assertIn('Dr. Minta Aladár', html)
        M = jbe(self.adat, 'megoldas.json')
        self.assertEqual(len(M), len(self.P()['sessions']))
        type(self).elso = out

    def test_4_ujratervezes_korlatozassal(self):
        """Egy oktató egy napja kiesik: a minimális változtatású újratervezés betartja a korlátozást, és az órarend nagy része a helyén marad."""
        out = getattr(type(self), 'elso', None)
        if not out: self.skipTest('a teljes futás nem sikerült')
        P = self.P(); M = jbe(out, 'megoldas.json')
        s = next(x for x in M if not x['fix']); nap = P['dates'][s['d']]
        erintett = [x['id'] for x in M if x['mono'] == s['mono'] and x['d'] == s['d']]
        cfg = dict(made='helyi-' + os.path.basename(out), constraints=[dict(type='tea', who=s['mono'], date=nap, t0=0, t1=12, note='teszt')], pins=[])
        cf = os.path.join(self.tmp, 'orarend-beallitasok-teszt.json'); 
        with open(cf, 'w', encoding='utf-8') as f: json.dump(cfg, f, ensure_ascii=False)
        while datetime.datetime.now().strftime('%Y-%m-%d_%H%M') == os.path.basename(out): time.sleep(2)      # az eredménymappa neve perc pontosságú
        r = py(os.path.join(self.pkg, 'program', 'run.py'), '--mod', 'ujraterv', '--perc', PERC, '--beallitas', cf, '--nem-nyit')
        uj = self.futasok()[-1]
        self.assertNotEqual(uj, out)
        Z = jbe(uj, 'osszegzes.json'); self.assertEqual(Z['hibak'], [], r.stdout[-2000:])
        N = {x['id']: x for x in jbe(uj, 'megoldas.json')}
        self.assertFalse([x for x in N.values() if x['mono'] == s['mono'] and x['d'] == s['d']], 'az oktatónak nem maradhat órája a kiesett napon')
        mozdult = [i for i, x in N.items() if (x['d'], x['t']) != (M[i]['d'], M[i]['t'])]
        # A megoldó időkorlátos és nem determinisztikus, a stabilitás pedig súly, nem korlát: néhány további alkalom is elmozdulhat.
        # A teljes újraoptimalizálás szinte mindent átrendez, ettől kell egyértelműen különböznie.
        self.assertGreaterEqual(len(mozdult), len(erintett))
        self.assertLessEqual(len(mozdult), len(M) // 3, f'túl sok alkalom mozdult: {len(mozdult)} / {len(M)} (érintett: {len(erintett)})')


    def test_5_frissites(self):
        """A frissítés a kiadási zipből lecseréli a programot, az adatokhoz nem nyúl, és elmenti az előző változatot."""
        import zipfile
        masolat = os.path.join(self.tmp, 'telepitett'); shutil.copytree(self.pkg, masolat)
        ell = os.path.join(REPO, 'eszkozok', 'ellenoriz_frissites.py'); zp = os.path.join(self.tmp, 'helyi_optimalizalo.zip')
        py(ell, masolat, '--elotte')
        r = py(os.path.join(masolat, 'program', 'frissit.py'), zp)
        self.assertIn('v0.0.1  ->  fejlesztői', r.stdout)
        py(ell, masolat, '--utana', zp)
        rossz = os.path.join(self.tmp, 'mas.zip')
        with zipfile.ZipFile(rossz, 'w') as z: z.writestr('valami/egyeb.txt', 'x')
        r = py(os.path.join(masolat, 'program', 'frissit.py'), rossz, check=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('nem a helyi optimalizáló kiadási csomagja', r.stdout + r.stderr)


    def test_5b_frissites_a_githubrol(self):
        """Paraméter nélkül a frissítő a kiadási oldalról tölt le (itt: helyi álkiszolgálóról), kulccsal és anélkül;
        azonos verziónál nem tesz semmit; ha a hálózat nem megy, a megosztott mappából frissít, de régebbire nem."""
        import http.server, threading, zipfile
        zp = os.path.join(self.tmp, 'helyi_optimalizalo.zip'); ell = os.path.join(REPO, 'eszkozok', 'ellenoriz_frissites.py')

        def csomag(nev, ver):                                 # a kiadási zip másolata más verziószámmal
            cel = os.path.join(self.tmp, nev)
            with zipfile.ZipFile(zp) as be, zipfile.ZipFile(cel, 'w', zipfile.ZIP_DEFLATED) as ki:
                for n in be.namelist(): ki.writestr(n, (ver + '\n').encode() if n.endswith('/VERZIO.txt') else be.read(n))
            return cel
        v9 = csomag('kiadas_v9.zip', 'v9.0.0'); allapot = {'kulcs': '', 'latta': []}

        class K(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                allapot['latta'].append((self.path, self.headers.get('Authorization')))
                if allapot['kulcs'] and self.headers.get('Authorization') != 'Bearer ' + allapot['kulcs']: self.send_response(404); self.end_headers(); return
                alap = f'http://127.0.0.1:{self.server.server_port}'
                if self.path.endswith('/releases/latest'):
                    b = json.dumps({'tag_name': 'v9.0.0', 'assets': [{'name': 'orarend-bongeszo-minta-v9.0.0.html', 'url': alap + '/x', 'browser_download_url': alap + '/x'},
                        {'name': 'helyi_optimalizalo-v9.0.0.zip', 'size': os.path.getsize(v9), 'url': alap + '/api-asset', 'browser_download_url': alap + '/nyilvanos.zip'}]}).encode()
                elif self.path in ('/nyilvanos.zip', '/api-asset'): b = bajt(v9)
                else: self.send_response(404); self.end_headers(); return
                self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), K); threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
        otthon = os.path.join(self.tmp, 'ures_otthon'); os.makedirs(otthon, exist_ok=True)      # a Letöltések mappa ne szóljon bele

        def fut(mappa, api=None, kulcs=''):
            env = dict(os.environ, ORAREND_FRISSITES_API=api or f'http://127.0.0.1:{srv.server_port}', ORAREND_NEM_NYIT='1', HOME=otthon, USERPROFILE=otthon, PYTHONUTF8='1', ORAREND_GITHUB_KULCS=kulcs)
            return subprocess.run([sys.executable, os.path.join(mappa, 'program', 'frissit.py')], capture_output=True, text=True, encoding='utf-8', env=env)

        def telepitett(nev):
            m = os.path.join(self.tmp, nev); shutil.copytree(self.pkg, m); py(ell, m, '--elotte'); return m

        # 1. nyilvános tárhely: kulcs nélkül letölt és telepít, az adatok érintetlenek
        m = telepitett('gh_nyilvanos'); r = fut(m)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('v0.0.1  ->  v9.0.0', r.stdout); py(ell, m, '--utana', v9)
        # 2. másodszorra nincs teendő, és nem készül újabb mentés
        r = fut(m); self.assertIn('Nincs teendő', r.stdout); self.assertEqual(len(os.listdir(os.path.join(m, 'elozo_verzio'))), 1)
        # 3. privát tárhely kulcs nélkül: érthető üzenet, semmi sem változik
        allapot['kulcs'] = 'titkos'; m = telepitett('gh_privat'); r = fut(m)
        self.assertNotEqual(r.returncode, 0); self.assertIn('nem nyilvános', r.stdout); self.assertIn('minden maradt, ahogy volt', r.stdout + r.stderr)
        self.assertEqual(bajt(m, 'VERZIO.txt').decode().strip(), 'v0.0.1')
        # 4. privát tárhely a beallitasok\github_kulcs.txt kulcsával
        with open(os.path.join(m, 'beallitasok', 'github_kulcs.txt'), 'w', encoding='utf-8') as f: f.write('titkos\n')
        allapot['latta'].clear(); r = fut(m)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('v0.0.1  ->  v9.0.0', r.stdout); py(ell, m, '--utana', v9)
        self.assertIn(('/api-asset', 'Bearer titkos'), allapot['latta'])
        self.assertTrue(os.path.exists(os.path.join(m, 'beallitasok', 'github_kulcs.txt')), 'a kulcsfájl a frissítés után is megvan')
        # 5. nincs hálózat: a megosztott mappában lévő újabb csomagból frissít, régebbire nem áll vissza
        m = telepitett('megosztott'); kozos = os.path.join(self.tmp, 'kozos mappa'); os.makedirs(kozos)
        with open(os.path.join(m, 'beallitasok', 'frissites_helye.txt'), 'w', encoding='utf-8') as f: f.write(kozos + '\n')
        holt = 'http://127.0.0.1:9'
        r = fut(m, holt); self.assertNotEqual(r.returncode, 0); self.assertIn('minden maradt, ahogy volt', r.stdout + r.stderr)
        shutil.copy(csomag('regi.zip', 'v0.0.1'), os.path.join(kozos, 'helyi_optimalizalo-v0.0.1.zip'))
        r = fut(m, holt); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('nem újabb', r.stdout)
        self.assertFalse(os.path.exists(os.path.join(m, 'elozo_verzio')))
        shutil.copy(v9, os.path.join(kozos, 'helyi_optimalizalo-v9.0.0.zip'))
        r = fut(m, holt); self.assertEqual(r.returncode, 0, r.stdout + r.stderr); self.assertIn('v0.0.1  ->  v9.0.0', r.stdout); py(ell, m, '--utana', v9)

    def test_5c_frissites_ertesites(self):
        """Verziók összehasonlítása, és az értesítő mondat: csak újabb kiadásnál szól, hálózat nélkül hallgat."""
        sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
        import frissit
        self.assertTrue(frissit.ujabb('v0.10.0', 'v0.9.9')); self.assertFalse(frissit.ujabb('v0.5.0', 'v0.5.0')); self.assertFalse(frissit.ujabb('v0.4.9', 'v0.5'))
        self.assertEqual(frissit.szam('fejlesztői'), ())
        m = os.path.join(self.tmp, 'ertesites'); os.makedirs(m)
        with open(os.path.join(m, 'VERZIO.txt'), 'w', encoding='utf-8') as f: f.write('v0.5.0\n')
        regi = dict(os.environ); self.addCleanup(lambda: (os.environ.clear(), os.environ.update(regi)))
        os.environ.pop('ORAREND_NEM_NYIT', None); os.environ['LOCALAPPDATA'] = os.path.join(self.tmp, 'appdata')
        eredeti = frissit.legujabb; self.addCleanup(setattr, frissit, 'legujabb', eredeti); hivas = []
        frissit.legujabb = lambda k='', timeout=3: (hivas.append(1), ('v0.6.0', 'x', 0))[1]
        u = frissit.ertesites(m); self.assertIn('v0.6.0', u); self.assertIn('frissit.bat', u)
        frissit.ertesites(m); self.assertEqual(len(hivas), 1, 'naponta egyszer kérdez')
        os.environ['LOCALAPPDATA'] = os.path.join(self.tmp, 'appdata2')
        def nincs(k='', timeout=3): raise frissit.Elerhetetlen('nincs net')
        frissit.legujabb = nincs; self.assertIsNone(frissit.ertesites(m))
        os.environ['LOCALAPPDATA'] = os.path.join(self.tmp, 'appdata3'); os.environ['ORAREND_NEM_NYIT'] = '1'
        frissit.legujabb = eredeti; self.assertIsNone(frissit.ertesites(m))


    def test_6_kibontas_nem_ir_felul_adatot(self):
        """A kiadási zip meglévő mappára bontva nem változtat felhasználói adatot; adatot tartalmazó zipet a csomagoló elutasít."""
        import zipfile
        sys.path.insert(0, os.path.join(REPO, 'eszkozok'))
        import csomag, ellenoriz_kibontas
        zp = os.path.join(self.tmp, 'helyi_optimalizalo.zip')
        self.assertIsNone(ellenoriz_kibontas.vizsgal(zp))
        with zipfile.ZipFile(zp) as z: nevek = z.namelist()
        self.assertFalse([n for n in nevek if n.endswith(('adatok/sessions.json', 'adatok/megoldas.json')) or n.endswith('helyi_optimalizalo/felev_adatok.xlsx')], nevek)
        for tiltott in ('adatok/sessions.json', 'adatok/megoldas.json', 'adatok/bea_occ.json', 'felev_adatok.xlsx', 'beallitasok/orarend-beallitasok.json', 'eredmeny/2027-01-10_1015/megoldas.json'):
            rossz = os.path.join(self.tmp, 'rossz.zip')
            with zipfile.ZipFile(rossz, 'w') as z: z.writestr('helyi_optimalizalo/program/run.py', '#'); z.writestr('helyi_optimalizalo/' + tiltott, 'x')
            with self.assertRaises(SystemExit, msg=tiltott): csomag.ellenoriz(rossz)
            self.assertIsNotNone(ellenoriz_kibontas.vizsgal(rossz), tiltott)

    def test_7_minta_futas_nem_nyul_az_adatokhoz(self):
        """A --minta futás a minta mappából dolgozik, az adatok mappát nem változtatja, és a felület jelzi a minta-adatot."""
        import build_html
        adat = {f: bajt(self.adat, f) for f in os.listdir(self.adat) if os.path.isfile(os.path.join(self.adat, f))}
        r = py(os.path.join(self.pkg, 'program', 'run.py'), '--minta', '--mod', 'teljes', '--perc', '0.15', '--nem-nyit')
        self.assertIn('MINTA-ADATOK', r.stdout)
        mf = sorted(glob.glob(os.path.join(self.pkg, 'eredmeny', 'MINTA_*')))
        self.assertTrue(mf, 'a minta-futás eredménye MINTA_ kezdetű mappába kerül')
        self.assertEqual(adat, {f: bajt(self.adat, f) for f in os.listdir(self.adat) if os.path.isfile(os.path.join(self.adat, f))}, 'az adatok mappa nem változhat')
        with open(os.path.join(mf[-1], 'orarend-bongeszo.html'), encoding='utf-8') as f: self.assertIn('"minta":true', f.read())
        # valódi (nem minta) adatkészletnél nincs jelzés
        P = jbe(mf[-1], 'sessions.json'); P['keszlet'] = '2027-01-10_101500'; vs = os.path.join(self.tmp, 'valodi_sessions.json'); vh = os.path.join(self.tmp, 'valodi.html')
        with open(vs, 'w', encoding='utf-8') as f: json.dump(P, f, ensure_ascii=False)
        build_html.build(vs, os.path.join(mf[-1], 'megoldas.json'), None, os.path.join(self.adat, 'template.html'), vh, 'helyi-teszt')
        with open(vh, encoding='utf-8') as f: self.assertIn('"minta":false', f.read())

    def test_5d_kezikonyv_a_csomagban(self):
        """A felhasználói kézikönyv PDF-ként benne van a csomagban és a zipben, és a frissítés lecseréli."""
        import zipfile
        import frissit
        pdf = bajt(self.pkg, 'KEZIKONYV.pdf')
        self.assertTrue(pdf.startswith(b'%PDF'), 'a KEZIKONYV.pdf nem PDF')
        self.assertGreater(pdf.count(b'/Type /Page') - pdf.count(b'/Type /Pages'), 10, 'a kézikönyv gyanúsan rövid')
        with zipfile.ZipFile(os.path.join(self.tmp, 'helyi_optimalizalo.zip')) as z: self.assertIn('helyi_optimalizalo/KEZIKONYV.pdf', z.namelist())
        self.assertTrue(frissit.cserelendo('KEZIKONYV.pdf'))
        for n in ('UJ_LEIRAS.pdf', 'orarend.bat', 'program/x.py', 'minta/a.json', 'adatok/template.html'): self.assertTrue(frissit.cserelendo(n), n)      # a gyökér új fájlja is megérkezik
        for n in ('felev_adatok.xlsx', 'hibanaplo.txt', 'orarend-beallitasok.json', 'adatok/sessions.json', 'beallitasok/kozzetetel.json', 'eredmeny/2030-01-01_1000/sol.json', ''): self.assertFalse(frissit.cserelendo(n), n)
        sys.path.insert(0, os.path.join(REPO, 'eszkozok'))
        import kezikonyv
        with open(kezikonyv.FORRAS, encoding='utf-8') as f: tombok = list(kezikonyv.tombok(f.read()))
        jel = kezikonyv.forras_verzio(); self.assertRegex(jel, r'^v\d+\.\d+\.\d+$', 'a kézikönyv első sorából hiányzik a kezikonyv-verzio jelzés')
        kezikonyv.ellenoriz_verzio(jel); kezikonyv.ellenoriz_verzio('fejlesztői')
        with self.assertRaises(SystemExit) as hiba: kezikonyv.ellenoriz_verzio('v99.0.0')      # kiadás nem készülhet el régi kézikönyvvel
        self.assertIn('kezikonyv-verzio: v99.0.0', str(hiba.exception))
        self.assertTrue(os.path.exists(os.path.join(REPO, 'kiadasok', jel + '.md')), 'a kézikönyv olyan kiadásra hivatkozik, amelynek nincs tesztlistája')
        for t in tombok:      # minden hivatkozott kép megvan, és a táblázatok sorai egyforma hosszúak
            if t[0] == 'kep': self.assertTrue(os.path.exists(os.path.join(os.path.dirname(kezikonyv.FORRAS), t[2])), t[2])
            if t[0] == 'tabla': self.assertEqual(len({len(r) for r in t[1]}), 1, t[1][0])
        self.assertEqual(kezikonyv.sorkozi('**a** `x\\y<z` & b'), '<b>a</b> <font color="%s">x\\<font size="1"> </font>y&lt;z</font> &amp; b' % kezikonyv.TURKIZ)

    def test_5e_regi_orarendfajl_uj_feluletet_kap(self):
        """Frissítés után a korábban készült órarendfájl a mostani felülettel nyílik meg; az adatai és a bélyege nem változnak."""
        import build_html
        sablon = os.path.join(self.pkg, 'adatok', 'template.html'); html = os.path.join(self.tmp, 'regi', 'orarend-bongeszo.html'); os.makedirs(os.path.dirname(html))
        with open(sablon, encoding='utf-8') as f: t = f.read()
        regi_adat = dict(dates=['2030-02-01', '2030-02-02'], slots=['08:00'], versions=dict(opt=[dict(c='X</script>1', d=0, t=0)], bea=[]), made='helyi-TESZT', size={'A 1': 5})      # régebbi kiadás fájlja: jelzés nélkül
        regi = t.replace('<title>', '<title>REGI-FELULET ', 1).replace('/*DATA*/', json.dumps(regi_adat, ensure_ascii=False).replace('</', '<\\/'))
        D = dict(tpl=build_html.lenyomat(t))
        with open(html, 'w', encoding='utf-8') as f: f.write(regi)
        self.assertTrue(build_html.felulet_frissit(html, sablon))
        with open(html, encoding='utf-8') as f: uj = f.read()
        U = json.loads(build_html.ADAT.search(uj).group(2))
        self.assertNotIn('REGI-FELULET', uj); self.assertEqual(U.pop('tpl'), D['tpl']); U.pop('ver'); self.assertEqual(U, regi_adat)
        self.assertEqual(bajt(os.path.dirname(html), 'orarend-bongeszo.elozo-felulet.html').decode('utf-8'), regi)
        self.assertFalse(build_html.felulet_frissit(html, sablon), 'másodszor már nincs mit cserélni')
        nem = os.path.join(self.tmp, 'regi', 'mas.html')
        with open(nem, 'w', encoding='utf-8') as f: f.write('<html>nem órarend</html>')
        self.assertFalse(build_html.felulet_frissit(nem, sablon)); self.assertEqual(bajt(nem), b'<html>nem \xc3\xb3rarend</html>')

    def test_8_nincs_betoltott_felev(self):
        """Frissen kibontott csomagban (nincs adatok/sessions.json) a futtatás érthető üzenettel áll meg, és semmit sem hoz létre az adatok mappában."""
        import zipfile
        uj = os.path.join(self.tmp, 'friss'); os.makedirs(uj)
        with zipfile.ZipFile(os.path.join(self.tmp, 'helyi_optimalizalo.zip')) as z: z.extractall(uj)
        pkg = os.path.join(uj, 'helyi_optimalizalo'); elotte = sorted(os.listdir(os.path.join(pkg, 'adatok')))
        r = py(os.path.join(pkg, 'program', 'run.py'), '--mod', 'teljes', '--nem-nyit', check=False)
        self.assertNotEqual(r.returncode, 0); self.assertIn('Még nincs betöltött félév', r.stdout + r.stderr); self.assertIn('minta_futtat.bat', r.stdout + r.stderr)
        self.assertEqual(elotte, sorted(os.listdir(os.path.join(pkg, 'adatok')))); self.assertEqual(elotte, ['template.html'])
        r = py(os.path.join(pkg, 'program', 'felev.py'), 'betolt', os.path.join(pkg, 'felev_adatok.xlsx'), check=False)
        self.assertEqual(r.returncode, 1); self.assertIn('felev_adatok_minta.xlsx', r.stdout)


if __name__ == '__main__':
    unittest.main(verbosity=2)
