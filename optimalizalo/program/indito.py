"""Indító: megnyitja az órarendet a böngészőben, és a háttérben kiszolgálja a felület „a saját gépen” gombjait.

  indito.py [minta] [--hatterben] [--nem-nyit] [--proba]

A --proba csak kipróbálja, hogy a kiszolgáló elindul és válaszol ezen a gépen (automata teszthez), majd kilép.
A --hatterben (az orarend.bat így indítja) ablak nélküli háttérprogramként hagyja futni a kiszolgálót, az indító ablaka
pedig rögtön bezárul. A háttérprogram a felület „A program leállítása” gombjára áll le, vagy magától, ha fél órán át
egyetlen megnyitott órarend sem jelentkezett (futó feladat közben soha). A naplója a felhasználó saját mappájában van
(LOCALAPPDATA, levelezos_orarend, indito_naplo.txt). Kapcsoló nélkül az ablak nyitva marad, a napló benne látszik, és az ablak bezárása állítja le.

Az orarend.bat indítja. Amíg a program fut, a böngészős felületről egy kattintással indítható mindaz, amihez korábban
külön indítófájl kellett: a Beállítások nézetből a teljes optimalizálás és az alapos újratervezés (run.py), a Műveletek
nézetből az igényűrlap készítése és a válaszok begyűjtése (igeny.py), a félév betöltése (felev.py, majd run.py) és a
közzétételi csomag (kozzetesz.py). A felület a futás állását is innen kérdezi le, a végén pedig megnyitja az eredményt.
A program frissítése szándékosan nem innen megy: arra a frissit.bat való.

Hogyan beszél a böngésző a programmal?
  Egy csak erről a gépről elérhető címen (127.0.0.1, véletlen kapu). A cím mellé az indító véletlen kulcsot ad a megnyitott
  lapnak (?ind=kapu.kulcs), amelyet a lap a böngésző helyi tárolójába tesz. Kulcs nélkül a program semmit sem tesz, és
  weboldalról érkező kérésre nem válaszol: más gépről vagy egy idegen weblapról semmi sem indítható el.
  A felület nem adhat meg sem parancsot, sem fájlnevet: csak az alábbi, névvel azonosított feladatok és helyek közül választhat.

Végpontok (mind a kulccsal, az X-Orarend-Kulcs fejlécben):
  GET  /allapot       fut-e éppen valami, hol tart, mi lett az utolsó feladat eredménye; a félév helyzete (mi van már meg)
  POST /indit         {mod: feladat, ...}  egyszerre egy feladat futhat
                        teljes | ujraterv   {perc, minta, beallitas: a felület beállításai és mostani órarendje}
                        kozzetesz           {orarend: a megnyitott órarend a kézi módosításokkal}
                        igeny_urlap         {hatarido, kapcsolat}
                        igeny_begyujt       {}
                        betolt              {igen: a felhasználó megerősítette-e, perc, perc_ujraterv: az utána induló futás időkerete}
  POST /leallit       a futó feladat megszakítása
  POST /megnyit       {mit: mappa | munkafuzet | kikuldes | valaszok | jelentes | eredmeny | kozzetetel | kezikonyv}
  POST /uj_munkafuzet a minta-munkafüzet másolata felev_adatok.xlsx néven, ha még nincs munkafüzet
  POST /mappa         a program mappájának megnyitása (a korábbi felületek hívják így)
  POST /kilep         a program leállítása (futó feladat közben 409)
"""
import collections, glob, http.server, json, os, pathlib, secrets, shutil, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SAJAT = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.cache'), 'levelezos_orarend')
JELZO = os.path.join(SAJAT, 'indito.json')      # a futó indító címe és kulcsa: a második indítás ebből találja meg az elsőt
NEV = 'levelezos-orarend-indito'
MAX_TEST = 20 * 1024 * 1024
MODOK = {'teljes': 'teljes optimalizálás', 'ujraterv': 'alapos újratervezés', 'kozzetesz': 'közzétételi csomag',
         'igeny_urlap': 'igényűrlap készítése', 'igeny_begyujt': 'igények begyűjtése', 'betolt': 'félév betöltése'}
MUNKAFUZET = os.path.join(ROOT, 'felev_adatok.xlsx'); IGENYEK = os.path.join(ROOT, 'igenyek')
NAPLO = os.path.join(SAJAT, 'indito_naplo.txt')
try: TETLEN = float(os.environ.get('ORAREND_TETLEN_MP') or 1800)      # háttérben: ennyi másodperc csend után áll le magától
except ValueError: TETLEN = 1800.0
KERDES = 5      # felev.py betolt --csak-kerdes: megerősítés kell, semmi sem változott


