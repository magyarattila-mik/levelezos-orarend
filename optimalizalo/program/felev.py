"""Félév eleji adatbetöltés egyetlen Excel-munkafüzetből.

  felev.py sablon  [sessions.json] [kimenet.xlsx]   a mostani adatkészlet kiírása kitöltött munkafüzetként (minta a következő félévhez)
  felev.py betolt  [felev_adatok.xlsx] [--igen | --csak-kerdes]   ellenőrzés, hiánylista, majd az adatkészlet (adatok/sessions.json) cseréje
                   (--igen: nem kérdez; --csak-kerdes: ha megerősítés kellene, kiírja, mi történne, és 5-ös kóddal kilép, semmit sem változtat)
                                                    kilépési kód: 0 betöltve, 1 hiba, 2 nincs változás, 3 megszakítva,
                                                    4 betöltve, és csak a szaktájékoztatók változtak (a kész órarend megmaradt)

Munkalapok: Naptár, Évfolyamok, Termek, Oktatók, Tárgyak. A fejlécek sorrendje kötött, a sorok sorrendje szabad.
"""
import datetime, json, math, os, re, shutil, sys
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); DATA = os.path.join(ROOT, 'adatok')
SLOTS = ['08:00', '08:45', '09:45', '10:30', '11:30', '12:15', '13:30', '14:15', '15:15', '16:00', '17:00', '17:45']   # a napi 12 tanóra kezdete
TYPN = {'L': 'előadó', 'P': 'gépterem', 'S': 'speciális'}; TYPC = {v: k for k, v in TYPN.items()}
SITES = ['Veszprém', 'Zalaegerszeg', 'Nagykanizsa']; SITE0 = SITES[0]      # telephelyek; az üres cella Veszprémet jelent
DAYRULES = ['nincs', 'kötelező: szombat', 'csak péntek']                   # az évfolyam napszabálya az igénybekéréshez (MSc; tanárképzés)
TAJ = ['igen', 'online', 'személyes']                                      # szaktájékoztató az évfolyamnak: igen (bármelyik forma), vagy kötött formával
TAVFORMA = 'e-learning'                                                    # időpont nélküli tárgy: órarendi alkalma nincs, de a közzétett órarendben szerepel
TAJ_KOD, TAJ_NEV, TAJ_ROVID = 'SZAKTAJ', 'Szaktájékoztató', 'SZAKTÁJ'      # az automatikusan készülő alkalom kódja és neve
HEAD = {
    'Naptár': [('Dátum', 14), ('Nap', 10)],
    'Évfolyamok': [('Évfolyam', 22), ('Létszám', 10), ('Telephely', 14), ('Napszabály', 18), ('Szakfelelős (monogram)', 14), ('Szaktájékoztató', 16)],
    'Termek': [('Terem', 12), ('Férőhely', 10), ('Típus', 12), ('Telephely', 14)],
    'Oktatók': [('Monogram', 12), ('Név', 34), ('Nem ér rá (dátumok)', 60)],
    'Tárgyak': [('Kód', 16), ('Tárgy', 44), ('Rövid név', 14), ('Oktató (monogram)', 12), ('Évfolyamok', 46), ('Órabontás', 18), ('Forma', 12),
                ('Terem', 12), ('Napigény', 12), ('Rögzített napok', 34), ('Legkorábbi kezdés', 16), ('Együtt oktatás', 16), ('Megjegyzés', 40), ('Indoklás (csak személyes)', 40), ('Létszámkeret', 12)],
}
HELP = {
    'Naptár': 'A tanítási napok időrendben, hétvégénként egy péntek és az utána következő szombat. A kieső hétvégéket hagyd ki.',
    'Évfolyamok': 'Minden évfolyam (órarendi csoport) a becsült létszámával. A Tárgyak lapon ezekre a nevekre kell hivatkozni. '
                  'Telephely: Veszprém (üresen is az), Zalaegerszeg vagy Nagykanizsa. Napszabály (az oktatói igénybekérés szabálya): '
                  '"kötelező: szombat" (MSc: a kötelező tárgyak szombaton), "csak péntek" (tanárképzés), egyébként nincs. '
                  'Szaktájékoztató: az induló évfolyamnál "igen" (vagy kötött formával "online" / "személyes"), a Szakfelelős oszlopban az Oktatók lap monogramjával: '
                  'a program magától felvesz egy 1 tanórás tájékoztatót az első hétvégére. Tavasszal csak az induló mesterszakoknál, ősszel minden induló évfolyamnál.',
    'Termek': 'Típus: előadó, gépterem vagy speciális (labor, amelyet csak név szerint kérő tárgy kap meg). Összenyitható terem külön sorban, + jellel: '
              '"A227+A228", az együttes férőhellyel; a részei is maradjanak külön sorban. '
              'Telephely: Veszprém (üresen is az), Zalaegerszeg vagy Nagykanizsa; egy tárgy csak az évfolyama telephelyén kap termet.',
    'Oktatók': 'A tiltott napok ÉÉÉÉ-HH-NN alakban, vesszővel elválasztva. Csak a Naptár lapon szereplő napoknak van hatása.',
    'Tárgyak': 'Egy sor = egy tárgy egy oktatóval. Évfolyamok: "MI BSc 2:K; PI BSc 2:KV" (K kötelező, KV választható). Órabontás: "6+6+4ZH". '
               'Forma: mindegy / személyes / online. Időpont nélküli tárgy: Forma "e-learning", az Órabontásban az összes óraszám (például 18) – '
               'órarendi alkalmat nem kap, de a közzétett órarendek tárgylistájában szerepel. Terem: előadó / gépterem / egy terem neve. Napigény: bármelyik / péntek / szombat. '
               'Rögzített napok és legkorábbi kezdés: alkalmanként, pontosvesszővel (üresen hagyható), például "2027-02-19; ; 2027-04-09". '
               'Együtt oktatás (a másik oktató monogramja), Megjegyzés, Indoklás: tájékoztató adatok az oktatói igénybekérésből, az órarendet nem befolyásolják. '
               'Létszámkeret: a meghirdetett kurzus maximális létszáma (üresen hagyható). Ha kisebb, mint az évfolyamok együttes létszáma, '
               'a teremválasztás és a férőhely-ellenőrzés ezzel számol az évfolyamlétszámból becsült érték helyett.',
}


