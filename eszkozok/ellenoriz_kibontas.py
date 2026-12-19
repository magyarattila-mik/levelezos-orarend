"""Ellenőrzi, hogy a kiadási zip egy meglévő, valódi adatokat tartalmazó mappára bontva semmilyen felhasználói adatot nem ír felül.

  ellenoriz_kibontas.py <kiadási zip>

Egy ideiglenes mappában felépít egy „használatban lévő” helyi_optimalizalo mappát (félév adatai, órarend, munkafüzet,
beállítások, eredmények, korábbi programváltozat), a zipet ráfelé kibontja úgy, ahogy egy fájlkezelő tenné
(minden ütköző fájl felülírásával), majd összeveti a felhasználói fájlok lenyomatát.
"""
import hashlib, os, shutil, sys, tempfile, zipfile

SAJAT = {   # a felhasználó fájljai: ezek egyike sem változhat
    'adatok/sessions.json': '{"keszlet": "2027-01-10_101500", "valodi": "félév"}',
    'adatok/megoldas.json': '[{"valodi": "órarend"}]',
    'adatok/bea_occ.json': '{"valodi": "kézi órarend"}',
    'adatok/archiv/2026-12-19_101010/sessions.json': '{"regi": 1}',
    'felev_adatok.xlsx': 'valódi munkafüzet (a tesztben szöveg áll a helyén)',
    'beallitasok/orarend-beallitasok.json': '{"made": "helyi-2027-01-10_1015"}',
    'eredmeny/2027-01-10_1015/megoldas.json': '[1]',
    'eredmeny/2027-01-10_1015/orarend-bongeszo.html': '<html>valódi</html>',
    'elozo_verzio/2026-12-19_154000/program/run.py': '# régi',
    'igenyek/valaszok/igeny_XX.json': '{"valodi": "oktatói válasz"}',
    'igenyek/kikuldes/igenyurlap.html': '<html>valódi űrlap</html>',
    'beallitasok/kozzetetel.json': '{"felev": "2026/27-2"}',
    'kozzetetel/2027-01-10_101500/OSSZEFOGLALO.txt': 'valódi közzétételi csomag',
}


def lenyomat(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            with open(p, 'rb') as fh: out[os.path.relpath(p, root).replace(os.sep, '/')] = hashlib.sha256(fh.read()).hexdigest()
    return out


def vizsgal(zp):
    tmp = tempfile.mkdtemp(prefix='orarend_kibontas_')
    try:
        root = os.path.join(tmp, 'helyi_optimalizalo')
        for r, s in SAJAT.items():
            p = os.path.join(root, *r.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as f: f.write(s)
        os.makedirs(os.path.join(root, 'program'), exist_ok=True)
        with open(os.path.join(root, 'program', 'run.py'), 'w', encoding='utf-8') as f: f.write('# előző programváltozat\n')
        elotte = lenyomat(root)
        with zipfile.ZipFile(zp) as z: z.extractall(tmp)          # kibontás a meglévő mappára, felülírással
        utana = lenyomat(root)
        valtozott = sorted(r for r in SAJAT if utana.get(r) != elotte[r])
        if valtozott: return 'A kibontás felülírta a felhasználó adatait: ' + ', '.join(valtozott)
        if utana.get('program/run.py') == elotte['program/run.py']: return 'A kibontás nem cserélte le a programot (a teszt nem azt vizsgálja, amit kellene).'
        for kell in ('minta/sessions.json', 'minta/felev_adatok_minta.xlsx', 'adatok/template.html'):
            if kell not in utana: return f'Hiányzik a csomagból: {kell}'
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    hiba = vizsgal(sys.argv[1])
    if hiba: sys.exit('HIBA: ' + hiba)
    print(f'Rendben: a zip meglévő mappára bontva {len(SAJAT)} felhasználói fájlból egyet sem változtat, a programot lecseréli.')
