"""CP-SAT órarendmodell (helyi futtatásra).

A modell ugyanaz, mint a projekt eredeti solve.py-ja, kiegészítve azzal, amit a böngésző
Beállítások nézetéből mentett fájl tartalmazhat:
  weights, target, hardpref – a célfüggvény súlyai, az online célarány, a napigény kezelése
  constraints – eseti korlátozások (terem, oktató, évfolyam vagy mindenki számára tiltott idősáv)
  pins        – rögzített alkalmak (nap, kezdés, forma nem változhat)
  allapot     – a böngészőben látott órarend (kiindulópont; minimális változtatásnál ehhez mérünk)
  stab        – egy alkalom elmozdításának költsége a minimális változtatású újratervezésben
"""
import collections, os
from ortools.sat.python import cp_model

DEFAULT_W = dict(day=100, span=6, over8=5, over10=25, tday=15, pref=150, ksat=2, online=2, samewk=8, wkend=60)
NS = 12


class Megoldhatatlan(Exception):
    pass


def blocked_slots(s, d, cons, dates):
    """Az s alkalom számára a d. napon tiltott sávok bitmaszkja (terem nélkül)."""
    mask = 0
    for c in cons:
        if c['type'] == 'room' or c.get('date') != dates[d]: continue
        if c['type'] == 'all' or (c['type'] == 'tea' and c['who'] == s['mono']) or (c['type'] == 'coh' and c['who'] in s['cohs']):
            for t in range(int(c['t0']), int(c['t1'])): mask |= 1 << t
    return mask


