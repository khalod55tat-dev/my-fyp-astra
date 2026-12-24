"""Map Ramulator sink stalls into one matched matrix-call envelope."""
import csv,json
from pathlib import Path
from sweep import maps,depths,intervals,dump
here=Path(__file__).resolve().parent
cases=json.loads((here/'functional.json').read_text())
raw={}
for r in csv.DictReader((here/'raw.csv').open()):
    assert int(r['num_write_reqs'])==0 and int(r['pending'])==0
    raw[r['policy'],r['mapping'],int(r['depth']),int(r['interval'])]=int(r['cycles'])
assert len(raw)==324
rows=[]
for policy,k in cases.items():
    n=k['bytes']//64
    setup=0 if policy=='D4' else 256+8+256+k['entries']
    tail=519
    # Descriptor and completion each use one line. Dense uses implicit runs.
    plan=0 if policy=='D4' else (4*k['entries']+63)//64
    for m in maps:
        for d in depths:
            for L in [2,4]+intervals:
                def ticks(host):
                    spacing=max(5,L) if host else 5
                    launch=raw[policy,m,d,spacing]
                    control=(2+plan if host else 2+16+144)*L
                    # Pipelined host transfer, then last compute cycle.
                    return 2*120+control+5*(setup+tail)+launch+(L if host else 0)+5
                h=ticks(True)
                p=ticks(False)
                hb=(2+plan+n)*64
                pb=(2+16+144)*64
                rows.append(dict(policy=policy,mapping=m,depth=d,link_ticks=L,GBps=76.8/L,
                  ddr_B=n*64,axi_B=n*64,host_B=hb,nmp_B=pb,host_us=h/1200,nmp_us=p/1200,
                  speedup=h/p,host_useful_GBps=n*64*1.2/h,nmp_useful_GBps=n*64*1.2/p,
                  link_delta_uJ_at_10pJ_bit=(hb-pb)*8e-5,margin_ticks=h-p))
dump('placement.csv',rows)
for r in rows:
    if r['depth']==64 and r['link_ticks'] in (4,6,8,16):
        print('%s %-11s %5.2f %7.3f %7.3f %6.4f %5.2f %5.2f'%tuple(r[k] for k in
         'policy mapping GBps host_us nmp_us speedup host_useful_GBps nmp_useful_GBps'.split()))
for m in maps:
    for d in depths:
        rr=[r for r in rows if r['policy']=='N30' and r['mapping']==m and r['depth']==d]
        print(m,d,raw['N30',m,d,5],next((r['GBps'] for r in rr if r['speedup']>1),None),
              round(next(r['speedup'] for r in rr if r['link_ticks']==8),4))