def verzio():
    try:
        with open(os.path.join(ROOT, 'VERZIO.txt'), encoding='utf-8') as f: return f.read().strip()
    except OSError: return ''


def legfrissebb_html(minta=False):
    """A legutóbbi futás böngészős felülete. Valódi félévnél a MINTA_ mappák nem számítanak."""
    fs = [f for f in glob.glob(os.path.join(ROOT, 'eredmeny', '*', 'orarend-bongeszo.html')) if os.path.basename(os.path.dirname(f)).startswith('MINTA_') == minta]
    return max(fs, key=os.path.getmtime) if fs else None


def minta_lap():
    """Vadonatúj telepítésen még egyetlen órarend sincs: a csomag kitalált minta-órarendjéből készít megnyitható lapot
    (optimalizálás nélkül, pillanatok alatt), hogy a felület és benne a Műveletek nézet azonnal elérhető legyen."""
    M = os.path.join(ROOT, 'minta')
    if not all(os.path.exists(os.path.join(M, f)) for f in ('sessions.json', 'megoldas.json')): return None
    import build_html
    nev = 'MINTA_indulo'; ki = os.path.join(ROOT, 'eredmeny', nev); os.makedirs(ki, exist_ok=True)
    for f in ('sessions.json', 'megoldas.json'): shutil.copyfile(os.path.join(M, f), os.path.join(ki, f))
    html = os.path.join(ki, 'orarend-bongeszo.html')
    build_html.build(os.path.join(ki, 'sessions.json'), os.path.join(ki, 'megoldas.json'), None, os.path.join(ROOT, 'adatok', 'template.html'), html, 'helyi-' + nev)
    return html


def lap_cime(html, kapu, kulcs, nezet='beallitasok'):
    return pathlib.Path(html).resolve().as_uri() + f'?ind={kapu}.{kulcs}#{nezet}'


def _ido(p):
    try: return round(os.path.getmtime(p))
    except OSError: return None


def _legujabb(minta_mappa, almappa):
    """A legutóbb készült (nem minta) almappa az eredmeny vagy a kozzetetel mappában."""
    ds = [d for d in glob.glob(os.path.join(ROOT, minta_mappa, '*')) if os.path.isdir(d) and not os.path.basename(d).startswith('MINTA_') and (not almappa or os.path.exists(os.path.join(d, almappa)))]
    return max(ds, key=os.path.getmtime) if ds else None


def helyzet():
    """Hol tart a félév: mi van már meg a program mappájában. A Műveletek nézet ebből mutatja a lépések állását."""
    valaszok = glob.glob(os.path.join(IGENYEK, 'valaszok', '**', '*.json'), recursive=True)
    jel = glob.glob(os.path.join(IGENYEK, 'begyujtes_*.txt')); er = _legujabb('eredmeny', 'orarend-bongeszo.html'); kz = _legujabb('kozzetetel', None)
    return dict(munkafuzet=_ido(MUNKAFUZET), minta_munkafuzet=os.path.exists(os.path.join(ROOT, 'minta', 'felev_adatok_minta.xlsx')),
                felev=_ido(os.path.join(ROOT, 'adatok', 'sessions.json')), urlap=_ido(os.path.join(IGENYEK, 'kikuldes', 'igenyurlap.html')),
                valaszok=len(valaszok), valasz_ido=max((_ido(f) or 0 for f in valaszok), default=None), begyujtes=max((_ido(f) or 0 for f in jel), default=None),
                orarend=_ido(er) if er else None, kozzetetel=_ido(kz) if kz else None, kezikonyv=os.path.exists(os.path.join(ROOT, 'KEZIKONYV.pdf')))


def _szoveg(x, nev, hossz=200):
    if x is None: return ''
    if not isinstance(x, str) or len(x) > hossz or any(ord(c) < 32 for c in x): raise ValueError(f'hibás mező: {nev}')
    return x.strip()


