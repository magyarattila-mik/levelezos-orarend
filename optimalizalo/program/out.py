"""Megoldás független ellenőrzése, teremkiosztás, Excel-export.
Használat: out.py sessions.json sol.json kimeneti_mappa [bélyeg] [beallitasok.json]
A beállításfájl eseti korlátozásait (constraints) és rögzítéseit (pins) is ellenőrzi; a lefoglalt termet nem osztja ki."""
import json, sys, collections, datetime
from ortools.sat.python import cp_model
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter as CL
P = json.load(open(sys.argv[1], encoding='utf-8')); X = json.load(open(sys.argv[2], encoding='utf-8')); OUT = sys.argv[3]
STAMP = sys.argv[4] if len(sys.argv) > 4 else datetime.date.today().isoformat()
CFG = json.load(open(sys.argv[5], encoding='utf-8')) if len(sys.argv) > 5 else {}
CONS = [c for c in CFG.get('constraints', []) if c.get('date') in P['dates']]
S, DATES, SLOTS, ROOMS = P['sessions'], P['dates'], P['slots'], P['rooms']
sol = {x['id']: x for x in X['sessions']}
for s in S: s.update(d=sol[s['id']]['d'], t=sol[s['id']]['t'], m=sol[s['id']]['m'])
COH = sorted({c for s in S for c in s['cohs']})
def end(i): h, mi = map(int, SLOTS[i].split(':')); x = h * 60 + mi + 45; return '%02d:%02d' % (x // 60, x % 60)
def tm(s): return f"{SLOTS[s['t']]}–{end(s['t'] + s['len'] - 1)}"

# ---------- független ellenőrzés ----------
err = []
def ov(a, b): return a['d'] == b['d'] and a['t'] < b['t'] + b['len'] and b['t'] < a['t'] + a['len']
for i, a in enumerate(S):
    if a['t'] + a['len'] > 12: err.append(('napon túlnyúlik', a['name']))
    if DATES[a['d']] in a['busy']: err.append(('tiltott nap', a['name'], a['mono']))
    if a['fix'] and DATES[a['d']] != a['fix']: err.append(('fix nap', a['name']))
    if a.get('taj') and a['d'] > 1: err.append(('szaktájékoztató nem az első hétvégén', a['cohs'][0], a['mono']))
    if a['mode'] is not None and a['mode'] != a['m']: err.append(('forma', a['name']))
    for b in S[i + 1:]:
        if ov(a, b):
            if a['mono'] == b['mono']: err.append(('oktató ütközés', a['mono'], a['name'], b['name']))
            if set(a['cohs']) & set(b['cohs']): err.append(('évfolyam ütközés', a['name'], b['name']))
        if a['row'] == b['row'] and (a['k'] < b['k']) != (a['d'] < b['d']): err.append(('sorrend', a['name']))
dm = collections.defaultdict(set)
for s in S:
    for c in s['cohs']: dm[c, s['d']].add(s['m'])
for k, v in dm.items():
    if len(v) > 1: err.append(('kevert nap', k))
tmix = collections.defaultdict(set)
for s in S: tmix[s['mono'], s['d']].add(s['m'])
for k, v in tmix.items():
    if len(v) > 1: err.append(('oktató kevert napja', k))
for c in CONS:
    d = DATES.index(c['date'])
    for s in S:
        if s['d'] != d or not (s['t'] < c['t1'] and c['t0'] < s['t'] + s['len']): continue
        if c['type'] == 'all' or (c['type'] == 'tea' and c['who'] == s['mono']) or (c['type'] == 'coh' and c['who'] in s['cohs']):
            err.append(('eseti korlátozás', s['name'], s['mono'], c['date']))
for p in CFG.get('pins', []):
    s = S[p['id']]
    if (s['d'], s['t']) != (p['d'], p['t']): err.append(('rögzített alkalom elmozdult', s['name'], s['mono']))
print('HIBÁK:', len(err), err[:10])

# ---------- teremkiosztás ----------
cap = {n: c for n, c, _ in ROOMS}; typ = {n: t for n, c, t in ROOMS}
RSITE = P.get('roomSite', {}); SITE0 = 'Veszprém'      # telephely: egy tárgy csak az évfolyama telephelyén kap termet
def compat(s):
    if s['need'].startswith('S:'): return [s['need'][2:]]
    here = [(n, c) for n, c, t in ROOMS if t == s['need'] and RSITE.get(n, SITE0) == s.get('site', SITE0)]
    need = min(s['size'], max([c for _, c in here] or [0]))
    return [n for n, c in here if c >= need]
m = cp_model.CpModel(); xv = {}; per = collections.defaultdict(list); cost = []
INP = [s for s in S if s['m'] == 1]
for s in INP:
    cs = compat(s); A = s['d'] * 12 + s['t']
    free = [r for r in cs if not any(c['type'] == 'room' and c['who'] in r.split('+') + [r] and DATES.index(c['date']) == s['d'] and s['t'] < c['t1'] and c['t0'] < s['t'] + s['len'] for c in CONS)]
    if not free: err.append(('nincs szabad terem (minden megfelelő terem foglalt)', s['name'], s['mono'], DATES[s['d']])); s['noroom'] = True; continue
    cs = free
    for r in cs:
        v = m.NewBoolVar(''); xv[s['id'], r] = v
        for part in r.split('+'):      # összenyitható terem (pl. A227+A228): a részeit is lefoglalja
            per[part].append(m.NewOptionalFixedSizeIntervalVar(A, s['len'], v, ''))
        c = (cap[r] - min(s['size'], cap[r])) // 10 + (0 if r.startswith('I') or r == 'PC0' else 15) + (20 if '+' in r else 0) - (10 if r == s['reqroom'] else 0) - (200 if r == sol[s['id']].get('room0') else 0)      # room0: a helyén maradt alkalom korábbi terme
        cost.append(c * v)
    m.AddExactlyOne(xv[s['id'], r] for r in cs)
for r, iv in per.items(): m.AddNoOverlap(iv)
# ugyanaz a tárgysor lehetőleg ugyanabban a teremben: nem modellezzük, a költség úgyis hasonló termet ad
m.Minimize(sum(cost)); sv = cp_model.CpSolver(); sv.parameters.max_time_in_seconds = 60
st = sv.Solve(m); print('terem:', sv.StatusName(st))
ROOM_OK = st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
if not ROOM_OK: err.append(('a teremkiosztás nem oldható meg',))
for s in S: s['room'] = ''
for (i, r), v in xv.items():
    if ROOM_OK and sv.Value(v): S[i]['room'] = r
roomflag = [(s['name'], s['mono'], s['size'], s['room'], cap[s['room']]) for s in INP if s['room'] and s['size'] > cap[s['room']]]

# ---------- statisztika ----------
stat = []
for c in COH:
    ss = [s for s in S if c in s['cohs']]; days = sorted({s['d'] for s in ss})
    load = sum(s['len'] for s in ss); inp = sum(s['len'] for s in ss if s['m'])
    lr = sum(s['len'] for s in ss if not s.get('taj')) or 1; ir = sum(s['len'] for s in ss if s['m'] and not s.get('taj'))      # az online arányba a szaktájékoztató nem számít
    spans = [max(s['t'] + s['len'] for s in ss if s['d'] == d) - min(s['t'] for s in ss if s['d'] == d) for d in days]
    stat.append((c, P['size'][c], load, len(days), sum(1 for d in days if 1 in dm[c, d]), round(100 * (lr - ir) / lr),
                 sum(spans) - load, max(spans), sum(1 for x in spans if x > 8)))
prefv = [s for s in S if (s['daypref'] == 'péntek' and s['d'] % 2) or (s['daypref'] == 'szombat' and not s['d'] % 2)]
td = collections.defaultdict(set)
for s in S: td[s['mono']].add(s['d'])
print('évfolyam-nap', sum(x[3] for x in stat), 'oktatói nap', sum(len(v) for v in td.values()), 'napigény', len(prefv), 'teremtúllépés', len(roomflag))

# ---------- Excel ----------
thin = Side(style='thin', color='999999'); BR = Border(left=thin, right=thin, top=thin, bottom=thin)
F_ON = PatternFill('solid', fgColor='DCE9F7'); F_IN = PatternFill('solid', fgColor='FCE4C8'); F_H = PatternFill('solid', fgColor='E7E6E6')
CEN = Alignment(horizontal='center', vertical='center', wrap_text=True); B = Font(bold=True)
NW = len(DATES) // 2
def dstr(d): return DATES[d].replace('-', '. ') + '.'
def grid(ws, title, items, label, daymode=None):
    """items: alkalmak; label(s) -> cellaszöveg"""
    ws['B1'] = title; ws['B1'].font = Font(bold=True, size=14)
    ws['B2'] = '2026/27. tanév, tavaszi félév – levelező tagozat – JAVASLAT (optimalizáló)'
    ws.column_dimensions['A'].width = 3; ws.column_dimensions['B'].width = 14
    for w in range(NW): ws.column_dimensions[CL(3 + w)].width = 17
    for blk, top in ((0, 3), (1, 17)):
        ws.cell(top, 2, 'péntek' if blk == 0 else 'szombat').font = B
        ws.cell(top + 1, 2, 'forma').font = B
        for w in range(NW):
            d = 2 * w + blk
            c = ws.cell(top, 3 + w, dstr(d)); c.font = B; c.alignment = CEN; c.fill = F_H; c.border = BR
            md = daymode.get(d) if daymode else None
            c = ws.cell(top + 1, 3 + w, {1: 'személyes', 0: 'online'}.get(md, '')); c.alignment = CEN; c.border = BR
            if md is not None: c.fill = F_IN if md else F_ON
        for i in range(12):
            c = ws.cell(top + 2 + i, 2, f'{SLOTS[i]} - {end(i)}'); c.border = BR; c.alignment = CEN
            for w in range(NW): ws.cell(top + 2 + i, 3 + w).border = BR
    for s in items:
        top = (3 if s['d'] % 2 == 0 else 17) + 2; col = 3 + s['d'] // 2; r0 = top + s['t']
        c = ws.cell(r0, col, label(s)); c.alignment = CEN; c.fill = F_IN if s['m'] else F_ON
        for r in range(r0, r0 + s['len']): ws.cell(r, col).fill = F_IN if s['m'] else F_ON
        if s['len'] > 1: ws.merge_cells(start_row=r0, start_column=col, end_row=r0 + s['len'] - 1, end_column=col)
    ws.freeze_panes = 'C3'
    return 32

wb = Workbook(); ws = wb.active; ws.title = 'Összefoglaló'
ws.append(['Órarendjavaslat – 2026/27-2, levelező – készült: ' + STAMP]); ws['A1'].font = Font(bold=True, size=14)
ws.append(['Kék = online nap, narancs = személyes nap. Egy évfolyamnak egy napja vagy teljesen online, vagy teljesen személyes.'])
ws.append([])
hdr = ['Évfolyam', 'Létszám (becsült)', 'Tanóra', 'Tanítási napok', 'ebből személyes', 'Online arány %', 'Lyukasóra', 'Leghosszabb nap (tanóra)', '8 tanóránál hosszabb napok']
ws.append(hdr)
for c in ws[4]: c.font = B; c.fill = F_H; c.alignment = CEN
for r in stat: ws.append(list(r))
ws.append(['Összesen', '', sum(x[2] for x in stat), sum(x[3] for x in stat), sum(x[4] for x in stat), '', sum(x[6] for x in stat), '', sum(x[8] for x in stat)])
ws.append([]); ws.append(['Oktatói tanítási napok összesen', sum(len(v) for v in td.values())])
ws.append(['Nem teljesült oktatói napigény (alkalom)', len(prefv)])
ws.append(['Kemény feltételek megsértése (független ellenőrzés)', len(err)])
ws.column_dimensions['A'].width = 44
for i in range(2, 10): ws.column_dimensions[CL(i)].width = 16

ws = wb.create_sheet('Megjegyzések'); ws.append(['Típus', 'Tárgy', 'Oktató', 'Részlet'])
for c in ws[1]: c.font = B
for n in P['notes']: ws.append(list(n))
for n, mo, sz, r, cp in sorted(set(roomflag)): ws.append(['létszám > kiosztott terem', n, P['monoName'].get(mo, mo), f'{sz} fő, {r} ({cp} fő)'])
for s in prefv: ws.append(['napigény nem teljesült', s['name'], s['teacher'], f"kért: {s['daypref']}; kapott: {dstr(s['d'])} {tm(s)}"])
for i, w in enumerate((26, 48, 32, 70)): ws.column_dimensions[CL(i + 1)].width = w

ws = wb.create_sheet('Alkalmak')
ws.append(['Dátum', 'Nap', 'Kezdés', 'Vége', 'Tanóra', 'Tárgy', 'Rövid', 'Kód', 'Oktató', 'Monogram', 'Évfolyamok', 'Forma', 'Terem', 'Létszám (becsült)', 'ZH'])
for c in ws[1]: c.font = B
for s in sorted(S, key=lambda s: (s['d'], s['t'], s['name'])):
    ws.append([DATES[s['d']], 'péntek' if s['d'] % 2 == 0 else 'szombat', SLOTS[s['t']], end(s['t'] + s['len'] - 1), s['len'], s['name'], s['short'], s['code'],
               s['teacher'], s['mono'], ', '.join(s['cohs']), 'személyes' if s['m'] else 'online', s['room'], s['size'], 'ZH' if s['zh'] else ''])
for i, w in enumerate((12, 9, 8, 8, 7, 46, 14, 16, 30, 10, 44, 11, 8, 10, 5)): ws.column_dimensions[CL(i + 1)].width = w
ws.auto_filter.ref = ws.dimensions; ws.freeze_panes = 'A2'

for c in COH:
    ws = wb.create_sheet(c[:31]); ss = [s for s in S if c in s['cohs']]
    dmode = {d: (1 if 1 in dm[c, d] else 0) for (cc, d) in dm if cc == c}
    r = grid(ws, c, ss, lambda s: f"{s['short']} [{s['mono']}]" + (f"\n{s['room']}" if s['m'] else '') + ('\nZH' if s['zh'] else ''), dmode)
    for j, h in enumerate(['Rövid', 'Tárgy', 'Kód', 'Oktató', 'Típus', 'Tanóra', 'Forma, terem']):
        x = ws.cell(r, 2 + j, h); x.font = B; x.fill = F_H
    rws = collections.OrderedDict()
    for s in sorted(ss, key=lambda s: (s['name'], s['mono'])): rws.setdefault((s['code'], s['mono']), []).append(s)
    for (code, mono), v in rws.items():
        r += 1; s = v[0]; rooms = sorted({x['room'] for x in v if x['m']})
        forma = ', '.join((['online'] if any(not x['m'] for x in v) else []) + rooms)
        for j, val in enumerate([s['short'], s['name'], code, s['teacher'], s['typ'].get(c, ''), sum(x['len'] for x in v), forma]): ws.cell(r, 2 + j, val)
wb.save(OUT + '/orarendjavaslat.xlsx')

wb = Workbook(); wb.remove(wb.active)
for mono in sorted(td, key=lambda k: P['monoName'].get(k, k)):
    ss = [s for s in S if s['mono'] == mono]; ws = wb.create_sheet(mono[:31])
    grid(ws, f"{ss[0]['teacher']} [{mono}]", ss, lambda s: f"{s['short']}\n{', '.join(s['cohs'])}\n" + (s['room'] if s['m'] else 'online') + (' ZH' if s['zh'] else ''))
wb.save(OUT + '/oktatoi_orarendek_javaslat.xlsx')
json.dump(S, open(OUT + '/megoldas.json', 'w', encoding='utf-8'), ensure_ascii=False)
json.dump(dict(hibak=[list(map(str, e)) for e in err], evfolyam_nap=sum(x[3] for x in stat), evfolyam_hetvege=len({(c, s['d'] // 2) for s in S for c in s['cohs']}), oktatoi_nap=sum(len(v) for v in td.values()), lyukasora=sum(x[6] for x in stat),
               hosszu_nap=sum(x[8] for x in stat), napigeny=len(prefv), teremtullepes=len(set(roomflag))), open(OUT + '/osszegzes.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