def sablon(src, dst):
    P = json.load(open(src, encoding='utf-8')); S = P['sessions']; wb = Workbook(); wb.remove(wb.active)
    def sheet(name, rows):
        ws = wb.create_sheet(name); ws.append([h for h, _ in HEAD[name]])
        for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='285780'); c.alignment = Alignment(vertical='center', wrap_text=True)
        for i, (_, w) in enumerate(HEAD[name]): ws.column_dimensions[CL(i + 1)].width = w
        for r in rows: ws.append(r)
        ws.freeze_panes = 'A2'; k = len(HEAD[name]) + 2
        ws.cell(1, k, HELP[name]).alignment = Alignment(wrap_text=True, vertical='top'); ws.column_dimensions[CL(k)].width = 70; ws.row_dimensions[1].height = 75
        return ws
    sheet('Naptár', [[d, 'péntek' if i % 2 == 0 else 'szombat'] for i, d in enumerate(P['dates'])])
    site = P.get('site', {}); rsite = P.get('roomSite', {}); rule = P.get('dayrule', {})
    lead = P.get('lead', {}); taj = P.get('taj', {})
    ws = sheet('Évfolyamok', [[c, n, site.get(c, SITE0), rule.get(c, DAYRULES[0]), lead.get(c, ''), taj.get(c, '')] for c, n in sorted(P['size'].items())])
    for col, lst in (('C', SITES), ('D', DAYRULES), ('F', TAJ)):
        dv = DataValidation(type='list', formula1='"' + ','.join(lst) + '"', allow_blank=True); ws.add_data_validation(dv); dv.add(f'{col}2:{col}200')
    ws = sheet('Termek', [[n, c, TYPN[t], rsite.get(n, SITE0)] for n, c, t in P['rooms']])
    dv = DataValidation(type='list', formula1='"előadó,gépterem,speciális"', allow_blank=False); ws.add_data_validation(dv); dv.add('C2:C200')
    dv = DataValidation(type='list', formula1='"' + ','.join(SITES) + '"', allow_blank=True); ws.add_data_validation(dv); dv.add('D2:D200')
    busy = {}
    for s in S: busy.setdefault(s['mono'], set()).update(s['busy'])
    S = [s for s in S if not s.get('taj')]          # a szaktájékoztató nem tárgysor: az Évfolyamok lap jelöléséből készül
    names = dict(P.get('monoName', {}))
    for e in P.get('idopont_nelkul', []): busy.setdefault(e['mono'], set()); names.setdefault(e['mono'], e['teacher'])
    for s in S: names.setdefault(s['mono'], s['teacher'])
    sheet('Oktatók', [[m, names.get(m, m), ', '.join(sorted(busy[m]))] for m in sorted(busy, key=lambda m: names.get(m, m))])
    rooms = {n for n, _, _ in P['rooms']}; rows = {}
    for s in S: rows.setdefault(s['row'], []).append(s)
    out = []
    for r, v in rows.items():
        v.sort(key=lambda s: s['k']); f = v[0]; plain = [s for s in v if not s['zh']]; mode = plain[0]['mode'] if plain else 1
        need = f['need']; terem = need[2:] if need.startswith('S:') else (f.get('reqroom') if f.get('reqroom') in rooms else TYPN[need])
        out.append([f['code'], f['name'], f['short'], f['mono'], '; '.join(f"{c}:{f['typ'].get(c, 'K')}" for c in f['cohs']),
                    '+'.join(f"{s['len']}{'ZH' if s['zh'] else ''}" for s in v), {None: 'mindegy', 1: 'személyes', 0: 'online'}[mode], terem, f['daypref'] or 'bármelyik',
                    '; '.join(s['fix'] or '' for s in v) if any(s['fix'] for s in v) else '',
                    '; '.join(SLOTS[s['ws']] if s['ws'] is not None else '' for s in v) if any(s['ws'] is not None for s in v) else '',
                    f.get('co', ''), f.get('note', ''), f.get('why', ''), f.get('keret') or ''])
    for e in P.get('idopont_nelkul', []):
        out.append([e['code'], e['name'], e['short'], e['mono'], '; '.join(f"{c}:{e['typ'].get(c, 'K')}" for c in e['cohs']), str(e['hours'] or ''), TAVFORMA, '', '', '', '', '', '', '', ''])
    ws = sheet('Tárgyak', out)
    for col, lst in (('G', 'mindegy,személyes,online,' + TAVFORMA), ('I', 'bármelyik,péntek,szombat')):
        dv = DataValidation(type='list', formula1=f'"{lst}"', allow_blank=True); ws.add_data_validation(dv); dv.add(f'{col}2:{col}1000')
    wb.save(dst); print(f'Kiírva: {dst} ({len(out)} tárgysor, {len(S)} alkalom)')


