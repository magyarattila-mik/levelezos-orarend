"""A csomag programfájljainak cseréje egy újabb kiadásból. Az adatokhoz nem nyúl.

  frissit.py [helyi_optimalizalo-vX.Y.Z.zip]

Lecseréli:        program\\, minta\\ (kitalált adatok), a .bat indítók, OLVASSEL.txt, MI_VALTOZOTT.txt, VERZIO.txt, adatok\\template.html
Érintetlen marad: az adatok mappa minden más fájlja (a félév adatai és órarendje), a felev_adatok.xlsx,
                  a beallitasok és az eredmeny mappa.
A lecserélt fájlok előző változata az elozo_verzio\\<időbélyeg> mappába kerül, onnan visszamásolható.

A kiadás zip-fájlját így keresi (az első találat nyer):
  1. a parancssorban megadott fájl (a frissit.bat fájlra húzva is megadható),
  2. ha a GitHub parancssori eszköze (gh) telepítve van és be van jelentkezve: letölti a legújabb kiadást,
  3. a legfrissebb helyi_optimalizalo*.zip a csomag mappájában vagy a Letöltések mappában.
Csak a Python beépített moduljait használja, a csomag saját környezete nem kell hozzá.
"""
import datetime, glob, os, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = 'magyarattila-mik/levelezos-orarend'
GYOKER = 'helyi_optimalizalo/'
EGYEDI = ('OLVASSEL.txt', 'MI_VALTOZOTT.txt', 'VERZIO.txt', 'adatok/template.html')


def cserelendo(nev):
    """A zip egy bejegyzése a csomaghoz képest relatív útvonallal: lecserélhető-e?"""
    return nev.startswith('program/') or nev.startswith('minta/') or (nev.endswith('.bat') and '/' not in nev) or nev in EGYEDI


def verzio(mappa):
    p = os.path.join(mappa, 'VERZIO.txt')
    if not os.path.exists(p): return 'ismeretlen (első kiadás előtti)'
    with open(p, encoding='utf-8') as f: return f.read().strip() or 'ismeretlen'


def keres(tmp):
    try:
        r = subprocess.run(['gh', 'release', 'download', '--repo', REPO, '--pattern', 'helyi_optimalizalo-*.zip', '--dir', tmp], capture_output=True, text=True, timeout=120)
        z = glob.glob(os.path.join(tmp, 'helyi_optimalizalo-*.zip'))
        if r.returncode == 0 and z: print('A legújabb kiadás letöltve a GitHubról.'); return z[0]
    except (OSError, subprocess.TimeoutExpired): pass
    home = os.path.expanduser('~'); files = []
    for d in (ROOT, os.path.join(home, 'Downloads'), os.path.join(home, 'Letöltések')):
        files += glob.glob(os.path.join(d, 'helyi_optimalizalo*.zip'))
    return max(files, key=os.path.getmtime) if files else None


def frissit(zp, root=ROOT, log=print):
    """Visszaad: (régi verzió, új verzió, lecserélt fájlok száma, mentés mappája)."""
    with zipfile.ZipFile(zp) as z:
        nevek = [n for n in z.namelist() if n.startswith(GYOKER) and not n.endswith('/')]
        rel = {n[len(GYOKER):]: n for n in nevek}
        if 'program/run.py' not in rel or 'adatok/template.html' not in rel: raise SystemExit(f'Ez nem a helyi optimalizáló kiadási csomagja: {zp}')
        cs = sorted(r for r in rel if cserelendo(r))
        for r in cs:
            if os.path.isabs(r) or '..' in r.replace('\\', '/').split('/'): raise SystemExit(f'Gyanús útvonal a csomagban: {r}')
        uj = z.read(rel['VERZIO.txt']).decode('utf-8').strip() if 'VERZIO.txt' in rel else 'ismeretlen'
        regi = verzio(root); mentes = os.path.join(root, 'elozo_verzio', datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'))
        # mentés: minden, amit lecserélünk vagy eltávolítunk
        torlendo = [os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/') for d, _, fs in os.walk(os.path.join(root, 'program')) for f in fs if '__pycache__' not in d]
        for r in sorted(set(cs) | set(torlendo)):
            src = os.path.join(root, *r.split('/'))
            if os.path.exists(src): dst = os.path.join(mentes, *r.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
        for r in torlendo:                                   # a kiadásból kikerült programfájl ne maradjon ott
            if r not in rel:
                try: os.remove(os.path.join(root, *r.split('/')))
                except OSError: pass
        for r in cs:
            dst = os.path.join(root, *r.split('/')); os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst + '.uj', 'wb') as f: f.write(z.read(rel[r]))
            os.replace(dst + '.uj', dst)
    shutil.rmtree(os.path.join(root, 'program', '__pycache__'), ignore_errors=True)
    for d in ('adatok', 'beallitasok', 'eredmeny'): os.makedirs(os.path.join(root, d), exist_ok=True)
    log(f'Frissítve: {regi}  ->  {uj}   ({len(cs)} fájl)')
    log(f'Az előző változat ide került: {mentes}')
    log('Az adatok mappa (a félév adatai és órarendje), a munkafüzet, a beállítások és az eredmények változatlanok.')
    if os.path.exists(os.path.join(root, 'MI_VALTOZOTT.txt')): log('Hogy mi változott és mit érdemes kipróbálni: MI_VALTOZOTT.txt')
    return regi, uj, len(cs), mentes


def main():
    tmp = tempfile.mkdtemp(prefix='orarend_frissit_')
    try:
        zp = sys.argv[1] if len(sys.argv) > 1 else keres(tmp)
        if not zp or not os.path.exists(zp):
            sys.exit('Nem találtam kiadási csomagot.\nTöltsd le a legújabb helyi_optimalizalo-vX.Y.Z.zip fájlt innen (bejelentkezve):\n'
                     f'  https://github.com/{REPO}/releases/latest\nHagyd a Letöltések mappában (nem kell kicsomagolni), és indítsd újra a frissit.bat fájlt.')
        print(f'Kiadási csomag: {zp}')
        frissit(zp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
