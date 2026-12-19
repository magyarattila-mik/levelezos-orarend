"""Helyi órarend-optimalizáló: beállítások beolvasása -> CP-SAT -> ellenőrzés, termek, Excel -> böngésző.

  run.py [--mod teljes|ujraterv] [--perc N] [--beallitas fájl] [--nem-nyit]

Az ORAREND_NEM_NYIT környezeti változó (bármilyen értékkel) ugyanazt teszi, mint a --nem-nyit: a végén nem nyílik böngésző (automata tesztekhez).

A beállításfájl a böngésző Beállítások nézetéből mentett orarend-beallitasok*.json. Ha nincs megadva,
a legfrissebbet keressük a csomag beallitasok mappájában, a csomag gyökerében és a Letöltések mappában.
"""
import argparse, datetime, glob, json, os, subprocess, sys, time, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); DATA = os.path.join(ROOT, 'adatok')
sys.path.insert(0, HERE)


def find_settings():
    pats = [os.path.join(ROOT, 'beallitasok', 'orarend-beallitasok*.json'), os.path.join(ROOT, 'orarend-beallitasok*.json'),
            os.path.join(os.path.expanduser('~'), 'Downloads', 'orarend-beallitasok*.json'), os.path.join(os.path.expanduser('~'), 'Letöltések', 'orarend-beallitasok*.json')]
    files = [f for p in pats for f in glob.glob(p)]
    return max(files, key=os.path.getmtime) if files else None


