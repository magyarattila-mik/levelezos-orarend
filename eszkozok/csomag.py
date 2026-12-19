"""A letölthető csomag összeállítása a repóból, a kitalált minta-adatkészlettel.

  python eszkozok/csomag.py [--perc N] [--ki dist] [--verzio vX.Y.Z]

Eredmény (a --ki mappában):
  helyi_optimalizalo/            a futtatható csomag kicsomagolva (ezen futnak a tesztek)
  helyi_optimalizalo.zip         ugyanez tömörítve (kiadási melléklet)
  orarend-bongeszo-minta.html    az egyfájlos, offline böngészős felület a minta-órarenddel (csak ha --perc > 0)

A --perc az első minta-órarend elkészítésére szánt időkeret percben (alapérték 1; 0 = nincs optimalizálás,
ilyenkor a csomagban nincs kiinduló órarend és nem készül HTML).
A --verzio a csomag VERZIO.txt fájljába kerül (alapérték: fejlesztői), és ha van kiadasok/<verzió>.md, az lesz a csomag
MI_VALTOZOTT.txt fájlja (a kiadás tesztlistája).
A valódi félévi adatok SOHA nem kerülnek a repóba: a csomag adatok/ mappáját a saját gépeden cseréled le (betolt.bat).
"""
import argparse, glob, os, shutil, subprocess, sys, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--perc', type=float, default=1); ap.add_argument('--ki', default=os.path.join(REPO, 'dist')); ap.add_argument('--verzio', default='fejlesztői')
    a = ap.parse_args(); out = os.path.abspath(a.ki); pkg = os.path.join(out, 'helyi_optimalizalo')
    if os.path.exists(pkg): shutil.rmtree(pkg)
    os.makedirs(out, exist_ok=True)
    shutil.copytree(os.path.join(REPO, 'optimalizalo'), pkg, ignore=shutil.ignore_patterns('__pycache__', 'adatok', 'eredmeny', 'beallitasok', 'felev_adatok.xlsx'))
    for d in ('adatok', 'beallitasok', 'eredmeny'): os.makedirs(os.path.join(pkg, d))
    with open(os.path.join(pkg, 'VERZIO.txt'), 'w', encoding='utf-8') as f: f.write(a.verzio + '\n')
    lista = os.path.join(REPO, 'kiadasok', a.verzio + '.md')
    if os.path.exists(lista):
        with open(lista, encoding='utf-8') as f: szoveg = f.read()
        with open(os.path.join(pkg, 'MI_VALTOZOTT.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f: f.write(szoveg)
    shutil.copyfile(os.path.join(REPO, 'bongeszo', 'template.html'), os.path.join(pkg, 'adatok', 'template.html'))
    ses = os.path.join(pkg, 'adatok', 'sessions.json')
    subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), ses], check=True)
    subprocess.run([sys.executable, os.path.join(pkg, 'program', 'felev.py'), 'sablon', ses, os.path.join(pkg, 'felev_adatok.xlsx')], check=True)
    html = None
    if a.perc > 0:
        subprocess.run([sys.executable, os.path.join(pkg, 'program', 'run.py'), '--mod', 'teljes', '--perc', str(a.perc), '--nem-nyit'], check=True)
        runs = sorted(glob.glob(os.path.join(pkg, 'eredmeny', '*')))
        html = os.path.join(out, 'orarend-bongeszo-minta.html'); shutil.copyfile(os.path.join(runs[-1], 'orarend-bongeszo.html'), html)
        shutil.rmtree(os.path.join(pkg, 'eredmeny')); os.makedirs(os.path.join(pkg, 'eredmeny'))      # a csomagban csak a kiinduló órarend marad (adatok/megoldas.json)
    for d in ('beallitasok', 'eredmeny'): open(os.path.join(pkg, d, 'ide_kerul.txt'), 'w', encoding='utf-8').write('Ezt a mappát a program használja.\n')
    for d, _, _ in list(os.walk(pkg)):
        if os.path.basename(d) == '__pycache__': shutil.rmtree(d)
    z = os.path.join(out, 'helyi_optimalizalo.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for d, _, fs in os.walk(pkg):
            for f in sorted(fs): p = os.path.join(d, f); zf.write(p, os.path.join('helyi_optimalizalo', os.path.relpath(p, pkg)))
    print(f'\nCsomag: {pkg}\nZip:    {z}' + (f'\nHTML:   {html}' if html else ''))


if __name__ == '__main__':
    main()
