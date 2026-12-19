"""CP-SAT órarendmodell. Használat: solve.py sessions.json solution.json [időkorlát mp] [hint.json] [hard] [beallitasok.json]
A beallitasok.json a böngésző Beállítások nézetéből mentett fájl: {"weights": {...}, "target": 50, "hardpref": true}."""
import json, sys, collections
from ortools.sat.python import cp_model
src, dst = sys.argv[1], sys.argv[2]
TL = float(sys.argv[3]) if len(sys.argv) > 3 else 120
HINT = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else None
HARDPREF = len(sys.argv) > 5
P = json.load(open(src, encoding='utf-8'))
DATES, S, ROOMS = P['dates'], P['sessions'], P['rooms']
ND, NS = len(DATES), 12
COH = sorted({c for s in S for c in s['cohs']})
W = dict(day=100, span=6, over8=5, over10=25, tday=15, pref=150, ksat=2, online=2, samewk=8)
TARGET = 50  # online célarány, %
if len(sys.argv) > 6:
    CFG = json.load(open(sys.argv[6], encoding='utf-8'))
    W.update({k: int(v) for k, v in CFG.get('weights', {}).items() if k in W}); TARGET = int(CFG.get('target', 50))
    HARDPREF = bool(CFG.get('hardpref', HARDPREF))

m = cp_model.CpModel()
b, D, T, A, IV, M = {}, {}, {}, {}, {}, {}
for s in S:
    i = s['id']; L = s['len']
    allowed = [d for d in range(ND) if DATES[d] not in s['busy']]
    if HARDPREF and s['daypref'] in ('péntek', 'szombat'):
        allowed = [d for d in allowed if d % 2 == (0 if s['daypref'] == 'péntek' else 1)]
    if s['fix']: allowed = [DATES.index(s['fix'])]
    for d in allowed: b[i, d] = m.NewBoolVar(f'b{i}_{d}')
    m.AddExactlyOne(b[i, d] for d in allowed)
    D[i] = m.NewIntVarFromDomain(cp_model.Domain.FromValues(allowed), f'd{i}')
    m.Add(D[i] == sum(d * b[i, d] for d in allowed))
    lo = s['ws'] if (s['ws'] is not None and s['ws'] + L <= NS) else 0
    T[i] = m.NewIntVar(lo, NS - L, f't{i}')
    A[i] = m.NewIntVar(0, ND * NS, f'a{i}')
    m.Add(A[i] == NS * D[i] + T[i])
    IV[i] = m.NewIntervalVar(A[i], L, A[i] + L, f'iv{i}')
    if s['mode'] is None: M[i] = m.NewBoolVar(f'm{i}')
    else: M[i] = m.NewConstant(s['mode'])

# sorrend egy (tárgy, oktató) soron belül
rows = collections.defaultdict(list)
for s in S: rows[s['row']].append(s)
obj = []
for r, ss in rows.items():
    ss.sort(key=lambda s: s['k'])
    for x, y in zip(ss, ss[1:]):
        m.Add(D[x['id']] < D[y['id']])
        # lehetőleg ne ugyanazon a hétvégén
        sw = m.NewBoolVar('')
        for d in range(0, ND, 2):
            if (x['id'], d) in b and (y['id'], d + 1) in b:
                m.AddBoolOr([b[x['id'], d].Not(), b[y['id'], d + 1].Not(), sw])
        obj.append(W['samewk'] * sw)

# oktató és évfolyam: nincs átfedés
byT, byC = collections.defaultdict(list), collections.defaultdict(list)
for s in S:
    byT[s['mono']].append(s)
    for c in s['cohs']: byC[c].append(s)
for t, ss in byT.items(): m.AddNoOverlap([IV[s['id']] for s in ss])
for c, ss in byC.items(): m.AddNoOverlap([IV[s['id']] for s in ss])

# nap módja évfolyamonként (1 = személyes), napon belül nem keverhető
Y, U, SP = {}, {}, {}
for c in COH:
    for d in range(ND):
        Y[c, d] = m.NewBoolVar(f'y{c}_{d}'); U[c, d] = m.NewBoolVar(f'u{c}_{d}')
        lo = m.NewIntVar(0, NS, ''); hi = m.NewIntVar(0, NS, ''); sp = m.NewIntVar(0, NS, '')
        on = [s for s in byC[c] if (s['id'], d) in b]
        for s in on:
            i = s['id']; bb = b[i, d]
            m.AddImplication(bb, U[c, d])
            m.AddBoolOr([bb.Not(), M[i].Not(), Y[c, d]]); m.AddBoolOr([bb.Not(), M[i], Y[c, d].Not()])
            m.Add(lo <= T[i]).OnlyEnforceIf(bb); m.Add(hi >= T[i] + s['len']).OnlyEnforceIf(bb)
        m.AddBoolOr([b[s['id'], d] for s in on] + [U[c, d].Not()])
        m.Add(sp >= hi - lo)
        o8 = m.NewIntVar(0, 4, ''); m.Add(o8 >= sp - 8)
        SP[c, d] = sp
        o10 = m.NewIntVar(0, 2, ''); m.Add(o10 >= sp - 10)
        obj += [W['day'] * U[c, d], W['span'] * sp, W['over8'] * o8, W['over10'] * o10]

