"""A letölthető csomag összeállítása a repóból, a kitalált minta-adatkészlettel.

  python eszkozok/csomag.py [--perc N] [--ki dist] [--verzio vX.Y.Z] [--teszt-adat]

Eredmény (a --ki mappában):
  helyi_optimalizalo.zip         a kiadási csomag
  helyi_optimalizalo/            ugyanez kicsomagolva
  orarend-bongeszo-minta.html    az egyfájlos, offline böngészős felület a minta-órarenddel (csak ha --perc > 0)
  igenyurlap-minta/igenyurlap.html   az oktatói igénybekérő űrlap a minta-munkafüzetből

FONTOS SZABÁLY: a csomagban nincs olyan fájl, amely kibontáskor valódi adat helyére kerülhetne. A kitalált adatkészlet
a minta/ mappában van (sessions.json, megoldas.json, felev_adatok_minta.xlsx); az adatok/ mappába csak a felület sablonja
(template.html) kerül, a csomag gyökerébe nem kerül felev_adatok.xlsx. Így ha valaki a zipet véletlenül a meglévő
mappájára bontja ki, a féléve adatai, órarendje, munkafüzete, beállításai és eredményei érintetlenek maradnak.
Ezt a VEDETT lista és az ellenoriz() függvény kényszeríti ki, a tesztek pedig tényleges kibontással is ellenőrzik.

A --perc a minta-órarend elkészítésére szánt időkeret percben (alapérték 1; 0 = nincs optimalizálás és HTML).
A --verzio a csomag VERZIO.txt fájljába kerül, és ha van kiadasok/<verzió>.md, az lesz a csomag MI_VALTOZOTT.txt fájlja.
A --teszt-adat a zip elkészülte UTÁN a kicsomagolt példányban a minta-adatkészletet „valódi” félévként is betölti
(adatok/sessions.json, felev_adatok.xlsx): ezen a példányon futnak az automata tesztek. A zipbe ez nem kerül bele.
"""
import argparse, glob, os, re, shutil, subprocess, sys, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GYOKER = 'helyi_optimalizalo/'
# Ami a felhasználóé: ilyen útvonal a csomagban nem szerepelhet (az adatok/template.html programfájl, az az egyetlen kivétel).
VEDETT = re.compile(r'^(adatok/(?!template\.html$).+|felev_adatok\.xlsx|beallitasok/.+\.json|eredmeny/\d.*|elozo_verzio/.*|orarend-beallitasok.*\.json|orarend-kozzetetel.*\.json|kozzetetel/.*|igenyek/.*)$')