class Futas:
    """Egyszerre egy feladat futhat. Az állapotot a kiszolgáló szálai olvassák, ezért minden a zár alatt változik.
    Egy feladat egy vagy több egymás utáni programfutás (lépés); a tervét egy generátor adja: parancsot ad ki, a kilépési
    kódot kapja vissza, a végén pedig az eredmény leírásával tér vissza (vagy None-nal, ha a lépés hibával állt le)."""

    def __init__(self, kapu=0, kulcs=''):
        self.zar = threading.Lock(); self.proc = None; self.kapu = kapu; self.kulcs = kulcs; self.fut = False
        self.id = 0; self.mod = None; self.perc = None; self.minta = False; self.kezdet = None; self.lepes_kezdet = None; self.lepes = None
        self.sorok = collections.deque(maxlen=400); self.veg = None; self.megszakitva = False; self.utolso_mappa = {}
        self.hatter = False; self.utolso_keres = time.time(); self.kilep = threading.Event()

    def allapot(self):
        with self.zar:
            fut = self.fut
            A = dict(program=NEV, verzio=verzio(), mappa=ROOT, hatter=self.hatter, fut=fut, id=self.id, mod=self.mod, perc=self.perc, minta=self.minta, lepes=self.lepes if fut else None,
                     eltelt=round(time.time() - self.lepes_kezdet, 1) if fut else None, sorok=[s for s in list(self.sorok)[-12:]], veg=self.veg)
        A['helyzet'] = helyzet(); return A

    # ---- a feladatok tervei
    def _py(self, *a): return [sys.executable, '-u', os.path.join(HERE, a[0])] + list(a[1:])

    def _run_lepes(self, mod, perc, minta, bf, munka):
        ered = os.path.join(munka, 'eredmeny.json')
        if os.path.exists(ered): os.remove(ered)
        p = self._py('run.py', '--mod', mod, '--nem-nyit', '--eredmeny-ide', ered) + (['--perc', f'{perc:g}'] if perc else []) + (['--minta'] if minta else []) + (['--beallitas', bf] if bf else [])
        with self.zar: self.lepes = MODOK[mod]; self.perc = perc or (3 if mod == 'ujraterv' else 10)
        kod = yield p
        try:
            with open(ered, encoding='utf-8') as f: E = json.load(f)
        except (OSError, ValueError): E = None
        if kod != 0 or not E: return None
        return dict(ok=True, mappa=E['mappa'], cim=lap_cime(E['html'], self.kapu, self.kulcs), osszegzes=E.get('osszegzes'), puha_napigeny=bool(E.get('relaxed')), elmozditva=E.get('moved'), allapot=E.get('status'))

    def _terv_run(self, B, munka, mod):
        minta = bool(B.get('minta')); bf = None; beallitas = B.get('beallitas')
        if beallitas is not None:
            # A valódi félév beállításai oda kerülnek, ahol a futtat.bat is keresi: a következő kézi indítás is ezekkel számol.
            hova = munka if minta else os.path.join(ROOT, 'beallitasok'); os.makedirs(hova, exist_ok=True)
            bf = os.path.join(hova, 'orarend-beallitasok-bongeszobol.json')
            with open(bf, 'w', encoding='utf-8') as f: json.dump(beallitas, f, ensure_ascii=False)
        return (yield from self._run_lepes(mod, B['perc'], minta, bf, munka))

    def _terv_kozzetesz(self, B, munka):
        X = B['orarend']; minta = bool(X.get('minta'))
        # A valódi órarend oda kerül, ahol a kozzetesz.bat is keresi; a minta csak ideiglenes mappába.
        hova = munka if minta else os.path.join(ROOT, 'beallitasok'); os.makedirs(hova, exist_ok=True)
        f = os.path.join(hova, 'orarend-kozzetetel-bongeszobol.json'); ered = os.path.join(munka, 'kozzetetel.json')
        with open(f, 'w', encoding='utf-8') as fh: json.dump(X, fh, ensure_ascii=False)
        kod = yield self._py('kozzetesz.py', '--forras', f, '--nem-nyit', '--eredmeny-ide', ered)
        try:
            with open(ered, encoding='utf-8') as fh: E = json.load(fh)
        except (OSError, ValueError): E = None
        if kod != 0 or not E: return None
        self.utolso_mappa['kozzetetel'] = E['mappa']
        return dict(ok=True, mappa=E['mappa'], fajlok=len(E.get('fajlok') or []), figyelmeztetesek=(E.get('figyelmeztetesek') or [])[:40], pdf_hiany=E.get('pdf_hiany') or '')

    def _terv_igeny_urlap(self, B, munka):
        kod = yield self._py('igeny.py', 'urlap', MUNKAFUZET, '--oktatonkent', '--hatarido', B['hatarido'], '--kapcsolat', B['kapcsolat'])
        return dict(ok=True, mappa=os.path.join(IGENYEK, 'kikuldes'), szoveg=self._kiiras()) if kod == 0 else None

    def _terv_igeny_begyujt(self, B, munka):
        os.makedirs(os.path.join(IGENYEK, 'valaszok'), exist_ok=True)
        kod = yield self._py('igeny.py', 'begyujt', os.path.join(IGENYEK, 'valaszok'), MUNKAFUZET)
        # 2: volt hibás válasz (az nem került be), de a begyűjtés lefutott és a jelentés elkészült
        return dict(ok=True, hibas_valasz=kod == 2, mappa=IGENYEK, szoveg=self._kiiras()) if kod in (0, 2) else None

    def _terv_betolt(self, B, munka):
        with self.zar: self.lepes = 'a munkafüzet ellenőrzése és betöltése'
        kod = yield self._py('felev.py', 'betolt', MUNKAFUZET, '--igen' if B.get('igen') else '--csak-kerdes')
        if kod == KERDES: return dict(ok=False, kerdes=True, szoveg=self._kiiras())
        if kod == 2: return dict(ok=True, nincs_valtozas=True, szoveg=self._kiiras())
        if kod not in (0, 4): return None
        # 0: új adatkészlet, teljes optimalizálás kell; 4: a kész órarend megmaradt, csak az új és a megváltozott alkalmak kapnak helyet
        veg = yield from self._run_lepes('teljes' if kod == 0 else 'ujraterv', B.get('perc') if kod == 0 else B.get('perc_ujraterv'), False, None, munka)
        if veg: veg.update(megtartva=kod == 4, cim=veg['cim'].rsplit('#', 1)[0] + '#attekintes')
        return veg

    def _kiiras(self, n=200):
        with self.zar: return [s for s in self.sorok if s.strip()][-n:]

    def indit(self, mod, B):
        if mod not in MODOK: raise ValueError('ismeretlen mód')
        B = dict(B)
        for k in ('perc', 'perc_ujraterv'):
            if (k == 'perc' and mod in ('teljes', 'ujraterv')) or (mod == 'betolt' and B.get(k) is not None):
                try: B[k] = float(B.get(k))
                except (TypeError, ValueError): raise ValueError('az időkeret nem szám')
                if not (0.05 <= B[k] <= 600): raise ValueError('az időkeret 0,05 és 600 perc között lehet')
        if B.get('beallitas') is not None and not isinstance(B['beallitas'], dict): raise ValueError('hibás beállítások')
        if mod == 'kozzetesz':
            X = B.get('orarend')
            if not isinstance(X, dict) or X.get('tipus') != 'orarend-kozzetetel' or not isinstance(X.get('sessions'), list): raise ValueError('hiányzik a közzéteendő órarend')
        if mod == 'igeny_urlap': B['hatarido'] = _szoveg(B.get('hatarido'), 'határidő'); B['kapcsolat'] = _szoveg(B.get('kapcsolat'), 'kapcsolat')
        if mod in ('igeny_urlap', 'igeny_begyujt', 'betolt') and not os.path.exists(MUNKAFUZET):
            raise ValueError('nincs meg a félév munkafüzete (felev_adatok.xlsx) a program mappájában')
        with self.zar:
            if self.fut: raise RuntimeError('már fut egy feladat, előbb várd meg vagy szakítsd meg')
            munka = tempfile.mkdtemp(prefix='orarend_indito_')
            self.fut = True; self.id += 1; self.mod = mod; self.perc = B.get('perc') if mod in ('teljes', 'ujraterv') else None; self.minta = bool(B.get('minta')) and mod in ('teljes', 'ujraterv'); self.lepes = MODOK[mod]
            self.kezdet = self.lepes_kezdet = time.time(); self.sorok.clear(); self.veg = None; self.megszakitva = False
        terv = {'teljes': lambda: self._terv_run(B, munka, 'teljes'), 'ujraterv': lambda: self._terv_run(B, munka, 'ujraterv'), 'kozzetesz': lambda: self._terv_kozzetesz(B, munka),
                'igeny_urlap': lambda: self._terv_igeny_urlap(B, munka), 'igeny_begyujt': lambda: self._terv_igeny_begyujt(B, munka), 'betolt': lambda: self._terv_betolt(B, munka)}[mod]
        threading.Thread(target=self._figyel, args=(terv, munka), daemon=True).start()
        print(f'\n--- A böngészőből indítva: {MODOK[mod]}' + (f", {B['perc']:g} perc" if B.get('perc') else '') + (' (MINTA-ADATOK)' if self.minta else '') + ' ---', flush=True)
        return self.id

    def _figyel(self, terv, munka):
        veg = None; kod = None
        try:
            g = terv(); parancs = next(g)
            while True:
                with self.zar:
                    if self.megszakitva: break
                    self.lepes_kezdet = time.time()
                    self.proc = proc = subprocess.Popen(parancs, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding='utf-8', errors='replace',
                                                        env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8'))
                for sor in proc.stdout:
                    sor = sor.rstrip('\r\n')
                    with self.zar: self.sorok.append(sor)
                    print(sor, flush=True)
                kod = proc.wait()
                with self.zar: self.proc = None
                parancs = g.send(kod)
        except StopIteration as e: veg = e.value
        except Exception as e:      # a feladat előkészítése nem sikerült (például nem írható a mappa)
            with self.zar: self.sorok.append(f'NEM SIKERÜLT: {e}')
        with self.zar:
            alap = dict(mod=self.mod, minta=self.minta, mp=round(time.time() - self.kezdet))
            if self.megszakitva: veg = dict(ok=False, megszakitva=True)
            elif veg is None:
                szoveg = [s.strip() for s in self.sorok if s.strip()]; hiba = next((s for s in reversed(szoveg) if s.startswith('NEM SIKERÜLT')), None)
                veg = dict(ok=False, hiba=hiba or ' '.join(szoveg[-3:]) or f'a program {kod} kóddal állt le', szoveg=szoveg[-200:])
            if veg.get('ok') and veg.get('mappa'): self.utolso_mappa[self.mod] = veg['mappa']
            self.veg = dict(alap, **veg); self.proc = None; self.fut = False
        shutil.rmtree(munka, ignore_errors=True)
        print('--- ' + ('Kész.' if veg.get('ok') else 'Megszakítva.' if veg.get('megszakitva') else 'Megerősítésre vár a böngészőben.' if veg.get('kerdes') else 'Nem sikerült.')
              + ' ---\n', flush=True)

    def leallit(self):
        with self.zar:
            if not self.fut: return False
            self.megszakitva = True; p = self.proc
        if p is not None: p.terminate()
        return True


def megnyit(mit, F=None):
    """Egy névvel azonosított hely megnyitása a fájlkezelőben (mappa) vagy a hozzárendelt programban (munkafüzet, kézikönyv).
    A felület csak ezek közül választhat, útvonalat nem adhat meg. Visszaad: (sikerült-e, útvonal)."""
    kz = (F.utolso_mappa.get('kozzetetel') if F else None) or _legujabb('kozzetetel', None)
    jel = sorted(glob.glob(os.path.join(IGENYEK, 'begyujtes_*.txt')))
    hely = dict(mappa=ROOT, munkafuzet=MUNKAFUZET, kikuldes=os.path.join(IGENYEK, 'kikuldes'), valaszok=os.path.join(IGENYEK, 'valaszok'), jelentes=jel[-1] if jel else None,
                eredmeny=_legujabb('eredmeny', 'orarend-bongeszo.html'), kozzetetel=kz, kezikonyv=os.path.join(ROOT, 'KEZIKONYV.pdf')).get(mit)
    if mit == 'valaszok' and os.path.exists(MUNKAFUZET): os.makedirs(hely, exist_ok=True)
    if not hely or not os.path.exists(hely): return False, None
    if os.environ.get('ORAREND_NEM_NYIT'): return True, hely      # automata tesztben nem nyílik ablak
    try:
        if os.name == 'nt': os.startfile(hely)  # noqa: S606
        else: subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', hely], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, hely
    except Exception: return False, hely


def mappa_megnyit(): return megnyit('mappa')[0]


def uj_munkafuzet():
    """A minta-munkafüzet másolata felev_adatok.xlsx néven. Meglévő munkafüzetet soha nem ír felül."""
    minta = os.path.join(ROOT, 'minta', 'felev_adatok_minta.xlsx')
    if os.path.exists(MUNKAFUZET): raise ValueError('már van munkafüzet (felev_adatok.xlsx), nem írom felül')
    if not os.path.exists(minta): raise ValueError('nincs meg a minta-munkafüzet (minta\\felev_adatok_minta.xlsx); a frissit.bat visszateszi')
    shutil.copyfile(minta, MUNKAFUZET)


def kezelo(F):
    class K(http.server.BaseHTTPRequestHandler):
        server_version = 'OrarendIndito'; protocol_version = 'HTTP/1.1'

        def log_message(self, *a): pass

        def _cors(self):
            # Csak a fájlból megnyitott lap (Origin: null) kap választ, amelyet a böngésző el is olvashat; weboldal nem.
            if self.headers.get('Origin') == 'null':
                self.send_header('Access-Control-Allow-Origin', 'null'); self.send_header('Vary', 'Origin')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Orarend-Kulcs'); self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
                self.send_header('Access-Control-Allow-Private-Network', 'true'); self.send_header('Access-Control-Max-Age', '600')

        def _valasz(self, kod, obj=None):
            test = json.dumps(obj if obj is not None else {}, ensure_ascii=False).encode('utf-8')
            self.send_response(kod); self._cors(); self.send_header('Content-Type', 'application/json; charset=utf-8'); self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(test))); self.end_headers(); self.wfile.write(test)

        def _jogos(self):
            if self.headers.get('Origin') not in (None, 'null'): self._valasz(403, dict(hiba='innen nem érhető el')); return False
            if (self.headers.get('Host') or '').split(':')[0] not in ('127.0.0.1', 'localhost'): self._valasz(403, dict(hiba='innen nem érhető el')); return False
            if not secrets.compare_digest(self.headers.get('X-Orarend-Kulcs') or '', F.kulcs): self._valasz(401, dict(program=NEV, hiba='kulcs')); return False
            F.utolso_keres = time.time()      # egy megnyitott órarend jelentkezett: a háttérprogram addig nem áll le magától
            return True

        def do_OPTIONS(self):
            self.send_response(204); self._cors(); self.send_header('Content-Length', '0'); self.end_headers()

        def do_GET(self):
            if not self._jogos(): return
            if self.path.split('?')[0] == '/allapot': return self._valasz(200, F.allapot())
            self._valasz(404, dict(hiba='nincs ilyen'))

        def do_POST(self):
            try: n = int(self.headers.get('Content-Length') or 0)
            except ValueError: n = -1
            if n < 0 or n > MAX_TEST: self.close_connection = True; return self._valasz(413, dict(hiba='túl nagy kérés'))
            nyers = self.rfile.read(n) if n else b''
            if not self._jogos(): return
            try: B = json.loads(nyers.decode('utf-8')) if nyers else {}
            except ValueError: return self._valasz(400, dict(hiba='hibás kérés'))
            if not isinstance(B, dict): return self._valasz(400, dict(hiba='hibás kérés'))
            ut = self.path.split('?')[0]
            if ut == '/indit':
                try: F.indit(B.get('mod'), B)
                except ValueError as e: return self._valasz(400, dict(hiba=str(e)))
                except RuntimeError as e: return self._valasz(409, dict(hiba=str(e)))
                except OSError as e: return self._valasz(500, dict(hiba=f'a feladat nem indítható: {e}'))
                return self._valasz(200, F.allapot())
            if ut == '/leallit': F.leallit(); return self._valasz(200, F.allapot())
            if ut == '/mappa': return self._valasz(200, dict(ok=mappa_megnyit()))
            if ut == '/kilep':
                with F.zar: fut = F.fut
                if fut: return self._valasz(409, dict(hiba='most fut egy feladat; előbb várd meg vagy szakítsd meg'))
                self._valasz(200, dict(ok=True)); F.kilep.set(); return
            if ut == '/megnyit':
                ok, hely = megnyit(B.get('mit') if isinstance(B.get('mit'), str) else '', F)
                return self._valasz(200, dict(ok=ok, hely=hely))
            if ut == '/uj_munkafuzet':
                try: uj_munkafuzet()
                except ValueError as e: return self._valasz(400, dict(hiba=str(e)))
                except OSError as e: return self._valasz(500, dict(hiba=f'a munkafüzet nem hozható létre: {e}'))
                return self._valasz(200, F.allapot())
            self._valasz(404, dict(hiba='nincs ilyen'))
    return K


