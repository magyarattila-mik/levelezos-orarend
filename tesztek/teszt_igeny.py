"""Az oktatói igénybekérés tesztjei a kitalált minta-adatkészlettel: űrlap készítése, válaszok ellenőrzése és betöltése a munkafüzetbe.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v
"""
import copy, glob, json, os, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import felev, igeny          # noqa: E402


def valasz(A, mono, mentve='2030-01-10T10:00:00.000Z'):
    """Szabályos válasz a munkafüzet mostani tartalmából (ahogy az űrlap alapállapotban mentené)."""
    cs = []
    for c in A['courses']:
        if c['mono'] != mono: continue
        b = c['blocks'] or [dict(len=min(6, c['total'] - 6 * i), zh=False) for i in range((c['total'] + 5) // 6)]
        cs.append(dict(key=c['key'], code=c['code'], name=c['name'], blocks=copy.deepcopy(b), fix=[None] * len(b), form=c['form'],
                       why='Kitalált indoklás a teszthez.' if c['form'] == 'személyes' else '', room=c['room'], day=c['lock'] or c['day'], co='', note=''))
    return dict(format=igeny.FORMAT, mono=mono, name=A['tea'][mono]['name'], saved=mentve, busy=list(A['tea'][mono]['busy']), courses=cs)


class Igeny(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='orarend_igeny_'); self.wb = os.path.join(self.tmp, 'felev_adatok.xlsx'); self.val = os.path.join(self.tmp, 'igenyek', 'valaszok')
        ses = os.path.join(self.tmp, 'sessions.json')
        subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), ses], check=True, capture_output=True)
        felev.sablon(ses, self.wb); os.makedirs(self.val)
        self.A, err, _ = igeny.olvas(self.wb); self.assertEqual(err, [])
        self.log = []

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def ir(self, V, nev=None):
        with open(os.path.join(self.val, nev or f"igeny_{V['mono']}.json"), 'w', encoding='utf-8') as f: json.dump(V, f, ensure_ascii=False)

    def gyujt(self, **kw):
        self.log = []; return igeny.begyujt(self.val, self.wb, log=self.log.append, **kw)

    def bajt(self):
        with open(self.wb, 'rb') as f: return f.read()

    def targy(self, szuro):
        return next(c for c in self.A['courses'] if szuro(c))

    def test_1_urlap(self):
        """Az űrlap elkészül; a személyre szóló változatban csak az adott oktató tárgyai vannak."""
        out = os.path.join(self.tmp, 'igenyek', 'kikuldes')
        self.assertEqual(igeny.urlap(self.wb, out, oktatonkent=True, hatarido='holnap', log=self.log.append), 0)
        with open(os.path.join(out, 'igenyurlap.html'), encoding='utf-8') as f: html = f.read()
        self.assertNotIn('/*URLAP*/null', html); self.assertIn('Dr. Minta Aladár', html); self.assertIn('"hatarido":"holnap"', html)
        D = igeny.urlap_adat(self.A, 'MA'); self.assertEqual([p['m'] for p in D['people']], ['MA'])
        self.assertTrue(all(c['key'].split('|')[1] == 'MA' for c in D['people'][0]['courses']))
        self.assertEqual(len(glob.glob(os.path.join(out, 'oktatonkent', 'igenyurlap_*.html'))), len(igeny.urlap_adat(self.A)['people']))

    def test_2_betoltes(self):
        """Érvényes válasz: az órabontás, a forma, a rögzített nap, a megjegyzés és az elfoglalt napok a munkafüzetbe kerülnek, mentéssel és jelentéssel."""
        A = self.A; c = self.targy(lambda c: c['total'] == 16 and not c['lock']); m = c['mono']; V = valasz(A, m)
        szo = [d for i, d in enumerate(A['dates']) if i % 2]; V['busy'] = [A['dates'][0], A['dates'][2]]
        v = next(x for x in V['courses'] if x['key'] == c['key'])
        v.update(blocks=[dict(len=8, zh=False), dict(len=8, zh=True)], fix=[None, szo[5]], form='online', why='', day='szombat', room='gépterem', note='Kitalált megjegyzés.', co=next(t for t in A['tea'] if t != m))
        self.ir(V); self.assertEqual(self.gyujt(), 0, self.log)
        B, err, _ = igeny.olvas(self.wb); self.assertEqual(err, []); d = next(x for x in B['courses'] if x['key'] == c['key'])
        self.assertEqual(d['blocks'], [dict(len=8, zh=False), dict(len=8, zh=True)]); self.assertEqual(d['fix'], [None, szo[5]])
        self.assertEqual((d['form'], d['day'], d['room'], d['note'], d['co']), ('online', 'szombat', 'gépterem', 'Kitalált megjegyzés.', v['co']))
        self.assertEqual(B['tea'][m]['busy'], sorted(V['busy']))
        P, e2, _ = felev.beolvas(self.wb); self.assertEqual(e2, [])          # a kész munkafüzet a betolt.bat számára is hibátlan
        s = [x for x in P['sessions'] if x['code'] == c['code'] and x['mono'] == m]
        self.assertEqual([(x['len'], x['zh'], x['fix'], x['mode']) for x in s], [(8, False, None, 0), (8, True, szo[5], 1)])       # a ZH személyes, a többi online
        self.assertEqual(len(glob.glob(os.path.join(self.tmp, 'igenyek', 'mentes', 'felev_adatok_*.xlsx'))), 1)
        self.assertEqual(len(glob.glob(os.path.join(self.tmp, 'igenyek', 'begyujtes_*.txt'))), 1)
        szoveg = '\n'.join(self.log); self.assertIn('Érvényes válasz: 1 /', szoveg); self.assertIn('MÉG NEM VÁLASZOLT', szoveg); self.assertIn('Kitalált megjegyzés.', szoveg)

    def test_3_szabalyok(self):
        """Minden bekérési szabály megsértése elutasítást ad, és a munkafüzet nem változik."""
        A = self.A; d = A['dates']
        def proba(mono, modosit, kell):
            V = valasz(A, mono); modosit(V); e = igeny.ellenoriz(V, A); self.assertTrue(any(kell in x for x in e), (kell, e)); return V
        sima = self.targy(lambda c: not c['lock'] and c['site'] == 'Veszprém'); m = sima['mono']; k = lambda V, c=sima: next(x for x in V['courses'] if x['key'] == c['key'])
        self.assertEqual(igeny.ellenoriz(valasz(A, m), A), [])
        rossz = proba(m, lambda V: V.update(busy=d[:4]), 'legfeljebb 3')
        proba(m, lambda V: k(V)['blocks'].append(dict(len=2, zh=False)) or k(V)['fix'].append(None), 'az alkalmak összege')
        proba(m, lambda V: k(V).update(blocks=[dict(len=13, zh=False)], fix=[None]), 'hibás órabontás')
        proba(m, lambda V: k(V).update(form='személyes', why='rövid'), 'indoklás nélkül')
        proba(m, lambda V: k(V).update(room='Z1'), 'telephely')
        proba(m, lambda V: k(V).update(co=m), 'együtt oktató')
        proba(m, lambda V: (V.update(busy=[d[2]]), k(V)['fix'].__setitem__(0, d[2])), 'elfoglalt nap')
        proba(m, lambda V: (k(V).update(day='szombat'), k(V)['fix'].__setitem__(0, d[2])), 'nem szombat')
        proba(m, lambda V: V['courses'].pop(), 'hiányzik a válaszból')
        tobb = self.targy(lambda c: not c['lock'] and c['blocks'] and len(c['blocks']) > 1); kk = lambda V: next(x for x in V['courses'] if x['key'] == tobb['key'])
        proba(tobb['mono'], lambda V: kk(V).update(day='bármelyik', fix=[d[6], d[4]] + [None] * (len(kk(V)['blocks']) - 2)), 'sorrendjében')
        kotott = self.targy(lambda c: c['lock'] == 'szombat')
        proba(kotott['mono'], lambda V: next(x for x in V['courses'] if x['key'] == kotott['key']).update(day='péntek'), 'a nap kötött')
        self.assertEqual(igeny.ellenoriz(dict(format='más'), A), ['nem ehhez a programhoz tartozó válaszfájl'])
        elotte = self.bajt(); self.ir(rossz)
        with open(os.path.join(self.val, 'szemet.json'), 'w') as f: f.write('{nem json')
        self.assertEqual(self.gyujt(), 2); self.assertEqual(elotte, self.bajt())
        self.assertIn('HIBÁS VÁLASZ', '\n'.join(self.log)); self.assertIn('KIHAGYVA', '\n'.join(self.log))

    def test_4_legutobbi_szamit(self):
        """Egy oktatótól több válasz: a legutóbb mentett kerül be. A --proba nem ír."""
        A = self.A; c = self.targy(lambda c: not c['lock']); m = c['mono']
        regi = valasz(A, m, '2030-01-10T10:00:00.000Z'); uj = valasz(A, m, '2030-01-12T08:00:00.000Z')
        next(x for x in regi['courses'] if x['key'] == c['key'])['note'] = 'régi'; next(x for x in uj['courses'] if x['key'] == c['key'])['note'] = 'új'
        self.ir(uj, 'a_ujabb.json'); self.ir(regi, 'b_regebbi.json')
        elotte = self.bajt(); self.assertEqual(self.gyujt(proba=True), 0); self.assertEqual(elotte, self.bajt())
        self.assertEqual(self.gyujt(), 0)
        B, _, _ = igeny.olvas(self.wb); self.assertEqual(next(x for x in B['courses'] if x['key'] == c['key'])['note'], 'új')

    def test_5_csak_oraszam(self):
        """Bekérés előtt elég az összóraszám (16): a bontást az oktató adja meg, a válasz után a munkafüzet betölthető."""
        from openpyxl import load_workbook
        c = self.targy(lambda c: c['total'] == 16 and not c['lock']); wb = load_workbook(self.wb); wb['Tárgyak'].cell(c['xrow'], igeny.COL['Órabontás'] + 1, 16); wb.save(self.wb)
        P, err, _ = felev.beolvas(self.wb); self.assertTrue(err)             # bontás nélkül még nem tölthető be
        A, err, _ = igeny.olvas(self.wb); self.assertEqual(err, []); d = next(x for x in A['courses'] if x['key'] == c['key'])
        self.assertIsNone(d['blocks']); self.assertEqual(d['total'], 16)
        self.ir(valasz(A, c['mono'])); self.assertEqual(igeny.begyujt(self.val, self.wb, log=self.log.append), 0)
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual([s['len'] for s in P['sessions'] if s['code'] == c['code'] and s['mono'] == c['mono']], [6, 6, 4])

    def test_6_telephely(self):
        """Telephely az adatmodellben: megmarad a munkafüzet körbejárásakor, a más telephelyű terem kérése hiba."""
        from openpyxl import load_workbook
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual(P['site']['Példa MSc 2'], 'Zalaegerszeg'); self.assertEqual(P['roomSite']['Z1'], 'Zalaegerszeg'); self.assertEqual(P['roomSite']['E1'], 'Veszprém')
        self.assertTrue(all(s['site'] == P['site'][s['cohs'][0]] for s in P['sessions']))
        z = self.targy(lambda c: c['site'] == 'Zalaegerszeg')
        self.assertEqual({r['n'] for r in self.A['rooms'] if r['s'] == 'Zalaegerszeg'}, {'Z1', 'ZG1'})
        wb = load_workbook(self.wb); wb['Tárgyak'].cell(z['xrow'], igeny.COL['Terem'] + 1, 'E1'); wb['Évfolyamok'].cell(2, 3, 'Sehol'); wb.save(self.wb)
        P, err, _ = felev.beolvas(self.wb); szoveg = '\n'.join(err)
        self.assertIn('telephelye Veszprém, az évfolyamé Zalaegerszeg', szoveg); self.assertIn('a telephely Veszprém, Zalaegerszeg, Nagykanizsa lehet', szoveg)


if __name__ == '__main__':
    unittest.main()