def ellenoriz(zip_utvonal):
    """Hibát dob, ha a csomagban felhasználói adat helyére bontódó fájl van."""
    with zipfile.ZipFile(zip_utvonal) as z:
        rossz = [n for n in z.namelist() if not n.startswith(GYOKER) or VEDETT.match(n[len(GYOKER):])]
    if rossz: raise SystemExit('A csomag felhasználói adat helyére bontódó fájlt tartalmaz: ' + ', '.join(rossz))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--perc', type=float, default=1); ap.add_argument('--ki', default=os.path.join(REPO, 'dist'))
    ap.add_argument('--verzio', default='fejlesztői'); ap.add_argument('--teszt-adat', action='store_true')
    a = ap.parse_args(); out = os.path.abspath(a.ki); pkg = os.path.join(out, 'helyi_optimalizalo'); minta = os.path.join(pkg, 'minta')
    if os.path.exists(pkg): shutil.rmtree(pkg)
    os.makedirs(out, exist_ok=True)
    shutil.copytree(os.path.join(REPO, 'optimalizalo'), pkg, ignore=shutil.ignore_patterns('__pycache__', 'adatok', 'eredmeny', 'beallitasok', 'kozzetetel', 'minta', 'igenyek', 'felev_adatok.xlsx'))
    for d in ('adatok', 'beallitasok', 'eredmeny', 'minta'): os.makedirs(os.path.join(pkg, d))
    with open(os.path.join(pkg, 'VERZIO.txt'), 'w', encoding='utf-8') as f: f.write(a.verzio + '\n')
    lista = os.path.join(REPO, 'kiadasok', a.verzio + '.md')
    if os.path.exists(lista):
        with open(lista, encoding='utf-8') as f: szoveg = f.read()
        with open(os.path.join(pkg, 'MI_VALTOZOTT.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f: f.write(szoveg)
    shutil.copyfile(os.path.join(REPO, 'bongeszo', 'template.html'), os.path.join(pkg, 'adatok', 'template.html'))
    import kezikonyv; kezikonyv.keszit(os.path.join(pkg, 'KEZIKONYV.pdf'), '' if a.verzio == 'fejlesztői' else a.verzio)      # a felhasználói kézikönyv (forrás: kezikonyv/KEZIKONYV.md)
    ses = os.path.join(minta, 'sessions.json')
    subprocess.run([sys.executable, os.path.join(REPO, 'minta', 'general.py'), ses], check=True)
    subprocess.run([sys.executable, os.path.join(pkg, 'program', 'felev.py'), 'sablon', ses, os.path.join(minta, 'felev_adatok_minta.xlsx')], check=True)
    with open(os.path.join(minta, 'OLVASSEL_MINTA.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write('Ez a mappa KITALÁLT adatokat tartalmaz (oktatók, tárgyak, termek, létszámok), a program kipróbálásához.\n'
                'Kipróbálás: a csomag mappájában a minta_futtat.bat. A saját adataidhoz (adatok mappa) nem nyúl.\n'
                'felev_adatok_minta.xlsx: kitöltött példa a félévi munkafüzetre. Saját félévhez másold a csomag mappájába\n'
                'felev_adatok.xlsx néven, írd át, majd indítsd el a betolt.bat fájlt.\n'
                'A mappa tartalmát a frissit.bat minden frissítéskor lecseréli, ide ne tegyél saját fájlt.\n')
    # az oktatói igénybekérő űrlap a minta-munkafüzetből (a böngészős tesztek ezen futnak); a csomagba nem kerül bele
    subprocess.run([sys.executable, os.path.join(pkg, 'program', 'igeny.py'), 'urlap', os.path.join(minta, 'felev_adatok_minta.xlsx'), '--ki', os.path.join(out, 'igenyurlap-minta'),
                    '--hatarido', '2030. január 15. 9:00', '--kapcsolat', 'tanulmanyi@pelda.example'], check=True)
    html = None
    if a.perc > 0:
        subprocess.run([sys.executable, os.path.join(pkg, 'program', 'run.py'), '--minta', '--mod', 'teljes', '--perc', str(a.perc), '--nem-nyit'], check=True)
        runs = sorted(glob.glob(os.path.join(pkg, 'eredmeny', 'MINTA_*')))
        html = os.path.join(out, 'orarend-bongeszo-minta.html'); shutil.copyfile(os.path.join(runs[-1], 'orarend-bongeszo.html'), html)
        shutil.rmtree(os.path.join(pkg, 'eredmeny')); os.makedirs(os.path.join(pkg, 'eredmeny'))      # a csomagban csak a minta kiinduló órarendje marad (minta/megoldas.json)
    for d in ('beallitasok', 'eredmeny'):
        with open(os.path.join(pkg, d, 'ide_kerul.txt'), 'w', encoding='utf-8') as f: f.write('Ezt a mappát a program használja.\n')
    for d, _, _ in list(os.walk(pkg)):
        if os.path.basename(d) == '__pycache__': shutil.rmtree(d)
    z = os.path.join(out, 'helyi_optimalizalo.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for d, _, fs in os.walk(pkg):
            for f in sorted(fs): p = os.path.join(d, f); zf.write(p, GYOKER + os.path.relpath(p, pkg).replace(os.sep, '/'))
    ellenoriz(z)
    if a.teszt_adat:
        for f in ('sessions.json', 'megoldas.json'):
            if os.path.exists(os.path.join(minta, f)): shutil.copyfile(os.path.join(minta, f), os.path.join(pkg, 'adatok', f))
        shutil.copyfile(os.path.join(minta, 'felev_adatok_minta.xlsx'), os.path.join(pkg, 'felev_adatok.xlsx'))
    print(f'\nCsomag: {pkg}\nZip:    {z}' + (f'\nHTML:   {html}' if html else '') + ('\nA kicsomagolt példányban a minta teszt-adatként be van töltve (a zipben nincs).' if a.teszt_adat else ''))


if __name__ == '__main__':
    main()
