"""Oktatói igénybekérés: kitölthető űrlap a félévi munkafüzetből, és a visszaküldött válaszok betöltése a munkafüzetbe.

  igeny.py urlap   [felev_adatok.xlsx] [--ki mappa] [--oktatonkent] [--hatarido "szöveg"] [--kapcsolat "e-mail-cím"] [--felev "2027/28-1"]
  igeny.py begyujt [válaszok mappája] [felev_adatok.xlsx] [--proba]

A menet:
  1. A munkafüzet Tárgyak lapján szerepel minden tárgy az oktatójával, évfolyamaival és óraszámával (az Órabontás
     oszlopban elég az összóraszám, például 16). Az Évfolyamok lapon a telephely és a napszabály, a Naptár lapon a napok.
  2. „urlap”: elkészül az igenyek\\kikuldes\\igenyurlap.html (egyetlen fájl, internet nélkül is megnyitható; az oktató
     kiválasztja a nevét). Az --oktatonkent kapcsolóval oktatónként külön fájl is készül.
  3. Az oktató kitölti, az űrlap közben ellenőrzi a bekérés szabályait, és a végén letölt egy igeny_<monogram>.json fájlt.
  4. A visszaérkezett fájlok az igenyek\\valaszok mappába kerülnek. „begyujt”: újra ellenőrzi őket, a munkafüzet Tárgyak
     és Oktatók lapjára írja, a korábbi munkafüzetet az igenyek\\mentes mappába menti, és jelentést ír (ki válaszolt,
     ki hiányzik, indoklások, megjegyzések). Egy oktatótól mindig a legutóbb mentett válasz számít.

A szabályok (az űrlapban és itt is): legfeljebb 3 elfoglalt nap; az alkalmak hosszának összege a tárgy óraszáma, alkalmanként
1–12 tanóra; forma: mindegy / online / személyes, a csak személyeshez indoklás; a ZH-s alkalom mindig személyes; „kötelező: szombat”
napszabályú évfolyam kötelező tárgya szombat, „csak péntek” évfolyam tárgya péntek; rögzített nap nem lehet elfoglalt nap,
illeszkedik a napigényhez, és az alkalmak sorrendjét követi; terem csak a tárgy telephelyéről választható.
Szaktájékoztató (az Évfolyamok lapon megjelölt évfolyamok szakfelelősének): a formáját adhatja meg (bármelyik / online / személyes);
az első hétvége két napja közül legalább az egyik nem lehet elfoglalt nap.
"""
import argparse, datetime, glob, json, os, re, shutil, sys
from openpyxl import load_workbook
import felev
from felev import HEAD, SITE0, DAYRULES, TAJ, TYPN, _txt, _date, _site

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FORMAT = 'levelezos-igeny-1'; MAXBUSY = 3; MINWHY = 10; MAXTXT = 500
FORMAK = ('mindegy', 'online', 'személyes'); NAPOK = ('bármelyik', 'péntek', 'szombat')
COL = {h: i for i, (h, _) in enumerate(HEAD['Tárgyak'])}        # a Tárgyak lap oszlopai név szerint (0-tól)


