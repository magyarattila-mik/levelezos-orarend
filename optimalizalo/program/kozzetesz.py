"""Közzétételi csomag egy lépésben: képzésenkénti Excel, PDF és hallgatói HTML-órarend, oktatói órarend, Neptun-rögzítési lista.

  kozzetesz.py [--forras fájl_vagy_mappa] [--ki mappa] [--minta] [--nem-nyit] [--eredmeny-ide fájl]

Forrás (ha nincs megadva, a legfrissebb nyer, és a program kiírja, melyiket használta):
  - a böngészőből mentett orarend-kozzetetel*.json (a kézi módosításokkal együtt; a beallitasok mappában, a csomag
    gyökerében vagy a Letöltések mappában),
  - egy futás eredménymappája (eredmeny\\<időbélyeg>: sessions.json + megoldas.json), vagy az adatok mappa.

Kimenet: kozzetetel\\<időbélyeg>\\
  <KÉPZÉS>_<félév>.xlsx       képzésenként egy munkafüzet, évfolyamonként egy lap: rács, forma-sor, tárgylista, teremkód
  oktatok_orarendje.xlsx      oktatónként egy lap
  neptun_rogzites.xlsx        kurzusonként az alkalmak (dátum, időpont, terem), a Neptunba kézzel rögzítéshez
  oktatoi_naptarak\\           oktatónként egy naptárfájl (.ics): megnyitva az Outlook vagy a Google Naptár felveszi az órákat
  pdf\\                        ugyanezek PDF-ben, fekvő A4, laponként egy oldal (a reportlab csomag kell hozzá)
  hallgatoi\\<KÉPZÉS>_<félév>.html   hallgatóknak szóló, telefonon is jól olvasható órarend képzésenként, egy önálló fájlban:
                              alkalmak időrendben, naptár, féléves áttekintő, tárgylista (az időpont nélküli tárgyakkal)
  OSSZEFOGLALO.txt            mi készült, miből, és mire kell figyelni (figyelmeztetések)

A feliratok (félév, a képzések teljes neve, a hetek megjegyzései, teremkódok) a beallitasok\\kozzetetel.json fájlban
írhatók át; az első futás létrehozza az alapértékekkel.
"""
import argparse, collections, datetime, glob, json, os, re, shutil, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PAL = ['A4C400', '1BA1E1', 'F472D0', '00ABA9', 'FFFF00', 'AA00FF', '60A917', 'FA6800', '6A00FF', 'D80073', '76608A', 'E3C800',
       '008A00', 'A20025', '0050EF', 'F0A30A', '825A2C', '647687', '6D8764', 'E51400']
UNNEP = 'E7E6E6'      # a kieső hétvégék oszlopa
NAPOK = ['péntek', 'szombat']


# ---------------------------------------------------------------- forrás
def _json(p):
    with open(p, encoding='utf-8-sig') as f: return json.load(f)


def bongeszobol(X):
    """A böngészőből mentett közzétételi állapot -> (adatkészlet, alkalmak) a megoldas.json alakjában."""
    P = dict(dates=X['dates'], slots=X['slots'], rooms=X.get('rooms', []), size=X.get('size', {}), notes=X.get('notes', []), monoName=dict(X.get('teachers', {})),
             keszlet='minta' if X.get('minta') else X.get('made', ''))
    S = [dict(id=i, code=s['c'], name=s['n'], short=s['s'], mono=s['o'], teacher=P['monoName'].get(s['o'], s['o']), cohs=list(s['h']), typ=dict(s.get('y') or {}),
              d=int(s['d']), t=int(s['t']), len=int(s['l']), m=int(bool(s['m'])), room=s.get('r') or '', zh=bool(s.get('z')), size=s.get('sz') or 0) for i, s in enumerate(X['sessions'])]
    return P, S


def betolt(forras):
    """forras: közzétételi json vagy mappa (sessions.json + megoldas.json). Visszaad: (P, S, leírás)."""
    if os.path.isdir(forras):
        P = _json(os.path.join(forras, 'sessions.json')); S = _json(os.path.join(forras, 'megoldas.json'))
        return P, S, f'a helyi optimalizáló órarendje ({forras})'
    X = _json(forras)
    if X.get('tipus') != 'orarend-kozzetetel' or 'sessions' not in X: raise SystemExit(f'Ez nem a böngészőből mentett közzétételi fájl: {forras}')
    P, S = bongeszobol(X)
    return P, S, f"a böngészőből mentett állapot ({forras}, mentve: {X.get('mentve', '?')})"


def keres(minta=False):
    """A legfrissebb forrás: böngészős mentés vagy eredménymappa. Minta módban csak a MINTA_ futások jönnek szóba."""
    home = os.path.expanduser('~'); c = []
    if not minta:
        for d in (os.path.join(ROOT, 'beallitasok'), ROOT, os.path.join(home, 'Downloads'), os.path.join(home, 'Letöltések')):
            c += glob.glob(os.path.join(d, 'orarend-kozzetetel*.json'))
    mappak = [d for d in glob.glob(os.path.join(ROOT, 'eredmeny', '*')) if os.path.basename(d).startswith('MINTA_') == minta]
    for d in mappak + [os.path.join(ROOT, 'minta' if minta else 'adatok')]:
        if os.path.exists(os.path.join(d, 'megoldas.json')) and os.path.exists(os.path.join(d, 'sessions.json')): c.append(d)
    ido = lambda p: os.path.getmtime(os.path.join(p, 'megoldas.json') if os.path.isdir(p) else p)
    return max(c, key=ido) if c else None


