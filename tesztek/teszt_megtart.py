"""A munkafüzet kis változása után a kész órarend megmarad: csak az új és a megváltozott alkalmak kapnak helyet.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v
"""
import glob, json, os, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', ORAREND_NEM_NYIT='1')


def py(*a, check=True):
    r = subprocess.run([sys.executable, *a], capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
    if check and r.returncode: raise AssertionError(r.stdout[-1500:] + r.stderr[-1500:])
    return r


class Megtart(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_megtart_')
        py(os.path.join(REPO, 'eszkozok', 'csomag.py'), '--perc', '0.2', '--teszt-adat', '--ki', cls.tmp); cls.alap = os.path.join(cls.tmp, 'helyi_optimalizalo')

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        self.pkg = os.path.join(self.tmp, 'p_' + self._testMethodName); shutil.copytree(self.alap, self.pkg)
        self.wbp = os.path.join(self.pkg, 'felev_adatok.xlsx'); self.adat = os.path.join(self.pkg, 'adatok')
        self.P0 = json.load(open(os.path.join(self.adat, 'sessions.json'), encoding='utf-8')); self.M0 = json.load(open(os.path.join(self.adat, 'megoldas.json'), encoding='utf-8'))

    def betolt(self): return py(os.path.join(self.pkg, 'program', 'felev.py'), 'betolt', self.wbp, '--igen', check=False)

    def test_1_kis_valtozas_megtartja_az_orarendet(self):
        from openpyxl import load_workbook
        wb = load_workbook(self.wbp); s = self.M0[10]; nap = self.P0['dates'][s['d']]; mono = s['mono']
        for r in wb['Oktatók'].iter_rows(min_row=2):      # az oktató épp arra a napra kér tiltást, amelyen most órája van
            if r[0].value == mono: r[2].value = ((r[2].value + ', ') if r[2].value else '') + nap
        t = wb['Tárgyak']; uj = t.max_row + 1      # egy új tárgy két alkalommal
        for j, c in enumerate(t[2]): t.cell(uj, j + 1, c.value)
        t.cell(uj, 1, 'UJ999'); t.cell(uj, 2, 'Új tárgy'); t.cell(uj, 3, 'UJ'); t.cell(uj, 6, '4+4'); wb.save(self.wbp)
        r = self.betolt(); self.assertEqual(r.returncode, 4, r.stdout[-800:] + r.stderr[-800:]); self.assertIn('A kész órarend megmaradt', r.stdout)
        P = json.load(open(os.path.join(self.adat, 'sessions.json'), encoding='utf-8')); M = json.load(open(os.path.join(self.adat, 'megoldas.json'), encoding='utf-8'))
        self.assertEqual(len(P['sessions']), len(self.P0['sessions']) + 2); self.assertEqual(len(M), len(self.M0))      # a két új alkalomnak még nincs helye
        regi = {(m['code'], m['mono'], m['k'], m['len']): (m['d'], m['t'], m['m']) for m in self.M0 if not m.get('taj')}
        for m in M:
            self.assertEqual({k: P['sessions'][m['id']][k] for k in ('code', 'mono', 'k', 'len')}, {k: m[k] for k in ('code', 'mono', 'k', 'len')})
            if not m.get('taj'): self.assertEqual((m['d'], m['t'], m['m']), regi[m['code'], m['mono'], m['k'], m['len']])
        self.assertTrue(glob.glob(os.path.join(self.adat, 'archiv', '*', 'megoldas.json')))      # a korábbi állapot archiválva
        # a következő futás csak annyit mozdít, amennyit kell
        py(os.path.join(self.pkg, 'program', 'run.py'), '--mod', 'ujraterv', '--perc', '0.4', '--nem-nyit')
        ki = max(glob.glob(os.path.join(self.pkg, 'eredmeny', '2*')), key=os.path.getmtime)
        Z = json.load(open(os.path.join(ki, 'osszegzes.json'), encoding='utf-8')); self.assertEqual(Z['hibak'], [])
        V = json.load(open(os.path.join(ki, 'megoldas.json'), encoding='utf-8')); self.assertEqual(len(V), len(P['sessions']))
        mozdult = sum(1 for v in V if (v['code'], v['mono'], v['k'], v['len']) in regi and regi[v['code'], v['mono'], v['k'], v['len']][:2] != (v['d'], v['t']))
        self.assertLessEqual(mozdult, 12, 'a kész órarend nagy része a helyén kell maradjon')
        self.assertFalse([v for v in V if v['mono'] == mono and P['dates'][v['d']] == nap], 'a tiltott napra nem maradhat óra')

    def test_2_nagy_valtozas_uj_orarend(self):
        from openpyxl import load_workbook
        wb = load_workbook(self.wbp); t = wb['Tárgyak']      # a tárgyak nagy része más órabontást kap: ez már új félév
        for r in range(2, t.max_row + 1):
            if t.cell(r, 6).value and r % 5: t.cell(r, 6, '3+3+3')
        wb.save(self.wbp)
        r = self.betolt(); self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr[-800:])
        self.assertFalse(os.path.exists(os.path.join(self.adat, 'megoldas.json'))); self.assertTrue(glob.glob(os.path.join(self.adat, 'archiv', '*', 'megoldas.json')))


if __name__ == '__main__':
    unittest.main()