def letszam(becsult, teljes, keret):
    """Egy tárgy létszáma a teremhez. becsult: az évfolyamokból (kötelező: mind, választható: a fele); teljes: az évfolyamok együtt;
    keret: a meghirdetett kurzus maximális létszáma. A keret csak akkor mond valamit, ha kisebb a teljes létszámnál
    (a „korlátlan” 999 nem adat): ilyenkor a keretnyi hallgatónak kell hely, akkor is, ha a becslés kisebb volt."""
    return keret if keret and keret < teljes else becsult


def _txt(v):
    if v is None: return ''
    if isinstance(v, (datetime.datetime, datetime.date)): return v.strftime('%Y-%m-%d')
    if isinstance(v, float) and v.is_integer(): return str(int(v))
    return str(v).strip()


def _site(v):
    t = _txt(v).lower()
    if not t: return SITE0
    return next((s for s in SITES if s.lower() == t), None)


def _date(v):
    t = _txt(v); m = re.match(r'^(\d{4})[-. /]+(\d{1,2})[-. /]+(\d{1,2})\.?$', t)
    if not m: return None
    try: return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError: return None


def beolvas(path):
    """Visszaad: (P vagy None, hibák, figyelmeztetések). Hiba esetén nincs adatkészlet."""
    err, warn = [], []
    wb = load_workbook(path, data_only=True)
    def rows(name):
        if name not in wb.sheetnames: err.append(f'Hiányzik a(z) „{name}” munkalap.'); return []
        n = len(HEAD[name]); out = []
        for i, r in enumerate(wb[name].iter_rows(min_row=2, max_col=n, values_only=True), start=2):
            if any(_txt(x) for x in r): out.append((i, list(r) + [None] * (n - len(r))))
        if not out: err.append(f'A(z) „{name}” lap üres.')
        return out
    # Naptár
    dates = []; naptar_hiba = False      # egy elírt dátum ne hozzon maga után tucatnyi következményhibát
    for i, r in rows('Naptár'):
        d = _date(r[0])
        if not d: err.append(f'Naptár {i}. sor: nem dátum: „{_txt(r[0])}” (a várt alak: ÉÉÉÉ-HH-NN, például 2027-02-05).'); naptar_hiba = True; continue
        dates.append(d)
    if dates != sorted(set(dates)): err.append('Naptár: a napoknak időrendben, ismétlés nélkül kell állniuk.')
    if len(dates) % 2 and not naptar_hiba: err.append('Naptár: páros számú nap kell (hétvégénként péntek és szombat).')
    for k in range(0, len(dates) - 1, 2):
        if naptar_hiba: break
        if len(dates) % 2:      # hiányzik vagy fölös egy nap: csak az első el nem illő helyet jelezzük, a többi ennek a következménye
            a = datetime.date.fromisoformat(dates[k])
            if a.weekday() != 4 or (datetime.date.fromisoformat(dates[k + 1]) - a).days != 1: err.append(f'Naptár: {dates[k]} körül hiányzik vagy fölös egy nap (minden pénteket a másnapi szombatnak kell követnie).'); break
            continue
        a, b = datetime.date.fromisoformat(dates[k]), datetime.date.fromisoformat(dates[k + 1])
        if a.weekday() != 4 or (b - a).days != 1: err.append(f'Naptár: {dates[k]} és {dates[k + 1]} nem összetartozó péntek–szombat pár.')
    if len(dates) > 30: err.append('Naptár: legfeljebb 15 hétvége (30 nap) adható meg.')
    # Évfolyamok, termek, oktatók
    size, site, dayrule, rsite, lead, taj, tajrow = {}, {}, {}, {}, {}, {}, {}; rossz_evf = set()      # hibás sorú évfolyamok: a rájuk hivatkozó tárgyaknál nem jelzünk újra
    for i, r in rows('Évfolyamok'):
        c = _txt(r[0])
        try: n = int(float(_txt(r[1]))); assert n > 0
        except Exception: err.append(f'Évfolyamok {i}. sor: hiányzó vagy hibás létszám ({c}). A létszám egész szám legyen.'); rossz_evf.add(c); continue
        if c in size: err.append(f'Évfolyamok {i}. sor: kétszer szerepel: {c}.')
        size[c] = n; st = _site(r[2]); ru = _txt(r[3]).lower() or DAYRULES[0]
        if not st: err.append(f'Évfolyamok {i}. sor ({c}): a telephely {", ".join(SITES)} lehet.'); st = SITE0
        if ru not in DAYRULES: err.append(f'Évfolyamok {i}. sor ({c}): a napszabály ezek egyike lehet: {"; ".join(DAYRULES)}.'); ru = DAYRULES[0]
        site[c] = st; dayrule[c] = ru
        le = _txt(r[4]); tj = _txt(r[5]).lower()
        if tj in ('nem', 'nincs', '-'): tj = ''
        if tj and tj not in TAJ: err.append(f'Évfolyamok {i}. sor ({c}): a szaktájékoztató igen, online vagy személyes lehet (vagy üres).'); tj = ''
        if le: lead[c] = le
        if tj: taj[c] = tj; tajrow[c] = i
    rooms = []
    for i, r in rows('Termek'):
        n, t = _txt(r[0]), TYPC.get(_txt(r[2]).lower())
        try: c = int(float(_txt(r[1]))); assert c > 0
        except Exception: err.append(f'Termek {i}. sor: hibás férőhely ({n}).'); continue
        if not t: err.append(f'Termek {i}. sor: a típus előadó, gépterem vagy speciális lehet ({n}).'); continue
        if any(x[0] == n for x in rooms): err.append(f'Termek {i}. sor: kétszer szerepel: {n}.'); continue
        st = _site(r[3])
        if not st: err.append(f'Termek {i}. sor ({n}): a telephely {", ".join(SITES)} lehet.'); continue
        rooms.append([n, c, t]); rsite[n] = st
    for t in 'LP':
        if not any(r[2] == t for r in rooms): err.append(f'Termek: nincs egyetlen {TYPN[t]} sem.')
    tea = {}
    for i, r in rows('Oktatók'):
        m = _txt(r[0])
        if not m or not _txt(r[1]): err.append(f'Oktatók {i}. sor: monogram és név is kell.'); continue
        if m in tea: err.append(f'Oktatók {i}. sor: kétszer szerepel a monogram: {m}.')
        busy = []
        for x in re.split(r'[,;]\s*', _txt(r[2])):
            if not x: continue
            d = _date(x)
            if not d: err.append(f'Oktatók {i}. sor ({m}): nem dátum: „{x}”.')
            elif d not in dates: warn.append(f'Oktatók {i}. sor ({m}): {d} nem tanítási nap, nincs hatása.')
            else: busy.append(d)
        tea[m] = dict(name=_txt(r[1]), busy=sorted(set(busy)))
    # Tárgyak
    S, notes, elter, tav = [], [], [], []
    rn = {r[0]: r for r in rooms}; mx = {(st, t): max([r[1] for r in rooms if r[2] == t and rsite[r[0]] == st] or [0]) for t in 'LP' for st in SITES}
    for ri, (i, r) in enumerate(rows('Tárgyak')):
        code, name, short, mono, cohs_t, split, form, terem, day, fix_t, ws_t, co, note, why, keret_t = [_txt(x) for x in r]; w = f'Tárgyak {i}. sor ({name or code})'
        if not code or not name: err.append(f'{w}: kód és név is kell.'); continue
        if mono not in tea: err.append(f'{w}: ismeretlen oktató: „{mono}” (vedd fel az Oktatók lapra).'); continue
        cohs, typ = [], {}; hibas_evf = False
        for x in re.split(r'[;,]\s*', cohs_t):
            if not x: continue
            c, _, t = x.rpartition(':') if ':' in x else (x, '', 'K'); c, t = c.strip(), t.strip().upper()
            if c in rossz_evf: hibas_evf = True; continue
            if c not in size: err.append(f'{w}: ismeretlen évfolyam: „{c}” (az Évfolyamok lapon szereplő név kell, betűre pontosan).'); hibas_evf = True; continue
            if t not in ('K', 'KV'): err.append(f'{w}: az évfolyam típusa K vagy KV lehet ({c}).'); continue
            cohs.append(c); typ[c] = t
        if not cohs:
            if not hibas_evf: err.append(f'{w}: nincs évfolyam megadva.')
            continue
        if form.lower().replace('-', '') == TAVFORMA.replace('-', ''):       # időpont nélküli tárgy: nem kerül az órarendbe, csak a közzétett tárgylistákba
            if split and not re.fullmatch(r'\d{1,3}(\s*\+\s*\d{1,3})*', split): err.append(f'{w}: e-learning tárgynál az órabontás az összes óraszám (például 18), vagy üres.'); continue
            tav.append(dict(code=code, name=name, short=short or name[:8].upper(), teacher=tea[mono]['name'], mono=mono, cohs=cohs, typ=typ, hours=sum(int(x) for x in re.findall(r'\d+', split)), form=TAVFORMA))
            notes.append([TAVFORMA, name, tea[mono]['name'], 'nincs időpont']); continue
        blocks = []
        for x in re.split(r'\s*\+\s*', split):
            m = re.match(r'^(\d{1,2})\s*(zh)?$', x, re.I)
            if not m or not 1 <= int(m.group(1)) <= 12: blocks = None; break
            blocks.append((int(m.group(1)), bool(m.group(2))))
        if not blocks: err.append(f'{w}: hiányzó vagy hibás órabontás: „{split}” (példa: 6+6+4ZH, alkalmanként legfeljebb 12).'); continue
        mode = {'': None, 'mindegy': None, 'személyes': 1, 'online': 0}.get(form.lower(), 'x')
        if mode == 'x': err.append(f'{w}: a forma mindegy, személyes, online vagy (időpont nélküli tárgynál) e-learning lehet.'); continue
        day = day.lower() or 'bármelyik'
        if day not in ('bármelyik', 'péntek', 'szombat'): err.append(f'{w}: a napigény bármelyik, péntek vagy szombat lehet.'); continue
        tl = terem.lower(); req = ''; st = site[cohs[0]]
        if len({site[c] for c in cohs}) > 1 and mode != 0:
            warn.append(f'{w}: az évfolyamai több telephelyen vannak ({", ".join(sorted({site[c] for c in cohs}))}); személyes alkalom csak az első évfolyam telephelyén ({st}) kap termet.')
        if tl in ('', 'előadó', 'előadóterem'): need = 'L'
        elif tl == 'gépterem': need = 'P'
        elif terem in rn: need = 'S:' + terem if rn[terem][2] == 'S' else rn[terem][2]; req = terem
        else: err.append(f'{w}: ismeretlen terem: „{terem}”.'); continue
        if req and rsite[req] != st: err.append(f'{w}: a kért terem ({req}) telephelye {rsite[req]}, az évfolyamé {st}.'); continue
        if co and co not in tea: warn.append(f'{w}: az együtt oktató („{co}”) nincs az Oktatók lapon.')
        kotelezo = [c for c in cohs if typ[c] == 'K']
        if day != 'szombat' and any(dayrule[c] == DAYRULES[1] for c in kotelezo): elter.append(name)
        if day != 'péntek' and any(dayrule[c] == DAYRULES[2] for c in cohs): elter.append(name)
        def per(txt, conv, what):
            parts = [x.strip() for x in txt.split(';')] if txt else []
            if len(parts) > len(blocks): err.append(f'{w}: több {what}, mint alkalom.'); return [None] * len(blocks)
            out = []
            for x in parts + [''] * (len(blocks) - len(parts)):
                v = conv(x) if x else None
                if x and v is None: err.append(f'{w}: hibás {what}: „{x}”.')
                out.append(v)
            return out
        fix = per(fix_t, lambda x: (_date(x) if _date(x) in dates else None), 'rögzített nap')
        ws = per(ws_t, lambda x: (SLOTS.index(x.zfill(5)) if x.zfill(5) in SLOTS else None), 'legkorábbi kezdés')
        fx = [f for f in fix if f]
        if fx != sorted(set(fx)): err.append(f'{w}: a rögzített napoknak az alkalmak sorrendjében kell követniük egymást.')
        if len(blocks) > len(dates): err.append(f'{w}: több alkalom, mint tanítási nap.')
        for f in fx:
            if f in tea[mono]['busy']: err.append(f'{w}: a rögzített nap ({f}) az oktató tiltott napja.')
        sz = sum(size[c] if typ[c] == 'K' else math.ceil(size[c] / 2) for c in cohs); keret = None
        if keret_t:
            try: keret = int(float(keret_t)); assert keret > 0
            except Exception: err.append(f'{w}: a létszámkeret pozitív egész szám lehet („{keret_t}”), vagy maradjon üresen.'); continue
            sz = letszam(sz, sum(size[c] for c in cohs), keret)
        cap = rn[need[2:]][1] if need.startswith('S:') else mx[st, need]
        if not cap:
            if mode == 0 and not any(z for _, z in blocks): cap = sz        # tisztán online tárgyhoz nem kell terem
            else: err.append(f'{w}: {st} telephelyen nincs {TYPN[need]} a Termek lapon (vedd fel, vagy legyen a tárgy online és ZH nélküli).'); continue
        if sz > cap:
            if mode is None and need == 'P': mode = 0; notes.append(['létszám > gépterem', name, tea[mono]['name'], f'{sz} fő > {cap}: online-ra állítva'])
            elif mode != 0: notes.append(['létszám > terem', name, tea[mono]['name'], f'{sz} fő > {cap}: személyes alkalomnál csoportbontás kell'])
        for k, (L, zh) in enumerate(blocks):
            S.append(dict(id=len(S), row=ri, k=k, code=code, name=name, short=short or name[:8].upper(), teacher=tea[mono]['name'], mono=mono, cohs=cohs, typ=typ, len=L, zh=zh,
                          fix=fix[k], ws=ws[k], mode=(1 if zh else mode), need=need, size=sz, reqroom=req, daypref=day, busy=tea[mono]['busy'], site=st, co=co, note=note, why=why, keret=keret))
    # szaktájékoztató: az Évfolyamok lapon megjelölt évfolyamoknak 1 tanóra a szakfelelőssel, az első hétvégén
    nrow = max([s['row'] for s in S] or [-1]) + 1
    for c, le in sorted(lead.items()):
        if le not in tea: err.append(f'Évfolyamok ({c}): ismeretlen szakfelelős: „{le}” (vedd fel az Oktatók lapra).')
    for c, tj in sorted(taj.items()):
        w = f'Évfolyamok {tajrow[c]}. sor ({c})'; le = lead.get(c)
        if not le: err.append(f'{w}: a szaktájékoztatóhoz add meg a szakfelelős monogramját.'); continue
        if le not in tea or len(dates) < 2: continue
        if all(d in tea[le]['busy'] for d in dates[:2]): err.append(f"{w}: a szaktájékoztató az első hétvégén van ({dates[0]}, {dates[1]}), de a szakfelelős ({tea[le]['name']}) mindkét napja tiltott."); continue
        mode = {'igen': None, 'online': 0, 'személyes': 1}[tj]; st = site[c]
        if not mx[st, 'L']:
            if mode == 1: err.append(f'{w}: {st} telephelyen nincs előadó a Termek lapon, a szaktájékoztató csak online lehet.'); continue
            mode = 0
        elif size[c] > mx[st, 'L'] and mode != 0: notes.append(['létszám > terem', TAJ_NEV + ' – ' + c, tea[le]['name'], f"{size[c]} fő > {mx[st, 'L']}: személyes alkalomnál csoportbontás kell"])
        S.append(dict(id=len(S), row=nrow, k=0, code=TAJ_KOD, name=TAJ_NEV, short=TAJ_ROVID, teacher=tea[le]['name'], mono=le, cohs=[c], typ={c: 'K'}, len=1, zh=False,
                      fix=None, ws=None, mode=mode, need='L', size=size[c], reqroom='', daypref='bármelyik', busy=tea[le]['busy'], site=st, co='', note='', why='', taj=True))
        nrow += 1
    if elter: warn.append(f'{len(elter)} tárgy napigénye eltér az évfolyama napszabályától (kötelező: szombat, illetve csak péntek): ' + ', '.join(elter[:6]) + (' …' if len(elter) > 6 else '') + '.')
    # terhelés: elfér-e egyáltalán
    if dates and S:
        load = {}
        for s in S:
            for c in s['cohs']: load[c] = load.get(c, 0) + s['len']
        for c, h in sorted(load.items()):
            if h > 12 * len(dates): err.append(f'{c}: {h} tanóra nem fér el {len(dates)} napon (napi 12 tanórával).')
            elif h > 10 * len(dates): warn.append(f'{c}: {h} tanóra nagyon szoros {len(dates)} napra.')
        tl = {}
        for s in S: tl[s['mono']] = tl.get(s['mono'], 0) + s['len']
        for m, h in tl.items():
            free = len(dates) - len(tea[m]['busy'])
            if h > 12 * free: err.append(f"{tea[m]['name']}: {h} tanóra nem fér el a {free} szabad napján.")
        for c in size:
            if c not in load: warn.append(f'{c}: nincs egyetlen tárgya sem.')
        for m in tea:
            if m not in tl and m not in lead.values() and not any(e['mono'] == m for e in tav): warn.append(f"{tea[m]['name']} [{m}]: nincs tárgya.")
    if err: return None, err, warn
    P = dict(keszlet=datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S'), dates=dates, slots=SLOTS, sessions=S, rooms=rooms, size=size, notes=notes, monoName={m: t['name'] for m, t in tea.items()},
             site=site, roomSite=rsite, dayrule=dayrule, lead=lead, taj=taj, idopont_nelkul=tav)
    return P, err, warn


