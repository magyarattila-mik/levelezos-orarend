"""A csomag frissítése a legújabb kiadásra, egy dupla kattintással (frissit.bat). Az adatokhoz nem nyúl.

  frissit.py                                   megnézi a GitHubon a legújabb kiadást, és ha újabb, letölti és telepíti
  frissit.py helyi_optimalizalo-vX.Y.Z.zip     egy megadott kiadási csomagot telepít (a frissit.bat fájlra húzva is megadható)

Lecseréli:        program\\, minta\\ (kitalált adatok), a .bat indítók, OLVASSEL.txt, KEZIKONYV.pdf, MI_VALTOZOTT.txt, VERZIO.txt, adatok\\template.html
Érintetlen marad: az adatok mappa minden más fájlja (a félév adatai és órarendje), a felev_adatok.xlsx,
                  a beallitasok, az eredmeny, a kozzetetel és az igenyek mappa.
A lecserélt fájlok előző változata az elozo_verzio\\<időbélyeg> mappába kerül, onnan visszamásolható.

Honnan veszi a kiadást (az első, ami sikerül):
  1. a parancssorban megadott fájl,
  2. a GitHub kiadási oldala, közvetlen letöltéssel (se GitHub-fiók, se külön program nem kell hozzá).
     Privát repónál olvasási kulcs kell: a beallitasok\\github_kulcs.txt fájl egyetlen sora (vagy az ORAREND_GITHUB_KULCS változó).
  3. megosztott mappa: a beallitasok\\frissites_helye.txt fájlban megadott mappa helyi_optimalizalo*.zip fájljai,
  4. a csomag mappája és a Letöltések mappa.
A 3. és 4. helyen talált csomagot csak akkor telepíti, ha újabb a mostaninál.
Csak a Python beépített moduljait használja, a csomag saját környezete nem kell hozzá.
"""
import datetime, glob, json, os, re, shutil, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
REPO = 'magyarattila-mik/levelezos-orarend'
API = os.environ.get('ORAREND_FRISSITES_API', 'https://api.github.com').rstrip('/')    # a tesztek írják át
GYOKER = 'helyi_optimalizalo/'
EGYEDI = ('OLVASSEL.txt', 'KEZIKONYV.pdf', 'MI_VALTOZOTT.txt', 'VERZIO.txt', 'adatok/template.html')


SAJAT = re.compile(r'^(felev_adatok\.xlsx|hibanaplo\.txt|.*\.json)$', re.I)      # a csomag gyökerében ami a felhasználóé: ezt a frissítés soha nem írja felül


def cserelendo(nev):
    """A zip egy bejegyzése a csomaghoz képest relatív útvonallal: lecserélhető-e?
    A csomag gyökerében lévő minden programfájl az (indítók, leírások, kézikönyv), így egy később megjelenő új fájl
    is megérkezik a frissítéssel. (A v0.10.0-ig a lista rögzített volt, ezért az akkor futó frissítő a v0.11.0
    KEZIKONYV.pdf fájlját még nem tette a helyére.)"""
    if '/' not in nev: return bool(nev) and not SAJAT.match(nev)
    return nev.startswith('program/') or nev.startswith('minta/') or nev in EGYEDI


def verzio(mappa):
    p = os.path.join(mappa, 'VERZIO.txt')
    if not os.path.exists(p): return 'ismeretlen (első kiadás előtti)'
    with open(p, encoding='utf-8') as f: return f.read().strip() or 'ismeretlen'


def szam(v):
    """'v0.12.3' -> (0, 12, 3); ismeretlen vagy fejlesztői változat -> ()."""
    m = re.match(r'v?(\d+(?:\.\d+)*)', str(v).strip())
    return tuple(int(x) for x in m.group(1).split('.')) if m else ()


def ujabb(uj, regi):
    return szam(uj) > szam(regi)


def kulcs(root=ROOT):
    k = os.environ.get('ORAREND_GITHUB_KULCS', '').strip()
    p = os.path.join(root, 'beallitasok', 'github_kulcs.txt')
    if not k and os.path.exists(p):
        with open(p, encoding='utf-8-sig') as f: k = f.read().strip()
    return k


