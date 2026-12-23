"""A hallgatói HTML-órarend és az időpont nélküli (e-learning) tárgyak tesztjei, kizárólag kitalált adatokkal.

  python -m unittest discover -s tesztek -p "teszt_hallgatoi.py" -v

A közzétételi csomag képzésenként egy önálló HTML-t is készít (kozzetetel\\...\\hallgatoi); itt a beágyazott adatokat ellenőrizzük
(a megjelenítést a bongeszo/tesztek/hallgatoi.test.js). Az időpont nélküli tárgy a munkafüzet Tárgyak lapján "e-learning" formájú sor:
órarendi alkalmat nem kap, de a tárgylistákban szerepel, és a munkafüzet kiírása–visszaolvasása megőrzi.
"""
import datetime, json, os, re, shutil, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program')); sys.path.insert(0, os.path.join(REPO, 'minta')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kozzetesz as K  # noqa: E402
import felev as F  # noqa: E402
import general  # noqa: E402
import openpyxl  # noqa: E402
from teszt_kozzetetel import kis_orarend  # noqa: E402

TAV = dict(code='MINTA900', name='Önálló projektmunka', short='PROJEKT', teacher='Dr. Minta Aladár', mono='MA', cohs=['Minta BSc 4'], typ={'Minta BSc 4': 'KV'}, hours=18, form='e-learning')


def adat(html):
    m = re.search(r'const D = (\{.*?\});\nconst MON', html, re.S)
    return json.loads(m.group(1).replace('<\\/', '</'))


class HallgatoiHtml(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_hallg_'); cls.P, cls.S = kis_orarend(); cls.P['idopont_nelkul'] = [dict(TAV)]; cls.P['site'] = {'Minta BSc 4': 'Zalaegerszeg'}
        cls.B = K.beallitas(None, cls.P, cls.S); cls.B['kepzesek']['Minta BSc'] = 'Mintainformatikus BSc'; cls.B['het_megjegyzes']['2030-02-15'] = 'Szünet'
        cls.r = K.csomag(cls.P, cls.S, os.path.join(cls.tmp, 'ki'), cls.B, 'teszt')
        with open(os.path.join(cls.tmp, 'ki', 'hallgatoi', 'Minta_BSc_2029_30_2.html'), encoding='utf-8') as f: cls.html = f.read()
        cls.D = adat(cls.html)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_kepzesenkent_egy_onallo_fajl(self):
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, 'ki', 'hallgatoi'))), ['Minta_BSc_2029_30_2.html', 'Tanar_2029_30_2.html'])
        self.assertNotIn('/*DATA*/', self.html); self.assertNotIn('<!--LOGO-->', self.html); self.assertIn('data:image/png;base64,', self.html)
        self.assertNotRegex(self.html, r'<script[^>]+src=')        # nincs külső program: a fájl önmagában, internet nélkül is megnyílik

    def test_fejlec_es_evfolyamok(self):
        D = self.D; self.assertEqual((D['prog'], D['progName'], D['felev'], D['felevNev']), ('Minta BSc', 'Mintainformatikus BSc', '2029/30-2', '2029/30. tanév, tavaszi félév'))
        self.assertEqual(D['cohs'], [dict(id='Minta BSc 2', label='2. félév'), dict(id='Minta BSc 4', label='4. félév')])
        self.assertEqual(D['site'], {'Minta BSc 2': 'Veszprém', 'Minta BSc 4': 'Zalaegerszeg'}); self.assertFalse(D['minta'])
        self.assertEqual(D['allapotIso'], datetime.date.today().isoformat())
        T = adat(open(os.path.join(self.tmp, 'ki', 'hallgatoi', 'Tanar_2029_30_2.html'), encoding='utf-8').read())
        self.assertEqual(T['cohs'], [dict(id='Tanár BSc után', label='BSc után')])

    def test_hetek_a_kieso_hetvegevel(self):
        W = self.D['weeks']; self.assertEqual([(w['label'], w['tan'], w['note']) for w in W], [('Regisztrációs hét', True, ''), ('1. hét', True, ''), ('2. hét', False, 'Szünet'), ('3. hét', True, '')])
        self.assertEqual(W[0]['short'], 'Reg. hét'); self.assertEqual((W[2]['p'], W[2]['sz']), ('2030-02-15', '2030-02-16'))

    def test_alkalmak_a_lenyeges_adatokkal(self):
        S = self.D['S']; self.assertEqual(len(S), 4)                      # a másik képzés alkalma nincs benne
        zh = next(s for s in S if s['zh']); self.assertEqual({k: zh[k] for k in ('name', 'code', 'teacher', 'm', 'room', 'd', 't', 'len')},
                                                             dict(name='Programozás I.', code='MINTA101', teacher='Példa Borbála', m=1, room='A.2.A227–228', d=3, t=0, len=2))
        on = next(s for s in S if not s['m']); self.assertEqual(on['room'], '')
        kozos = next(s for s in S if s['code'] == 'MINTA102'); self.assertEqual(kozos['typ'], {'Minta BSc 2': 'K', 'Minta BSc 4': 'K'}); self.assertEqual(kozos['room'], 'I.4.415')

    def test_szaktajekoztatonak_nincs_kodja(self):
        P, S = kis_orarend(); S.append(dict(S[0], id=9, code='SZAKTAJ', name='Szaktájékoztató', short='SZAKTÁJ', taj=True, d=0, t=10, len=1))
        D = K.hallgatoi_adat('Minta BSc', ['Minta BSc 2', 'Minta BSc 4'], P, S, K.beallitas(None, P, S), datetime.date(2030, 1, 5))
        t = next(s for s in D['S'] if s['taj']); self.assertEqual((t['code'], t['name']), ('', 'Szaktájékoztató')); self.assertEqual(D['allapot'], '2030. 01. 05.')

    def test_idopont_nelkuli_targy(self):
        self.assertEqual(self.D['E'], [dict(name='Önálló projektmunka', code='MINTA900', teacher='Dr. Minta Aladár', form='e-learning', hours=18, typ={'Minta BSc 4': 'KV'})])
        ws = openpyxl.load_workbook(os.path.join(self.tmp, 'ki', 'Minta_BSc_2029_30_2.xlsx'))['Minta BSc 4. félév']
        sorok = [[ws.cell(r, c).value for c in range(2, 8)] for r in range(30, ws.max_row + 1)]
        self.assertIn(['PROJEKT', 'Önálló projektmunka', 'MINTA900', 'Dr. Minta Aladár', '18', 'e-learning'], sorok)        # az Excel (és a PDF) tárgylistájában is
        ws2 = openpyxl.load_workbook(os.path.join(self.tmp, 'ki', 'Minta_BSc_2029_30_2.xlsx'))['Minta BSc 2. félév']
        self.assertNotIn('PROJEKT', [ws2.cell(r, 2).value for r in range(30, ws2.max_row + 1)])                              # csak a saját évfolyamánál
        self.assertNotIn('Önálló projektmunka', '\n'.join(self.r['figyelmeztetesek']))                                       # ami a listában van, arra nem figyelmeztet
        self.assertIn('e-learning tárgy, alkalom nélkül (a tárgylistába kézzel pótolandó): Távtárgy', self.r['figyelmeztetesek'])   # a csak megjegyzésként ismertre igen

    def test_kiegeszites_a_felev_adataibol(self):
        """A böngészős mentésben nincs időpont nélküli tárgy és telephely: a félév adatkészletéből jön."""
        root = K.ROOT
        try:
            K.ROOT = self.tmp; os.makedirs(os.path.join(self.tmp, 'adatok'))
            with open(os.path.join(self.tmp, 'adatok', 'sessions.json'), 'w', encoding='utf-8') as f: json.dump(dict(idopont_nelkul=[TAV], site={'Minta BSc 4': 'Zalaegerszeg'}), f)
            P = K.kiegeszit(dict(dates=[], notes=[])); self.assertEqual(P['idopont_nelkul'], [TAV]); self.assertEqual(P['site'], {'Minta BSc 4': 'Zalaegerszeg'})
            K.ROOT = os.path.join(self.tmp, 'nincs'); self.assertEqual(K.kiegeszit(dict(dates=[]))['idopont_nelkul'], [])
        finally: K.ROOT = root


