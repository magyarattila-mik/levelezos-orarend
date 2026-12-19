import json,sys,collections
P=json.load(open(sys.argv[1]));X=json.load(open(sys.argv[2]))
S=P['sessions'];D=P['dates'];sol={x['id']:x for x in X['sessions']}
cd=collections.defaultdict(list)
for s in S:
    x=sol[s['id']]
    for c in s['cohs']: cd[c,x['d']].append((x['t'],x['t']+s['len'],x['m']))
coh=sorted({c for c,_ in cd})
tot=0
print('évf | napok | ebből személyes | tanóra | online% | lyuk | max nap | >8 napok')
for c in coh:
    days=[d for (cc,d) in cd if cc==c]; n=len(days); tot+=n
    load=sum(e-b for d in days for b,e,_ in cd[c,d]); inp=sum(e-b for d in days for b,e,mm in cd[c,d] if mm)
    spans=[max(e for _,e,_ in cd[c,d])-min(b for b,_,_ in cd[c,d]) for d in days]
    print(f'{c:14} {n:3} {sum(1 for d in days if cd[c,d][0][2]):3} {load:4} {100*(load-inp)//load:3}% {sum(spans)-load:3} {max(spans):3} {sum(1 for x in spans if x>8):3}')
print('össz évfolyam-nap',tot)
td=collections.defaultdict(set)
for s in S: td[s['mono']].add(sol[s['id']]['d'])
print('oktatói napok',sum(len(v) for v in td.values()))
pv=sum(1 for s in S if (s['daypref']=='péntek' and sol[s['id']]['d']%2==1) or (s['daypref']=='szombat' and sol[s['id']]['d']%2==0))
print('napigény-sértés',pv)
