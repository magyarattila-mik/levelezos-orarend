import openpyxl, glob, re, sys, json, datetime, warnings, os, collections, unicodedata
import json as _json, os as _os
_hp=_os.path.join(_os.path.dirname(_os.path.abspath(__file__)),'helyi_adatok.json')
HELYI=_json.load(open(_hp,encoding='utf-8')) if _os.path.exists(_hp) else {}
warnings.simplefilter('ignore')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from imp import pdate
X=os.path.expanduser('~/x')
D=json.load(open(X+'/tt.json'))
SLOTS=['08:00','08:45','09:45','10:30','11:30','12:15','13:30','14:15','15:15','16:00','17:00','17:45']
def nn(s):
    s=re.sub(r'\b(dr|phd|prof)\b\.?','',str(s).lower()); s=unicodedata.normalize('NFKD',s)
    return ' '.join(re.sub(r'[^a-z ]','',''.join(c for c in s if not unicodedata.combining(c))).split())
def normcoh(s):
    s=s.strip(); s=re.sub(r'(?i)bprof','BProf',s); s=re.sub(r'(?i)msc','MSc',s); s=re.sub(r'(?i)bsc','BSc',s); s=re.sub(r'(?i)foksz','FOKSz',s)
    s=re.sub(r'(?i)szaktanári','Szaktanári',s)
    m=re.match(r'(.*?)\s*(\d)\.?\s*f',s)
    return (m.group(1).strip()+' '+m.group(2)) if m else s
name2mono={nn(v['name']):k for k,v in D['teachers'].items()}; 
# az órarendfájlok oktatólistájából hiányzó oktatók: helyi_adatok.json "plusz_oktatok": {monogram: név} (nem része a repónak)
for _m,_n in HELYI.get('plusz_oktatok',{}).items(): name2mono[nn(_n)]=_m; D['teachers'].setdefault(_m,{'name':_n,'cells':[]})
CELL=re.compile(r'^(?:[\d:]+\s*-\s*)?(.+?)\s*\[([^\]]+)\](.*)$')
# timetable occurrences
occ=[]  # sheet, coh, date, slot, short, mono, code, note
subjmap={}; unknown=collections.Counter()
for sh,v in D['sheets'].items():
    coh=normcoh(sh); m={}
    for s in v['subj']:
        if s[2] and s[2]!=s[0]: m[s[0]]={'name':s[1],'code':s[2].split('#')[0],'teachers':s[3],'hours':s[4]}
    subjmap[sh]=m
    for d,sl,raw in v['cells']:
        mm=CELL.match(raw)
        if not mm: unknown[(sh,raw)]+=1; continue
        short,mono,note=mm.group(1).strip(),mm.group(2).strip(),mm.group(3).strip()
        code=m.get(short,{}).get('code')
        if not code: unknown[(sh,short)]+=1
        occ.append(dict(sheet=sh,coh=coh,date=d,slot=sl,short=short,mono=mono,code=code or ('?'+short),note=note))
# kitoltes
K=[]
for f in sorted(glob.glob(X+'/okt/*.xlsx')):
    prog=re.sub(r'_lev.*','',os.path.basename(f)).replace('_',' ')
    for ws in openpyxl.load_workbook(f):
        own=normcoh(prog+' '+ws.title)
        for r in ws.iter_rows(min_row=4,max_col=26,values_only=True):
            if not r[1] or not r[0] or str(r[1]).strip()=='Tárgykód': continue
            cohs={own}|{normcoh(p) for p in re.split(r'[,;\n]',str(r[5] or '')) if p.strip()}
            K.append(dict(sheet=own,name=str(r[0]).strip(),code=str(r[1]).strip().split('#')[0],teacher=str(r[2] or '').strip(),mono=name2mono.get(nn(r[2] or '')),
                hours=r[3],typ=str(r[4] or '').strip(),cohs=sorted(cohs),form=str(r[6] or '').strip(),sess=[str(x) for x in r[7:15] if x is not None],
                busy=[pdate(x) for x in r[15:18] if pdate(x)],busyraw=[str(x) for x in r[15:18] if x is not None and not pdate(x)],
                fix=[pdate(x) for x in r[18:24] if pdate(x)],fixraw=[str(x) for x in r[18:24] if x is not None and not pdate(x)],room=str(r[24] or '').strip(),day=str(r[25] or '').strip()))