def main():
    ap = argparse.ArgumentParser(description='Levelezős órarend – helyi optimalizáló')
    ap.add_argument('--mod', choices=['teljes', 'ujraterv'], default='teljes'); ap.add_argument('--perc', type=float, default=None)
    ap.add_argument('--beallitas'); ap.add_argument('--nem-nyit', action='store_true')
    a = ap.parse_args()
    try:
        from ortools.sat.python import cp_model  # noqa: F401
        import openpyxl  # noqa: F401
    except ImportError as e:
        sys.exit(f'Hiányzó Python-csomag: {e}. Indítsd a programot a futtat.bat fájllal, az telepíti.')
    from solve import solve, Megoldhatatlan
    from build_html import build

    os.makedirs(os.path.join(ROOT, 'beallitasok'), exist_ok=True)
    sf = a.beallitas or find_settings(); cfg = {}
    if sf:
        cfg = json.load(open(sf, encoding='utf-8'))
        print(f'Beállítások: {sf}')
        print(f"  mentve: {datetime.datetime.fromtimestamp(os.path.getmtime(sf)):%Y-%m-%d %H:%M}, eseti korlátozás: {len(cfg.get('constraints', []))}, rögzített alkalom: {len(cfg.get('pins', []))}")
    else:
        print('Nem találtam mentett beállításfájlt, az alapértékekkel számolok.')
    # Melyik adatkészlethez tartozik a beállításfájl? Egy korábbi helyi futás eredményéből mentett fájl annak a futásnak az alkalmaira hivatkozik.
    src = DATA; made = str(cfg.get('made', '')); kesz = json.load(open(os.path.join(DATA, 'sessions.json'), encoding='utf-8')).get('keszlet')
    stale = None
    if made.startswith('helyi-'):
        cand = os.path.join(ROOT, 'eredmeny', os.path.basename(made[6:]))
        if not os.path.exists(os.path.join(cand, 'sessions.json')): stale = f'egy korábbi helyi futás ({made[6:]}) órarendjéhez tartozik, de annak mappája már nincs meg'
        elif json.load(open(os.path.join(cand, 'sessions.json'), encoding='utf-8')).get('keszlet') != kesz: stale = 'egy korábban betöltött adatkészlethez (másik félévhez) tartozik'
        else: src = cand
    elif sf and kesz: stale = 'a munkafüzetből betöltött mostani adatkészlet előtti órarendhez tartozik'
    if stale:
        if a.beallitas: sys.exit(f'A megadott beállításfájl {stale}. Mentsd újra a böngészőből.')
        print(f'  Ezt a fájlt kihagyom, mert {stale}. Az alapértékekkel számolok.'); cfg = {}
    P = json.load(open(os.path.join(src, 'sessions.json'), encoding='utf-8'))
    mp = os.path.join(src, 'megoldas.json')      # új félévnél még nincs kiinduló órarend
    hint = [dict(id=s['id'], d=s['d'], t=s['t'], m=s['m']) for s in json.load(open(mp, encoding='utf-8'))] if os.path.exists(mp) else None
    if hint and len(hint) != len(P['sessions']): hint = None
    if cfg.get('igenyek'):
        # Az Igények nézetben szerkesztett órabontás és oktatói igények: az alkalomlista ebből épül újra.
        base = P['sessions']; new = []
        for i, g in enumerate(cfg['igenyek']):
            if g.get('sor'):      # a böngészőben felvett új tárgy
                r = g['sor']; s = dict(code=r['code'], name=r['name'], short=r['short'], cohs=list(r['cohs']), typ=dict(r['typ']), size=int(r['size']), reqroom='', ws=None)
            else:
                if g.get('base') is None or not (0 <= int(g['base']) < len(base)): sys.exit('A beállításfájl igényei nem ehhez az adatkészlethez tartoznak.')
                s = dict(base[int(g['base'])])
            if g.get('mono'): s['mono'] = g['mono']; s['teacher'] = g.get('teacher') or g['mono']; P['monoName'][g['mono']] = s['teacher']
            s.update(id=i, row=g['row'], k=g['k'], len=int(g['len']), zh=bool(g['zh']), mode=g['mode'], daypref=g['daypref'], busy=list(g['busy']), fix=g['fix'], need=g['need'] or 'L')
            if s['zh']: s['mode'] = 1
            new.append(s)
        print(f"  szerkesztett igények: {len(new)} alkalom (eredetileg {len(base)}), {sum(1 for g in cfg['igenyek'] if g.get('uj'))} új")
        P['sessions'] = new; hint = None
        P['size'].update({k: int(v) for k, v in (cfg.get('uj_evfolyamok') or {}).items()})
        if len(cfg.get('allapot') or []) != len(new): sys.exit('A beállításfájl hiányos (az órarend állapota nem egyezik az igényekkel). Mentsd újra a böngészőből.')
    n = len(P['sessions'])
    for key in ('pins', 'allapot'):
        if any(not (0 <= int(x['id']) < n) for x in cfg.get(key) or []): sys.exit('A beállításfájl nem ehhez az adatkészlethez tartozik (ismeretlen alkalomsorszám). Mentsd újra a böngészőből.')
    mode = 'min' if a.mod == 'ujraterv' else 'full'
    if mode == 'min' and not hint and not cfg.get('allapot'): mode = 'full'; print('Még nincs kiinduló órarend, ezért teljes optimalizálás fut.')
    secs = 60 * (a.perc if a.perc else (3 if mode == 'min' else 10))
    print(f"Mód: {'minimális változtatású újratervezés' if mode == 'min' else 'teljes optimalizálás'}, időkeret: {secs / 60:g} perc.\n")

    t0 = time.time(); relaxed = False
    try:
        try:
            sol = solve(P, cfg, mode, secs, hint)
        except Megoldhatatlan as e:
            if str(e) not in ('INFEASIBLE', 'TIMEOUT') or not cfg.get('hardpref', True): raise
            print('\nA feltételek így nem teljesíthetők (vagy az időkeret kevés volt). Újrapróbálom úgy, hogy az oktatók péntek/szombat igénye puha feltétel.\n')
            sol = solve(P, cfg, mode, secs, hint, hardpref=False); relaxed = True
    except Megoldhatatlan as e:
        msg = {'INFEASIBLE': 'A feltételek együtt nem teljesíthetők. Oldj fel rögzítést vagy korlátozást.',
               'TIMEOUT': 'Az időkeret alatt nem született megoldás. Adj több időt (például: futtat.bat 30).'}.get(str(e), str(e))
        sys.exit('\nNEM SIKERÜLT: ' + msg)
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H%M'); out = os.path.join(ROOT, 'eredmeny', stamp); os.makedirs(out, exist_ok=True)
    sp = os.path.join(out, 'sol.json'); json.dump(sol, open(sp, 'w', encoding='utf-8'))
    ses = os.path.join(out, 'sessions.json'); json.dump(P, open(ses, 'w', encoding='utf-8'), ensure_ascii=False)
    cp = os.path.join(out, 'beallitasok.json'); json.dump(cfg, open(cp, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f"\nMegoldás: {sol['status']}, célérték {sol['obj']:.0f} (alsó korlát {sol['bound']:.0f}), {time.time() - t0:.0f} mp." + (f" Elmozdított alkalom a kiinduló órarendhez képest: {sol['moved']}." if sol['moved'] is not None else ''))
    print('Független ellenőrzés, teremkiosztás, Excel…')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'out.py'), ses, sp, out, stamp, cp], capture_output=True, text=True, encoding='utf-8', errors='replace',
                       env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
    if r.returncode: sys.exit('Az ellenőrző és kimeneti lépés hibával állt le:\n' + r.stderr[-2000:])
    Z = json.load(open(os.path.join(out, 'osszegzes.json'), encoding='utf-8'))
    if src == DATA and not cfg.get('igenyek') and not Z['hibak']:      # a legfrissebb órarend lesz a következő futás kiindulópontja
        import shutil; shutil.copyfile(os.path.join(out, 'megoldas.json'), os.path.join(DATA, 'megoldas.json'))
    html = os.path.join(out, 'orarend-bongeszo.html')
    build(ses, os.path.join(out, 'megoldas.json'), os.path.join(DATA, 'bea_occ.json'), os.path.join(DATA, 'template.html'), html, 'helyi-' + stamp, cfg)
    print(f"\nKemény hiba: {len(Z['hibak'])}   évfolyam-nap: {Z['evfolyam_nap']}   oktatói nap: {Z['oktatoi_nap']}   lyukasóra: {Z['lyukasora']}   8 óránál hosszabb nap: {Z['hosszu_nap']}")
    for e in Z['hibak'][:15]: print('  HIBA:', ' | '.join(e))
    if relaxed: print(f"Figyelem: az oktatói péntek/szombat igény puha feltétel volt, {Z['napigeny']} alkalom nem a kért napra került.")
    print(f'\nEredmény mappa: {out}\n  orarend-bongeszo.html, orarendjavaslat.xlsx, oktatoi_orarendek_javaslat.xlsx')
    if not a.nem_nyit and not os.environ.get('ORAREND_NEM_NYIT'): webbrowser.open('file:///' + html.replace(os.sep, '/').lstrip('/'))


if __name__ == '__main__':
    try: main()
    except KeyboardInterrupt: sys.exit('\nMegszakítva.')
