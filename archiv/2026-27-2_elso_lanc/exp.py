import sys,os,io,contextlib,collections,re,json,glob,openpyxl,warnings
warnings.simplefilter('ignore')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import chk
from imp import pdate
X=os.path.expanduser('~/x')
def plen(x):
    s=str(x); zh='zh' in s.lower()
    nums=[float(n.replace(',','.')) for n in re.findall(r'\d+(?:[.,]\d+)?',s.split('(')[0])]
    return int(round(sum(nums))),zh
rows=collections.OrderedDict(); issues=[]
for f in sorted(glob.glob(X+'/okt/*.xlsx')):
    prog=re.sub(r'_lev.*','',os.path.basename(f)).replace('_',' ')
    for ws in openpyxl.load_workbook(f):
        own=chk.normcoh(prog+' '+ws.title)
        for r in ws.iter_rows(min_row=4,max_col=26,values_only=True):
            if not r[1] or not r[0] or str(r[1]).strip()=='Tárgykód': continue
            code=str(r[1]).strip().split('#')[0]; teacher=' '.join(str(r[2] or '').split())
            cohs={own}|{chk.normcoh(p) for p in re.split(r'[,;\n]',str(r[5] or '')) if p.strip()}
            typ='K' if str(r[4] or '').strip().startswith('Kötelező') and 'választ' not in str(r[4]) else 'KV'
            key=(code,chk.nn(teacher))
            sess=[]
            for i,x in enumerate(r[7:15]):
                if x is None or not str(x).strip(): continue
                L,zh=plen(x); fx=pdate(r[18+i]) if i<6 else None
                if L>0: sess.append({'len':L,'zh':zh,'fix':fx})
            d=rows.get(key)
            if d is None:
                d=rows[key]=dict(code=code,name=' '.join(str(r[0]).split()),teacher=teacher,mono=chk.name2mono.get(chk.nn(teacher)),hours=r[3],typ={},cohs=set(),form=str(r[6] or '').strip(),
                    sess=sess,busy=sorted({pdate(x) for x in r[15:18] if pdate(x)}),fixall=[pdate(x) for x in r[18:24] if pdate(x)],fixraw=[str(x) for x in r[18:24] if x is not None],room=str(r[24] or '').strip(),day=str(r[25] or '').strip())
            d['cohs']|=cohs
            for c in cohs: d['typ'].setdefault(c,'KV')
            d['typ'][own]=typ
out=[]
for d in rows.values():
    d['cohs']=sorted(d['cohs'])
    out.append(d)
short={}
for sh,m in chk.subjmap.items():
    for s,v in m.items(): short.setdefault(v['code'],s)
# current timetable occurrences for hint/compare
cur=collections.defaultdict(lambda:collections.defaultdict(set))
for o in chk.occ: cur[o['code']+'|'+o['mono']][o['date']].add(o['slot'])
P=dict(rows=out,short=short,dates=sorted({o['date'] for o in chk.occ}),slots=chk.SLOTS,monoName={k:v['name'] for k,v in chk.D['teachers'].items()},
       current={k:{d:sorted(s) for d,s in v.items()} for k,v in cur.items()})
p=os.path.expanduser('~/mnt/levelezos_orarend/optimalizalo'); os.makedirs(p,exist_ok=True)
json.dump(P,open(p+'/problem.json','w'),ensure_ascii=False,indent=0)
print(len(out),'rows',sum(len(d['sess']) for d in out),'sessions; dates',len(P['dates']),P['dates'][0],P['dates'][-1])
for d in out:
    tot=sum(s['len'] for s in d['sess'])
    if not d['sess'] or abs(tot-plen(d['hours'])[0])>0.01: print('  !',d['name'][:40],'|',d['teacher'][:20],'| óraszám',d['hours'],'bontás',[s['len'] for s in d['sess']],'fix',d['fixraw'],d['form'],d['day'])