def mar_fut():
    """Ha ebből a mappából már fut indító, visszaadja a címét (kapu, kulcs); különben None."""
    try:
        with open(JELZO, encoding='utf-8') as f: J = json.load(f)
        if os.path.normcase(J.get('mappa', '')) != os.path.normcase(ROOT): return None
        k = urllib.request.Request(f"http://127.0.0.1:{int(J['kapu'])}/allapot", headers={'X-Orarend-Kulcs': J['kulcs']})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(k, timeout=2) as r: A = json.load(r)
        return (int(J['kapu']), J['kulcs'], A) if A.get('program') == NEV else None
    except Exception: return None


def _kuld(kapu, kulcs, ut):
    k = urllib.request.Request(f'http://127.0.0.1:{kapu}{ut}', data=b'{}', headers={'X-Orarend-Kulcs': kulcs, 'Content-Type': 'application/json'})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(k, timeout=3) as r: return json.load(r)


def hatterbe(html, nezet, minta):
    """A kiszolgálót ablak nélküli, ettől a folyamattól független háttérprogramként indítja el, és megvárja, hogy válaszoljon.
    Windowson a Python ablak nélküli változatával (pythonw.exe); ha az nincs meg, None-t ad vissza (az indító ablaka marad nyitva)."""
    py = sys.executable; extra = {}
    if os.name == 'nt':
        py = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        if not os.path.exists(py): return None
        extra = dict(creationflags=0x00000008 | 0x00000200)      # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP: az indító ablakának bezárása nem állítja le
    else: extra = dict(start_new_session=True)
    try: os.remove(JELZO)
    except OSError: pass
    subprocess.Popen([py, os.path.abspath(__file__), '--szolgal', html, nezet] + (['minta'] if minta else []) + [a for a in sys.argv[1:] if a == '--nem-nyit'],
                     cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **extra)
    for _ in range(100):
        van = mar_fut()
        if van: return van
        time.sleep(0.2)
    return False


