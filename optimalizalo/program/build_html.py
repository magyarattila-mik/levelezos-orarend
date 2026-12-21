"""Az órarend-böngésző (egyetlen HTML-fájl) összeállítása egy megoldásból.
Használat: build_html.py sessions.json megoldas.json bea_occ.json template.html kimenet.html bélyeg [beallitasok.json]"""
import collections, hashlib, json, os, re, sys


ADAT = re.compile(r'(<script type="application/json" id="data">)(.*?)(</script>)', re.S)


def verzio():
    """A program változata (a csomag VERZIO.txt fájlja); a felület a fejlécben és a Súgóban mutatja."""
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'VERZIO.txt'), encoding='utf-8') as f: return f.read().strip()
    except OSError: return ''


def lenyomat(sablon_szoveg):
    return hashlib.sha1(sablon_szoveg.encode('utf-8')).hexdigest()[:12]


def felulet_frissit(html, template):
    """Egy kész órarendfájl felületét a mostani sablonra cseréli; az órarend adatai és a bélyege (made) változatlanok,
    így a böngészőben mentett kézi módosítások megmaradnak. Erre azért van szükség, mert az órarendfájl a felületet is
    magában hordja: frissítés után a korábban készült fájl a régi felülettel nyílna meg.
    Visszaad: True, ha cserélt; False, ha a fájl már a mostani felülettel készült, vagy nem órarendfájl.
    Az előző állapot a fájl mellett marad orarend-bongeszo.elozo-felulet.html néven."""
    with open(html, encoding='utf-8') as f: regi = f.read()
    with open(template, encoding='utf-8') as f: t = f.read()
    m = ADAT.search(regi)
    if not m or '/*DATA*/' not in t: return False
    try: D = json.loads(m.group(2))
    except ValueError: return False
    if not isinstance(D, dict) or 'versions' not in D or 'dates' not in D: return False
    jel, ver = lenyomat(t), verzio()
    if D.get('tpl') == jel and D.get('ver', '') == ver: return False
    D['tpl'] = jel; D['ver'] = ver
    uj = t.replace('/*DATA*/', json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/'))
    mappa = os.path.dirname(os.path.abspath(html))
    with open(os.path.join(mappa, 'orarend-bongeszo.elozo-felulet.html'), 'w', encoding='utf-8') as f: f.write(regi)
    ideigl = html + '.uj'
    with open(ideigl, 'w', encoding='utf-8') as f: f.write(uj)
    os.replace(ideigl, html)
    return True


def build(sessions, megoldas, bea_occ, template, out, made, cfg=None):
    P = json.load(open(sessions, encoding='utf-8')); S = json.load(open(megoldas, encoding='utf-8'))
    B = json.load(open(bea_occ, encoding='utf-8')) if bea_occ and os.path.exists(bea_occ) else dict(occ=[], name={}); cfg = cfg or {}
    DATES, SLOTS = P['dates'], P['slots']
    def conv(s):
        return dict(c=s['code'], n=s['name'], s=s['short'], o=s['mono'], h=s['cohs'], y=s['typ'], d=s['d'], t=s['t'], l=s['len'], m=s['m'], r=s['room'],
                    z=1 if s['zh'] else 0, sz=s['size'], b=s['busy'], p=s['daypref'], need=s['need'], fx=s['fix'], row=s['row'], k=s['k'], rm=s['mode'], ws=s['ws'], tj=1 if s.get('taj') else 0)
    opt = [conv(s) for s in S]
    meta = {}
    for s in S: meta.setdefault((s['code'], s['mono']), s); meta.setdefault((s['code'], None), s)
    # az eredeti (kézi) órarend cellái összefüggő alkalmakká vonva
    g = collections.defaultdict(set); note = collections.defaultdict(set); short = {}
    for o in B['occ']:
        if o['date'] not in DATES or o['slot'] not in SLOTS: continue
        g[o['code'], o['mono'], o['date'], o['coh']].add(SLOTS.index(o['slot'])); short[o['code']] = o['short']
        if o['note']: note[o['code'], o['mono'], o['date']].add(o['note'])
    runs = collections.defaultdict(list)
    for (code, mono, date, coh), sl in g.items():
        sl = sorted(sl); st = sl[0]; pr = sl[0]
        for x in sl[1:] + [None]:
            if x is None or x != pr + 1:
                runs[code, mono, date, st, pr - st + 1].append(coh); st = x
            pr = x
    bea = []
    for (code, mono, date, t, l), cohs in sorted(runs.items(), key=lambda kv: (kv[0][2], kv[0][3], kv[0][0])):
        m = meta.get((code, mono)) or meta.get((code, None)); own = meta.get((code, mono))
        bea.append(dict(c=code, n=(m['name'] if m else B['name'].get(code) or short[code]), s=short[code], o=mono, h=sorted(cohs),
                        y={c: (m['typ'].get(c, 'KV') if m else '') for c in cohs}, d=DATES.index(date), t=t, l=l, m=None, r='', z=0,
                        sz=(m['size'] if m else None), b=(own['busy'] if own else []), p=(own['daypref'] if own else 'bármelyik'),
                        need=(m['need'] if m else ''), fx=None, note=' '.join(sorted(note.get((code, mono, date), [])))))
    names = dict(P['monoName'])
    for s in S: names.setdefault(s['mono'], s['teacher'])
    for s in bea: names.setdefault(s['o'], s['o'])
    t = open(template, encoding='utf-8').read(); ver = verzio()
    D = dict(dates=DATES, slots=SLOTS, rooms=P['rooms'], site=P.get('site', {}), roomSite=P.get('roomSite', {}), size=P['size'], teachers=names, notes=P['notes'], versions=dict(opt=opt, bea=bea), made=made, ver=ver, tpl=lenyomat(t), minta=(P.get('keszlet') == 'minta'),
             cons0=[c for c in cfg.get('constraints', []) if c.get('date') in DATES], pins0=[int(p['id']) for p in cfg.get('pins', [])])
    data = json.dumps(D, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    if '/*DATA*/' not in t: raise SystemExit('A sablonban nincs /*DATA*/ helyőrző.')
    open(out, 'w', encoding='utf-8').write(t.replace('/*DATA*/', data))
    return len(opt), len(bea)


if __name__ == '__main__':
    a = sys.argv
    print(build(a[1], a[2], a[3], a[4], a[5], a[6], json.load(open(a[7], encoding='utf-8')) if len(a) > 7 else None))
