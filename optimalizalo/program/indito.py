"""Indító: megnyitja az órarendet a böngészőben, és a háttérben kiszolgálja a felület „a saját gépen” gombjait.

  indito.py [minta] [--nem-nyit] [--proba]

A --proba csak kipróbálja, hogy a kiszolgáló elindul és válaszol ezen a gépen (automata teszthez), majd kilép.

Az orarend.bat indítja. Amíg az ablaka nyitva van, a böngészős felület Beállítások nézetéből egy kattintással
indítható a teljes optimalizálás és az alapos újratervezés (ugyanaz a program fut, mint a futtat.bat és az
ujratervez.bat mögött: run.py). A felület a futás állását is innen kérdezi le, a végén pedig megnyitja az új órarendet.

Hogyan beszél a böngésző a programmal?
  Egy csak erről a gépről elérhető címen (127.0.0.1, véletlen kapu). A cím mellé az indító véletlen kulcsot ad a megnyitott
  lapnak (?ind=kapu.kulcs), amelyet a lap a böngésző helyi tárolójába tesz. Kulcs nélkül a program semmit sem tesz, és
  weboldalról érkező kérésre nem válaszol: más gépről vagy egy idegen weblapról a futás nem indítható el.

Végpontok (mind a kulccsal, az X-Orarend-Kulcs fejlécben):
  GET  /allapot    fut-e éppen valami, hol tart, mi lett az utolsó futás eredménye
  POST /indit      {mod: teljes|ujraterv, perc, minta, beallitas: a felület beállításai és mostani órarendje}
  POST /leallit    a futó optimalizálás megszakítása (eredmény nélkül)
  POST /mappa      a program mappájának megnyitása a fájlkezelőben
"""
import collections, glob, http.server, json, os, pathlib, secrets, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SAJAT = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.cache'), 'levelezos_orarend')
JELZO = os.path.join(SAJAT, 'indito.json')      # a futó indító címe és kulcsa: a második indítás ebből találja meg az elsőt
NEV = 'levelezos-orarend-indito'
MAX_TEST = 20 * 1024 * 1024
MODOK = {'teljes': 'teljes optimalizálás', 'ujraterv': 'alapos újratervezés'}


def verzio():
    try:
        with open(os.path.join(ROOT, 'VERZIO.txt'), encoding='utf-8') as f: return f.read().strip()
    except OSError: return ''


def legfrissebb_html(minta=False):
    """A legutóbbi futás böngészős felülete. Valódi félévnél a MINTA_ mappák nem számítanak."""
    fs = [f for f in glob.glob(os.path.join(ROOT, 'eredmeny', '*', 'orarend-bongeszo.html')) if os.path.basename(os.path.dirname(f)).startswith('MINTA_') == minta]
    return max(fs, key=os.path.getmtime) if fs else None


def lap_cime(html, kapu, kulcs):
    return pathlib.Path(html).resolve().as_uri() + f'?ind={kapu}.{kulcs}#beallitasok'


