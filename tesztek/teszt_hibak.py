"""Érthető hibaüzenetek: egy elírás a munkafüzetben egy hibát adjon, és a programok ne nyers Python-hibával álljanak meg.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v
"""
import os, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import felev, hiba          # noqa: E402
from openpyxl import load_workbook          # noqa: E402


class Munkafuzet(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='orarend_hibak_'); self.wb = os.path.join(self.tmp, 'felev_adatok.xlsx'); ses = os.path.join(self.tmp, 'sessions.json')
        subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), ses], check=True, capture_output=True)
        felev.sablon(ses, self.wb)

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def hibak(self, lap, cella, ertek=None, torol=None):
        wb = load_workbook(self.wb)
        if torol: wb[lap].delete_rows(torol)
        else: wb[lap][cella] = ertek
        wb.save(self.wb); P, err, _ = felev.beolvas(self.wb); self.assertIsNone(P); return err

    def test_alap_hibatlan(self):
        P, err, _ = felev.beolvas(self.wb); self.assertEqual(err, []); self.assertTrue(P['sessions'])

    def test_elirt_datum_egy_hiba(self):
        err = self.hibak('Naptár', 'A2', '2030-02-31')
        self.assertEqual(len(err), 1, err); self.assertIn('Naptár 2. sor', err[0]); self.assertIn('ÉÉÉÉ-HH-NN', err[0])

    def test_hianyzo_nap_ket_hiba(self):
        err = self.hibak('Naptár', None, torol=3)
        self.assertEqual(len(err), 2, err); self.assertIn('páros számú', err[0]); self.assertIn('hiányzik vagy fölös egy nap', err[1])

    def test_hibas_letszam_egy_hiba(self):
        # az évfolyam minden tárgya hivatkozik rá: régen tárgyanként két további hiba jött
        err = self.hibak('Évfolyamok', 'B2', 'kb. 40')
        self.assertEqual(len(err), 1, err); self.assertIn('Évfolyamok 2. sor', err[0])

    def test_elirt_evfolyamnev_egy_hiba(self):
        nev = load_workbook(self.wb)['Tárgyak']['E2'].value
        err = self.hibak('Tárgyak', 'E2', nev.upper())
        self.assertEqual(len(err), 1, err); self.assertIn('ismeretlen évfolyam', err[0])


class Hibakezeles(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.mkdtemp(prefix='orarend_hiba_'); self.root0 = hiba.ROOT; hiba.ROOT = self.tmp
    def tearDown(self): hiba.ROOT = self.root0; shutil.rmtree(self.tmp, ignore_errors=True)

    def test_kilepesi_kod_megmarad(self):
        # a betolt.bat a 4-es kódból tudja, hogy csak a szaktájékoztatók változtak
        with self.assertRaises(SystemExit) as c: hiba.futtat(lambda: 4)
        self.assertEqual(c.exception.code, 4)

    def test_nyitott_fajl(self):
        def fo(): raise PermissionError(13, 'Permission denied', 'felev_adatok.xlsx')
        with self.assertRaises(SystemExit) as c: hiba.futtat(fo)
        u = str(c.exception.code); self.assertIn('felev_adatok.xlsx', u); self.assertIn('Excel', u); self.assertNotIn('Traceback', u)

    def test_varatlan_hiba_naploba(self):
        def fo(): raise KeyError('nincs ilyen')
        with self.assertRaises(SystemExit) as c: hiba.futtat(fo)
        u = str(c.exception.code); self.assertIn('váratlan hiba', u); self.assertNotIn('Traceback', u)
        naplo = open(os.path.join(self.tmp, 'hibanaplo.txt'), encoding='utf-8').read(); self.assertIn('Traceback', naplo); self.assertIn('KeyError', naplo)

    def test_begyujtes_nyitott_munkafuzettel(self):
        # a válaszok begyűjtése a munkafüzetbe ír: ha az írás nem megy (nyitva van Excelben), érthető üzenet kell
        ses = os.path.join(self.tmp, 'sessions.json'); wb = os.path.join(self.tmp, 'felev_adatok.xlsx')
        subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), ses], check=True, capture_output=True); felev.sablon(ses, wb)
        kod = ("import sys, openpyxl; sys.path.insert(0, sys.argv[1]); import hiba\n"
               "def fo():\n    wb = openpyxl.load_workbook(sys.argv[2]); raise PermissionError(13, 'Permission denied', sys.argv[2])\n"
               "hiba.futtat(fo)")
        r = subprocess.run([sys.executable, '-c', kod, os.path.join(REPO, 'optimalizalo', 'program'), wb], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1'))
        self.assertEqual(r.returncode, 1); self.assertIn('Zárd be', r.stderr); self.assertNotIn('Traceback', r.stderr)


if __name__ == '__main__':
    unittest.main()
