"""Kitalált minta-adatkészlet előállítása (minta/sessions.json).

Minden név, tárgykód, terem és létszám kitalált; valós személyre vagy képzésre nem utal.
A kimenet determinisztikus (rögzített véletlenmag), ezért a tesztek ugyanazt az adatot látják.

  python minta/general.py [kimenet.json]
"""
import datetime, json, math, os, random, sys

SLOTS = ['08:00', '08:45', '09:45', '10:30', '11:30', '12:15', '13:30', '14:15', '15:15', '16:00', '17:00', '17:45']
ROOMS = [['E1', 80, 'L'], ['E2', 50, 'L'], ['E3', 36, 'L'], ['E4', 24, 'L'], ['G1', 40, 'P'], ['G2', 30, 'P'], ['G3', 20, 'P'], ['L1', 20, 'S'], ['Z1', 30, 'L'], ['ZG1', 20, 'P']]
SITE = {'Példa MSc 2': 'Zalaegerszeg'}; ROOMSITE = {'Z1': 'Zalaegerszeg', 'ZG1': 'Zalaegerszeg'}      # a többi Veszprém
DAYRULE = {'Minta MSc 2': 'kötelező: szombat', 'Példa MSc 2': 'kötelező: szombat'}
LEAD = {'Minta MSc 2': 'MA', 'Példa MSc 2': 'PB', 'Minta BSc 2': 'TE'}      # kitalált szakfelelősök
TAJ = {'Minta MSc 2': 'igen', 'Példa MSc 2': 'online'}                      # szaktájékoztató az induló mesterszakoknak (tavaszi minta)
SIZE = {'Minta BSc 2': 38, 'Minta BSc 4': 27, 'Minta BSc 6': 18, 'Példa BSc 2': 33, 'Példa BSc 4': 22, 'Minta MSc 2': 14, 'Példa MSc 2': 9}
TEACHERS = [('MA', 'Dr. Minta Aladár'), ('PB', 'Példa Borbála'), ('TE', 'Dr. Teszt Elek'), ('PP', 'Próba Piroska'), ('KG', 'Dr. Kitalált Gedeon'),
            ('MI', 'Mintás Ilona'), ('SO', 'Dr. Sablon Ottó'), ('VV', 'Vázlat Vilma'), ('HH', 'Dr. Helyőrző Hugó'), ('ME', 'Minta Emese'),
            ('AZ', 'Dr. Akárki Zénó'), ('BK', 'Bárki Kamilla'), ('NN', 'Dr. Névtelen Nándor'), ('FF', 'Fiktív Flóra'), ('KB', 'Dr. Költött Bertalan'),
            ('GJ', 'Gyakorló Jolán'), ('DT', 'Dr. Demó Tódor'), ('SL', 'Szemléltető Lenke')]
TOPICS = ['Programozás', 'Adatbázisok', 'Hálózatok', 'Algoritmusok', 'Matematika', 'Statisztika', 'Operációs rendszerek', 'Szoftvertechnológia',
          'Webfejlesztés', 'Gépi tanulás', 'Irányítástechnika', 'Projektmenedzsment', 'Adatvizualizáció', 'Biztonság', 'Modellezés', 'Jelfeldolgozás']
ABBR = ['PROG', 'ADATB', 'HÁL', 'ALG', 'MAT', 'STAT', 'OPR', 'SZT', 'WEB', 'GT', 'IRT', 'PM', 'VIZ', 'BIZT', 'MOD', 'JEL']
SPLITS = [[6, 6, 4], [6, 6], [5, 5, 4], [8, 6], [6, 4, 4], [4, 4, 4, 4], [10], [6, 6, 6]]


def dates(first=datetime.date(2030, 2, 1), weekends=13, skip=(5, 9)):
    out = []; w = 0
    while len(out) < 2 * weekends:
        if w not in skip:
            fr = first + datetime.timedelta(days=7 * w); out += [fr.isoformat(), (fr + datetime.timedelta(days=1)).isoformat()]
        w += 1
    return out