# ---------------------------------------------------------------- feliratok, beállítások
def ekezet_nelkul(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', s) if not unicodedata.combining(ch))


def felev_nev(dates):
    y, m = int(dates[0][:4]), int(dates[0][5:7])
    return f'{y - 1}/{y % 100:02d}-2' if m <= 7 else f'{y}/{(y + 1) % 100:02d}-1'


def kepzes(coh):
    """Évfolyam -> (képzés, lapnév): 'PI BSc 4' -> ('PI BSc', 'PI BSc 4. félév'); szám nélkül az első szó a képzés."""
    m = re.fullmatch(r'(.*\S)\s+(\d+)', coh.strip())
    if m: return m[1], f'{m[1]} {m[2]}. félév'
    return coh.split()[0], coh.strip()


def teremkod(r, sajat=None):
    """A terem rövid neve a kari órarendekben használt kóddá: I1 -> I.fsz.I1, I415 -> I.4.415, A227+A228 -> A.2.A227–228."""
    sajat = sajat or {}
    if r in sajat: return sajat[r]
    if '+' in r:
        a, *tobbi = r.split('+'); return teremkod(a, sajat) + ''.join('–' + (x[1:] if x[:1] == a[:1] else x) for x in tobbi)
    m = re.fullmatch(r'([IM])(\d)', r)
    if m: return f'{m[1]}.fsz.{r}'
    m = re.fullmatch(r'I(\d)(\d\d)', r)
    if m: return f'I.{m[1]}.{m[1]}{m[2]}'
    m = re.fullmatch(r'A(\d)(\d\d)', r)
    if m: return f'A.{m[1]}.{r}'
    if re.fullmatch(r'A0\d', r): return 'A.AL.' + r
    if re.fullmatch(r'A\d', r): return 'A.fsz.' + r
    return r


def hetek(dates):
    """A félév hétvégéi folyamatosan, a kieső (nem tanítási) hétvégékkel együtt: [(péntek, szombat, tanítási-e)]."""
    D = [datetime.date.fromisoformat(d) for d in dates]
    p = min(D); p -= datetime.timedelta(days=(p.weekday() - 4) % 7); out = []
    while p <= max(D):
        sz = p + datetime.timedelta(days=1); out.append((p.isoformat(), sz.isoformat(), p.isoformat() in dates or sz.isoformat() in dates)); p += datetime.timedelta(days=7)
    return out


def beallitas(path, P, S):
    """A feliratok beállításai; hiányzó fájlnál vagy új képzésnél az alapértékekkel kiegészítve visszaírja."""
    B = _json(path) if path and os.path.exists(path) else {}
    alap = dict(felev=felev_nev(P['dates']), elso_het='Regisztrációs hét', het_megjegyzes={}, kepzesek={}, teremkod={}, labjegyzet='')
    uj = {k: v for k, v in alap.items() if k not in B}; B.update(uj)
    for c in sorted({c for s in S for c in s['cohs']}):
        k = kepzes(c)[0]
        if k not in B['kepzesek']: B['kepzesek'][k] = k; uj[k] = 1
    for a, b, tan in hetek(P['dates']):
        if not tan and a not in B['het_megjegyzes']: B['het_megjegyzes'][a] = ''; uj[a] = 1
    if path and uj and P.get('keszlet') != 'minta':
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f: json.dump(B, f, ensure_ascii=False, indent=1)
    return B


# ---------------------------------------------------------------- lapmodell (az Excel és a PDF közös forrása)
def lapmodell(cim, items, P, B, label, szin, lista=None, labjegyzet=''):
    """Egy lap: fejléc, a két napi blokk cellái, a napok formája, tárgylista. Visszaad: (lap, figyelmeztetések)."""
    DATES = P['dates']; H = hetek(DATES); warn = []
    oszlop = {}
    for j, (a, b, tan) in enumerate(H): oszlop[a] = (0, j); oszlop[b] = (1, j)
    fej = []; n = 0
    for j, (a, b, tan) in enumerate(H):
        if j == 0 and B['elso_het']: nev = B['elso_het']
        else: n += 1; nev = f'{n}. hét'
        megj = B['het_megjegyzes'].get(a, '')
        fej.append(dict(nev=nev + (f' - {megj}' if megj else ''), napok=(a.replace('-', '.'), b.replace('-', '.')), tanitasi=(a in DATES, b in DATES)))
    cella = {}; forma = collections.defaultdict(set)
    for s in sorted(items, key=lambda s: (s['d'], s['t'], s['short'])):
        blk, j = oszlop[DATES[s['d']]]; forma[blk, j].add(s['m']); txt = label(s); rgb = szin(s)
        for k in range(s['len']):
            key = (blk, j, s['t'] + k)
            if key in cella:
                warn.append(f"átfedés: {cim} – {DATES[s['d']]} {P['slots'][s['t'] + k]}: {cella[key][0].splitlines()[0]} / {txt.splitlines()[0]}")
                cella[key] = (cella[key][0] + '\n' + txt, cella[key][1], cella[key][2])
            else: cella[key] = (txt, rgb, s['id'])
    fs = {}
    for k, ms in forma.items():
        fs[k] = ' / '.join({1: 'személyes', 0: 'online'}[m] for m in sorted(ms, reverse=True))
        if len(ms) > 1: warn.append(f'kevert nap (online és személyes is): {cim} – {H[k[1]][k[0]]}')
    return dict(cim=cim, fej=fej, cella=cella, forma=fs, lista=lista or [], labjegyzet=labjegyzet, nslot=len(P['slots']), slots=P['slots']), warn


def savveg(slots, i):
    h, mi = map(int, slots[i].split(':')); x = h * 60 + mi + 45; return '%02d:%02d' % (x // 60, x % 60)


def sotet(rgb):
    r, g, b = int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16); return 0.299 * r + 0.587 * g + 0.114 * b < 140


def taj(s):
    """Szaktájékoztató (az Évfolyamok lap jelöléséből készült alkalom): nem Neptun-kurzus, tárgykódja nincs."""
    return bool(s.get('taj')) or s.get('code') == 'SZAKTAJ'


def osszeallit(P, S, B):
    """A teljes csomag lapmodelljei: {képzés: [lap]}, oktatói lapok, figyelmeztetések."""
    tk = lambda r: teremkod(r, B['teremkod']); warn = []; minta = P.get('keszlet') == 'minta'
    elo = 'MINTA – ' if minta else ''
    by = collections.defaultdict(list)
    for s in S:
        for c in s['cohs']: by[c].append(s)
    allapot = B['labjegyzet'] or f"A naponkénti „online” / „személyes” jelölés az évfolyam egész napjára érvényes. A ZH-alkalmak személyesek. Állapot: {datetime.date.today():%Y. %m. %d.}"
    kepz = collections.OrderedDict()
    for c in sorted(by, key=lambda c: (kepzes(c)[0], c)):
        k, lapnev = kepzes(c); items = by[c]
        col = {}
        for s in sorted(items, key=lambda s: (s['name'], s['short'])): col.setdefault(s['short'], PAL[len(col) % len(PAL)])
        sorok = collections.OrderedDict()
        for s in sorted(items, key=lambda s: (s['name'], s['code'])): sorok.setdefault((s['short'], s['code']), []).append(s)
        lista = []
        for (sh, code), v in sorok.items():
            tea = list(dict.fromkeys(x['teacher'] for x in v)); ora = [str(sum(x['len'] for x in v if x['teacher'] == t)) for t in tea]
            termek = sorted({tk(x['room']) for x in v if x['m'] and x['room']})
            lista.append(dict(szin=col[sh], ertek=[sh, v[0]['name'], '' if taj(v[0]) else code, '\n'.join(tea), ' + '.join(ora), ', '.join((['online'] if any(not x['m'] for x in v) else []) + termek)]))
        for e in P.get('idopont_nelkul', []):
            if c in e['cohs']: lista.append(dict(szin='FFFFFF', ertek=[e['short'], e['name'], e['code'], e['teacher'], str(e['hours'] or ''), e.get('form', 'e-learning')]))
        label = lambda s: f"{s['short']} [{s['mono']}]" + (' – ZH' if s['zh'] else '') + (f"\n{tk(s['room'])}" if s['m'] and s['room'] else '')
        cim = elo + (f"{B['kepzesek'].get(k, k)} {lapnev[len(k):].strip()}" if lapnev.startswith(k) else lapnev)
        lap, w = lapmodell(cim, items, P, B, label, lambda s, col=col: col[s['short']], lista, allapot)
        lap['lapnev'] = lapnev; kepz.setdefault(k, []).append(lap); warn += w
    byT = collections.defaultdict(list)
    for s in S: byT[s['mono']].append(s)
    okt = []
    for mono in sorted(byT):
        items = byT[mono]; col = {}
        for s in sorted(items, key=lambda s: s['short']): col.setdefault(s['short'], PAL[len(col) % len(PAL)])
        label = lambda s: f"{s['short']} [{s['mono']}]\n" + '\n'.join(', '.join(s['cohs'][i:i + 2]) for i in range(0, len(s['cohs']), 2)) + '\n' + (tk(s['room']) if s['m'] and s['room'] else 'online') + (' – ZH' if s['zh'] else '')
        # egy oktatónál a közös (több évfolyamos) alkalom egyszer szerepel, ezért itt a valódi átfedés hiba
        lap, w = lapmodell(elo + P.get('monoName', {}).get(mono, items[0]['teacher']), items, P, B, label, lambda s, col=col: col[s['short']])
        lap['lapnev'] = mono; okt.append(lap); warn += ['oktató: ' + x for x in w]
    for s in S:
        if s['m'] and not s['room']: warn.append(f"személyes alkalom terem nélkül: {s['name']} [{s['mono']}] {P['dates'][s['d']]}")
        if s['zh'] and not s['m']: warn.append(f"online ZH: {s['name']} [{s['mono']}] {P['dates'][s['d']]}")
    cap = {r[0]: r[1] for r in P.get('rooms', [])}
    for n, r, sz in sorted({(s['name'], s['room'], s.get('size') or 0) for s in S if s['m'] and s['room'] in cap and (s.get('size') or 0) > cap[s['room']]}):
        warn.append(f'létszám > terem: {n} – {sz} fő, {r} ({cap[r]} fő)')
    ismert = {e['name'] for e in P.get('idopont_nelkul', [])}
    for nt in P.get('notes', []):
        if nt and nt[0] == 'e-learning' and nt[1] not in ismert: warn.append(f'e-learning tárgy, alkalom nélkül (a tárgylistába kézzel pótolandó): {nt[1]}')
    return kepz, okt, list(dict.fromkeys(warn))


# ---------------------------------------------------------------- Excel
def excel_lap(ws, lap, colw=21, rowh=32):
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as CL
    from openpyxl.worksheet.properties import PageSetupProperties
    v = Side(style='thin', color='000000'); BR = Border(left=v, right=v, top=v, bottom=v)
    CEN = Alignment(horizontal='center', vertical='center', wrap_text=True); F = lambda **k: Font(name='Arial', sz=11, **k)
    n = lap['nslot']; nw = len(lap['fej']); utolso = 2 + nw
    TOP = {0: 5, 1: 5 + n + 3}; DATUM = {0: 3, 1: TOP[1] - 2}; FORMA = {0: 4, 1: TOP[1] - 1}
    def c(r, col, val=None, bold=False, fill=None, color=None):
        x = ws.cell(r, col); x.value = val; x.font = F(bold=bold, color=color) if color else F(bold=bold); x.alignment = CEN; x.border = BR
        if fill: x.fill = PatternFill('solid', fgColor='FF' + fill)
        return x
    c(1, 2, lap['cim'], True)
    for col in range(3, utolso + 1): c(1, col)
    ws.merge_cells(start_row=1, start_column=2, end_row=1, end_column=utolso)
    c(2, 2, 'Időpont', True); c(3, 2); ws.merge_cells('B2:B3')
    for j, h in enumerate(lap['fej']): c(2, 3 + j, h['nev'], True)
    for blk in (0, 1):
        c(FORMA[blk], 2, None, True)
        if blk: c(DATUM[blk], 2, None, True)
        for j, h in enumerate(lap['fej']):
            c(DATUM[blk], 3 + j, h['napok'][blk], True); c(FORMA[blk], 3 + j, lap['forma'].get((blk, j)), True)
        for i in range(n):
            c(TOP[blk] + i, 2, f"{lap['slots'][i]} - {savveg(lap['slots'], i)}", True)
            for j, h in enumerate(lap['fej']):
                if not h['tanitasi'][blk]: c(TOP[blk] + i, 3 + j, None, fill=UNNEP); continue
                t = lap['cella'].get((blk, j, i))
                if t: c(TOP[blk] + i, 3 + j, t[0], fill=t[1], color='FFFFFFFF' if sotet(t[1]) else 'FF000000')
                else: c(TOP[blk] + i, 3 + j)
        for j, h in enumerate(lap['fej']):
            if not h['tanitasi'][blk]: ws.merge_cells(start_row=TOP[blk], start_column=3 + j, end_row=TOP[blk] + n - 1, end_column=3 + j)
    r = TOP[1] + n + 1
    if lap['lista']:
        for j, h in enumerate(['Rövid', 'Tárgynév', 'Tárgykód', 'Oktató', 'Óraszám', 'Terem']): c(r, 2 + j, h, True)
        ws.row_dimensions[r].height = 24
        for sor in lap['lista']:
            r += 1; e = sor['ertek']
            for j, val in enumerate(e): c(r, 2 + j, val, j < 5, sor['szin'] if j < 5 else None, ('FFFFFFFF' if sotet(sor['szin']) else 'FF000000') if j < 5 else None)
            ws.row_dimensions[r].height = 24 * max(1, max(str(x).count('\n') + 1 for x in e))
        r += 2
    if lap['labjegyzet']:
        x = ws.cell(r, 2, lap['labjegyzet']); x.font = Font(name='Arial', sz=10, italic=True)
    ws.column_dimensions['A'].width = 2; ws.column_dimensions['B'].width = 14.6
    for col in range(3, utolso + 1): ws.column_dimensions[CL(col)].width = colw
    for rr in range(1, 5): ws.row_dimensions[rr].height = 24
    for blk in (0, 1):
        ws.row_dimensions[DATUM[blk]].height = 24; ws.row_dimensions[FORMA[blk]].height = 24
        for i in range(n): ws.row_dimensions[TOP[blk] + i].height = rowh
    ws.print_area = f'B1:{CL(utolso)}{r}'; ws.page_setup.orientation = 'landscape'; ws.page_setup.paperSize = 9
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True); ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
    ws.page_margins.left = ws.page_margins.right = 0.25; ws.page_margins.top = ws.page_margins.bottom = 0.4
    ws.freeze_panes = 'C5'