def kiszolgalo(kulcs=None):
    """Elindítja a kiszolgálót egy szabad kapun; visszaadja (kiszolgáló, futáskezelő)."""
    F = Futas(kulcs=kulcs or secrets.token_urlsafe(24))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), kezelo(F)); srv.daemon_threads = True; F.kapu = srv.server_address[1]
    return srv, F


def main():
    minta = 'minta' in sys.argv[1:]; nem_nyit = '--nem-nyit' in sys.argv[1:] or bool(os.environ.get('ORAREND_NEM_NYIT'))
    html = legfrissebb_html(minta); nezet = 'beallitasok'
    if not html and not minta and not os.path.exists(os.path.join(ROOT, 'adatok', 'sessions.json')) and legfrissebb_html(True):
        minta = True; html = legfrissebb_html(True); nezet = 'muveletek'
        print('Még nincs betöltött saját félév, ezért a kitalált MINTA-órarend nyílik meg.\n'
              'A saját félév betöltése a böngészőben, a Műveletek nézetből indítható.\n')
    if not html:
        # Vadonatúj telepítés: a kitalált minta-órarend nyílik meg, és a Műveletek nézetből indítható a saját félév betöltése.
        try: html = minta_lap()
        except Exception as e: print(f'A minta-órarend lapját nem sikerült elkészíteni ({e}).')
        if html: minta = True; nezet = 'muveletek'; print('Még nincs órarend ebben a mappában, ezért a kitalált MINTA-órarend nyílik meg.\n'
                                     'A saját félév betöltése a böngészőben, a Műveletek nézetből indítható.\n')
    if not html:
        print('Még nincs megnyitható órarend ebben a mappában.\n'
              '  Saját félév:   töltsd ki a felev_adatok.xlsx munkafüzetet, majd indítsd el a betolt.bat fájlt\n'
              '                 (ha a félév már be van töltve: futtat.bat).\n'
              '  Kipróbálás kitalált adatokkal:   minta_futtat.bat, utána újra ez az indító.\n'
              '  A részletek az OLVASSEL.txt fájlban vannak.')
        if not nem_nyit: mappa_megnyit()
        return 1
    try:      # frissítés után a korábban készült órarendfájl még a régi felületet hordozza: megnyitás előtt a mostanira cseréljük
        import build_html
        if build_html.felulet_frissit(html, os.path.join(ROOT, 'adatok', 'template.html')):
            print(f'Az órarend felülete a program mostani változatára frissült ({verzio() or "ismeretlen változat"}). Az órarend és a kézi módosítások változatlanok.\n'
                  '  Ha az órarend már nyitva volt a böngészőben, töltsd újra a lapot (F5).\n')
    except Exception as e:
        print(f'Az órarend felületét nem sikerült frissíteni ({e}); a korábbi felülettel nyílik meg.\n')
    van = mar_fut()
    if van and van[2].get('verzio') != verzio() and not van[2].get('fut') and '--proba' not in sys.argv[1:]:
        # Frissítés előtt indított, régebbi változatú program fut még a háttérben: leállítjuk, és a mostani indul el helyette.
        try: _kuld(van[0], van[1], '/kilep')
        except Exception: pass
        for _ in range(50):
            if not mar_fut(): break
            time.sleep(0.2)
        van = mar_fut()
        if not van: print('A háttérben futó korábbi programváltozatot leállítottam, a mostani indul el.\n')
    if van:
        print('A program már fut, az órarendet megnyitom a böngészőben.')
        if not nem_nyit: webbrowser.open(lap_cime(html, van[0], van[1], nezet))
        else: print('CIM ' + lap_cime(html, van[0], van[1], nezet), flush=True)
        return 0
    if '--proba' in sys.argv[1:]:
        srv, F = kiszolgalo()
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        k = urllib.request.Request(f'http://127.0.0.1:{F.kapu}/allapot', headers={'X-Orarend-Kulcs': F.kulcs})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(k, timeout=5) as r: A = json.load(r)
        srv.shutdown(); print('INDITO RENDBEN' if A.get('program') == NEV and A.get('fut') is False else 'INDITO HIBA', flush=True); return 0
    if '--hatterben' in sys.argv[1:]:
        van = hatterbe(html, nezet, minta)
        if van:
            print('LEVELEZŐS ÓRAREND' + (' – MINTA-ADATOK' if minta else '') + '\nA program a háttérben fut, az órarend megnyílik a böngészőben. Ez az ablak bezárható.\n'
                  'Leállítás: a böngészőben a Műveletek vagy a Beállítások nézet tetején „A program leállítása”.', flush=True)
            if nem_nyit: print('CIM ' + lap_cime(html, van[0], van[1], nezet), flush=True)
            return 0
        if van is False:
            print(f'A program nem indult el a háttérben. A részletek: {NAPLO}\nMost ebben az ablakban indítom el; amíg dolgozol, hagyd nyitva.\n')
    return szolgal(html, nezet, minta, nem_nyit, hatter=False)


