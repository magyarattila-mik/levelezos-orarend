"""A frissit.bat tesztjéhez (GitHub Actions, Windows).

  ellenoriz_frissites.py <csomag> --elotte          elrontja a programot és megjelöli az adatokat (ezt kell a frissítésnek helyrehoznia, illetve békén hagynia)
  ellenoriz_frissites.py <csomag> --utana <zip>     ellenőrzi: a program a zipből való, az adatok érintetlenek, van mentés
"""
import glob, hashlib, json, os, sys, zipfile


def h(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def main():
    pkg = sys.argv[1]; adat = [os.path.join(pkg, 'adatok', 'sessions.json'), os.path.join(pkg, 'felev_adatok.xlsx')]; jel = os.path.join(pkg, 'adatok', 'sajat_adat.txt'); lenyomat = os.path.join(pkg, '..', 'frissites_elott.json')
    if '--elotte' in sys.argv:
        with open(jel, 'w', encoding='utf-8') as f: f.write('ez a felhasználó adata, a frissítés nem érhet hozzá\n')
        with open(os.path.join(pkg, 'program', 'out.py'), 'a', encoding='utf-8') as f: f.write('\n# régi változat\n')
        with open(os.path.join(pkg, 'program', 'megszunt.py'), 'w', encoding='utf-8') as f: f.write('# ez a fájl már nincs a kiadásban\n')
        with open(os.path.join(pkg, 'VERZIO.txt'), 'w', encoding='utf-8') as f: f.write('v0.0.1\n')
        with open(lenyomat, 'w', encoding='utf-8') as f: json.dump({p: h(p) for p in adat + [jel]}, f)
        print('Előkészítve.'); return
    with open(lenyomat, encoding='utf-8') as f: elotte = json.load(f)
    for p, x in elotte.items():
        if not os.path.exists(p) or h(p) != x: sys.exit(f'HIBA: a frissítés megváltoztatta az adatot: {p}')
    with zipfile.ZipFile(sys.argv[sys.argv.index('--utana') + 1]) as z:
        for n in z.namelist():
            r = n[len('helyi_optimalizalo/'):]
            if r.startswith('program/') or r.startswith('minta/') or (r.endswith('.bat') and '/' not in r) or r in ('adatok/template.html', 'OLVASSEL.txt', 'VERZIO.txt'):
                p = os.path.join(pkg, *r.split('/'))
                if not os.path.exists(p) or hashlib.sha256(z.read(n)).hexdigest() != h(p): sys.exit(f'HIBA: nem a kiadásból való: {r}')
    if os.path.exists(os.path.join(pkg, 'program', 'megszunt.py')): sys.exit('HIBA: a kiadásból kikerült programfájl ott maradt.')
    if not glob.glob(os.path.join(pkg, 'elozo_verzio', '*', 'program', 'out.py')): sys.exit('HIBA: nincs mentés az előző változatról.')
    print('Rendben: a program frissült, az adatok érintetlenek, az előző változat elmentve.')


if __name__ == '__main__':
    main()