def excel(lapok, path, **meret):
    from openpyxl import Workbook
    wb = Workbook(); wb.remove(wb.active)
    for lap in lapok: excel_lap(wb.create_sheet(re.sub(r'[\[\]:*?/\\]', ' ', lap['lapnev'])[:31]), lap, **meret)
    wb.save(path)


def neptun(P, S, B, path):
    """Kurzusonként az alkalmak a Neptunba rögzítéshez, és soronkénti összesítő."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as CL
    D, SL = P['dates'], P['slots']; tk = lambda r: teremkod(r, B['teremkod'])
    kulcs = lambda s: (s['code'], s['name'], s['teacher'], s['mono'])
    rend = sorted([s for s in S if not taj(s)], key=lambda s: (s['code'], s['name'], s['teacher'], s['d'], s['t']))      # a szaktájékoztató nem kerül a Neptunba
    wb = Workbook(); ws = wb.active; ws.title = 'Kurzusonként'
    fej = ['Tárgykód', 'Tárgynév', 'Oktató', 'Évfolyamok', 'Dátum', 'Nap', 'Kezdés', 'Vége', 'Tanóra', 'Forma', 'Terem', 'ZH', 'Rögzítve']
    ws.append(fej); sav = PatternFill('solid', fgColor='FFF2F2F2'); elozo = None; csikos = False
    for s in rend:
        if kulcs(s) != elozo: elozo = kulcs(s); csikos = not csikos
        ws.append([s['code'], s['name'], s['teacher'], ', '.join(s['cohs']), D[s['d']].replace('-', '.'), NAPOK[datetime.date.fromisoformat(D[s['d']]).weekday() == 5], SL[s['t']],
                   savveg(SL, s['t'] + s['len'] - 1), s['len'], 'személyes' if s['m'] else 'online', (tk(s['room']) if s['room'] else '') if s['m'] else 'online', 'ZH' if s['zh'] else '', ''])
        if csikos:
            for x in ws[ws.max_row]: x.fill = sav
    for x in ws[1]: x.font = Font(bold=True)
    for i, w in enumerate((16, 44, 30, 34, 12, 9, 8, 8, 8, 11, 16, 5, 10)): ws.column_dimensions[CL(i + 1)].width = w
    ws.auto_filter.ref = ws.dimensions; ws.freeze_panes = 'A2'
    ws2 = wb.create_sheet('Összesítő'); ws2.append(['Tárgykód', 'Tárgynév', 'Oktató', 'Évfolyamok', 'Alkalom', 'Tanóra', 'Ebből online', 'Termek', 'Alkalmak'])
    cs = collections.OrderedDict()
    for s in rend: cs.setdefault(kulcs(s), []).append(s)
    for (code, name, tea, mono), v in cs.items():
        alk = '; '.join(f"{D[s['d']][5:].replace('-', '.')}. {NAPOK[datetime.date.fromisoformat(D[s['d']]).weekday() == 5][:1].upper()} {SL[s['t']]}–{savveg(SL, s['t'] + s['len'] - 1)} "
                        + ((tk(s['room']) or 'terem nélkül') if s['m'] else 'online') + (' ZH' if s['zh'] else '') for s in v)
        ws2.append([code, name, tea, ', '.join(sorted({c for s in v for c in s['cohs']})), len(v), sum(s['len'] for s in v), sum(s['len'] for s in v if not s['m']),
                    ', '.join(sorted({tk(s['room']) for s in v if s['m'] and s['room']})), alk])
        ws2.cell(ws2.max_row, 9).alignment = Alignment(wrap_text=True, vertical='top')
    for x in ws2[1]: x.font = Font(bold=True)
    for i, w in enumerate((16, 44, 30, 34, 9, 8, 12, 24, 110)): ws2.column_dimensions[CL(i + 1)].width = w
    ws2.auto_filter.ref = ws2.dimensions; ws2.freeze_panes = 'A2'
    wb.save(path); return len(cs)


# ---------------------------------------------------------------- PDF
BETUK = [('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'), ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Supplemental/Arial Bold.ttf'),
         ('/Library/Fonts/Arial.ttf', '/Library/Fonts/Arial Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf', '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf', '/usr/share/fonts/liberation-sans/LiberationSans-Bold.ttf'),
         ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')]


def pdf_kesz():
    """A PDF-íráshoz kell a reportlab és egy ékezetes betűkészlet. Visszaad: None, ha rendben, különben a hiány oka."""
    try:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return 'a reportlab csomag nincs telepítve (a kozzetesz.bat telepíti)'
    if 'Orarend' in pdfmetrics.getRegisteredFontNames(): return None
    win = os.environ.get('WINDIR')
    jel = ([(os.path.join(win, 'Fonts', 'arial.ttf'), os.path.join(win, 'Fonts', 'arialbd.ttf'))] if win else []) + BETUK
    for a, b in jel:
        if os.path.exists(a) and os.path.exists(b):
            pdfmetrics.registerFont(TTFont('Orarend', a)); pdfmetrics.registerFont(TTFont('Orarend-B', b)); return None
    return 'nem találtam ékezetes betűkészletet (Arial, Liberation Sans vagy DejaVu Sans)'


def pdf(lapok, path):
    """Laponként egy fekvő A4 oldal: rács (az egy alkalomhoz tartozó cellák összevonva), alatta a tárgylista."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas
    W, Hh = landscape(A4); M = 20; cv = canvas.Canvas(path, pagesize=(W, Hh)); cv.setTitle(os.path.splitext(os.path.basename(path))[0])
    hexc = lambda h: (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255)

    def doboz(x, y, w, h, szoveg='', bold=False, fill=None, meret=6.0, balra=False):
        """Keretes cella; a szöveg a dobozba zsugorítva, középre. (x, y) a bal felső sarok, felülről mért y."""
        if fill: cv.setFillColorRGB(*hexc(fill))
        cv.setLineWidth(0.4); cv.rect(x, Hh - y - h, w, h, stroke=1, fill=1 if fill else 0)
        sorok = [s for s in str(szoveg or '').split('\n') if s.strip()]
        if not sorok: return
        f = 'Orarend-B' if bold else 'Orarend'; m = meret
        m = min(m, (h - 1.5) / (1.12 * len(sorok)), *[m * (w - 3) / max(stringWidth(s, f, m), 0.01) for s in sorok])
        if m < 2.6:      # túl sok sor fér a cellába: inkább kevesebb sor, olvashatóan
            marad = max(1, int((h - 1.5) / (1.12 * 2.6))); sorok = sorok[:marad]; m = min(meret, (h - 1.5) / (1.12 * len(sorok)), *[meret * (w - 3) / max(stringWidth(s, f, meret), 0.01) for s in sorok])
        cv.setFillColorRGB(1, 1, 1) if fill and sotet(fill) else cv.setFillColorRGB(0, 0, 0); cv.setFont(f, m)
        y0 = Hh - y - h / 2 + (len(sorok) - 1) * 1.12 * m / 2 - 0.35 * m
        for i, s in enumerate(sorok):
            if balra: cv.drawString(x + 2, y0 - i * 1.12 * m, s)
            else: cv.drawCentredString(x + w / 2, y0 - i * 1.12 * m, s)

    for lap in lapok:
        n = lap['nslot']; nw = len(lap['fej']); L = lap['lista']
        w0 = 52; cw = (W - 2 * M - w0) / nw; fh = 11; cimh = 16; ls = 9.5
        lista_h = (sum(ls * max(1, max(str(v).count('\n') + 1 for v in s['ertek'])) for s in L) + ls + 8) if L else 0
        lab_h = 10 if lap['labjegyzet'] else 0
        sh = min(30.0, (Hh - 2 * M - cimh - 5 * fh - 6 - lista_h - lab_h) / (2 * n))
        if sh < 8:      # nagyon hosszú tárgylista: a lista sorait is összébb húzzuk
            k = max(0.5, (Hh - 2 * M - cimh - 5 * fh - 6 - lab_h - 2 * n * 8) / max(lista_h, 1)); ls *= k; lista_h *= k; sh = 8
        y = M; doboz(M, y, W - 2 * M, cimh, lap['cim'], True, meret=9); y += cimh
        for blk in (0, 1):
            if blk == 0:
                doboz(M, y, w0, 2 * fh, 'Időpont', True)
                for j, h in enumerate(lap['fej']): doboz(M + w0 + j * cw, y, cw, fh, h['nev'], True)
                y += fh
            else:
                y += 6; doboz(M, y, w0, fh, NAPOK[1], True)
            for j, h in enumerate(lap['fej']): doboz(M + w0 + j * cw, y, cw, fh, h['napok'][blk], True)
            y += fh; doboz(M, y, w0, fh, NAPOK[blk] if blk == 0 else '', True)
            for j, h in enumerate(lap['fej']):
                f = lap['forma'].get((blk, j)); doboz(M + w0 + j * cw, y, cw, fh, f, True, fill={'online': 'DCE9F7', 'személyes': 'FCE4C8'}.get(f))
            y += fh
            for i in range(n): doboz(M, y + i * sh, w0, sh, f"{lap['slots'][i]} - {savveg(lap['slots'], i)}", True)
            for j, h in enumerate(lap['fej']):
                x = M + w0 + j * cw
                if not h['tanitasi'][blk]: doboz(x, y, cw, n * sh, '', fill=UNNEP); continue
                i = 0
                while i < n:
                    t = lap['cella'].get((blk, j, i)); k = i + 1
                    while t and k < n and lap['cella'].get((blk, j, k)) == t: k += 1
                    if t: doboz(x, y + i * sh, cw, (k - i) * sh, t[0], fill=t[1], meret=6.5)
                    else: doboz(x, y + i * sh, cw, sh)
                    i = k
            y += n * sh
        if L:
            y += 8; sz = [70, 190, 80, 150, 50, 150]
            x = M
            for j, h in enumerate(['Rövid', 'Tárgynév', 'Tárgykód', 'Oktató', 'Óraszám', 'Terem']): doboz(x, y, sz[j], ls, h, True); x += sz[j]
            y += ls
            for s in L:
                hh = ls * max(1, max(str(v).count('\n') + 1 for v in s['ertek'])); x = M
                for j, v in enumerate(s['ertek']): doboz(x, y, sz[j], hh, v, j < 5, s['szin'] if j < 5 else None); x += sz[j]
                y += hh
        if lap['labjegyzet']:
            cv.setFillColorRGB(0, 0, 0); cv.setFont('Orarend', 5.5); cv.drawString(M, Hh - y - 8, lap['labjegyzet'])
        cv.showPage()
    cv.save()