def _build(P, cfg, mode, hint, hardpref, fix=False):
    """A modell felépítése. fix=True: minden alkalom a kiinduló helyén marad (a kiinduló megoldás kiegészítéséhez)."""
    DATES, S, ROOMS = P['dates'], P['sessions'], P['rooms']
    ND = len(DATES)
    COH = sorted({c for s in S for c in s['cohs']})
    W = dict(DEFAULT_W); W.update({k: int(v) for k, v in cfg.get('weights', {}).items() if k in W})
    TARGET = int(cfg.get('target', 50))
    HARDPREF = bool(cfg.get('hardpref', True)) if hardpref is None else hardpref
    CONS = [c for c in cfg.get('constraints', []) if c.get('date') in DATES]
    PINS = {int(p['id']): p for p in cfg.get('pins', [])}
    BASE = {int(a['id']): a for a in (cfg.get('allapot') or [])}
    STAB = max(1, int(cfg.get('stab', 300))) if mode == 'min' else 0
    if mode == 'min' and not BASE:
        BASE = {int(h['id']): h for h in (hint or [])}

    m = cp_model.CpModel(); VARS = []   # a létrehozott változók sorrendben: így egy teljes megoldás átadható kiindulópontnak
    def new_bool(name): v = m.NewBoolVar(name); VARS.append(v); return v
    def new_int(lb, ub, name): v = m.NewIntVar(lb, ub, name); VARS.append(v); return v
    def new_dom(dom, name): v = m.NewIntVarFromDomain(dom, name); VARS.append(v); return v
    b, D, T, A, IV, M = {}, {}, {}, {}, {}, {}
    obj = []
    for s in S:
        i = s['id']; L = s['len']
        lo = s['ws'] if (s['ws'] is not None and s['ws'] + L <= NS) else 0
        allowed = [d for d in range(ND) if DATES[d] not in s['busy']]
        if HARDPREF and s['daypref'] in ('péntek', 'szombat'):
            allowed = [d for d in allowed if d % 2 == (0 if s['daypref'] == 'péntek' else 1)]
        if s.get('taj'): allowed = [d for d in allowed if d < 2]      # szaktájékoztató: csak az első hétvégén
        if s['fix']: allowed = [DATES.index(s['fix'])]
        starts = {}
        for d in allowed:
            bm = blocked_slots(s, d, CONS, DATES)
            ok = [t for t in range(lo, NS - L + 1) if not (bm & (((1 << L) - 1) << t))]
            if ok: starts[d] = ok
        if i in PINS:
            p = PINS[i]
            if p['d'] not in starts or p['t'] not in starts[p['d']]:
                raise Megoldhatatlan(f"A rögzített alkalom helye ütközik egy korlátozással vagy az oktató tiltott napjával: {s['name']} ({s['teacher']}), {DATES[p['d']]}")
            starts = {p['d']: [p['t']]}
        if not starts:
            raise Megoldhatatlan(f"Ennek az alkalomnak a korlátozások mellett egyetlen megengedett napja sem maradt: {s['name']} ({s['teacher']})")
        allowed = sorted(starts)
        for d in allowed: b[i, d] = new_bool(f'b{i}_{d}')
        m.AddExactlyOne(b[i, d] for d in allowed)
        D[i] = new_dom(cp_model.Domain.FromValues(allowed), f'd{i}')
        m.Add(D[i] == sum(d * b[i, d] for d in allowed))
        T[i] = new_int(lo, NS - L, f't{i}')
        for d in allowed:
            if len(starts[d]) < NS - L - lo + 1:
                m.AddLinearExpressionInDomain(T[i], cp_model.Domain.FromValues(starts[d])).OnlyEnforceIf(b[i, d])
        A[i] = new_int(0, ND * NS, f'a{i}')
        m.Add(A[i] == NS * D[i] + T[i])
        IV[i] = m.NewIntervalVar(A[i], L, A[i] + L, f'iv{i}')
        if s['mode'] is not None: M[i] = m.NewConstant(s['mode'])
        elif i in PINS and PINS[i].get('m') in (0, 1): M[i] = m.NewConstant(PINS[i]['m'])
        else: M[i] = new_bool(f'm{i}')
        # minimális változtatás: az elmozdítás és a formaváltás költség
        if STAB and i in BASE:
            a = BASE[i]
            if (i, a['d']) in b and a['t'] in starts[a['d']]:
                mv = new_bool(f'mv{i}')
                m.Add(D[i] == a['d']).OnlyEnforceIf(mv.Not()); m.Add(T[i] == a['t']).OnlyEnforceIf(mv.Not())
                obj.append(STAB * mv)
            if s['mode'] is None and i not in PINS and a.get('m') in (0, 1):
                obj.append((STAB // 2) * (M[i] if a['m'] == 0 else 1 - M[i]))

    # sorrend egy (tárgy, oktató) soron belül
    rows = collections.defaultdict(list)
    for s in S: rows[s['row']].append(s)
    for r, ss in rows.items():
        ss.sort(key=lambda s: s['k'])
        for x, y in zip(ss, ss[1:]):
            m.Add(D[x['id']] < D[y['id']])
            sw = new_bool('')          # lehetőleg ne ugyanazon a hétvégén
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
    Y, U = {}, {}
    for c in COH:
        for d in range(ND):
            Y[c, d] = new_bool(f'y{c}_{d}'); U[c, d] = new_bool(f'u{c}_{d}')
            lo = new_int(0, NS, ''); hi = new_int(0, NS, ''); sp = new_int(0, NS, '')
            on = [s for s in byC[c] if (s['id'], d) in b]
            for s in on:
                i = s['id']; bb = b[i, d]
                m.AddImplication(bb, U[c, d])
                m.AddBoolOr([bb.Not(), M[i].Not(), Y[c, d]]); m.AddBoolOr([bb.Not(), M[i], Y[c, d].Not()])
                m.Add(lo <= T[i]).OnlyEnforceIf(bb); m.Add(hi >= T[i] + s['len']).OnlyEnforceIf(bb)
            m.AddBoolOr([b[s['id'], d] for s in on] + [U[c, d].Not()])
            m.Add(sp >= hi - lo)
            o8 = new_int(0, 4, ''); m.Add(o8 >= sp - 8)
            o10 = new_int(0, 2, ''); m.Add(o10 >= sp - 10)
            obj += [W['day'] * U[c, d], W['span'] * sp, W['over8'] * o8, W['over10'] * o10]
        # hétvége: a péntek és a szombat lehetőleg együtt mozogjon, hogy több teljesen szabad hétvége maradjon
        if W['wkend']:
            for d in range(0, ND - 1, 2):
                wk = new_bool(f'w{c}_{d}')
                m.AddImplication(U[c, d], wk); m.AddImplication(U[c, d + 1], wk)
                obj.append(W['wkend'] * wk)

    # oktatói napok; egy oktató egy napja sem keverhető (vagy teljesen online, vagy teljesen személyes)
    for t, ss in byT.items():
        for d in range(ND):
            on = [b[s['id'], d] for s in ss if (s['id'], d) in b]
            if not on: continue
            if len(on) > 1:
                z = new_bool('')
                for s in ss:
                    if (s['id'], d) in b:
                        bb = b[s['id'], d]; m.AddBoolOr([bb.Not(), M[s['id']].Not(), z]); m.AddBoolOr([bb.Not(), M[s['id']], z.Not()])
            if len(on) == 1: obj.append(W['tday'] * on[0]); continue
            v = new_bool('')
            for x in on: m.AddImplication(x, v)
            obj.append(W['tday'] * v)

    # napigény, kötelező tárgy szombaton
    for s in S:
        i = s['id']
        fri = [b[i, d] for d in range(0, ND, 2) if (i, d) in b]; sat = [b[i, d] for d in range(1, ND, 2) if (i, d) in b]
        if s['daypref'] == 'péntek': obj.append(W['pref'] * sum(sat))
        elif s['daypref'] == 'szombat': obj.append(W['pref'] * sum(fri))
        elif 'K' in s['typ'].values() and not s.get('taj'): obj.append(W['ksat'] * sum(fri))

    # online arány évfolyamonként
    for c in COH:
        tot = sum(s['len'] for s in byC[c] if not s.get('taj'))        # a szaktájékoztató nem számít az online arányba
        inp = sum(s['len'] * M[s['id']] for s in byC[c] if not s.get('taj'))
        dev = new_int(0, 2 * tot, '')
        tgt = round(2 * tot * (100 - TARGET) / 100)
        m.Add(dev >= 2 * inp - tgt); m.Add(dev >= tgt - 2 * inp)
        obj.append(W['online'] * dev)

    # termek: személyes alkalmak, beágyazott kapacitásosztályok (a pontos kiosztás külön lépés);
    # a más által lefoglalt terem a foglalás idejére kiesik a készletből
    def room_block(name):
        return [m.NewFixedSizeIntervalVar(DATES.index(c['date']) * NS + int(c['t0']), int(c['t1']) - int(c['t0']), '')
                for c in CONS if c['type'] == 'room' and c['who'] == name and int(c['t1']) > int(c['t0'])]
    OIV = {}
    for s in S:
        i = s['id']
        if s['mode'] == 0: continue
        OIV[i] = m.NewOptionalIntervalVar(A[i], s['len'], A[i] + s['len'], M[i], f'o{i}')
    # telephelyenként külön készlet: egy tárgy csak az (első) évfolyama telephelyén kaphat termet
    RSITE = P.get('roomSite', {}); SITE0 = 'Veszprém'
    for site in sorted({RSITE.get(n, SITE0) for n, _, _ in ROOMS} | {s.get('site', SITE0) for s in S}):
        here = [r for r in ROOMS if RSITE.get(r[0], SITE0) == site]
        for typ in 'LP':
            caps = sorted({c for _, c, t in here if t == typ})
            mine = [s for s in S if s['need'] == typ and s['id'] in OIV and s.get('site', SITE0) == site]
            if not caps:
                for s in mine: m.Add(M[s['id']] == 0)      # nincs ilyen terem a telephelyen: csak online tartható
                continue
            mx = caps[-1]
            for k, v in enumerate(caps):
                low = caps[k - 1] if k else 0
                dem = [OIV[s['id']] for s in mine if min(s['size'], mx) > low]
                blk = [iv for name, c, t in here if t == typ and c >= v for iv in room_block(name)]
                lim = sum(1 for _, c, t in here if t == typ and c >= v)
                if len(dem) + len(blk) > lim and dem: m.AddCumulative(dem + blk, [1] * (len(dem) + len(blk)), lim)
    for name, c, t in ROOMS:
        if t == 'S':
            dem = [OIV[s['id']] for s in S if s['need'] == 'S:' + name and s['id'] in OIV] + room_block(name)
            if len(dem) > 1: m.AddNoOverlap(dem)

    m.Minimize(sum(obj))
    start = BASE or {int(h['id']): h for h in (hint or [])}
    for i, h in start.items():
        if i not in D: continue
        if fix:
            if (i, h['d']) not in b: return None          # a kiinduló hely már nem megengedett
            m.Add(D[i] == h['d']); m.Add(T[i] == h['t'])
            if S[i]['mode'] is None and i not in PINS and h.get('m') in (0, 1): m.Add(M[i] == h['m'])
            continue
        m.AddHint(T[i], h['t'])
        if (i, h['d']) in b: m.AddHint(D[i], h['d'])
        if S[i]['mode'] is None and i not in PINS and h.get('m') in (0, 1): m.AddHint(M[i], h['m'])
    return dict(m=m, vars=VARS, D=D, T=T, M=M, S=S, W=W, start=start, hardpref=HARDPREF)


def solve(P, cfg=None, mode='full', secs=600, hint=None, log=print, hardpref=None):
    """Visszaad: dict(sessions=[{id,d,t,m}], obj, bound, status, moved, ...). mode: 'full' vagy 'min'."""
    cfg = cfg or {}
    B = _build(P, cfg, mode, hint, hardpref)
    m, D, T, M, S, W, start, HARDPREF = B['m'], B['D'], B['T'], B['M'], B['S'], B['W'], B['start'], B['hardpref']
    # 1. lépés: a kiinduló órarend kiegészítése teljes megoldássá. Ha megfelel a mostani feltételeknek,
    #    a keresés biztosan innen indul, és az eredmény nem lehet rosszabb nála.
    def seed(cfg_):
        F = _build(P, cfg_, mode, hint, hardpref, fix=True)
        if not F: return None
        s0 = cp_model.CpSolver(); s0.parameters.max_time_in_seconds = min(60.0, float(secs) / 4); s0.parameters.num_workers = max(1, min(8, os.cpu_count() or 4))
        if s0.Solve(F['m']) not in (cp_model.OPTIMAL, cp_model.FEASIBLE) or len(F['vars']) != len(B['vars']): return None
        m.ClearHints()
        for a, c in zip(F['vars'], B['vars']): m.AddHint(c, s0.Value(a))
        return s0.ObjectiveValue()
    if start:
        v = seed(cfg)
        if v is not None:
            log(f'  A kiinduló órarend megfelel a feltételeknek, célértéke {v:.0f}. Innen indul a keresés.')
        elif mode == 'full':
            # A kiinduló órarend sért valamit (például új eseti korlátozást): előbb a legkevesebb elmozdítással
            # megengedetté tesszük, és a teljes keresés ebből a javított órarendből indul.
            log('  A kiinduló órarend nem felel meg minden mostani feltételnek. Előbb javítás a legkevesebb elmozdítással…')
            t_fix = min(120.0, float(secs) / 3)
            r = solve(P, dict(cfg, allapot=[dict(id=i, **{k: h[k] for k in ('d', 't', 'm')}) for i, h in start.items()]), 'min', t_fix, None, lambda *_: None, hardpref)
            v = seed(dict(cfg, allapot=r['sessions'])); secs = max(30.0, float(secs) - t_fix)
            log(f"  Javítva: {r['moved']} alkalom került új helyre" + (f', a célérték {v:.0f}. Innen indul a keresés.' if v is not None else '.'))
        else:
            log('  A kiinduló órarend nem felel meg minden mostani feltételnek, a megoldó javítja.')

    sv = cp_model.CpSolver()
    sv.parameters.max_time_in_seconds = float(secs)
    sv.parameters.num_workers = max(1, min(8, os.cpu_count() or 4))

    class CB(cp_model.CpSolverSolutionCallback):
        def __init__(self): super().__init__(); self.n = 0
        def on_solution_callback(self):
            self.n += 1
            log(f'  {self.n}. megoldás: célérték {self.ObjectiveValue():.0f} (alsó korlát {self.BestObjectiveBound():.0f}), {self.WallTime():.0f} mp')
    st = sv.Solve(m, CB())
    name = sv.StatusName(st)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise Megoldhatatlan('INFEASIBLE' if st == cp_model.INFEASIBLE else 'TIMEOUT')
    out = [dict(id=s['id'], d=sv.Value(D[s['id']]), t=sv.Value(T[s['id']]), m=sv.Value(M[s['id']])) for s in S]
    moved = sum(1 for x in out if x['id'] in start and (start[x['id']]['d'], start[x['id']]['t']) != (x['d'], x['t'])) if start else None
    return dict(sessions=out, obj=sv.ObjectiveValue(), bound=sv.BestObjectiveBound(), status=name, weights=W, moved=moved, hardpref=HARDPREF)