def olvas(path):
    """A munkafüzet engedékeny beolvasása a bekéréshez: az Órabontás lehet csak összóraszám. Visszaad: (adat, hibák, megjegyzések)."""
    err, info = [], []; wb = load_workbook(path, data_only=True)
    def rows(name):
        if name not in wb.sheetnames: err.append(f'Hiányzik a(z) „{name}” munkalap.'); return []
        n = len(HEAD[name])
        return [(i, list(r) + [None] * (n - len(r))) for i, r in enumerate(wb[name].iter_rows(min_row=2, max_col=n, values_only=True), start=2) if any(_txt(x) for x in r)]
    dates = [d for d in (_date(r[0]) for _, r in rows('Naptár')) if d]
    if not dates or len(dates) % 2 or dates != sorted(set(dates)): err.append('Naptár: páros számú, időrendben álló nap kell (hétvégénként péntek és szombat).')
    coh = {}
    for i, r in rows('Évfolyamok'):
        c = _txt(r[0]); ru = _txt(r[3]).lower()
        tj = _txt(r[5]).lower()
        coh[c] = dict(site=_site(r[2]) or SITE0, rule=ru if ru in DAYRULES else '', lead=_txt(r[4]), taj=tj if tj in TAJ else '', xrow=i)
    if coh and not any(v['rule'] for v in coh.values()):      # régi munkafüzet, még nincs Napszabály oszlopa
        msc = [c for c in coh if re.search(r'\bMSc\b', c)]
        for c in msc: coh[c]['rule'] = DAYRULES[1]
        info.append('Az Évfolyamok lapon nincs napszabály megadva. ' + (f'Az „MSc” nevű évfolyamok ({", ".join(msc)}) „kötelező: szombat” szabályt kaptak; ' if msc else '') +
                    'a tanárképzés évfolyamainál a „csak péntek” szabályt a Napszabály oszlopban kell beállítani.')
    rooms = [dict(n=_txt(r[0]), c=int(float(_txt(r[1]) or 0)), t=_txt(r[2]).lower(), s=_site(r[3]) or SITE0) for _, r in rows('Termek') if _txt(r[0])]
    tea = {}
    for i, r in rows('Oktatók'):
        m = _txt(r[0])
        if m: tea[m] = dict(name=_txt(r[1]) or m, busy=sorted({d for d in (_date(x) for x in re.split(r'[,;]\s*', _txt(r[2])) if x) if d in dates}), xrow=i)
    courses, seen = [], {}
    for i, r in rows('Tárgyak'):
        v = [_txt(x) for x in r]; code, name, mono = v[COL['Kód']], v[COL['Tárgy']], v[COL['Oktató (monogram)']]; w = f'Tárgyak {i}. sor ({name or code})'
        if v[COL['Forma']].lower().replace('-', '') == 'elearning': continue        # időpont nélküli tárgy: nincs mit bekérni róla, a sora érintetlen marad
        if not code or mono not in tea: err.append(f'{w}: hiányzó kód vagy ismeretlen oktató („{mono}”).'); continue
        cohs = []
        for x in re.split(r'[;,]\s*', v[COL['Évfolyamok']]):
            if not x: continue
            c, _, t = x.rpartition(':') if ':' in x else (x, '', 'K'); c, t = c.strip(), t.strip().upper()
            if c not in coh: err.append(f'{w}: ismeretlen évfolyam: „{c}”.'); continue
            cohs.append(dict(n=c, t='KV' if t == 'KV' else 'K'))
        if not cohs: err.append(f'{w}: nincs évfolyam megadva.'); continue
        parts = [re.match(r'^(\d{1,3})\s*(zh)?$', x, re.I) for x in re.split(r'\s*\+\s*', v[COL['Órabontás']])]
        if not all(parts): err.append(f'{w}: az Órabontás oszlopban óraszám (16) vagy bontás (6+6+4ZH) álljon.'); continue
        blocks = [dict(len=int(m.group(1)), zh=bool(m.group(2))) for m in parts]; total = sum(b['len'] for b in blocks)
        if any(b['len'] > 12 for b in blocks): blocks = None       # csak összóraszám volt megadva: a bontást az oktató adja meg
        if not 1 <= total <= 200: err.append(f'{w}: hibás óraszám ({total}).'); continue
        site = coh[cohs[0]['n']]['site']
        szo = any(coh[c['n']]['rule'] == DAYRULES[1] and c['t'] == 'K' for c in cohs); pe = any(coh[c['n']]['rule'] == DAYRULES[2] for c in cohs)
        lock = '' if szo == pe else ('szombat' if szo else 'péntek')
        if szo and pe: info.append(f'{w}: egyszerre „kötelező: szombat” és „csak péntek” évfolyama van, a napja nincs kötve.')
        fix = [(_date(x) if _date(x) in dates else None) for x in (v[COL['Rögzített napok']].split(';') if v[COL['Rögzített napok']] else [])]
        n = seen[code, mono] = seen.get((code, mono), -1) + 1
        form = v[COL['Forma']].lower() or 'mindegy'; day = v[COL['Napigény']].lower() or 'bármelyik'; terem = v[COL['Terem']]
        courses.append(dict(key=f'{code}|{mono}|{n}', xrow=i, code=code, name=name, mono=mono, cohs=cohs, site=site, total=total, blocks=blocks,
                            fix=(fix + [None] * 99)[:len(blocks)] if blocks else [], form=form if form in FORMAK else 'mindegy', day=day if day in NAPOK else 'bármelyik',
                            room={'': 'előadó', 'előadóterem': 'előadó'}.get(terem.lower(), terem.lower() if terem.lower() in ('előadó', 'gépterem') else terem),
                            lock=lock, lockWhy={'szombat': 'Mesterképzés kötelező tárgya: szombat.', 'péntek': 'Tanárképzés: csak péntek.', '': ''}[lock],
                            co=v[COL['Együtt oktatás']], note=v[COL['Megjegyzés']], why=v[COL['Indoklás (csak személyes)']]))
    if not courses and not err: err.append('A Tárgyak lap üres.')
    taj = []                      # szaktájékoztatók: a megjelölt évfolyamok, a szakfelelősükkel
    for c, v in coh.items():
        if not v['taj']: continue
        if v['lead'] not in tea: err.append(f"Évfolyamok {v['xrow']}. sor ({c}): a szaktájékoztatóhoz az Oktatók lapon szereplő szakfelelős monogramja kell (most: „{v['lead']}”)."); continue
        taj.append(dict(coh=c, mono=v['lead'], form=v['taj'], xrow=v['xrow']))
    return dict(dates=dates, coh=coh, rooms=rooms, tea=tea, courses=courses, taj=taj), err, info


