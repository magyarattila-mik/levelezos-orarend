"""A kurzusok létszámkeretének tesztjei a kitalált minta-adatkészlettel.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v

A Tárgyak lap „Létszámkeret” oszlopa a meghirdetett kurzus maximális létszáma. Ha kisebb az évfolyamok együttes létszámánál,
a tárgy létszáma (amellyel a teremválasztás és a férőhely-ellenőrzés számol) a keret; egyébként marad az évfolyamokból becsült érték.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from openpyxl import load_workbook

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import felev          # noqa: E402

T = {h: i + 1 for i, (h, _) in enumerate(felev.HEAD['Tárgyak'])}          # a Tárgyak lap oszlopai (1-től)
KERET = T['Létszámkeret']


class Letszamkeret(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='orarend_keret_'); self.wb = os.path.join(self.tmp, 'felev_adatok.xlsx'); self.ses = os.path.join(self.tmp, 'sessions.json')
        subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), self.ses], check=True, capture_output=True)
        felev.sablon(self.ses, self.wb)
        self.P0, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def sor(self, szuro):
        """Az első tárgysor (Excel-sorszám, alkalmai), amelyre a szűrő igaz; a szűrő a sor első alkalmát és az évfolyamok teljes létszámát kapja."""
        for r in sorted({s['row'] for s in self.P0['sessions'] if not s.get('taj')}):
            v = [s for s in self.P0['sessions'] if s['row'] == r]
            if szuro(v[0], sum(self.P0['size'][c] for c in v[0]['cohs'])): return r + 2, v
        self.fail('nincs ilyen tárgysor a mintában')

    def beir(self, sor, ertek, lap='Tárgyak', oszlop=KERET):
        wb = load_workbook(self.wb); wb[lap].cell(sor, oszlop, ertek); wb.save(self.wb)

    def meret(self, v):
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        return {s['size'] for s in P['sessions'] if s['row'] == v[0]['row']}, P

    def test_1_szabaly(self):
        self.assertEqual(felev.letszam(40, 40, 25), 25)       # kötelező tárgy, szűkebb keret
        self.assertEqual(felev.letszam(30, 60, 45), 45)       # választható: a becslés a fél évfolyam, de 45 főt hirdettek meg
        self.assertEqual(felev.letszam(30, 60, 20), 20)
        self.assertEqual(felev.letszam(30, 60, 999), 30)      # „korlátlan” keret: marad a becslés
        self.assertEqual(felev.letszam(40, 40, 40), 40)
        self.assertEqual(felev.letszam(40, 40, None), 40)

    def test_2_ures_oszlop_es_regi_munkafuzet(self):
        """Keret nélkül semmi sem változik; a régi (oszlop nélküli) munkafüzet ugyanúgy beolvasható."""
        with open(self.ses, encoding='utf-8') as f: S0 = json.load(f)['sessions']
        self.assertEqual([s['size'] for s in self.P0['sessions']], [s['size'] for s in S0])
        wb = load_workbook(self.wb); ws = wb['Tárgyak']; self.assertEqual(ws.cell(1, KERET).value, 'Létszámkeret')
        ws.delete_cols(KERET, ws.max_column - KERET + 1); wb.save(self.wb)
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual([s['size'] for s in P['sessions']], [s['size'] for s in S0])

    def test_3_keret_adja_a_letszamot(self):
        r, v = self.sor(lambda s, teljes: s['size'] > 12)
        self.beir(r, 12); m, P = self.meret(v); self.assertEqual(m, {12})
        self.assertTrue(all(s['keret'] == 12 for s in P['sessions'] if s['row'] == v[0]['row']))
        self.beir(r, 999); m, _ = self.meret(v); self.assertEqual(m, {v[0]['size']})

    def test_4_valaszthato_targy(self):
        """Választható tárgynál a keret a fél évfolyamos becslésnél nagyobb is lehet."""
        r, v = self.sor(lambda s, teljes: set(s['typ'].values()) == {'KV'} and teljes - s['size'] >= 2)
        teljes = sum(self.P0['size'][c] for c in v[0]['cohs'])
        self.beir(r, teljes - 1); m, _ = self.meret(v); self.assertEqual(m, {teljes - 1})

    def test_5_korbejaras(self):
        """A munkafüzet újraírása (sablon) megőrzi a keretet."""
        r, v = self.sor(lambda s, teljes: s['size'] > 12)
        self.beir(r, 12); _, P = self.meret(v)
        with open(self.ses, 'w', encoding='utf-8') as f: json.dump(P, f, ensure_ascii=False)
        uj = os.path.join(self.tmp, 'ujra.xlsx'); felev.sablon(self.ses, uj)
        ws = load_workbook(uj)['Tárgyak']
        self.assertEqual([x for x in (ws.cell(i, KERET).value for i in range(2, ws.max_row + 1)) if x], [12])
        Q, err, _ = felev.beolvas(uj); self.assertEqual(err, [])
        self.assertEqual([s['size'] for s in Q['sessions']], [s['size'] for s in P['sessions']])

    def test_6_hibas_ertek(self):
        r, v = self.sor(lambda s, teljes: True)
        for rossz in ('sok', 0, -5):
            self.beir(r, rossz); P, err, _ = felev.beolvas(self.wb)
            self.assertIsNone(P); self.assertEqual(len(err), 1); self.assertIn('létszámkeret', err[0])

    def test_7_gepterem(self):
        """A gépteremnél nagyobb évfolyam tárgya online-ra állna; ha a kurzus kerete belefér, marad a gépteremben."""
        r, v = self.sor(lambda s, teljes: s['need'] == 'P' and s['mode'] is None and len(s['cohs']) == 1 and s['typ'][s['cohs'][0]] == 'K' and s.get('site', 'Veszprém') == 'Veszprém')
        wb = load_workbook(self.wb); ws = wb['Évfolyamok']
        for i in range(2, ws.max_row + 1):
            if ws.cell(i, 1).value == v[0]['cohs'][0]: ws.cell(i, 2, 500)
        wb.save(self.wb)
        nev = v[0]['name']; jegyz = lambda P: [n for n in P['notes'] if n[1] == nev]
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual([n[0] for n in jegyz(P)], ['létszám > gépterem'])
        self.assertTrue(all(s['mode'] == 0 for s in P['sessions'] if s['row'] == v[0]['row'] and not s['zh']))
        self.beir(r, 15); P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual(jegyz(P), [])
        self.assertTrue(all(s['mode'] is None and s['size'] == 15 for s in P['sessions'] if s['row'] == v[0]['row'] and not s['zh']))


if __name__ == '__main__':
    unittest.main()