# ---------------------------------------------------------------- hallgatói HTML-órarend
def kiegeszit(P, minta=False):
    """Ami nem az órarend része, és a böngészős mentésben vagy egy régebbi futás mappájában nincs benne (időpont nélküli tárgyak,
    telephelyek), az a félév mostani adatkészletéből (adatok\\sessions.json, minta módban minta\\sessions.json) jön."""
    p = os.path.join(ROOT, 'minta' if minta else 'adatok', 'sessions.json'); A = {}
    if os.path.exists(p):
        try: A = _json(p)
        except (OSError, ValueError): A = {}
    if 'idopont_nelkul' in A: P['idopont_nelkul'] = A['idopont_nelkul']
    P.setdefault('idopont_nelkul', [])
    if not P.get('site'): P['site'] = A.get('site', {})
    return P


def hallgatoi_adat(k, cohs, P, S, B, ma=None):
    """Egy képzés hallgatói órarendjének adatai (a hallgatoi.html sablon D változója)."""
    tk = lambda r: teremkod(r, B['teremkod']); ma = ma or datetime.date.today(); y = B['felev']
    m = re.fullmatch(r'(\d{4})/(\d\d)-([12])', y)
    felev_nev = f"{m[1]}/{m[2]}. tanév, {'őszi' if m[3] == '1' else 'tavaszi'} félév" if m else y
    W = []
    for n, (p, sz, tan) in enumerate(hetek(P['dates'])):
        megj = B['het_megjegyzes'].get(p, '')
        W.append(dict(p=p, sz=sz, tan=tan, label=B['elso_het'] if n == 0 else f'{n}. hét', short=('Reg. hét' if B['elso_het'] == 'Regisztrációs hét' else B['elso_het']) if n == 0 else f'{n}. hét', note=megj))
    ses = []
    for s in S:
        typ = {c: s.get('typ', {}).get(c) or 'K' for c in s['cohs'] if c in cohs}
        if not typ: continue
        ses.append(dict(id=s['id'], d=s['d'], t=s['t'], len=s['len'], m=1 if s['m'] else 0, room=tk(s['room']) if s['m'] and s['room'] else '', zh=bool(s['zh']),
                        name=s['name'], code='' if taj(s) else s['code'], teacher=s['teacher'], typ=typ, taj=taj(s)))
    E = [dict(name=e['name'], code=e['code'], teacher=e['teacher'], form=e.get('form', 'e-learning'), hours=e.get('hours') or 0, typ={c: e['typ'].get(c, 'K') for c in e['cohs'] if c in cohs})
         for e in P.get('idopont_nelkul', []) if any(c in cohs for c in e['cohs'])]
    cimke = lambda c: kepzes(c)[1][len(k):].strip() if kepzes(c)[1].startswith(k) else c
    return dict(prog=k, progName=B['kepzesek'].get(k, k), felev=y, felevNev=felev_nev, allapot=f'{ma:%Y. %m. %d.}', allapotIso=ma.isoformat(), minta=P.get('keszlet') == 'minta',
                dates=P['dates'], slots=P['slots'], weeks=W, cohs=[dict(id=c, label=cimke(c)) for c in cohs], site={c: (P.get('site') or {}).get(c, 'Veszprém') for c in cohs}, S=ses, E=E)