class Munkafuzet(unittest.TestCase):
    """Az e-learning sor a félévi munkafüzetben: kiírás, visszaolvasás, hibás kitöltés."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_hallg_'); cls.P0 = general.general(); cls.xl = os.path.join(cls.tmp, 'felev.xlsx')
        with open(os.path.join(cls.tmp, 's.json'), 'w', encoding='utf-8') as f: json.dump(cls.P0, f, ensure_ascii=False)
        F.sablon(os.path.join(cls.tmp, 's.json'), cls.xl)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_korbejar(self):
        P, err, _ = F.beolvas(self.xl); self.assertEqual(err, [])
        self.assertEqual(P['idopont_nelkul'], self.P0['idopont_nelkul']); self.assertEqual(len(P['idopont_nelkul']), 1)
        self.assertEqual(len(P['sessions']), len(self.P0['sessions']))                         # órarendi alkalom nem lesz belőle
        self.assertFalse(any(s['code'] == 'MINTA900' for s in P['sessions']))
        self.assertIn(['e-learning', 'Önálló projektmunka', self.P0['idopont_nelkul'][0]['teacher'], 'nincs időpont'], P['notes'])

    def test_hibas_oraszam(self):
        wb = openpyxl.load_workbook(self.xl); ws = wb['Tárgyak']
        r = next(r for r in range(2, ws.max_row + 1) if ws.cell(r, 7).value == 'e-learning'); ws.cell(r, 6).value = 'sok'
        rossz = os.path.join(self.tmp, 'rossz.xlsx'); wb.save(rossz); P, err, _ = F.beolvas(rossz)
        self.assertIsNone(P); self.assertTrue(any('e-learning tárgynál az órabontás' in e for e in err), err)
        ws.cell(r, 6).value = '6+6'; wb.save(rossz); P, err, _ = F.beolvas(rossz); self.assertEqual(P['idopont_nelkul'][0]['hours'], 12)      # összegként is megadható
        ws.cell(r, 6).value = None; wb.save(rossz); P, err, _ = F.beolvas(rossz)
        self.assertEqual(err, []); self.assertEqual(P['idopont_nelkul'][0]['hours'], 0)        # az óraszám elhagyható


if __name__ == '__main__':
    unittest.main()
