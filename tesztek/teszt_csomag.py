"""A helyi optimalizáló csomag tesztjei a kitalált minta-adatkészlettel.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v

Egy ideiglenes mappában összeállítja a csomagot (eszkozok/csomag.py --perc 0 --teszt-adat), majd végigjárja:
munkafüzet körbejárása, hibás munkafüzet elutasítása, teljes optimalizálás, újratervezés eseti korlátozással, frissítés,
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