class Futas:
    """Egyszerre egy optimalizálás futhat. Az állapotot a kiszolgáló szálai olvassák, ezért minden a zár alatt változik."""

    def __init__(self, kapu=0, kulcs=''):
        self.zar = threading.Lock(); self.proc = None; self.kapu = kapu; self.kulcs = kulcs
        self.id = 0; self.mod = None; self.perc = None; self.minta = False; self.kezdet = None
        self.sorok = collections.deque(maxlen=400); self.veg = None; self.megszakitva = False

    def allapot(self):
        with self.zar:
            fut = self.proc is not None
            return dict(program=NEV, verzio=verzio(), mappa=ROOT, fut=fut, id=self.id, mod=self.mod, perc=self.perc, minta=self.minta,
                        eltelt=round(time.time() - self.kezdet, 1) if fut else None, sorok=[s for s in list(self.sorok)[-12:]], veg=self.veg)

    def indit(self, mod, perc, minta, beallitas):
        if mod not in MODOK: raise ValueError('ismeretlen mód')
        try: perc = float(perc)
        except (TypeError, ValueError): raise ValueError('az időkeret nem szám')
        if not (0.05 <= perc <= 600): raise ValueError('az időkeret 0,05 és 600 perc között lehet')
        if beallitas is not None and not isinstance(beallitas, dict): raise ValueError('hibás beállítások')
        with self.zar:
            if self.proc is not None: raise RuntimeError('már fut egy optimalizálás, előbb várd meg vagy szakítsd meg')
            munka = tempfile.mkdtemp(prefix='orarend_indito_'); ered = os.path.join(munka, 'eredmeny.json')
            parancs = [sys.executable, '-u', os.path.join(HERE, 'run.py'), '--mod', mod, '--perc', f'{perc:g}', '--nem-nyit', '--eredmeny-ide', ered]
            if minta: parancs.append('--minta')
            if beallitas is not None:
                # A valódi félév beállításai oda kerülnek, ahol a futtat.bat is keresi: a következő kézi indítás is ezekkel számol.
                hova = munka if minta else os.path.join(ROOT, 'beallitasok'); os.makedirs(hova, exist_ok=True)
                bf = os.path.join(hova, 'orarend-beallitasok-bongeszobol.json')
                with open(bf, 'w', encoding='utf-8') as f: json.dump(beallitas, f, ensure_ascii=False)
                parancs += ['--beallitas', bf]
            self.proc = subprocess.Popen(parancs, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, encoding='utf-8', errors='replace',
                                         env=dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8'))
            self.id += 1; self.mod = mod; self.perc = perc; self.minta = bool(minta); self.kezdet = time.time(); self.sorok.clear(); self.veg = None; self.megszakitva = False
            threading.Thread(target=self._figyel, args=(self.proc, ered, munka), daemon=True).start()
            print(f'\n--- A böngészőből indítva: {MODOK[mod]}, {perc:g} perc' + (' (MINTA-ADATOK)' if minta else '') + ' ---', flush=True)
            return self.id

    def _figyel(self, proc, ered, munka):
        for sor in proc.stdout:
            sor = sor.rstrip('\r\n')
            with self.zar: self.sorok.append(sor)
            print(sor, flush=True)
        kod = proc.wait(); veg = dict(mod=self.mod, minta=self.minta, mp=round(time.time() - self.kezdet))
        try:
            with open(ered, encoding='utf-8') as f: E = json.load(f)
        except (OSError, ValueError): E = None
        with self.zar:
            if kod == 0 and E:
                veg.update(ok=True, mappa=E['mappa'], cim=lap_cime(E['html'], self.kapu, self.kulcs), osszegzes=E.get('osszegzes'), puha_napigeny=bool(E.get('relaxed')), elmozditva=E.get('moved'), allapot=E.get('status'))
            elif self.megszakitva: veg.update(ok=False, megszakitva=True)
            else:
                szoveg = [s.strip() for s in self.sorok if s.strip()]; hiba = next((s for s in reversed(szoveg) if s.startswith('NEM SIKERÜLT')), None)
                veg.update(ok=False, hiba=hiba or ' '.join(szoveg[-3:]) or f'a program {kod} kóddal állt le')
            self.veg = veg; self.proc = None
        import shutil; shutil.rmtree(munka, ignore_errors=True)
        print('--- ' + ('Kész. A böngészőben megnyitható az új órarend.' if veg.get('ok') else 'Megszakítva.' if veg.get('megszakitva') else 'Nem sikerült.') + ' Az ablak maradjon nyitva, amíg az órarenddel dolgozol. ---\n', flush=True)

    def leallit(self):
        with self.zar:
            if self.proc is None: return False
            self.megszakitva = True; p = self.proc
        p.terminate(); return True


def mappa_megnyit():
    try:
        if os.name == 'nt': os.startfile(ROOT)  # noqa: S606
        else: subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception: return False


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
                try: F.indit(B.get('mod'), B.get('perc'), bool(B.get('minta')), B.get('beallitas'))
                except ValueError as e: return self._valasz(400, dict(hiba=str(e)))
                except RuntimeError as e: return self._valasz(409, dict(hiba=str(e)))
                return self._valasz(200, F.allapot())
            if ut == '/leallit': F.leallit(); return self._valasz(200, F.allapot())
            if ut == '/mappa': return self._valasz(200, dict(ok=mappa_megnyit()))
            self._valasz(404, dict(hiba='nincs ilyen'))
    return K


def mar_fut():
    """Ha ebből a mappából már fut indító, visszaadja a címét (kapu, kulcs); különben None."""
    try:
        with open(JELZO, encoding='utf-8') as f: J = json.load(f)
        if os.path.normcase(J.get('mappa', '')) != os.path.normcase(ROOT): return None
        k = urllib.request.Request(f"http://127.0.0.1:{int(J['kapu'])}/allapot", headers={'X-Orarend-Kulcs': J['kulcs']})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(k, timeout=2) as r: A = json.load(r)
        return (int(J['kapu']), J['kulcs']) if A.get('program') == NEV else None
    except Exception: return None


def kiszolgalo(kulcs=None):
    """Elindítja a kiszolgálót egy szabad kapun; visszaadja (kiszolgáló, futáskezelő)."""
    F = Futas(kulcs=kulcs or secrets.token_urlsafe(24))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), kezelo(F)); srv.daemon_threads = True; F.kapu = srv.server_address[1]
    return srv, F


