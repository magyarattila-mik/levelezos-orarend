"""problem.json -> sessions.json: konkrét alkalmak, létszámok, teremigény-osztályok."""
import json, math, sys, re
src, dst = sys.argv[1], sys.argv[2]
p = json.load(open(src, encoding='utf-8'))
DATES = p['dates']; SLOTS = p['slots']
# A létszámok, a teremlista és a kézi bontások félévfüggő adatok: a helyi_adatok.json fájlból jönnek (nem része a repónak,
# a szerkezetét a helyi_adatok.minta.json mutatja).
import os
HELYI = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'helyi_adatok.json'), encoding='utf-8'))
SIZE = HELYI['letszam']
ROOMS = [tuple(r) for r in HELYI['termek']]  # név, férőhely, típus (L előadó, P gépterem, S speciális)
SPECIAL = {r[0] for r in ROOMS if r[2] == 'S'}

def slot_of(hhmm):  # az utolsó sáv, amely legkésőbb ekkor kezdődik
    k = 0
    for i, s in enumerate(SLOTS):
        if s <= hhmm: k = i
    return k

def win(raw):
    m = re.search(r'(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})', raw or '')
    return slot_of('%02d:%s' % (int(m.group(1)), m.group(2))) if m else None

# kézi bontás a bontás nélküli sorokhoz: {(tárgykód vagy a tárgynév eleje, monogram): [(hossz, fix nap, legkorábbi kezdősáv), ...]}
SYN = {(x['targy'], x['mono']): [tuple(a) for a in x['alkalmak']] for x in HELYI.get('kezi_bontas', [])}
notes = []
busyT = {}
for r in p['rows']:
    busyT.setdefault(r['mono'], set()).update(r['busy'])
S = []
for ri, r in enumerate(p['rows']):
    if r['day'] == 'e-learning' or r['form'] == 'e-learning':
        notes.append(('e-learning', r['name'], r['teacher'], 'nincs időpont')); continue
    sess = [(s['len'], s['fix'], None, s['zh']) for s in r['sess']]
    if not sess:
        for (k, mono), v in SYN.items():
            if mono == r['mono'] and (r['code'] == k or r['name'].startswith(k)):
                sess = [(a, b, c, False) for a, b, c in v]
        if not sess:
            notes.append(('NINCS BONTÁS', r['name'], r['teacher'], 'kimaradt')); continue
        notes.append(('bontás feltételezve', r['name'], r['teacher'], '+'.join(str(x[0]) for x in sess)))
    size = sum(SIZE[c] if r['typ'].get(c, 'K') == 'K' else math.ceil(SIZE[c] / 2) for c in r['cohs'])
    rm = (r['room'] or '').strip()
    if rm in SPECIAL: need = 'S:' + rm
    elif rm == 'gépterem' or any(r[0] == rm and r[2] == 'P' for r in ROOMS): need = 'P'
    else: need = 'L'
    form = r['form']
    mode = {'online': 0, 'személyes': 1}.get(form)  # None = szabad
    cap = {'P': 51, 'L': 238}.get(need) or dict((a, b) for a, b, _ in ROOMS)[need[2:]]
    if size > cap:
        if mode is None and need == 'P':
            mode = 0; notes.append(('létszám > gépterem', r['name'], r['teacher'], f'{size} fő > {cap}: online-ra állítva'))
        elif mode != 0:
            notes.append(('létszám > terem', r['name'], r['teacher'], f'{size} fő > {cap} ({need}): személyes alkalomnál csoportbontás kell'))
    for i, (L, fix, ws, zh) in enumerate(sess):
        if fix and fix not in DATES:
            notes.append(('fix nap nem tanítási nap', r['name'], r['teacher'], fix)); fix = None
        S.append(dict(id=len(S), row=ri, k=i, code=r['code'], name=r['name'], short=p['short'].get(r['code'], r['name'][:8]),
                      teacher=r['teacher'], mono=r['mono'], cohs=r['cohs'], typ=r['typ'], len=int(L), zh=bool(zh), fix=fix, ws=ws,
                      mode=(1 if zh else mode), need=need,  # a ZH-alkalom mindig személyes (Attila, 2026-12-18)
                       size=size, reqroom=rm, daypref=r['day'],
                      busy=sorted(busyT[r['mono']])))
json.dump(dict(dates=DATES, slots=SLOTS, sessions=S, rooms=ROOMS, size=SIZE, notes=notes, monoName=p['monoName']),
          open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print(len(S), 'alkalom,', sum(s['len'] for s in S), 'tanóra')
for n in notes: print(' ', n)
import collections
tot = collections.Counter()
for s in S:
    for c in s['cohs']: tot[c] += s['len']
print(sorted(tot.items()))
