import openpyxl, glob, re, sys, json, datetime, warnings, os
warnings.simplefilter('ignore')
X=os.path.expanduser('~/x')
TIME=re.compile(r'^\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})')
def pdate(v):
    if isinstance(v,(datetime.datetime,datetime.date)): return v.strftime('%Y-%m-%d')
    m=re.match(r'\s*(\d{4})\.\s*(\d{2})\.\s*(\d{2})',str(v or ''))
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None
def grid(ws):
    """returns list of (date,slotstart,raw) and subject table rows"""
    mer={}
    for rg in ws.merged_cells.ranges:
        v=ws.cell(rg.min_row,rg.min_col).value
        for r in range(rg.min_row,rg.max_row+1):
            for c in range(rg.min_col,rg.max_col+1): mer[(r,c)]=v
    def val(r,c):
        v=ws.cell(r,c).value
        return v if v is not None else mer.get((r,c))
    cells=[]; dates={}; subj=[]; hdr=None; notes=[]
    for r in range(1,ws.max_row+1):
        b=val(r,2)
        drow={c:pdate(val(r,c)) for c in range(3,ws.max_column+1)}
        if sum(1 for d in drow.values() if d)>=5: dates={c:d for c,d in drow.items() if d}; continue
        if b and TIME.match(str(b)):
            st=TIME.match(str(b)); slot=f"{int(st.group(1)):02d}:{st.group(2)}"
            for c,d in dates.items():
                v=val(r,c)
                if v is not None and str(v).strip(): cells.append((d,slot,str(v).strip()))
            continue
        if b and str(b).strip()=='Rövid': hdr=r; continue
        if hdr and b:
            subj.append([str(val(r,c) or '').strip() for c in range(2,8)])
    return cells,subj
def load():
    D={'sheets':{}, 'teachers':{}}
    for f in sorted(glob.glob(X+'/ora/*.xlsx')):
        wb=openpyxl.load_workbook(f)
        for ws in wb:
            cells,subj=grid(ws)
            if 'oktatok' in f: D['teachers'][ws.title.strip()]={'name':str(ws['B1'].value or '').strip(),'cells':cells}
            else: D['sheets'][ws.title.strip()]={'cells':cells,'subj':subj}
    return D
if __name__=='__main__':
    D=load()
    json.dump(D,open(X+'/tt.json','w'),ensure_ascii=False)
    for k,v in D['sheets'].items():
        raws=sorted({c[2] for c in v['cells']})
        odd=[x for x in raws if not re.match(r'^[^\[\]]+ \[[^\]]+\]$',x)]
        print(k,'cells',len(v['cells']),'distinct',len(raws),'subj',len([s for s in v['subj'] if s[2]]),'ODD',odd[:8])
    print('teachers',len(D['teachers']), sum(len(t['cells']) for t in D['teachers'].values()))
    print(D['sheets']['PI MSc 2. félév']['subj'][:4])