def felev_nev(dates):
    d = datetime.date.fromisoformat(dates[0])
    return f'{d.year - 1}/{d.year % 100:02d}-2' if d.month <= 7 else f'{d.year}/{(d.year + 1) % 100:02d}-1'


def urlap_adat(A, csak=None, **meta):
    """Az űrlapba ágyazott adat. csak: egyetlen oktató monogramja (személyre szóló űrlap)."""
    pub = ('key', 'code', 'name', 'cohs', 'site', 'total', 'blocks', 'fix', 'form', 'day', 'room', 'lock', 'lockWhy', 'co', 'note', 'why')
    people = [dict(m=m, n=t['name'], busy=t['busy'], courses=[{k: c[k] for k in pub} for c in A['courses'] if c['mono'] == m],
                   taj=[dict(coh=x['coh'], form=x['form']) for x in A.get('taj', []) if x['mono'] == m])
              for m, t in sorted(A['tea'].items(), key=lambda kv: re.sub(r'^Dr\. ', '', kv[1]['name'])) if (csak is None or m == csak)]
    people = [p for p in people if p['courses'] or p['taj']]
    return dict(dates=A['dates'], rooms=[dict(r, t=r['t'] or 'terem') for r in A['rooms']], teachers=[dict(m=m, n=t['name']) for m, t in sorted(A['tea'].items(), key=lambda kv: kv[1]['name'])],
                people=people, **meta)


