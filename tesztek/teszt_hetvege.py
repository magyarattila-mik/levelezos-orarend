"""A hétvége-szempont tesztje: egy évfolyam pénteki és szombati napjai lehetőleg ugyanarra a hétvégére kerüljenek.

  python -m unittest discover -s tesztek -p "teszt_*.py" -v

Kitalált, pici feladat: egy évfolyam, két 8 tanórás online alkalom (egy napra nem férnek el). Az egyik rögzített napja egy szombat,
a másik kötelező tárgy, amelyet a „kötelező tárgy szombaton” terelés egy másik hétvége szombatjára húzna. A hétvége súlya ennél
erősebb, ezért a rögzített szombat előtti péntekre kell kerülnie; a súlyt kikapcsolva (0) viszont szombatra kerül.
"""
import os, sys, unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'optimalizalo', 'program'))
import solve          # noqa: E402

DATES = ['2030-02-01', '2030-02-02', '2030-02-08', '2030-02-09', '2030-02-15', '2030-02-16', '2030-02-22', '2030-02-23']


def feladat():
    def alk(i, mono, fix):
        return dict(id=i, row=i, k=0, code=f'T{i}', name=f'Tárgy {i}', short=f'T{i}', teacher=f'Oktató {mono}', mono=mono, cohs=['Minta BSc 2'], typ={'Minta BSc 2': 'K'},
                    len=8, ws=None, busy=[], daypref=None, fix=fix, mode=0, zh=False, need='L', size=10)
    return dict(dates=DATES, rooms=[['E1', 40, 'L']], sessions=[alk(0, 'AA', DATES[5]), alk(1, 'BB', None)])


class Hetvege(unittest.TestCase):
    def nap(self, sulyok):
        r = solve.solve(feladat(), dict(weights=sulyok), 'full', 20, None, log=lambda *a: None)
        self.assertEqual(r['status'], 'OPTIMAL')
        return {x['id']: x['d'] for x in r['sessions']}, r

    def test_1_egyutt_mozog(self):
        """Az alapértelmezett súlyokkal a szabad alkalom a rögzített szombat hétvégéjének péntekére kerül."""
        self.assertGreater(solve.DEFAULT_W['wkend'], 0)
        self.assertLess(solve.DEFAULT_W['wkend'], solve.DEFAULT_W['day'], 'a hétvége súlya nem előzheti meg a tanítási napét')
        d, _ = self.nap({})
        self.assertEqual((d[0], d[1]), (5, 4))

    def test_2_kikapcsolhato(self):
        """0 súllyal a szempont nem hat: a kötelező tárgy szombatra kerül, azaz másik hétvégére."""
        d, r0 = self.nap(dict(wkend=0))
        self.assertEqual(d[1] % 2, 1); self.assertNotEqual(d[1] // 2, d[0] // 2)
        _, r = self.nap({})
        self.assertEqual(r['obj'] - r0['obj'], solve.DEFAULT_W['wkend'] + solve.DEFAULT_W['ksat'])      # egy használt hétvége + a kötelező tárgy pénteken


if __name__ == '__main__':
    unittest.main()