def general(seed=2030):
    R = random.Random(seed); D = dates(); cohs = list(SIZE); rows = []; n = 0
    busy = {m: sorted(R.sample(D, R.choice([0, 0, 1, 2, 3]))) for m, _ in TEACHERS}
    name = dict(TEACHERS)
    def row(cs, typ):
        nonlocal n
        t = n % len(TOPICS); lvl = 'I.' if n < len(TOPICS) else ('II.' if n < 2 * len(TOPICS) else 'III.'); n += 1
        mono = TEACHERS[R.randrange(len(TEACHERS))][0]; split = list(R.choice(SPLITS)); zh = len(split) > 1 and R.random() < .6
        kind = R.choice(['L', 'L', 'L', 'P', 'P', 'S:L1' if sum(SIZE[c] for c in cs) <= 20 else 'L'])
        if kind == 'S:L1' and cs[0] in SITE: kind = 'P'      # a labor veszprémi
        mode = R.choice([None, None, None, 1, 0]) if kind == 'L' else R.choice([None, 1, 1])
        rows.append(dict(code='MINTA%03d' % (100 + n), name=f'{TOPICS[t]} {lvl}', short=f'{ABBR[t]}{lvl.count("I")}', mono=mono, cohs=cs, typ=typ, split=split, zh=zh, need=kind, mode=mode,
                         daypref=R.choice(['bármelyik', 'bármelyik', 'péntek', 'szombat'])))
    for c in cohs:                                     # évfolyamonként hat saját kötelező tárgy
        for _ in range(6): row([c], {c: 'K'})
    for a, b in (('Minta BSc 2', 'Példa BSc 2'), ('Minta BSc 4', 'Példa BSc 4'), ('Minta MSc 2', 'Példa MSc 2')):
        row([a, b], {a: 'K', b: 'K'}); row([a, b], {a: 'K', b: 'KV'})      # közös tárgyak
    for c in ('Minta BSc 6', 'Minta MSc 2', 'Példa BSc 4'):
        row([c], {c: 'KV'}); row([c], {c: 'KV'})                           # választható tárgyak
    S = []; notes = []; mx = {t: max(r[1] for r in ROOMS if r[2] == t and r[0] not in ROOMSITE) for t in 'LP'}
    for ri, r in enumerate(rows):
        sz = sum(SIZE[c] if r['typ'][c] == 'K' else math.ceil(SIZE[c] / 2) for c in r['cohs']); mode = r['mode']
        if r['need'] == 'P' and sz > mx['P'] and mode is None:
            mode = 0; notes.append(['létszám > gépterem', r['name'], name[r['mono']], f"{sz} fő > {mx['P']}: online-ra állítva"])
        for k, L in enumerate(r['split']):
            z = r['zh'] and k == len(r['split']) - 1
            S.append(dict(id=len(S), row=ri, k=k, code=r['code'], name=r['name'], short=r['short'], teacher=name[r['mono']], mono=r['mono'], cohs=r['cohs'], typ=r['typ'], len=L, zh=z,
                          fix=None, ws=None, mode=(1 if z else mode), need=r['need'], size=sz, reqroom=('L1' if r['need'] == 'S:L1' else ''), daypref=r['daypref'], why=('Kitalált indoklás: eszközigényes gyakorlat.' if r['mode'] == 1 else ''), busy=busy[r['mono']], site=SITE.get(r['cohs'][0], 'Veszprém')))
    D2 = D[:2]; nrow = len(rows)
    for c, tj in TAJ.items():                           # szaktájékoztató: 1 tanóra a szakfelelőssel, az első hétvégén
        m = LEAD[c]
        if all(d in busy[m] for d in D2): busy[m] = [d for d in busy[m] if d != D2[1]]
        S.append(dict(id=len(S), row=nrow, k=0, code='SZAKTAJ', name='Szaktájékoztató', short='SZAKTÁJ', teacher=name[m], mono=m, cohs=[c], typ={c: 'K'}, len=1, zh=False, fix=None, ws=None,
                      mode={'igen': None, 'online': 0, 'személyes': 1}[tj], need='L', size=SIZE[c], reqroom='', daypref='bármelyik', why='', busy=busy[m], site=SITE.get(c, 'Veszprém'), taj=True))
        nrow += 1
    for s in S: s['busy'] = busy[s['mono']]
    tm = TEACHERS[0][0]; tav = [dict(code='MINTA900', name='Önálló projektmunka', short='PROJEKT', teacher=name[tm], mono=tm, cohs=['Minta BSc 6'], typ={'Minta BSc 6': 'KV'}, hours=18, form='e-learning')]
    notes.append(['e-learning', tav[0]['name'], tav[0]['teacher'], 'nincs időpont'])
    return dict(keszlet='minta', idopont_nelkul=tav, lead=LEAD, taj=TAJ, dates=D, slots=SLOTS, sessions=S, rooms=ROOMS, size=SIZE, notes=notes, monoName={m: v for m, v in TEACHERS if any(s['mono'] == m for s in S) or m in LEAD.values() or m == tm},
                site={c: SITE.get(c, 'Veszprém') for c in SIZE}, roomSite={r[0]: ROOMSITE.get(r[0], 'Veszprém') for r in ROOMS}, dayrule={c: DAYRULE.get(c, 'nincs') for c in SIZE})


if __name__ == '__main__':
    dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sessions.json')
    P = general(); json.dump(P, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    S = P['sessions']; print(f"Kiírva: {dst} ({len({s['row'] for s in S})} tárgysor, {len(S)} alkalom, {sum(s['len'] for s in S)} tanóra)")