def urlap(path, out, oktatonkent=False, hatarido='', kapcsolat='', felev_cimke='', log=print):
    A, err, info = olvas(path)
    for x in info: log('  megjegyzés: ' + x)
    if err:
        log(f'\n{len(err)} hiba miatt nem készült űrlap. Javítsd a munkafüzetet, és futtasd újra:')
        for x in err: log('  HIBA: ' + x)
        return 1
    with open(os.path.join(HERE, 'igenyurlap.html'), encoding='utf-8') as f: sablon = f.read()
    if '/*URLAP*/null' not in sablon: raise SystemExit('Az űrlap sablonjában nincs /*URLAP*/ helyőrző.')
    minta = os.path.basename(path).lower().startswith('felev_adatok_minta')
    meta = dict(felev=felev_cimke or felev_nev(A['dates']), hatarido=hatarido, kapcsolat=kapcsolat, minta=minta, stamp=datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'))
    def ir(nev, csak=None):
        D = urlap_adat(A, csak, **meta); p = os.path.join(out, nev); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f: f.write(sablon.replace('/*URLAP*/null', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')))
        return D
    D = ir('igenyurlap.html'); n = len(D['people'])
    if oktatonkent:
        for p in D['people']: ir(os.path.join('oktatonkent', f"igenyurlap_{re.sub(r'[^0-9A-Za-zÀ-ž_-]', '_', p['m'])}.html"), p['m'])
    log(f"\nElkészült: {os.path.join(out, 'igenyurlap.html')}  ({n} oktató, {sum(len(p['courses']) for p in D['people'])} tárgysor, {sum(len(p['taj']) for p in D['people'])} szaktájékoztató, félév: {meta['felev']})" +
        (f"\nOktatónként külön: {os.path.join(out, 'oktatonkent')}  ({n} fájl)" if oktatonkent else '') +
        '\nEzt a fájlt küldd ki az oktatóknak. A visszakapott igeny_*.json fájlokat tedd az igenyek\\valaszok mappába, majd indítsd el az igeny_begyujt.bat fájlt.')
    return 0


def ellenoriz(V, A):
    """Egy válasz ellenőrzése a munkafüzet mostani állapotához. Ugyanazok a szabályok, mint az űrlapban. Visszaad: hibalista."""
    e = []; mono = V.get('mono'); dates = A['dates']
    if V.get('format') != FORMAT: return ['nem ehhez a programhoz tartozó válaszfájl']
    if mono not in A['tea']: return [f'ismeretlen oktató: „{mono}”']
    busy = V.get('busy')
    if not isinstance(busy, list) or any(d not in dates for d in busy) or len(set(busy)) != len(busy): e.append('az elfoglalt napok között nem tanítási nap vagy ismétlés van'); busy = []
    if len(busy) > MAXBUSY: e.append(f'{len(busy)} elfoglalt nap (legfeljebb {MAXBUSY} lehet)')
    sajat = {c['key']: c for c in A['courses'] if c['mono'] == mono}; kapott = {}
    for c in V.get('courses') if isinstance(V.get('courses'), list) else []:
        if isinstance(c, dict): kapott[c.get('key')] = c
    tj = [x for x in A.get('taj', []) if x['mono'] == mono]
    if tj:                        # szakfelelős: a szaktájékoztató az első hétvégén van, a formája választható
        if len(dates) >= 2 and all(d in busy for d in dates[:2]): e.append('szaktájékoztatót tart az első hétvégén, de annak mindkét napja elfoglalt nap')
        kt = {x.get('coh'): x.get('form') for x in (V.get('taj') if isinstance(V.get('taj'), list) else []) if isinstance(x, dict)}
        for x in tj:
            if x['coh'] in kt and kt[x['coh']] not in TAJ: e.append(f"szaktájékoztató ({x['coh']}): hibás forma")
    for k in kapott:
        if k not in sajat: e.append(f'a válaszban szereplő tárgy már nincs az oktatónál a munkafüzetben: {kapott[k].get("name") or k}')
    for k, c in sajat.items():
        w = c['name']; v = kapott.get(k)
        if v is None: e.append(f'{w}: hiányzik a válaszból (a munkafüzet a kiküldés óta változott?)'); continue
        b = v.get('blocks'); ok = isinstance(b, list) and b and all(isinstance(x, dict) and isinstance(x.get('len'), int) and not isinstance(x.get('len'), bool) and 1 <= x['len'] <= 12 for x in b)
        if not ok: e.append(f'{w}: hibás órabontás'); continue
        if sum(x['len'] for x in b) != c['total']: e.append(f"{w}: az alkalmak összege {sum(x['len'] for x in b)} óra, a tárgy óraszáma {c['total']}")
        form, day, room, co = v.get('form'), v.get('day'), v.get('room'), v.get('co') or ''
        why, note = v.get('why') or '', v.get('note') or ''
        if not isinstance(why, str) or not isinstance(note, str) or len(why) > MAXTXT or len(note) > MAXTXT: e.append(f'{w}: túl hosszú vagy hibás szöveges mező'); why = note = ''
        if form not in FORMAK: e.append(f'{w}: hibás forma')
        elif form == 'személyes' and len(why.strip()) < MINWHY: e.append(f'{w}: csak személyes forma indoklás nélkül')
        if day not in NAPOK: e.append(f'{w}: hibás napigény'); day = 'bármelyik'
        elif c['lock'] and day != c['lock']: e.append(f"{w}: a nap kötött ({c['lock']}), a válaszban: {day}")
        if not (room in ('előadó', 'gépterem') or any(r['n'] == room and r['s'] == c['site'] for r in A['rooms'])): e.append(f"{w}: a kért terem nincs a(z) {c['site']} telephely termei között")
        if co and (co == mono or co not in A['tea']): e.append(f'{w}: hibás együtt oktató')
        fix = v.get('fix') if isinstance(v.get('fix'), list) else []
        if len(fix) != len(b): e.append(f'{w}: a rögzített napok száma nem egyezik az alkalmakéval'); continue
        prev = ''
        for i, f in enumerate(fix):
            if not f: continue
            if f not in dates: e.append(f'{w}: {i + 1}. alkalom rögzített napja nem tanítási nap'); continue
            if f in busy: e.append(f'{w}: {i + 1}. alkalom rögzített napja ({f}) elfoglalt nap')
            if day != 'bármelyik' and ('szombat' if dates.index(f) % 2 else 'péntek') != day: e.append(f'{w}: {i + 1}. alkalom rögzített napja ({f}) nem {day}')
            if prev and f <= prev: e.append(f'{w}: a rögzített napok nem az alkalmak sorrendjében követik egymást')
            prev = f
    return e


def begyujt(mappa, path, proba=False, log=print):
    if not os.path.exists(path): log(f'Nem találom a munkafüzetet: {path}'); return 1
    A, err, info = olvas(path)
    if err:
        log('A munkafüzet hibás, a válaszok nem tölthetők be:')
        for x in err: log('  HIBA: ' + x)
        return 1
    legjobb, sor = {}, []       # monogram -> (mentés ideje, fájl, válasz)
    for f in sorted(glob.glob(os.path.join(mappa, '**', '*.json'), recursive=True)):
        try:
            with open(f, encoding='utf-8-sig') as fh: V = json.load(fh)
            assert isinstance(V, dict) and V.get('format') == FORMAT
        except Exception: sor.append(f'KIHAGYVA  {os.path.relpath(f, mappa)}: nem válaszfájl'); continue
        m = V.get('mono'); t = str(V.get('saved') or '')
        if m in legjobb and legjobb[m][0] >= t: sor.append(f'KORÁBBI   {os.path.relpath(f, mappa)}: van frissebb válasz ettől az oktatótól'); continue
        if m in legjobb: sor.append(f'KORÁBBI   {os.path.relpath(legjobb[m][1], mappa)}: van frissebb válasz ettől az oktatótól')
        legjobb[m] = (t, f, V)
    jo, rossz = {}, {}
    for m, (t, f, V) in sorted(legjobb.items(), key=lambda kv: str(kv[0])):
        e = ellenoriz(V, A)
        if e: rossz[m] = (f, e)
        else: jo[m] = V
    kell = sorted({c['mono'] for c in A['courses']} | {x['mono'] for x in A['taj']}, key=lambda m: A['tea'][m]['name']); nev = lambda m: f"{A['tea'][m]['name']} [{m}]" if m in A['tea'] else str(m)
    R = [f"Oktatói igények begyűjtése – {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", f'Munkafüzet: {path}', f'Válaszok mappája: {mappa}', '',
         f'Érvényes válasz: {len(jo)} / {len(kell)} oktató' + (' (PRÓBA: a munkafüzet nem változott)' if proba else '')]
    R += ['', 'HIBÁS VÁLASZ (nem került be, az oktatónak újra kell küldenie):'] + [f'  {nev(m)} – {os.path.basename(f)}\n' + '\n'.join('      ' + x for x in e) for m, (f, e) in rossz.items()] if rossz else []
    hiany = [m for m in kell if m not in jo]
    R += ['', f'MÉG NEM VÁLASZOLT ({len(hiany)}):'] + ['  ' + nev(m) + (' (hibás választ küldött)' if m in rossz else '') for m in hiany] if hiany else ['', 'Minden oktató válaszolt.']
    szem, megj, valt = [], [], []
    by = {c['key']: c for c in A['courses']}
    if jo and not proba:
        mentes = os.path.join(os.path.dirname(os.path.abspath(mappa)), 'mentes'); os.makedirs(mentes, exist_ok=True)
        ment = os.path.join(mentes, 'felev_adatok_' + datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S') + '.xlsx'); shutil.copy2(path, ment)
        R.insert(4, f'A munkafüzet előző állapota: {ment}')
    wb = load_workbook(path); ws = wb['Tárgyak']; wo = wb['Oktatók']
    for j, (h, szel) in enumerate(HEAD['Tárgyak'], start=1):           # régi munkafüzet: az új oszlopok fejlécét pótoljuk (a súgószöveg kerülhetett a helyükre)
        if ws.cell(1, j).value != h: ws.cell(1, j, h)
    we = wb['Évfolyamok']
    if A['taj']:
        for j, (h, szel) in enumerate(HEAD['Évfolyamok'], start=1):
            if we.cell(1, j).value != h: we.cell(1, j, h)
    for m, V in jo.items():
        wo.cell(A['tea'][m]['xrow'], 3, ', '.join(sorted(V['busy'])))
        kt = {x.get('coh'): x.get('form') for x in (V.get('taj') or []) if isinstance(x, dict)}
        for x in A['taj']:
            if x['mono'] == m and kt.get(x['coh']) in TAJ:
                we.cell(x['xrow'], 6, kt[x['coh']])
                if kt[x['coh']] != x['form']: valt.append(f"  Szaktájékoztató ({x['coh']}, {nev(m)}): forma – {'bármelyik' if kt[x['coh']] == 'igen' else kt[x['coh']]}")
        for v in V['courses']:
            c = by[v['key']]; r = c['xrow']; b = v['blocks']
            uj = '+'.join(f"{x['len']}{'ZH' if x.get('zh') else ''}" for x in b)
            regi = _txt(ws.cell(r, COL['Órabontás'] + 1).value)
            if len(re.split(r'\s*\+\s*', regi)) != len(b) and _txt(ws.cell(r, COL['Legkorábbi kezdés'] + 1).value):
                ws.cell(r, COL['Legkorábbi kezdés'] + 1, None); valt.append(f"  {c['name']} ({nev(m)}): az alkalmak száma változott, a „Legkorábbi kezdés” törölve")
            for oszlop, ertek in (('Órabontás', uj), ('Forma', v['form']), ('Terem', v['room']), ('Napigény', v['day']),
                                  ('Rögzített napok', '; '.join(f or '' for f in v['fix']) if any(v['fix']) else None),
                                  ('Együtt oktatás', v.get('co') or None), ('Megjegyzés', (v.get('note') or '').strip() or None), ('Indoklás (csak személyes)', (v.get('why') or '').strip() or None)):
                ws.cell(r, COL[oszlop] + 1, ertek)
            if v['form'] == 'személyes': szem.append(f"  {c['name']} ({nev(m)}): {v['why'].strip()}")
            if (v.get('note') or '').strip(): megj.append(f"  {c['name']} ({nev(m)}): {v['note'].strip()}")
            if v.get('co'): megj.append(f"  {c['name']} ({nev(m)}): együtt oktatás – {nev(v['co'])}")
    if jo and not proba: wb.save(path)
    R += ['', 'CSAK SZEMÉLYES IGÉNYEK (a dékánhelyettes bírálja el):'] + szem if szem else []
    R += ['', 'MEGJEGYZÉSEK, EGYÜTT OKTATÁS:'] + megj if megj else []
    R += ['', 'EGYÉB:'] + valt if valt else []
    R += ['', 'FÁJLOK:'] + ['  ' + x for x in sor] if sor else []
    if jo and not proba:        # a kész munkafüzet teljes ellenőrzése (ugyanaz, amit a betolt.bat végez)
        P, e2, w2 = felev.beolvas(path)
        R += ['', 'A MUNKAFÜZET ELLENŐRZÉSE A BETÖLTÉS UTÁN: ' + ('rendben, a betolt.bat indítható.' if not e2 else f'{len(e2)} hiba (ezeket a betolt.bat előtt javítani kell):')]
        R += ['  HIBA: ' + x for x in e2] + ['  figyelmeztetés: ' + x for x in w2]
    szoveg = '\n'.join(R); log(szoveg)
    if not proba:
        rp = os.path.join(os.path.dirname(os.path.abspath(mappa)), 'begyujtes_' + datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S') + '.txt')
        with open(rp, 'w', encoding='utf-8-sig', newline='\r\n') as f: f.write(szoveg + '\n')
        log(f'\nA jelentés ide került: {rp}')
    return 0 if not rossz else 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sub = ap.add_subparsers(dest='parancs', required=True)
    u = sub.add_parser('urlap'); u.add_argument('munkafuzet', nargs='?', default=os.path.join(ROOT, 'felev_adatok.xlsx')); u.add_argument('--ki', default=None)
    u.add_argument('--oktatonkent', action='store_true'); u.add_argument('--hatarido', default=''); u.add_argument('--kapcsolat', default=''); u.add_argument('--felev', default='')
    b = sub.add_parser('begyujt'); b.add_argument('mappa', nargs='?', default=None); b.add_argument('munkafuzet', nargs='?', default=os.path.join(ROOT, 'felev_adatok.xlsx')); b.add_argument('--proba', action='store_true')
    a = ap.parse_args(argv)
    if a.parancs == 'urlap':
        if not os.path.exists(a.munkafuzet): print(f'Nem találom a munkafüzetet: {a.munkafuzet}'); return 1
        ig = os.path.join(os.path.dirname(os.path.abspath(a.munkafuzet)), 'igenyek')
        if not a.ki: os.makedirs(os.path.join(ig, 'valaszok'), exist_ok=True)       # ide kerülnek majd a visszakapott válaszok
        return urlap(a.munkafuzet, a.ki or os.path.join(ig, 'kikuldes'), a.oktatonkent, a.hatarido, a.kapcsolat, a.felev)
    mappa = a.mappa or os.path.join(os.path.dirname(os.path.abspath(a.munkafuzet)), 'igenyek', 'valaszok')
    if not os.path.isdir(mappa): print(f'Nincs meg a válaszok mappája: {mappa}\nElőbb készítsd el az űrlapot (igeny_urlap.bat), és ide tedd a visszakapott igeny_*.json fájlokat.'); return 1
    return begyujt(mappa, a.munkafuzet, a.proba)


if __name__ == '__main__':
    import hiba; hiba.futtat(main)