# oktatói napok; egy oktató egy napja sem keverhető (vagy teljesen online, vagy teljesen személyes) – Attila, 2026-12-18
for t, ss in byT.items():
    for d in range(ND):
        on = [b[s['id'], d] for s in ss if (s['id'], d) in b]
        if not on: continue
        if len(on) > 1:
            z = m.NewBoolVar('')
            for s in ss:
                if (s['id'], d) in b:
                    bb = b[s['id'], d]; m.AddBoolOr([bb.Not(), M[s['id']].Not(), z]); m.AddBoolOr([bb.Not(), M[s['id']], z.Not()])
        if len(on) == 1: obj.append(W['tday'] * on[0]); continue
        v = m.NewBoolVar('')
        for x in on: m.AddImplication(x, v)
        obj.append(W['tday'] * v)

# napigény, kötelező tárgy szombaton
for s in S:
    i = s['id']
    fri = [b[i, d] for d in range(0, ND, 2) if (i, d) in b]; sat = [b[i, d] for d in range(1, ND, 2) if (i, d) in b]
    if s['daypref'] == 'péntek': obj.append(W['pref'] * sum(sat))
    elif s['daypref'] == 'szombat': obj.append(W['pref'] * sum(fri))
    elif 'K' in s['typ'].values(): obj.append(W['ksat'] * sum(fri))

# online arány évfolyamonként: cél 50 %
for c in COH:
    tot = sum(s['len'] for s in byC[c])
    inp = sum(s['len'] * M[s['id']] for s in byC[c])
    dev = m.NewIntVar(0, 2 * tot, '')
    tgt = round(2 * tot * (100 - TARGET) / 100)  # a személyes órák kétszeresének célértéke
    m.Add(dev >= 2 * inp - tgt); m.Add(dev >= tgt - 2 * inp)
    obj.append(W['online'] * dev)

# termek: személyes alkalmak, beágyazott kapacitásosztályok (pontos kiosztás külön lépésben)
OIV = {}
for s in S:
    i = s['id']
    if s['mode'] == 0: continue
    OIV[i] = m.NewOptionalIntervalVar(A[i], s['len'], A[i] + s['len'], M[i], f'o{i}')
for typ in 'LP':
    caps = sorted({c for _, c, t in ROOMS if t == typ})
    mx = caps[-1]
    for k, v in enumerate(caps):
        low = caps[k - 1] if k else 0
        dem = [OIV[s['id']] for s in S if s['need'] == typ and s['id'] in OIV and min(s['size'], mx) > low]
        lim = sum(1 for _, c, t in ROOMS if t == typ and c >= v)
        if len(dem) > lim: m.AddCumulative(dem, [1] * len(dem), lim)
for name, c, t in ROOMS:
    if t == 'S':
        dem = [OIV[s['id']] for s in S if s['need'] == 'S:' + name and s['id'] in OIV]
        if len(dem) > 1: m.AddNoOverlap(dem)

m.Minimize(sum(obj))
if HINT:
    for h in HINT['sessions']:
        i = h['id']; d = h['d']
        m.AddHint(T[i], h['t'])
        if (i, d) in b: m.AddHint(D[i], d)
        if S[i]['mode'] is None: m.AddHint(M[i], h['m'])
sv = cp_model.CpSolver()
sv.parameters.max_time_in_seconds = TL; sv.parameters.num_workers = 4; sv.parameters.log_search_progress = True
sv.parameters.log_to_stdout = False
class CB(cp_model.CpSolverSolutionCallback):
    def __init__(s): super().__init__(); s.n = 0
    def on_solution_callback(s):
        s.n += 1; print(f'  megoldás {s.n}: cél {s.ObjectiveValue():.0f} korlát {s.BestObjectiveBound():.0f} t={s.WallTime():.0f}s', flush=True)
st = sv.Solve(m, CB())
print(sv.StatusName(st), sv.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else '', sv.BestObjectiveBound())
if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    out = [dict(id=s['id'], d=sv.Value(D[s['id']]), t=sv.Value(T[s['id']]), m=sv.Value(M[s['id']])) for s in S]
    ymode = {f'{c}|{d}': sv.Value(Y[c, d]) for c in COH for d in range(ND) if sv.Value(U[c, d])}
    json.dump(dict(sessions=out, ymode=ymode, obj=sv.ObjectiveValue(), bound=sv.BestObjectiveBound(), weights=W), open(dst, 'w'))