def betolt(path, igen=False, csak_kerdes=False):
    if not os.path.exists(path):
        print(f'Nem találom a munkafüzetet: {path}\nKiindulásnak másold a minta\\felev_adatok_minta.xlsx fájlt a csomag mappájába felev_adatok.xlsx néven, és írd át a saját féléved adataira.'); return 1
    print(f'Beolvasás: {path}')
    P, err, warn = beolvas(path)
    for x in warn: print('  figyelmeztetés:', x)
    if err:
        print(f'\n{len(err)} hiba miatt az adatkészlet NEM változott. Javítsd a munkafüzetet, és futtasd újra:')
        for x in err: print('  HIBA:', x)
        return 1
    for n in P['notes']: print('  megjegyzés:', ' | '.join(n))
    os.makedirs(DATA, exist_ok=True); cur = os.path.join(DATA, 'sessions.json'); csak_taj = False
    if os.path.exists(cur):
        old = json.load(open(cur, encoding='utf-8'))
        key = lambda s: [s[k] for k in ('code', 'mono', 'k', 'len', 'zh', 'fix', 'ws', 'mode', 'need', 'size', 'daypref', 'busy', 'cohs', 'typ')] + [s.get('site', SITE0), bool(s.get('taj'))]
        keret = lambda Q: [Q.get('dates'), [list(r) for r in Q.get('rooms', [])], Q.get('size'), sorted((Q.get('roomSite') or {}).items())]
        targyak = lambda Q: [key(s) for s in Q['sessions'] if not s.get('taj')]
        if keret(old) == keret(P) and [key(s) for s in old['sessions']] == [key(s) for s in P['sessions']]:
            if (old.get('idopont_nelkul') or []) != P['idopont_nelkul']:      # az órarendet nem érinti: helyben frissül, a kész órarend marad
                old['idopont_nelkul'] = P['idopont_nelkul']; old['notes'] = [n for n in old.get('notes', []) if not n or n[0] != TAVFORMA] + [n for n in P['notes'] if n[0] == TAVFORMA]
                with open(cur, 'w', encoding='utf-8') as f: json.dump(old, f, ensure_ascii=False)
                print(f"\nCsak az időpont nélküli (e-learning) tárgyak változtak ({len(P['idopont_nelkul'])} tárgy): az adatkészlet frissült, a kész órarend változatlan."); return 2
            print('\nAz adatkészlet megegyezik a mostanival, nincs teendő.'); return 2
        # A kész órarend megtartása: ami a munkafüzetben nem változott (ugyanaz a tárgy, oktató, alkalom és hossz), a helyén marad,
        # a következő (minimális változtatású) futás csak az új vagy megváltozott alkalmaknak keres helyet, és azt mozdítja el,
        # ami az új feltételek (tiltott nap, terem, létszám) miatt nem maradhat. Ha csak a szaktájékoztatók változtak, ugyanez történik.
        mp = os.path.join(DATA, 'megoldas.json'); M = None; uj = []
        csak_szaktaj = keret(old) == keret(P) and targyak(old) == targyak(P)
        if os.path.exists(mp):
            M = json.load(open(mp, encoding='utf-8'))
            if len(M) != len(old['sessions']): M = None
        if M is not None:
            azon = lambda s: ('taj', s['cohs'][0], s['mono']) if s.get('taj') else ('targy', s['code'], s['mono'], s['k'], s['len'])
            regi = {}; termek = {r[0] for r in P['rooms']}; odates = old.get('dates') or []
            for o, m in zip(old['sessions'], M): regi.setdefault(azon(o), []).append(m)
            for s in P['sessions']:
                lst = regi.get(azon(s))
                if not lst: continue
                m = lst.pop(0)
                if not (0 <= m['d'] < len(odates)) or odates[m['d']] not in P['dates']: continue      # a napja kikerült a naptárból
                if s['mode'] is not None and m['m'] != s['mode']: continue                           # más formát kér, mint amiben eddig volt
                uj.append(dict(s, d=P['dates'].index(odates[m['d']]), t=m['t'], m=m['m'], room=m.get('room', '') if m.get('room', '') in termek else ''))
            # ha az alkalmak kevesebb mint fele vihető át, az már új félév: tiszta lappal jobb órarend készül
            if not csak_szaktaj and len(uj) * 2 < len(P['sessions']): M = None
        megtart = M is not None; marad = len(uj) if megtart else 0
        if not igen:
            print(f"\nA munkafüzet eltér a mostani adatkészlettől ({len(old['sessions'])} alkalom helyett {len(P['sessions'])}).")
            if megtart and csak_szaktaj: print('Csak a szaktájékoztatók változtak: a mostani órarend megmarad, a program csak ezeket illeszti be (a korábbi állapot az adatok\\archiv mappába kerül).')
            elif megtart: print(f"A kész órarend megmarad: {marad} alkalom a helyén marad, {len(P['sessions']) - marad} új vagy megváltozott alkalom kap helyet.\n"
                                'Elmozdul az is, ami az új feltételek miatt nem maradhat a helyén (a korábbi állapot az adatok\\archiv mappába kerül).\n'
                                'A böngészőben azóta kézzel áthelyezett alkalmak csak akkor jönnek át, ha utána volt alapos újratervezés vagy teljes optimalizálás.')
            else: print('Betöltéskor a mostani adatkészlet és a hozzá tartozó órarend az adatok\\archiv mappába kerül, és új órarend készül.')
            if csak_kerdes: return 5      # a kérdést a böngészős felület teszi fel (indito.py); eddig semmi sem változott
            if input('Folytatod? (i/n) ').strip().lower() not in ('i', 'igen', 'y'): print('Megszakítva, semmi sem változott.'); return 3
        arch = os.path.join(DATA, 'archiv', datetime.datetime.now().strftime('%Y-%m-%d_%H%M%S')); os.makedirs(arch)
        for f in ('sessions.json', 'megoldas.json', 'bea_occ.json'):
            if os.path.exists(os.path.join(DATA, f)): (shutil.copy2 if megtart and f == 'bea_occ.json' else shutil.move)(os.path.join(DATA, f), os.path.join(arch, f))
        print(f'\nA korábbi adatkészlet és órarend ide került: {arch}')
        if megtart:
            with open(mp, 'w', encoding='utf-8') as f: json.dump(uj, f, ensure_ascii=False)
            csak_taj = True; uzenet = ('Csak a szaktájékoztatók változtak: a kész órarend megmaradt, a következő futás (ujratervez.bat) illeszti be őket.' if csak_szaktaj else
                                       f"A kész órarend megmaradt: {marad} alkalom a helyén marad, a következő futás (ujratervez.bat) a többi {len(P['sessions']) - marad} alkalomnak keres helyet.")
    json.dump(P, open(cur, 'w', encoding='utf-8'), ensure_ascii=False)
    S = P['sessions']
    print(f"\nBetöltve: {len({s['row'] for s in S})} tárgysor, {len(S)} alkalom, {sum(s['len'] for s in S)} tanóra, {len(P['size'])} évfolyam, {len(P['monoName'])} oktató, {len(P['rooms'])} terem, {len(P['dates']) // 2} hétvége.")
    if csak_taj: print(uzenet); return 4
    return 0


def main():
    a = sys.argv[1:]
    if a and a[0] == 'sablon': sablon(a[1] if len(a) > 1 else os.path.join(DATA, 'sessions.json'), a[2] if len(a) > 2 else os.path.join(ROOT, 'felev_adatok.xlsx'))
    elif a and a[0] == 'betolt':
        rest = [x for x in a[1:] if x not in ('--igen', '--csak-kerdes')]
        return betolt(rest[0] if rest else os.path.join(ROOT, 'felev_adatok.xlsx'), '--igen' in a, '--csak-kerdes' in a)
    else: return __doc__


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hiba; hiba.futtat(main)
