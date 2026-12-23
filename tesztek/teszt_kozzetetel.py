"""A közzétételi csomag (optimalizalo/program/kozzetesz.py) tesztjei, kizárólag kitalált adatokkal.

  python -m unittest discover -s tesztek -p "teszt_kozzetetel.py" -v

Kézzel összerakott kis órarenden ellenőrzi az Excel-rács celláit, a forma-sort, a kieső hétvégét, a tárgylistát, a teremkódot,
a Neptun-listát, a figyelmeztetéseket és a PDF-et; majd a kiadási csomagban a kozzetesz.py teljes futását minta- és
(teszt-)félévadaton, a böngészős mentésből is, és azt, hogy a futás a félév adataihoz nem nyúl.
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import kozzetesz as K  # noqa: E402
import openpyxl  # noqa: E402

ENV = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', ORAREND_NEM_NYIT='1')
SLOTS = ['08:00', '08:45', '09:45', '10:30', '11:30', '12:15', '13:30', '14:15', '15:15', '16:00', '17:00', '17:45']


def kis_orarend():
    """Három tanítási hétvége, köztük egy kieső; két évfolyam egy képzésben, egy szám nélküli évfolyam."""
    D = ['2030-02-01', '2030-02-02', '2030-02-08', '2030-02-09', '2030-02-22', '2030-02-23']
    P = dict(keszlet='teszt', dates=D, slots=SLOTS, rooms=[['I415', 56, 'L'], ['A227', 40, 'P'], ['A228', 40, 'P'], ['A227+A228', 80, 'P'], ['E4', 10, 'L']], size={}, notes=[['e-learning', 'Távtárgy', '', '']],
             monoName={'MA': 'Dr. Minta Aladár', 'PB': 'Példa Borbála'})
    def a(i, code, name, short, mono, cohs, d, t, ln, m, room='', zh=False, size=20):
        return dict(id=i, code=code, name=name, short=short, mono=mono, teacher=P['monoName'][mono], cohs=cohs, typ={c: 'K' for c in cohs}, d=d, t=t, len=ln, m=m, room=room, zh=zh, size=size)
    S = [a(0, 'MINTA101', 'Programozás I.', 'PROG1', 'MA', ['Minta BSc 2'], 0, 2, 3, 0),
         a(1, 'MINTA101', 'Programozás I.', 'PROG1', 'PB', ['Minta BSc 2'], 3, 0, 2, 1, 'A227+A228', True, 60),
         a(2, 'MINTA102', 'Adatbázisok I.', 'ADATB1', 'PB', ['Minta BSc 2', 'Minta BSc 4'], 4, 6, 4, 1, 'I415'),
         a(3, 'MINTA103', 'Hálózatok I.', 'HÁL1', 'MA', ['Minta BSc 4'], 4, 8, 2, 1, 'E4', False, 25),      # KV-ütközés az ADATB1-gyel, kis terem
         a(4, 'MINTA104', 'Szakmódszertan', 'MÓD', 'MA', ['Tanár BSc után'], 1, 0, 2, 0, '', True)]            # online ZH: figyelmeztetés
    return P, S


class Segedek(unittest.TestCase):
    def test_teremkod(self):
        for r, k in [('I1', 'I.fsz.I1'), ('I415', 'I.4.415'), ('A227', 'A.2.A227'), ('A227+A228', 'A.2.A227–228'), ('A02', 'A.AL.A02'), ('A1', 'A.fsz.A1'), ('M3', 'M.fsz.M3'), ('PC0', 'PC0'), ('G1', 'G1')]:
            self.assertEqual(K.teremkod(r), k)
        self.assertEqual(K.teremkod('I103', {'I103': 'I.1.I103'}), 'I.1.I103')

    def test_kepzes_es_felev(self):
        self.assertEqual(K.kepzes('PI BSc 4'), ('PI BSc', 'PI BSc 4. félév'))
        self.assertEqual(K.kepzes('IT BSc után'), ('IT', 'IT BSc után'))
        self.assertEqual(K.felev_nev(['2027-02-05']), '2026/27-2'); self.assertEqual(K.felev_nev(['2026-09-04']), '2026/27-1'); self.assertEqual(K.felev_nev(['2030-02-01']), '2029/30-2')

    def test_hetek_a_kieso_hetvegevel(self):
        P, _ = kis_orarend(); H = K.hetek(P['dates'])
        self.assertEqual([h[2] for h in H], [True, True, False, True]); self.assertEqual(H[2][:2], ('2030-02-15', '2030-02-16'))

    def test_bongeszos_mentes_atalakitasa(self):
        X = dict(tipus='orarend-kozzetetel', made='helyi-x', minta=True, dates=['2030-02-01', '2030-02-02'], slots=SLOTS, rooms=[], size={}, teachers={'MA': 'Dr. Minta Aladár'}, notes=[],
                 sessions=[dict(c='MINTA101', n='Programozás I.', s='PROG1', o='MA', h=['Minta BSc 2'], y={'Minta BSc 2': 'K'}, d=1, t=3, l=2, m=1, r='E1', z=1, sz=12)])
        P, S = K.bongeszobol(X)
        self.assertEqual(P['keszlet'], 'minta')
        self.assertEqual({k: S[0][k] for k in ('code', 'teacher', 'd', 't', 'len', 'm', 'room', 'zh')}, dict(code='MINTA101', teacher='Dr. Minta Aladár', d=1, t=3, len=2, m=1, room='E1', zh=True))


class KisOrarend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_kozz_'); cls.P, cls.S = kis_orarend()
        cls.B = K.beallitas(os.path.join(cls.tmp, 'beallitasok', 'kozzetetel.json'), cls.P, cls.S)
        cls.B['kepzesek']['Minta BSc'] = 'Mintainformatikus BSc'; cls.B['het_megjegyzes']['2030-02-15'] = 'Szünet'
        cls.r = K.csomag(cls.P, cls.S, os.path.join(cls.tmp, 'ki'), cls.B, 'teszt')
        cls.wb = openpyxl.load_workbook(os.path.join(cls.tmp, 'ki', 'Minta_BSc_2029_30_2.xlsx'))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_beallitasfajl_letrejon_az_alapertekekkel(self):
        with open(os.path.join(self.tmp, 'beallitasok', 'kozzetetel.json'), encoding='utf-8') as f: B = json.load(f)
        self.assertEqual(B['felev'], '2029/30-2'); self.assertEqual(sorted(B['kepzesek']), ['Minta BSc', 'Tanár']); self.assertIn('2030-02-15', B['het_megjegyzes'])

    def test_fajlok(self):
        self.assertEqual([f for f in self.r['fajlok'] if not f.startswith('pdf/')], ['Minta_BSc_2029_30_2.xlsx', 'Tanar_2029_30_2.xlsx', 'oktatok_orarendje.xlsx', 'neptun_rogzites.xlsx',
                                                                             'hallgatoi/Minta_BSc_2029_30_2.html', 'hallgatoi/Tanar_2029_30_2.html'])
        self.assertTrue(os.path.exists(os.path.join(self.tmp, 'ki', 'OSSZEFOGLALO.txt')))

    def test_racs_forma_es_kieso_hetvege(self):
        self.assertEqual(self.wb.sheetnames, ['Minta BSc 2. félév', 'Minta BSc 4. félév']); ws = self.wb['Minta BSc 2. félév']
        self.assertEqual(ws['B1'].value, 'Mintainformatikus BSc 2. félév')
        self.assertEqual([ws.cell(2, c).value for c in range(2, 7)], ['Időpont', 'Regisztrációs hét', '1. hét', '2. hét - Szünet', '3. hét'])
        self.assertEqual([ws.cell(3, c).value for c in range(3, 7)], ['2030.02.01', '2030.02.08', '2030.02.15', '2030.02.22'])
        self.assertEqual(ws['B5'].value, '08:00 - 08:45'); self.assertEqual(ws['B20'].value, '08:00 - 08:45'); self.assertEqual(ws['C18'].value, '2030.02.02')
        # péntek, 1. hétvége, 3–5. sáv: online alkalom, terem nélkül
        self.assertEqual([ws.cell(r, 3).value for r in range(5, 11)], [None, None, 'PROG1 [MA]', 'PROG1 [MA]', 'PROG1 [MA]', None]); self.assertEqual(ws['C4'].value, 'online')
        # szombat, 2. hétvége: személyes ZH az összenyitott teremben; a szombati blokknak is van forma-sora
        self.assertEqual(ws['D20'].value, 'PROG1 [PB] – ZH\nA.2.A227–228'); self.assertEqual(ws['D21'].value, ws['D20'].value); self.assertEqual(ws['D19'].value, 'személyes')
        self.assertEqual(ws['F11'].value, 'ADATB1 [PB]\nI.4.415'); self.assertEqual(ws['F4'].value, 'személyes')
        self.assertEqual(ws['D20'].fill.fgColor.rgb, ws['C7'].fill.fgColor.rgb)          # egy tárgy egy szín
        self.assertNotEqual(ws['F11'].fill.fgColor.rgb, ws['C7'].fill.fgColor.rgb)
        egyesitett = {str(m) for m in ws.merged_cells.ranges}
        self.assertIn('E5:E16', egyesitett); self.assertIn('E20:E31', egyesitett); self.assertIsNone(ws['E5'].value)      # a kieső hétvége oszlopa üres, egyesített
        self.assertEqual(ws.page_setup.orientation, 'landscape'); self.assertTrue(ws.sheet_properties.pageSetUpPr.fitToPage)

    def test_targylista(self):
        ws = self.wb['Minta BSc 2. félév']; fej = next(r for r in range(30, 40) if ws.cell(r, 2).value == 'Rövid')
        sorok = {ws.cell(r, 2).value: [ws.cell(r, c).value for c in range(2, 8)] for r in range(fej + 1, fej + 3)}
        self.assertEqual(sorok['PROG1'], ['PROG1', 'Programozás I.', 'MINTA101', 'Dr. Minta Aladár\nPélda Borbála', '3 + 2', 'online, A.2.A227–228'])
        self.assertEqual(sorok['ADATB1'][3:], ['Példa Borbála', '4', 'I.4.415'])

    def test_oktatoi_orarend(self):
        wb = openpyxl.load_workbook(os.path.join(self.tmp, 'ki', 'oktatok_orarendje.xlsx')); self.assertEqual(wb.sheetnames, ['MA', 'PB'])
        ws = wb['PB']; self.assertEqual(ws['B1'].value, 'Példa Borbála'); self.assertEqual(ws['F11'].value, 'ADATB1 [PB]\nMinta BSc 2, Minta BSc 4\nI.4.415')

    def test_oktatoi_naptarfajlok(self):
        self.assertEqual(self.r['naptarak'], ['Dr_Minta_Aladar.ics', 'Pelda_Borbala.ics'])
        with open(os.path.join(self.tmp, 'ki', 'oktatoi_naptarak', 'Pelda_Borbala.ics'), 'rb') as f: nyers = f.read()
        t = nyers.decode('utf-8'); sorok = t.split('\r\n')
        self.assertEqual((sorok[0], sorok[-2], sorok[-1]), ('BEGIN:VCALENDAR', 'END:VCALENDAR', '')); self.assertNotIn('\n', t.replace('\r\n', ''))
        self.assertLessEqual(max(len(s.encode('utf-8')) for s in sorok), 75)
        egybe = t.replace('\r\n ', '')      # a tördelt sorok visszaillesztve
        self.assertEqual(egybe.count('BEGIN:VEVENT'), 2); self.assertIn('BEGIN:VTIMEZONE', egybe)
        self.assertIn('DTSTART;TZID=Europe/Budapest:20300209T080000', egybe); self.assertIn('DTEND;TZID=Europe/Budapest:20300209T093000', egybe)      # 2 tanóra 8:00-tól
        self.assertIn('SUMMARY:Programozás I. (ZH)', egybe); self.assertIn('LOCATION:A227+A228', egybe)
        self.assertIn('DESCRIPTION:Évfolyamok: Minta BSc 2\\, Minta BSc 4\\nTárgykód: MINTA102', egybe)
        uid = [s for s in egybe.split('\r\n') if s.startswith('UID:')]; self.assertEqual(len(set(uid)), 2)
        self.assertEqual(uid[0], 'UID:2030_02_01_MINTA101_PB_Minta_BSc_2_1@levelezos-orarend')
        with open(os.path.join(self.tmp, 'ki', 'oktatoi_naptarak', 'Dr_Minta_Aladar.ics'), encoding='utf-8') as f: self.assertIn('LOCATION:online (Teams)', f.read())
        with open(os.path.join(self.tmp, 'ki', 'OSSZEFOGLALO.txt'), encoding='utf-8-sig') as f: self.assertIn('oktatoi_naptarak', f.read())

    def test_neptun_lista(self):
        wb = openpyxl.load_workbook(os.path.join(self.tmp, 'ki', 'neptun_rogzites.xlsx')); ws = wb['Kurzusonként']; rows = list(ws.iter_rows(values_only=True))
        self.assertEqual(len(rows), 1 + len(self.S)); self.assertEqual(rows[0][:5], ('Tárgykód', 'Tárgynév', 'Oktató', 'Évfolyamok', 'Dátum'))
        zh = next(r for r in rows if r[0] == 'MINTA101' and r[11] == 'ZH')
        self.assertEqual(zh[2:11], ('Példa Borbála', 'Minta BSc 2', '2030.02.09', 'szombat', '08:00', '09:30', 2, 'személyes', 'A.2.A227–228'))
        self.assertEqual(next(r for r in rows if r[0] == 'MINTA101' and r[11] != 'ZH')[5:11], ('péntek', '09:45', '12:15', 3, 'online', 'online'))
        o = list(wb['Összesítő'].iter_rows(values_only=True)); self.assertEqual(len(o), 1 + 5)      # kurzus = tárgy + oktató
        self.assertIn('02.22. P 13:30–16:45 I.4.415', next(r for r in o if r[0] == 'MINTA102')[8])

    def test_figyelmeztetesek(self):
        w = '\n'.join(self.r['figyelmeztetesek'])
        for kell in ('átfedés: Mintainformatikus BSc 4. félév', 'online ZH: Szakmódszertan', 'létszám > terem: Hálózatok I. – 25 fő, E4 (10 fő)', 'e-learning tárgy, alkalom nélkül', ): self.assertIn(kell, w)
        self.assertNotIn('kevert nap', w)
        self.assertNotIn('Programozás I. – 60 fő', w)      # az összenyitott terembe (80 fő) belefér

    @unittest.skipIf(K.pdf_kesz(), 'nincs reportlab vagy ékezetes betűkészlet: ' + str(K.pdf_kesz()))
    def test_pdf_laponkent_egy_oldal(self):
        def oldal(f):
            with open(os.path.join(self.tmp, 'ki', 'pdf', f), 'rb') as fh: return len(re.findall(rb'/Type\s*/Page\b', fh.read()))
        self.assertEqual(oldal('Minta_BSc_2029_30_2.pdf'), 2); self.assertEqual(oldal('Tanar_2029_30_2.pdf'), 1); self.assertEqual(oldal('oktatok_orarendje.pdf'), 2)
        self.assertIsNone(self.r['pdf_hiany'])


class Csomagban(unittest.TestCase):
    """A kiadási csomag példányában: kozzetesz.py minta-adaton, betöltött (teszt-)féléven és böngészős mentésből."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='orarend_kozz_')
        subprocess.run([sys.executable, os.path.join(REPO, 'eszkozok', 'csomag.py'), '--perc', '0.2', '--teszt-adat', '--ki', cls.tmp], check=True, capture_output=True, env=ENV)
        cls.pkg = os.path.join(cls.tmp, 'helyi_optimalizalo')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def fut(self, *args, check=True):
        r = subprocess.run([sys.executable, os.path.join(self.pkg, 'program', 'kozzetesz.py'), '--nem-nyit', *args], capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV)
        if check and r.returncode: raise AssertionError(r.stdout[-2000:] + r.stderr[-2000:])
        return r

    def lenyomat(self):
        out = {}
        for d in ('adatok', 'minta'):
            for p in glob.glob(os.path.join(self.pkg, d, '**', '*'), recursive=True):
                if os.path.isfile(p):
                    with open(p, 'rb') as f: out[p] = hashlib.sha256(f.read()).hexdigest()
        return out

    def test_1_minta(self):
        elotte = self.lenyomat(); r = self.fut('--minta'); self.assertIn('MINTA-ADATOK', r.stdout)
        ki = glob.glob(os.path.join(self.pkg, 'kozzetetel', 'MINTA_*')); self.assertEqual(len(ki), 1)
        nevek = sorted(os.listdir(ki[0])); self.assertIn('Minta_BSc_2029_30_2.xlsx', nevek); self.assertIn('Pelda_MSc_2029_30_2.xlsx', nevek); self.assertIn('neptun_rogzites.xlsx', nevek)
        ws = openpyxl.load_workbook(os.path.join(ki[0], 'Minta_BSc_2029_30_2.xlsx')).worksheets[0]; self.assertTrue(ws['B1'].value.startswith('MINTA – '))
        with open(os.path.join(ki[0], 'OSSZEFOGLALO.txt'), encoding='utf-8-sig') as f: self.assertTrue(f.read().startswith('MINTA-ADATOK'))
        self.assertEqual(self.lenyomat(), elotte)                                                   # a félév adataihoz és a mintához nem nyúl
        self.assertFalse(os.path.exists(os.path.join(self.pkg, 'beallitasok', 'kozzetetel.json')))  # minta-futás nem ír beállítást
        if not K.pdf_kesz(): self.assertEqual(len(glob.glob(os.path.join(ki[0], 'pdf', '*.pdf'))), len([n for n in nevek if n.endswith('.xlsx')]) - 1)

    def test_2_nincs_mibol(self):
        ures = os.path.join(self.tmp, 'ures'); os.makedirs(os.path.join(ures, 'program')); [shutil.copy(os.path.join(self.pkg, 'program', f), os.path.join(ures, 'program')) for f in ('kozzetesz.py', 'hiba.py')]
        r = subprocess.run([sys.executable, os.path.join(ures, 'program', 'kozzetesz.py'), '--nem-nyit'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(ENV, HOME=ures, USERPROFILE=ures))
        self.assertNotEqual(r.returncode, 0); self.assertIn('Nincs miből közzétenni', r.stderr); self.assertFalse(os.path.exists(os.path.join(ures, 'kozzetetel')))

    def test_3_bongeszos_mentesbol_es_sajat_feliratokkal(self):
        with open(os.path.join(self.pkg, 'minta', 'sessions.json'), encoding='utf-8') as f: P = json.load(f)
        with open(os.path.join(self.pkg, 'minta', 'megoldas.json'), encoding='utf-8') as f: S = json.load(f)
        X = dict(tipus='orarend-kozzetetel', made='helyi-2030-01-10_1015', minta=False, mentve='2030-01-10T10:15:00Z', dates=P['dates'], slots=P['slots'], rooms=P['rooms'], size=P['size'], teachers=P['monoName'], notes=[],
                 sessions=[dict(c=s['code'], n=s['name'], s=s['short'], o=s['mono'], h=s['cohs'], y=s['typ'], d=s['d'], t=s['t'], l=s['len'], m=s['m'], r=s['room'], z=int(s['zh']), sz=s['size']) for s in S])
        with open(os.path.join(self.pkg, 'beallitasok', 'orarend-kozzetetel.json'), 'w', encoding='utf-8') as f: json.dump(X, f, ensure_ascii=False)
        r = self.fut(); self.assertIn('a böngészőből mentett állapot', r.stdout)
        bp = os.path.join(self.pkg, 'beallitasok', 'kozzetetel.json'); self.assertTrue(os.path.exists(bp))
        with open(bp, encoding='utf-8') as f: B = json.load(f)
        B['kepzesek']['Minta BSc'] = 'Mintainformatikus BSc'
        with open(bp, 'w', encoding='utf-8') as f: json.dump(B, f, ensure_ascii=False)
        ki = os.path.join(self.tmp, 'sajat'); self.fut('--ki', ki)
        ws = openpyxl.load_workbook(os.path.join(ki, 'Minta_BSc_2029_30_2.xlsx')).worksheets[0]; self.assertEqual(ws['B1'].value, 'Mintainformatikus BSc 2. félév')
        with open(bp, encoding='utf-8') as f: self.assertEqual(json.load(f)['kepzesek']['Minta BSc'], 'Mintainformatikus BSc')      # a saját felirat megmarad
        r = self.fut('--forras', os.path.join(self.pkg, 'minta', 'sessions.json'), check=False); self.assertIn('nem a böngészőből mentett', r.stderr)


if __name__ == '__main__':
    unittest.main()