R=collections.OrderedDict()
def rng(slots):
    idx=sorted(SLOTS.index(s) for s in slots if s in SLOTS)
    if not idx: return ','.join(sorted(slots))
    out=[];a=p=idx[0]
    for i in idx[1:]+[None]:
        if i is None or i!=p+1:
            out.append(SLOTS[a]+('' if a==p else '–'+SLOTS[p])); a=i
        p=i
    return ', '.join(out)
name={}
for sh,m in subjmap.items():
    for s,v in m.items(): name.setdefault(v['code'],v['name'])
for k in K: name.setdefault(k['code'],k['name'])
# A teacher double booking
A=[]; by=collections.defaultdict(lambda:collections.defaultdict(set))
for o in occ: by[(o['mono'],o['date'])][o['slot']].add(o['code'])
grp=collections.defaultdict(lambda:collections.defaultdict(set))
for (mono,d),sl in by.items():
    for s,codes in sl.items():
        if len(codes)>1: grp[(mono,d,tuple(sorted(codes)))]['slots'].add(s)
for (mono,d,codes),v in sorted(grp.items()):
    sheets={c:sorted({o['coh'] for o in occ if o['mono']==mono and o['date']==d and o['code']==c and o['slot'] in v['slots']}) for c in codes}
    A.append([D['teachers'].get(mono,{}).get('name',mono),mono,d,rng(v['slots']),len(v['slots']),' ↔ '.join(f"{name.get(c,c)} ({', '.join(sheets[c])})" for c in codes)])
R['A']=A
# B joint consistency: same code, different sheets, differing occurrence sets
B=[]; per=collections.defaultdict(lambda:collections.defaultdict(set))
for o in occ: per[o['code']][o['coh']].add((o['date'],o['slot'],o['mono']))
kcoh=collections.defaultdict(set)
for k in K: kcoh[k['code']]|=set(k['cohs'])
for code,d in sorted(per.items()):
    allc=set(d)|{c for c in kcoh.get(code,set())}
    union=set().union(*d.values())
    for c in sorted(allc):
        have=d.get(c,set()); miss=union-have
        if miss:
            dates=collections.defaultdict(set)
            for (dt,sl,mo) in miss: dates[(dt,mo)].add(sl)
            B.append([name.get(code,code),code,c,'nincs a lapon' if not have else 'részben hiányzik',len(miss),'; '.join(f"{dt} {rng(s)} [{mo}]" for (dt,mo),s in sorted(dates.items()))[:300],', '.join(sorted(set(d)-{c}))])
R['B']=B
# C hours
C=[]; sched=collections.defaultdict(set)
for o in occ: sched[(o['code'],o['mono'])].add((o['date'],o['slot']))
kh=collections.defaultdict(float); kt={}
for k in {(k['code'],k['teacher'],k['mono'],str(k['hours'])) for k in K}:
    try: kh[(k[0],k[2] or k[1])]+=float(k[3])
    except: kh[(k[0],k[2] or k[1])]+=0
    kt[(k[0],k[2] or k[1])]=k[1]
for key in sorted(set(sched)|set(kh), key=str):
    s=len(sched.get(key,())); h=kh.get(key)
    if h is None: C.append([name.get(key[0],key[0]),key[0],D['teachers'].get(key[1],{}).get('name',key[1]),'',s,'','órarendben van, a kitöltésben nincs ilyen oktató–tárgy pár'])
    elif s!=h: C.append([name.get(key[0],key[0]),key[0],kt[key],h,s,s-h,'nincs az órarendben' if s==0 else ('kevesebb' if s<h else 'több')])
