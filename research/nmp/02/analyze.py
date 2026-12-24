from run import cases,write,maps
import csv,statistics
def read(f):
    return list(csv.DictReader(open(f)))
raw=read('raw.csv')
index={(r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L'])):r for r in raw}
assert len(index)==len(raw)==504
pairs=[]
for (case,m,seed,D,L),h in index.items():
    if not L: continue
    p=index[case,m,seed,D,0]
    c=cases[case]
    dense=case.endswith('D4')
    header=2 # 64 B command and completion
    plan=0 if dense else (4*c['entries']+63)//64
    x=c['input']//64; y=c['rows']*36//512
    setup=0 if dense else c['input']//2+8+c['entries']
    host=240+5*setup+(header+plan)*L+int(h['reduced'])
    nmp=240+5*setup+(header+x+y)*L+int(p['reduced'])
    payload=256*c['bursts']
    hostlines=header+plan+payload//64
    nmplines=header+x+y
    pairs.append(dict(case=case,mapping=m,seed=seed,depth=D,L=L,GBps=76.8/L,ddr_axi=payload,
            bg_bytes=int(h['bg'])*64,host_B=hostlines*64,nmp_B=nmplines*64,
            host_framed=hostlines*66,nmp_framed=nmplines*66,host_us=host/1200,nmp_us=nmp/1200,
            speedup=host/nmp,delta_us=(host-nmp)/1200,host_GBps=payload*1.2/host,nmp_GBps=payload*1.2/nmp,
            link_saving_uJ_10pJbit=(hostlines-nmplines)*66*8e-5))
assert len(pairs)==360
write('placement.csv',pairs)
for L in (4,6,8,16):
    for load in [False,True]:
        a=[r for r in pairs if r['depth']==4 and bool(r['seed'])==load and r['L']==L]
        s=[r['speedup'] for r in a]
        print(L,load,len(s),sum(v>1 for v in s),*(round(f(s),4) for f in (min,statistics.median,max)))
for case in cases:
    for m in maps:
        a=[r for r in pairs if r['case']==case and r['mapping']==m and r['L']==8 and r['depth']==4]
        print(case,m,*(round(a[0][k],3) for k in ('host_us','nmp_us','speedup')),round(statistics.median(i['speedup'] for i in a[1:]),3))