def szolgal(html, nezet, minta, nem_nyit, hatter):
    """A kiszolgáló futtatása: előtérben (az ablak bezárásáig) vagy háttérprogramként (leállításig, illetve tétlenségig)."""
    srv, F = kiszolgalo(); F.hatter = hatter
    os.makedirs(SAJAT, exist_ok=True)
    with open(JELZO, 'w', encoding='utf-8') as f: json.dump(dict(mappa=ROOT, kapu=F.kapu, kulcs=F.kulcs, pid=os.getpid()), f)
    cim = lap_cime(html, F.kapu, F.kulcs, nezet)
    if hatter: print(f'=== {time.strftime("%Y-%m-%d %H:%M:%S")}  indul ({verzio() or "ismeretlen változat"}), órarend: {html}', flush=True)
    else:
        print('LEVELEZŐS ÓRAREND' + (' – MINTA-ADATOK' if minta else '') + '\n' + '=' * 60)
        print(f'Megnyitom a böngészőben: {html}\n')
        print('Hagyd nyitva ezt az ablakot, amíg az órarenddel dolgozol:\n'
              '  a böngészőben a Műveletek nézet gombjai (igényűrlap, begyűjtés, félév betöltése, közzétételi csomag) és a\n'
              '  Beállítások nézet „a saját gépen” gombjai (teljes optimalizálás, alapos újratervezés) ezen az ablakon\n'
              '  keresztül indítják a programot, és itt látszik a futás naplója is.\n'
              'Kilépés: az ablak bezárása (vagy Ctrl+C). Az órarend ettől még megnyitva marad a böngészőben.\n', flush=True)
    if not nem_nyit: webbrowser.open(cim)
    elif not hatter: print('CIM ' + cim, flush=True)

    def or_():      # leállítás kérésre, háttérben tétlenség után is; futó feladat közben soha
        while True:
            if F.kilep.wait(5): break
            with F.zar: fut = F.fut
            if fut: F.utolso_keres = time.time()
            elif hatter and time.time() - F.utolso_keres > TETLEN:
                print(f'=== {time.strftime("%Y-%m-%d %H:%M:%S")}  {TETLEN / 60:g} perce egyetlen megnyitott órarend sem jelentkezett: leállok.', flush=True); break
        srv.shutdown()
    threading.Thread(target=or_, daemon=True).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\nKilépés.')
    finally:
        F.leallit()
        try: os.remove(JELZO)
        except OSError: pass
        if hatter: print(f'=== {time.strftime("%Y-%m-%d %H:%M:%S")}  leállt', flush=True)
    return 0


def szolgal_fo():
    """A háttérprogram belépési pontja (indito.py --szolgal html nézet [minta] [--nem-nyit]): nincs ablaka, ezért minden kiírás a naplóba megy."""
    os.makedirs(SAJAT, exist_ok=True)
    try:
        if os.path.getsize(NAPLO) > 1024 * 1024: os.replace(NAPLO, NAPLO + '.elozo')
    except OSError: pass
    sys.stdout = sys.stderr = open(NAPLO, 'a', encoding='utf-8', buffering=1, errors='replace')
    a = sys.argv[2:]
    try: return szolgal(a[0], a[1], 'minta' in a[2:], '--nem-nyit' in a[2:] or bool(os.environ.get('ORAREND_NEM_NYIT')), hatter=True)
    except Exception:
        import traceback; traceback.print_exc(); return 1


if __name__ == '__main__':
    sys.exit(szolgal_fo() if sys.argv[1:2] == ['--szolgal'] else main())