class _Atiranyitas(urllib.request.HTTPRedirectHandler):
    """A letöltés a GitHubról másik gépre irányít át: oda a kulcsot nem küldjük tovább."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        r = super().redirect_request(req, fp, code, msg, headers, newurl)
        if r is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            for h in list(r.headers):
                if h.lower() == 'authorization': del r.headers[h]
        return r


def _nyit(url, k='', accept='application/vnd.github+json', timeout=20):
    h = {'User-Agent': 'levelezos-orarend-frissito', 'Accept': accept, 'X-GitHub-Api-Version': '2022-11-28'}
    if k: h['Authorization'] = 'Bearer ' + k
    return urllib.request.build_opener(_Atiranyitas).open(urllib.request.Request(url, headers=h), timeout=timeout)


class Elerhetetlen(Exception):
    """A GitHubról most nem lehet kiadást letölteni; a szöveg a felhasználónak szól."""


def legujabb(k='', timeout=20):
    """A legújabb kiadás a GitHubon: (verzió, a zip letöltési címe, a zip mérete)."""
    try:
        with _nyit(f'{API}/repos/{REPO}/releases/latest', k, timeout=timeout) as r: j = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and k: raise Elerhetetlen('a beallitasok\\github_kulcs.txt fájlban lévő olvasási kulcs lejárt vagy érvénytelen (újat a program gazdájától kérhetsz)')
        if e.code == 403: raise Elerhetetlen('a GitHub most túl sok kérést kapott erről a hálózatról, egy óra múlva újra próbálható')
        if e.code == 404: raise Elerhetetlen('a program tárhelye nem nyilvános, és nincs olvasási kulcs a beallitasok\\github_kulcs.txt fájlban' if not k else 'az olvasási kulcs ehhez a tárhelyhez nem ad hozzáférést')
        raise Elerhetetlen(f'a GitHub hibát jelzett ({e.code})')
    except (OSError, ValueError) as e:
        raise Elerhetetlen(f'nincs internetkapcsolat, vagy a GitHub nem érhető el ({getattr(e, "reason", e)})')
    for a in j.get('assets', []):
        if re.fullmatch(r'helyi_optimalizalo.*\.zip', a.get('name', '')):
            return j.get('tag_name', ''), (a['url'] if k else a['browser_download_url']), a.get('size', 0)
    raise Elerhetetlen('a legújabb kiadáshoz nincs csatolva telepíthető csomag')


def letolt(url, cel, k='', meret=0, log=print):
    try:
        with _nyit(url, k, accept='application/octet-stream', timeout=60) as r, open(cel, 'wb') as f:
            n = 0; kov = 0.25
            while True:
                b = r.read(65536)
                if not b: break
                f.write(b); n += len(b)
                if meret and n / meret >= kov: log(f'  letöltve: {min(100, round(100 * n / meret))}%'); kov += 0.25
    except (OSError, ValueError) as e:
        raise Elerhetetlen(f'a letöltés megszakadt ({getattr(e, "reason", e)})')
    if not zipfile.is_zipfile(cel): raise Elerhetetlen('a letöltött fájl sérült')
    return cel


def zip_verzio(zp):
    try:
        with zipfile.ZipFile(zp) as z: return z.read(GYOKER + 'VERZIO.txt').decode('utf-8').strip()
    except (OSError, KeyError, zipfile.BadZipFile): return ''


def helyi_csomag(root=ROOT):
    """A legmagasabb verziójú kiadási zip a megosztott mappában, a csomag mappájában és a Letöltésekben: (fájl, verzió) vagy None."""
    home = os.path.expanduser('~'); mappak = []
    p = os.path.join(root, 'beallitasok', 'frissites_helye.txt')
    if os.path.exists(p):
        with open(p, encoding='utf-8-sig') as f: mappak += [os.path.expandvars(x.strip().strip('"')) for x in f if x.strip() and not x.lstrip().startswith('#')]
    mappak += [root, os.path.join(home, 'Downloads'), os.path.join(home, 'Letöltések')]
    talalt = [(szam(v), os.path.getmtime(z), z, v) for d in mappak for z in glob.glob(os.path.join(d, 'helyi_optimalizalo*.zip')) for v in [zip_verzio(z)] if v]
    return max(talalt)[2:] if talalt else None


def ertesites(root=ROOT, timeout=3):
    """Egy mondat, ha a GitHubon újabb kiadás van, különben None. Naponta legfeljebb egyszer kérdez, és soha nem dob hibát."""
    try:
        if os.environ.get('ORAREND_NEM_NYIT') or os.environ.get('ORAREND_NINCS_FRISSITESFIGYELES'): return None
        jelen = verzio(root)
        if not szam(jelen): return None
        gy = os.path.join(os.environ.get('LOCALAPPDATA') or tempfile.gettempdir(), 'levelezos_orarend', 'frissites_figyeles.json'); uj = None
        try:
            with open(gy, encoding='utf-8') as f: c = json.load(f)
            if time.time() - c['mikor'] < 86400: uj = c['verzio']
        except (OSError, ValueError, KeyError, TypeError): pass
        if uj is None:
            try: uj = legujabb(kulcs(root), timeout=timeout)[0]
            except Elerhetetlen: uj = ''
            try:
                os.makedirs(os.path.dirname(gy), exist_ok=True)
                with open(gy, 'w', encoding='utf-8') as f: json.dump({'mikor': time.time(), 'verzio': uj}, f)
            except OSError: pass
        if ujabb(uj, jelen): return f'Újabb változat érhető el: {uj} (ezen a gépen: {jelen}). Frissítés: dupla kattintás a frissit.bat fájlra.'
    except Exception: pass
    return None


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
    if os.path.exists(os.path.join(root, 'MI_VALTOZOTT.txt')): log('Hogy mi változott és mit érdemes kipróbálni: MI_VALTOZOTT.txt (most megnyílik)')
    return regi, uj, len(cs), mentes


KEZI = ('Kézi frissítés: kérd el a legújabb helyi_optimalizalo-vX.Y.Z.zip fájlt, tedd a Letöltések mappába\n'
        '(nem kell kicsomagolni), és indítsd el újra a frissit.bat fájlt.')


def megnyit(root=ROOT):
    p = os.path.join(root, 'MI_VALTOZOTT.txt')
    if os.path.exists(p) and hasattr(os, 'startfile') and not os.environ.get('ORAREND_NEM_NYIT'):
        try: os.startfile(p)
        except OSError: pass


def main(root=ROOT):
    tmp = tempfile.mkdtemp(prefix='orarend_frissit_')
    try:
        if len(sys.argv) > 1:
            zp = sys.argv[1]
            if not os.path.exists(zp): sys.exit(f'Nincs ilyen fájl: {zp}')
            print(f'Kiadási csomag: {zp}'); frissit(zp, root); megnyit(root); return
        jelen = verzio(root); print(f'A gépeden lévő változat: {jelen}'); print('A legújabb kiadás keresése a GitHubon...')
        k = kulcs(root); miert = ''
        try:
            uj, url, meret = legujabb(k)
            if szam(jelen) and not ujabb(uj, jelen):
                print(f'\nNincs teendő: a legfrissebb változat van a gépeden ({jelen}).'); return
            print(f'Új változat: {uj}. Letöltés...')
            zp = letolt(url, os.path.join(tmp, f'helyi_optimalizalo-{uj}.zip'), k, meret)
            frissit(zp, root); megnyit(root); return
        except Elerhetetlen as e:
            miert = str(e); print(f'A GitHubról most nem sikerült: {miert}.')
        h = helyi_csomag(root)
        if not h: sys.exit('\nA frissítés nem történt meg, a gépeden minden maradt, ahogy volt.\n' + KEZI)
        zp, v = h
        if szam(jelen) and not ujabb(v, jelen):
            print(f'\nA gépeden talált legújabb csomag ({v}) nem újabb a mostani változatnál ({jelen}), ezért semmi sem változott.')
            print('Hogy van-e ennél újabb kiadás, azt internet nélkül nem tudom megnézni.'); return
        print(f'Kiadási csomag a gépedről: {zp}'); frissit(zp, root); megnyit(root)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    main()
