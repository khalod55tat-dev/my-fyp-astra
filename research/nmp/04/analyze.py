"""Placement and return paths, controller ticks as the time base."""
from run import write, maps, cases
import csv,json,statistics as st
from pathlib import Path
def read(path):return list(csv.DictReader(open(path)))
raw=read('raw.csv')
stats=json.loads(Path('stripe.json').read_text())['screen16']['tiles']
assert len(raw)==54
index={(r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L'])):r for r in raw}
assert len(index)==54
def model(r,L,mode):
    h=mode=='host'; i8=r['case']=='I8'
    assert (int(r['L'])==L if h else int(r['L'])==0)
    # Score FIFO is distinct from partial tile banks. Tile ends are measured.
    times=list(map(int,r['tiles'].split()))
    B=int(r['fg'])*64
    setup=0 if i8 else 520+cases['N30']['entries']
    control=2+((0 if i8 else 15) if h else 16)
    done=egress=host_end=0
    frames=0;worst=0
    for j,(start,s) in enumerate(zip(times,stats,strict=True)):
        n=s['valid']
        # One score per accelerator clock plus pipeline fill. For uniform-S,
        # pass 36-bit keys through the same stage. Heap replaces cost extra.
        local_select=mode in ('host','local')
        ticks=5*(n+8+(0 if i8 or not local_select else 8*s['full_updates']))
        if mode=='stripe':ticks+=5*128
        done=max(start,done)+ticks
        # Shared engine with one tile staging buffer must be released before
        # next reduction starts. No unmodelled backpressure accepted.
        if j<148:
            slack=times[j+1]-1300-done
            assert slack>=0
        if mode in ('all','stripe'):
            count=(n*(32 if i8 else 36)//512) if mode=='all' else s['frames']
            frames+=count
            sent=n if mode=='all' else s['sent']
            updates=s['full_updates'] if mode=='all' else s['host_updates']
            # Stream completed tiles. For FP32 greedy the host compares one
            # score per cycle as link frames arrive. Use store-and-forward
            # per tile then serialized scanning, a conservative upper cost.
            egress=max(egress,done)+L*count
            host_end=max(host_end,egress)+5*(sent+(0 if i8 else 8*updates))
            if j<148:
                assert egress<=times[j+1]-1300
                assert host_end<=times[j+1]-1300
            worst=max(worst,host_end-start)
    if mode=='local':
        frames=1 if i8 else 16
        done+=L*frames
    # Sorting 128 entries at eight cycles per entry, paid once in both paths.
    elapsed=max(host_end,done)+(0 if i8 else 128*8*5)+240+5*setup+control*L
    link=(control+frames)*64+(B if h else 0)
    return elapsed,link
out=[]
for (case,m,seed,depth,l),r in index.items():
    if l:continue
    for L in ([4,8] if seed==0 else [8]):
        host=index[case,m,seed,8,L]
        ht,hb=model(host,L,'host')
        for mode in (['all','local'] if case=='I8' else ['all','local','stripe']):
            t,b=model(r,L,mode)
            payload=int(r['fg'])*64
            useful=payload*151936/(149*1024)
            out.append(dict(case=case,mapping=m,seed=seed,nmp_depth=depth,link_GBps=76.8/L,mode=mode,
                host_ms=ht/1.2e6,nmp_ms=t/1.2e6,speedup=ht/t,margin_us=(ht-t)/1200,
                host_B=hb,nmp_B=b,host_framed=hb//64*66,nmp_framed=b//64*66,ddr_axi_B=payload,
                host_bg_B=int(host['bg'])*64,nmp_bg_B=int(r['bg'])*64,
                host_useful_GBps=useful*1.2/ht,nmp_useful_GBps=useful*1.2/t,
                saved_mJ_10pJbit=(hb-b)//64*66*8e-8))
write('pairs.csv',out)
def ratio(a):return sum(r['host_ms'] for r in a)/sum(r['nmp_ms'] for r in a)
for case in ['I8','N30']:
    for mode in (['all','local'] if case=='I8' else ['all','local','stripe']):
        for depth in [4,8]:
            for load in [False,True]:
                a=[r for r in out if r['case']==case and r['mode']==mode and r['nmp_depth']==depth and bool(r['seed'])==load and r['link_GBps']==9.6]
                print(case,mode,depth,load,'%.5f'%ratio(a),*(round(ratio([r for r in a if r['mapping']==m]),4) for m in maps),
                    'mean ms',*(round(st.mean(r[k] for r in a),6) for k in ('host_ms','nmp_ms')),a[0]['host_B'],a[0]['nmp_B'])
a=[r for r in out if r['mode']=='local' and r['link_GBps']==19.2 and r['case']=='I8' and r['nmp_depth']==8]
print('19.2',ratio(a),[r['speedup'] for r in a])
print('total reads',sum(int(r['num_read_reqs']) for r in raw))
# Match each projected N3.0 call sequence to a head with the same mapping/seed.
scenarios=[]
for s in read('../03/scenarios.csv'):
    if s['policy']!='N3.0':continue
    r=next(r for r in out if r['case']=='I8' and r['mapping']==s['mapping'] and r['seed']==int(s['seed']) and r['link_GBps']==9.6 and r['mode']=='local' and r['nmp_depth']==4)
    a=float(s['layer_host_ms']);b=float(s['layer_nmp_ms'])
    h,p=r['host_ms'],r['nmp_ms']
    scenarios.append(dict(layer=s['repeat_layer'],mapping=r['mapping'],seed=r['seed'],
        host=a+h+1.8,layers_only=b+h+1.8,head_only=a+p+1.8,both=b+p+1.8,
        ratio=(a+h+1.8)/(b+p+1.8)))
write('scenario.csv',scenarios)
for loaded in (False,True):
    a=[r for r in scenarios if bool(r['seed'])==loaded]
    print('scenario',loaded,*(st.mean(r[k] for r in a) for k in ['host','layers_only','head_only','both']),min(r['ratio'] for r in a),max(r['ratio'] for r in a))