def hallgatoi(P, S, B, ki, veg):
    """Képzésenként egy önálló HTML a ki\\hallgatoi mappába; visszaadja a fájlneveket (a sablon hiányában üres lista)."""
    sablon = os.path.join(HERE, 'hallgatoi.html')
    if not os.path.exists(sablon): return []
    with open(sablon, encoding='utf-8') as f: t = f.read()
    if '/*DATA*/' not in t: raise SystemExit('A hallgatoi.html sablonban nincs /*DATA*/ helyőrző.')
    by = collections.OrderedDict()
    for c in sorted({c for s in S for c in s['cohs']}, key=lambda c: (kepzes(c)[0], c)): by.setdefault(kepzes(c)[0], []).append(c)
    os.makedirs(os.path.join(ki, 'hallgatoi'), exist_ok=True); out = []
    for k, cohs in by.items():
        nev = re.sub(r'[^A-Za-z0-9]+', '_', ekezet_nelkul(k)).strip('_') + '_' + veg + '.html'
        adat = json.dumps(hallgatoi_adat(k, cohs, P, S, B), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
        with open(os.path.join(ki, 'hallgatoi', nev), 'w', encoding='utf-8') as f: f.write(t.replace('/*DATA*/', adat))
        out.append('hallgatoi/' + nev)
    return out


# ---------------------------------------------------------------- oktatói naptárfájlok (.ics)
ICS_TZ = ['BEGIN:VTIMEZONE', 'TZID:Europe/Budapest', 'BEGIN:DAYLIGHT', 'TZOFFSETFROM:+0100', 'TZOFFSETTO:+0200', 'TZNAME:CEST', 'DTSTART:19700329T020000',
          'RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU', 'END:DAYLIGHT', 'BEGIN:STANDARD', 'TZOFFSETFROM:+0200', 'TZOFFSETTO:+0100', 'TZNAME:CET', 'DTSTART:19701025T030000',
          'RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU', 'END:STANDARD', 'END:VTIMEZONE']


def fajlnev(s):
    return re.sub(r'[^A-Za-z0-9]+', '_', ekezet_nelkul(s)).strip('_') or 'orarend'


def ics(P, items, cim, felev, most=None):
    """Egy oktató alkalmai iCalendar-szövegként (budapesti idő, időzóna-leírással). Az azonosító (UID) képzése megegyezik a böngészőével (icsText),
    így a módosított órarend újbóli betöltése a legtöbb naptárban a régi bejegyzést frissíti."""
    q = lambda t: str(t or '').replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\r\n', '\\n').replace('\n', '\\n')
    hm = lambda x: '%02d%02d00' % tuple(map(int, x.split(':')))
    st = (most or datetime.datetime.now(datetime.timezone.utc)).strftime('%Y%m%dT%H%M%SZ'); sorsz = collections.Counter()
    out = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Levelezos orarend//HU', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH', 'X-WR-CALNAME:' + q(cim), 'X-WR-TIMEZONE:Europe/Budapest'] + ICS_TZ
    for s in sorted(items, key=lambda s: (s['d'], s['t'])):
        dt = P['dates'][s['d']].replace('-', ''); kulcs = '-'.join([P['dates'][0], s['code'], s['mono'], '+'.join(s['cohs'])]); sorsz[kulcs] += 1
        hely = (s.get('room') or 'személyes, terem később') if s['m'] else 'online (Teams)'
        leiras = ['Évfolyamok: ' + ', '.join(s['cohs']), '' if taj(s) else 'Tárgykód: ' + s['code'], 'Oktató: ' + s['teacher'], 'Forma: ' + ('személyes' if s['m'] else 'online'),
                  f"{s['len']} tanóra" + (', zárthelyi' if s.get('zh') else ''), f'{felev}, levelező tagozat']
        out += ['BEGIN:VEVENT', 'UID:' + fajlnev(f'{kulcs}-{sorsz[kulcs]}') + '@levelezos-orarend', 'DTSTAMP:' + st,
                f"DTSTART;TZID=Europe/Budapest:{dt}T{hm(P['slots'][s['t']])}", f"DTEND;TZID=Europe/Budapest:{dt}T{hm(savveg(P['slots'], s['t'] + s['len'] - 1))}",
                'SUMMARY:' + q(s['name'] + (' (ZH)' if s.get('zh') else '')), 'LOCATION:' + q(hely), 'DESCRIPTION:' + q('\n'.join(x for x in leiras if x)), 'END:VEVENT']
    out.append('END:VCALENDAR')

    def tor(l):      # egy sor legfeljebb 75 bájt (UTF-8); a folytatósor szóközzel kezdődik
        r, cur, n = [], '', 0
        for ch in l:
            b = len(ch.encode('utf-8'))
            if n + b > (74 if r else 75): r.append(cur); cur, n = '', 0
            cur += ch; n += b
        return '\r\n '.join(r + [cur])
    return '\r\n'.join(tor(l) for l in out) + '\r\n'


def naptarak(P, S, B, mappa):
    """Oktatónként egy .ics fájl a mappába. Visszaad: a fájlnevek listája."""
    by = collections.defaultdict(list)
    for s in S: by[s['mono']].append(s)
    os.makedirs(mappa, exist_ok=True); nevek = []
    for mono in sorted(by, key=lambda m: ekezet_nelkul(by[m][0]['teacher']).lower()):
        nev = fajlnev(by[mono][0]['teacher'])
        if nev + '.ics' in nevek: nev += '_' + fajlnev(mono)
        with open(os.path.join(mappa, nev + '.ics'), 'w', encoding='utf-8', newline='') as f:
            f.write(ics(P, by[mono], f"Levelezős órarend – {by[mono][0]['teacher']} ({B['felev']})", B['felev']))
        nevek.append(nev + '.ics')
    return nevek


# ---------------------------------------------------------------- a csomag
def csomag(P, S, ki, B, leiras='', log=print):
    """Elkészíti a közzétételi csomagot a ki mappába. Visszaad: dict(fajlok, figyelmeztetesek, pdf_hiany)."""
    os.makedirs(ki, exist_ok=True); kepz, okt, warn = osszeallit(P, S, B)
    veg = B['felev'].replace('/', '_').replace('-', '_'); fajlok = []; hiany = pdf_kesz()
    if not hiany: os.makedirs(os.path.join(ki, 'pdf'), exist_ok=True)
    for k, lapok in kepz.items():
        nev = re.sub(r'[^A-Za-z0-9]+', '_', ekezet_nelkul(k)).strip('_') + '_' + veg
        excel(lapok, os.path.join(ki, nev + '.xlsx')); fajlok.append(nev + '.xlsx')
        if not hiany: pdf(lapok, os.path.join(ki, 'pdf', nev + '.pdf')); fajlok.append('pdf/' + nev + '.pdf')
    excel(okt, os.path.join(ki, 'oktatok_orarendje.xlsx'), colw=27, rowh=62); fajlok.append('oktatok_orarendje.xlsx')
    if not hiany: pdf(okt, os.path.join(ki, 'pdf', 'oktatok_orarendje.pdf')); fajlok.append('pdf/oktatok_orarendje.pdf')
    nk = neptun(P, S, B, os.path.join(ki, 'neptun_rogzites.xlsx')); fajlok.append('neptun_rogzites.xlsx')
    fajlok += hallgatoi(P, S, B, ki, veg)
    ics_nevek = naptarak(P, S, B, os.path.join(ki, 'oktatoi_naptarak'))
    minta = P.get('keszlet') == 'minta'
    sor = (['MINTA-ADATOK: kitalált oktatók, tárgyak és termek. Ez NEM a valódi félév órarendje.', ''] if minta else []) + [
        f"Közzétételi csomag – {B['felev']} – készült: {datetime.datetime.now():%Y-%m-%d %H:%M}", f'Forrás: {leiras}', '',
        f'{len(S)} alkalom, {sum(len(v) for v in kepz.values())} évfolyam {len(kepz)} képzésben, {len(okt)} oktató, {nk} kurzus a Neptun-listában.', '',
        'Fájlok:'] + ['  ' + f for f in fajlok] + [f'  oktatoi_naptarak\\ ({len(ics_nevek)} naptárfájl, oktatónként egy: az oktató megnyitja, és az Outlook vagy a Google Naptár felveszi az óráit)', '']
    if hiany: sor += [f'PDF NEM KÉSZÜLT: {hiany}.', '']
    sor += ([f'Figyelmeztetések ({len(warn)}):'] + ['  - ' + w for w in warn]) if warn else ['Figyelmeztetés nincs.']
    sor += ['', 'A feliratok (félév, képzések teljes neve, hetek megjegyzései, teremkódok) a beallitasok\\kozzetetel.json fájlban írhatók át.']
    with open(os.path.join(ki, 'OSSZEFOGLALO.txt'), 'w', encoding='utf-8-sig', newline='\r\n') as f: f.write('\n'.join(sor) + '\n')
    return dict(fajlok=fajlok, naptarak=ics_nevek, figyelmeztetesek=warn, pdf_hiany=hiany)


def main():
    ap = argparse.ArgumentParser(description='Levelezős órarend – közzétételi csomag')
    ap.add_argument('--forras'); ap.add_argument('--ki'); ap.add_argument('--minta', action='store_true'); ap.add_argument('--nem-nyit', action='store_true'); ap.add_argument('--eredmeny-ide')
    a = ap.parse_args()
    try: import openpyxl  # noqa: F401
    except ImportError: sys.exit('Hiányzó Python-csomag: openpyxl. Indítsd a programot a kozzetesz.bat fájllal, az telepíti.')
    forras = a.forras or keres(a.minta)
    if not forras:
        sys.exit('Nincs miből közzétenni: nem találtam sem böngészőből mentett közzétételi fájlt (orarend-kozzetetel.json),\n'
                 'sem kész órarendet az eredmeny mappában. Előbb futtasd a futtat.bat fájlt, vagy a böngészőben nyomd meg a „Közzétételi csomag” gombot.')
    P, S, leiras = betolt(forras); minta = P.get('keszlet') == 'minta'; P = kiegeszit(P, minta)
    if not S: sys.exit('A forrásban nincs egyetlen alkalom sem.')
    print(f'Forrás: {leiras}')
    if minta: print('=' * 78 + '\n  MINTA-ADATOK: kitalált oktatók, tárgyak és termek. Ez NEM a valódi félév órarendje.\n' + '=' * 78)
    B = beallitas(os.path.join(ROOT, 'beallitasok', 'kozzetetel.json'), P, S)
    stamp = ('MINTA_' if minta else '') + datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'); ki = a.ki or os.path.join(ROOT, 'kozzetetel', stamp)
    r = csomag(P, S, ki, B, leiras)
    if os.path.isdir(forras) and os.path.exists(os.path.join(forras, 'orarend-bongeszo.html')): shutil.copyfile(os.path.join(forras, 'orarend-bongeszo.html'), os.path.join(ki, 'orarend-bongeszo.html'))
    print(f"\nElkészült {len(r['fajlok'])} fájl és {len(r['naptarak'])} oktatói naptárfájl: {ki}")
    if r['pdf_hiany']: print(f"FIGYELEM: PDF nem készült, mert {r['pdf_hiany']}.")
    print(f"Figyelmeztetés: {len(r['figyelmeztetesek'])}" + (' (részletek: OSSZEFOGLALO.txt)' if r['figyelmeztetesek'] else ''))
    for w in r['figyelmeztetesek'][:12]: print('  - ' + w)
    if a.eredmeny_ide:      # gépi összefoglaló az indítónak (indito.py): a böngészőből indított közzététel ebből tudja, mi készült
        with open(a.eredmeny_ide, 'w', encoding='utf-8') as f: json.dump(dict(mappa=ki, **r), f, ensure_ascii=False)
    if not a.nem_nyit and not os.environ.get('ORAREND_NEM_NYIT') and hasattr(os, 'startfile'): os.startfile(ki)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hiba; hiba.futtat(main)
