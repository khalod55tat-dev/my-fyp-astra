from analyze import *
extra=read('host4.csv')
assert len(extra)==12
equal=[]
for r in extra:
    seed=int(r['seed']); L=int(r['L'])
    p=index['I8',r['mapping'],seed,4,0]
    ht,hb=model(r,L,'host'); nt,nb=model(p,L,'local')
    assert r['fg']==p['fg']
    equal.append(dict(mapping=r['mapping'],seed=seed,GBps=76.8/L,host4_ms=ht/1.2e6,nmp4_ms=nt/1.2e6,ratio=ht/nt))
write('equal.csv',equal)
for gb,load in ((9.6,0),(9.6,1),(19.2,0)):
    a=[v for v in equal if v['GBps']==gb and bool(v['seed'])==bool(load)]
    print('4 vs 4',gb,load,sum(v['host4_ms'] for v in a)/sum(v['nmp4_ms'] for v in a))
print('accepted',sum(int(r['num_read_reqs']) for r in raw+extra))
# Traffic changes, stalled tile risks and absolute score margins.
small=[]
for k,v in json.loads(Path('stripe.json').read_text()).items():
    dense=int(v['rows']*v['bits']/8)
    small.append(dict(case=k,rows=v['rows'],K=v['k'],bits=v['bits'],sent=v['sent'],dense_B=dense,
                 filtered_B=v['filtered_B'],saved_fraction=1-v['filtered_B']/dense,
                 max_updates=max(t['full_updates'] for t in v['tiles'])))
write('filters.csv',small)
risk=[]
for c in ['I8','N30']:
    for b in [0,1,8]:
        # If each score requires b extra cycles, count unhidden service.
        gaps=[]
        for r in raw:
            if r['case']!=c: continue
            t=list(map(int,r['tiles'].split()))
            gaps.extend(y-x-1300-5*(1024*(1+b)+8) for x,y in zip(t,t[1:]))
        risk.append(dict(case=c,extra_per_row=b,intervals=len(gaps),overrun=sum(g<0 for g in gaps),min_slack_ticks=min(gaps)))
write('risk.csv',risk)
