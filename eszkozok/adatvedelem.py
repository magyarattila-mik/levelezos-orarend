"""Ellenőrzi, hogy a repóba nem került-e adatfájl. A tesztfolyamat (GitHub Actions) minden feltöltésnél lefuttatja.

  python eszkozok/adatvedelem.py

Szabály: a repó csak kódot és kitalált mintát tartalmaz. Neptun-export, létszámlista, oktatói kitöltés,
valódi órarend (sessions.json, megoldas.json, bea_occ.json), Excel-, PDF- és zip-fájl nem kerülhet bele.
"""
import os, re, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILTOTT_KITERJESZTES = {'.xlsx', '.xls', '.xlsm', '.zip', '.pdf', '.csv', '.docx', '.7z', '.msg', '.eml'}
TILTOTT_NEV = re.compile(r'^(sessions|megoldas|bea_occ|problem|data|helyi_adatok|sol\d*|orarend-beallitasok.*|orarend-kozzetetel.*|igeny_.*)\.json$', re.I)
ENGEDETT_JSON = {'package.json', 'package-lock.json', 'archiv/2026-27-2_elso_lanc/helyi_adatok.minta.json'}
MAX_JSON = 20_000     # bájt: ennél nagyobb JSON gyanús (adat, nem beállítás)


def main():
    files = subprocess.run(['git', '-C', REPO, 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], capture_output=True, check=True).stdout.decode('utf-8').split('\0')
    bad = []
    for f in filter(None, files):
        b = os.path.basename(f); ext = os.path.splitext(b)[1].lower(); p = os.path.join(REPO, f)
        if not os.path.exists(p): continue
        if ext in TILTOTT_KITERJESZTES: bad.append((f, 'tiltott fájltípus'))
        elif TILTOTT_NEV.match(b): bad.append((f, 'órarendi adatfájl'))
        elif ext == '.json' and f.replace(os.sep, '/') not in ENGEDETT_JSON and os.path.getsize(p) > MAX_JSON: bad.append((f, 'nagy JSON-fájl'))
        elif re.search(r'(^|/)(adatok|eredmeny|beallitasok|kozzetetel|igenyek)/', f.replace(os.sep, '/')): bad.append((f, 'adatmappa tartalma'))
    for f, why in bad: print(f'TILOS: {f}  ({why})')
    if bad: sys.exit('\nA fenti fájlok nem kerülhetnek a repóba. A valódi adatok helye a NextCloud-mappa.')
    print(f'Rendben: {len([f for f in files if f])} fájl, adatfájl nincs köztük.')


if __name__ == '__main__':
    main()
