"""A szaktájékoztató tesztjei a kitalált minta-adatkészlettel.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v

Az Évfolyamok lap „Szaktájékoztató” jelöléséből és a „Szakfelelős (monogram)” oszlopból a betöltés 1 tanórás alkalmat készít;
az optimalizáló csak az első hétvégére teheti; a Neptun-listába nem kerül be; a szakfelelős az igényűrlapon a formáját adhatja meg.
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from openpyxl import load_workbook

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import felev, igeny, kozzetesz, solve          # noqa: E402


class Szaktaj(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='orarend_taj_'); self.wb = os.path.join(self.tmp, 'felev_adatok.xlsx'); self.ses = os.path.join(self.tmp, 'sessions.json')
        subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), self.ses], check=True, capture_output=True)
        felev.sablon(self.ses, self.wb)

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def cella(self, lap, sor_szuro, oszlop, ertek):
        wb = load_workbook(self.wb); ws = wb[lap]
        for r in range(2, ws.max_row + 1):
            if sor_szuro(ws.cell(r, 1).value): ws.cell(r, oszlop, ertek)
        wb.save(self.wb)

    def test_1_munkafuzet(self):
        """A jelölésből alkalom lesz (1 tanóra, a szakfelelőssel), a Tárgyak lapra nem kerül, és a körbejárás megőrzi."""
        wb = load_workbook(self.wb)
        self.assertEqual([c.value for c in wb['Évfolyamok'][1]][:6], [h for h, _ in felev.HEAD['Évfolyamok']])
        self.assertFalse(any(r[0] == felev.TAJ_KOD for r in wb['Tárgyak'].iter_rows(min_row=2, values_only=True)))
        P, err, warn = felev.beolvas(self.wb); self.assertEqual(err, [])
        with open(self.ses, encoding='utf-8') as f: P0 = json.load(f)
        T = [s for s in P['sessions'] if s.get('taj')]
        self.assertEqual({s['cohs'][0]: (s['mono'], s['mode'], s['len']) for s in T}, {'Minta MSc 2': ('MA', None, 1), 'Példa MSc 2': ('PB', 0, 1)})
        self.assertEqual((P['lead'], P['taj']), (P0['lead'], P0['taj']))
        self.assertEqual(len(P['sessions']), len(P0['sessions']))
        self.assertEqual(len({s['row'] for s in P['sessions']}), len({s['row'] for s in P0['sessions']}))
        self.assertFalse(any('nincs tárgya' in w and '[TE]' in w for w in warn))       # a szakfelelős tárgy nélkül sem kap figyelmeztetést

    def test_2_hibak(self):
        """Szakfelelős nélküli jelölés, ismeretlen szakfelelős, hibás érték és az első hétvégén végig tiltott szakfelelős: hiba."""
        self.cella('Évfolyamok', lambda c: c == 'Minta BSc 4', 6, 'igen')
        self.cella('Évfolyamok', lambda c: c == 'Példa BSc 2', 5, 'XX')
        self.cella('Évfolyamok', lambda c: c == 'Példa BSc 4', 6, 'talán')
        P, err, _ = felev.beolvas(self.wb); self.assertIsNone(P); szoveg = '\n'.join(err)
        self.assertIn('add meg a szakfelelős monogramját', szoveg); self.assertIn('ismeretlen szakfelelős: „XX”', szoveg); self.assertIn('a szaktájékoztató igen, online vagy személyes lehet', szoveg)
        felev.sablon(self.ses, self.wb); D = felev.beolvas(self.wb)[0]['dates']
        self.cella('Oktatók', lambda c: c == 'MA', 3, f'{D[0]}, {D[1]}')
        P, err, _ = felev.beolvas(self.wb); self.assertIsNone(P); self.assertTrue(any('mindkét napja tiltott' in e for e in err), err)

    def test_3_elso_hetvege_es_neptun(self):
        """Az optimalizáló a szaktájékoztatót az első hétvégére teszi; a Neptun-listából kimarad, a tárgylistában kód nélkül áll."""
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        R = solve.solve(P, secs=float(os.environ.get('ORAREND_TESZT_PERC', '0.3')) * 60, log=lambda *_: None)
        pos = {x['id']: x for x in R['sessions']}; S = [dict(s, room='', **{k: pos[s['id']][k] for k in 'dtm'}) for s in P['sessions']]
        T = [s for s in S if s.get('taj')]; self.assertEqual(len(T), 2)
        for s in T:
            self.assertLess(s['d'], 2, s); self.assertNotIn(P['dates'][s['d']], s['busy'])
        self.assertEqual(next(s for s in T if s['cohs'] == ['Példa MSc 2'])['m'], 0)
        for c in ('Minta MSc 2', 'Példa MSc 2'):       # az évfolyam napja a tájékoztatóval sem kevert
            for d in (0, 1): self.assertLessEqual(len({s['m'] for s in S if c in s['cohs'] and s['d'] == d}), 1)
        B = kozzetesz.beallitas(os.path.join(self.tmp, 'kozzetetel.json'), P, S); ki = os.path.join(self.tmp, 'neptun.xlsx')
        kozzetesz.neptun(P, S, B, ki); wb = load_workbook(ki)
        for ws in wb: self.assertFalse(any(r[0] == felev.TAJ_KOD or r[1] == felev.TAJ_NEV for r in ws.iter_rows(min_row=2, values_only=True)), ws.title)
        kepz, okt, _ = kozzetesz.osszeallit(P, S, B)
        sor = [x['ertek'] for lapok in kepz.values() for lap in lapok for x in lap['lista'] if x['ertek'][1] == felev.TAJ_NEV]
        self.assertEqual(len(sor), 2); self.assertTrue(all(e[2] == '' for e in sor))

    def test_4_igenyurlap(self):
        """A szakfelelős az űrlapon megkapja a szaktájékoztatót; a választott forma az Évfolyamok lapra kerül; az első hétvége nem lehet végig elfoglalt."""
        A, err, _ = igeny.olvas(self.wb); self.assertEqual(err, [])
        self.assertEqual(sorted((x['coh'], x['mono'], x['form']) for x in A['taj']), [('Minta MSc 2', 'MA', 'igen'), ('Példa MSc 2', 'PB', 'online')])
        D = igeny.urlap_adat(A, 'MA'); self.assertEqual(D['people'][0]['taj'], [dict(coh='Minta MSc 2', form='igen')])
        sys.path.insert(0, os.path.join(REPO, 'tesztek')); from teszt_igeny import valasz
        V = valasz(A, 'MA'); V['busy'] = []; V['taj'] = [dict(coh='Minta MSc 2', form='személyes')]
        for c in V['courses']:
            if c['form'] == 'személyes': c['why'] = 'Kitalált indoklás a teszthez.'
        self.assertEqual(igeny.ellenoriz(V, A), [])
        self.assertTrue(any('hibás forma' in e for e in igeny.ellenoriz(dict(V, taj=[dict(coh='Minta MSc 2', form='hibrid')]), A)))
        self.assertTrue(any('mindkét napja elfoglalt' in e for e in igeny.ellenoriz(dict(V, busy=A['dates'][:2]), A)))
        self.assertEqual(igeny.ellenoriz({k: v for k, v in V.items() if k != 'taj'}, A), [])       # régebbi űrlap válasza: a forma marad
        val = os.path.join(self.tmp, 'igenyek', 'valaszok'); os.makedirs(val)
        with open(os.path.join(val, 'igeny_MA.json'), 'w', encoding='utf-8') as f: json.dump(V, f, ensure_ascii=False)
        log = []; self.assertEqual(igeny.begyujt(val, self.wb, log=log.append), 0, log)
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, [])
        self.assertEqual(P['taj']['Minta MSc 2'], 'személyes'); self.assertEqual(next(s for s in P['sessions'] if s.get('taj') and s['mono'] == 'MA')['mode'], 1)

    def test_5_kesz_orarend_megmarad(self):
        """Ha a munkafüzetben csak a szaktájékoztató jelölése változik, a betöltés megtartja a kész órarendet (4-es kód),
        és a minimális változtatású újratervezés úgy illeszti be az új alkalmat, hogy a többi a helyén marad."""
        adat = os.path.join(self.tmp, 'adatok'); os.makedirs(adat); regi_DATA = felev.DATA; felev.DATA = adat
        try:
            self.cella('Évfolyamok', lambda c: c == 'Minta MSc 2', 6, '')                  # kiindulás: csak az egyik évfolyamnak van szaktájékoztatója
            self.assertEqual(felev.betolt(self.wb, igen=True), 0)
            with open(os.path.join(adat, 'sessions.json'), encoding='utf-8') as f: P0 = json.load(f)
            R = solve.solve(P0, secs=float(os.environ.get('ORAREND_TESZT_PERC', '0.3')) * 60, log=lambda *_: None); pos = {x['id']: x for x in R['sessions']}
            M0 = [dict(s, room='', **{k: pos[s['id']][k] for k in 'dtm'}) for s in P0['sessions']]
            with open(os.path.join(adat, 'megoldas.json'), 'w', encoding='utf-8') as f: json.dump(M0, f, ensure_ascii=False)
            self.assertEqual(felev.betolt(self.wb, igen=True), 2)                                # változatlan munkafüzet: nincs teendő
            self.cella('Évfolyamok', lambda c: c == 'Minta MSc 2', 6, 'igen')
            self.assertEqual(felev.betolt(self.wb, igen=True), 4)
            with open(os.path.join(adat, 'sessions.json'), encoding='utf-8') as f: P1 = json.load(f)
            with open(os.path.join(adat, 'megoldas.json'), encoding='utf-8') as f: M1 = json.load(f)
            self.assertEqual(len(P1['sessions']), len(P0['sessions']) + 1); self.assertEqual(len(M1), len(M0))
            for m in M1:                                                                         # mindegyik megmaradt hely ugyanahhoz az alkalomhoz tartozik
                s = P1['sessions'][m['id']]; self.assertEqual((s['code'], s['mono'], s['k'], s['len']), (m['code'], m['mono'], m['k'], m['len']))
            regi = sorted((m['code'], m['mono'], m['k'], m['cohs'][0], m['d'], m['t'], m['m']) for m in M0)
            self.assertEqual(sorted((m['code'], m['mono'], m['k'], m['cohs'][0], m['d'], m['t'], m['m']) for m in M1), regi)
            self.assertTrue(os.path.exists(os.path.join(adat, 'archiv')))
            R = solve.solve(P1, None, 'min', 20, [dict(id=m['id'], d=m['d'], t=m['t'], m=m['m']) for m in M1], log=lambda *_: None)
            uj = next(s for s in P1['sessions'] if s.get('taj') and s['cohs'] == ['Minta MSc 2']); hely = {x['id']: x for x in R['sessions']}[uj['id']]
            self.assertLess(hely['d'], 2); self.assertLessEqual(R['moved'], 3, R['moved'])
            self.cella('Tárgyak', lambda c: c == 'MINTA101', 9, 'péntek')                         # tárgy is változik: a szokásos út, új órarend készül
            self.cella('Évfolyamok', lambda c: c == 'Minta MSc 2', 6, 'online')
            self.assertEqual(felev.betolt(self.wb, igen=True), 0); self.assertFalse(os.path.exists(os.path.join(adat, 'megoldas.json')))
        finally: felev.DATA = regi_DATA


if __name__ == '__main__':
    unittest.main()