R['C']=C
# D busy days / E fix days / F day pref
Dd=[];E=[];F=[]
seenD=set()
for k in K:
    if not k['mono']: continue
    for b in k['busy']:
        hit=[o for o in occ if o['mono']==k['mono'] and o['date']==b]
        if hit and (k['mono'],b) not in seenD:
            seenD.add((k['mono'],b))
            Dd.append([k['teacher'],b,len({(o['slot']) for o in hit}),', '.join(sorted({name.get(o['code'],o['code']) for o in hit})),', '.join(sorted({o['coh'] for o in hit}))])
    for fx in k['fix']:
        if not any(o['code']==k['code'] and o['mono']==k['mono'] and o['date']==fx for o in occ): E.append([k['teacher'],k['name'],k['code'],fx,k['sheet']])
    if k['day'] in('péntek','szombat'):
        wd=4 if k['day']=='péntek' else 5
        bad={(o['date'],o['slot']) for o in occ if o['code']==k['code'] and o['mono']==k['mono'] and datetime.date.fromisoformat(o['date']).weekday()!=wd}
        if bad: F.append([k['teacher'],k['name'],k['code'],k['day'],len(bad),', '.join(sorted({b[0] for b in bad}))])
ded=lambda L:[list(x) for x in sorted({tuple(x) for x in L})]
R['D']=ded(Dd);R['E']=ded(E);R['F']=ded(F)
# H day length, J holidays
H=[];J=[]
cd=collections.defaultdict(set)
for o in occ: cd[(o['coh'],o['date'])].add(o['slot'])
for (c,d),s in sorted(cd.items()):
    if len(s)>12: H.append([c,d,len(s),rng(s)])
    if d in('2027-03-26','2027-03-27','2027-04-30','2027-05-01'): J.append([c,d,len(s)])
R['H']=H;R['J']=J
# I teacher sheets vs cohort sheets
I=[]
for mono,t in D['teachers'].items():
    ts=set()
    for d,sl,raw in t['cells']:
        mm=CELL.match(raw); ts.add((d,sl,mm.group(1).strip() if mm else raw))
    cs={(o['date'],o['slot'],o['short']) for o in occ if o['mono']==mono}
    a=cs-ts;b=ts-cs
    if a or b: I.append([t['name'],mono,len(a),len(b),'; '.join(sorted({f"{x[0]} {x[2]}" for x in a}))[:250],'; '.join(sorted({f"{x[0]} {x[2]}" for x in b}))[:250]])
monos={o['mono'] for o in occ}
for m in sorted(monos-set(D['teachers'])): I.append(['(nincs oktatói lap)',m,len([o for o in occ if o['mono']==m]),0,', '.join(sorted({o['short'] for o in occ if o['mono']==m})),''])
R['I']=I
# K unknown / missing
Kk=[[sh,str(s),n,'rövidnév nincs a lap tárgylistájában'] for (sh,s),n in sorted(unknown.items())]
tcodes={o['code'] for o in occ}
for k in sorted({(k['sheet'],k['name'],k['code'],k['form']) for k in K}):
    if not any(o['code']==k[2] and o['coh']==k[0] for o in occ): Kk.append([k[0],f"{k[1]} ({k[2]})",0,'a kitöltésben szerepel, az évfolyam órarendjében nincs'+(' – e-learning?' if 'learn' in k[3].lower() else '')])
kc={(k['sheet'],k['code']) for k in K}
for (c,code) in sorted({(o['coh'],o['code']) for o in occ}):
    if (c,code) not in kc and not code.startswith('?') and c not in kcoh.get(code,set()): Kk.append([c,f"{name.get(code,code)} ({code})",len([1 for o in occ if o['coh']==c and o['code']==code]),'az órarendben szerepel, a kitöltés szerint nem ehhez az évfolyamhoz tartozik'])
R['K']=Kk
R['meta']=dict(occ=len(occ),courses=len({o['code'] for o in occ}),krows=len(K),unmapped_teachers=sorted({k['teacher'] for k in K if not k['mono']}),busyraw=sorted({x for k in K for x in k['busyraw']})[:20],fixraw=sorted({x for k in K for x in k['fixraw']})[:20])
json.dump(R,open(X+'/res.json','w'),ensure_ascii=False)
for k,v in R.items(): print(k,len(v) if k!='meta' else v)