def main():
    minta = 'minta' in sys.argv[1:]; nem_nyit = '--nem-nyit' in sys.argv[1:] or bool(os.environ.get('ORAREND_NEM_NYIT'))
    html = legfrissebb_html(minta)
    if not html and not minta and not os.path.exists(os.path.join(ROOT, 'adatok', 'sessions.json')) and legfrissebb_html(True):
        minta = True; html = legfrissebb_html(True)
        print('Még nincs betöltött saját félév, ezért a kitalált MINTA-órarend nyílik meg.\n')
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
    if van:
        print('Az indító már fut egy másik ablakban, az órarendet megnyitom a böngészőben.')
        if not nem_nyit: webbrowser.open(lap_cime(html, *van))
        return 0
    srv, F = kiszolgalo()
    if '--proba' in sys.argv[1:]:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        k = urllib.request.Request(f'http://127.0.0.1:{F.kapu}/allapot', headers={'X-Orarend-Kulcs': F.kulcs})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(k, timeout=5) as r: A = json.load(r)
        srv.shutdown(); print('INDITO RENDBEN' if A.get('program') == NEV and A.get('fut') is False else 'INDITO HIBA', flush=True); return 0
    os.makedirs(SAJAT, exist_ok=True)
    with open(JELZO, 'w', encoding='utf-8') as f: json.dump(dict(mappa=ROOT, kapu=F.kapu, kulcs=F.kulcs, pid=os.getpid()), f)
    print('LEVELEZŐS ÓRAREND' + (' – MINTA-ADATOK' if minta else '') + '\n' + '=' * 60)
    print(f'Megnyitom a böngészőben: {html}\n')
    print('Hagyd nyitva ezt az ablakot, amíg az órarenddel dolgozol:\n'
          '  a böngészőben a Beállítások nézet „a saját gépen” gombjai (teljes optimalizálás, alapos újratervezés)\n'
          '  ezen az ablakon keresztül indítják a programot, és itt látszik a futás naplója is.\n'
          'Kilépés: az ablak bezárása (vagy Ctrl+C). Az órarend ettől még megnyitva marad a böngészőben.\n', flush=True)
    if not nem_nyit: webbrowser.open(lap_cime(html, F.kapu, F.kulcs))
    else: print('CIM ' + lap_cime(html, F.kapu, F.kulcs), flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: print('\nKilépés.')
    finally:
        F.leallit()
        try: os.remove(JELZO)
        except OSError: pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
