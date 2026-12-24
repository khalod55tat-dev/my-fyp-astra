"""Independent reconstruction. No imports from any earlier accounting model."""
from pathlib import Path
import csv,json,statistics,itertools
from math import ceil
from collections import defaultdict
def read(path):
    def parse(v):
        if not v or '_' in v or ' ' in v:return v
        try:return int(v)
        except ValueError:
            try:return float(v)
            except ValueError:return v
    with open(path+'.csv') as f:return [{k:parse(v) for k,v in row.items()} for row in csv.DictReader(f)]
def dump(path,rows):
    with open(path+'.csv','w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
def tot(a,k):return sum(r[k] for r in a)
def sub(a,**kwargs):return [r for r in a if all(r[k]==v for k,v in kwargs.items())]
def number(a,k):return sum(r[k]*r['weight'] for r in a)
def ok(r):return r['p99']<=512 and r['late']*25<=r['bursts']
meta=json.load(open('../09/manifest.json'))
# Single normalization. Allow both scan budgets to be checked in parallel at one bin per cycle.
vect=read('../10/vector')
assert len(vect)==14 and tot(vect,'cycles')==2840
Vlayer=tot(vect,'cycles')+40*(len(vect)+4)+168
Vlast=3*(1024//16+16)+24+40
assert Vlayer*28+Vlast==104688
def classify(r):
    name=r['case']
    return 'head' if name=='I8' else 'attention' if 'stride' in name else 'projection'
def key(r):return r['case'],r['seed']
def cmd(r,rate,legacy=False):
    name=r['case']; kind=classify(r); host=bool(r['L'])
    assert r['L'] in (0,rate)
    DDR=64*r['fg']
    f=2 # command and completion
    ticks=r['reduced']+240+5
    pack=plan=0
    if kind=='head':
        assert DDR==149*(1024*1024+8*1024+2*1024)
        assert r['pairs']==149*2048
        assert len(r['tiles'].split())==149
        if not host:f+=16+1
        ticks+=(384+8)*5
    elif kind=='attention':
        n=int(name.split('_')[1])
        assert DDR==n*8*(2*128+4) and r['compute_cycles']==1676
        if not host:f+=33+33
    else:
        c=meta[name]
        assert DDR==512*r['pairs']+1024*r['groups']==256*c['bursts']
        if c['policy']!='D4':
            plan=(2*(c['input']//4)+(8 if legacy else 15)+c['entries'])*5
            if host:f+=ceil(c['entries']/16)
        if not host:
            f+=c['input']//64
            # Last 144-bit staging word launched at cycle R/4 - 1. Transfer
            # starts 1 tick later. All tested wire periods are faster than production.
            assert c['rows']%128==0 and rate<=15
            pack=(c['rows']//4-1)*5+1+rate
    ticks+=f*rate+plan+pack
    link=f*64+(DDR if host else (meta[name]['rows']*36//8 if kind=='projection' else 0))
    return dict(kind=kind,case=name,seed=r['seed'],weight=.5 if kind=='head' else 1,DDR=DDR,link=link,ticks=ticks,
       reduced=r['reduced'],plan=plan,packing=pack,extra_frames=f,bg=r['bg']*64,late=r['late'],bursts=r['bursts'],
       p99=r['p99'],worst=r['worst'],passed=int(ok(r)),hits=r['row_hits'],conflicts=r['row_conflicts'],reads=r['checked'],queue=r['read_queue_len_avg'])
def source(path):
    a=[r for r in read(path) if r['slots']==2 and r.get('width',16)==16]
    for r in a:r.setdefault('bridge',0)
    return a
def part(a,pol,ctx,L,b):
    return [r for r in a if r['L']==L and r['bridge']==b and (r['case']=='I8' or r['case'].startswith(pol+'_1_') or r['case'].endswith(f'_{ctx}_stride'))]
def append(ctx):
    a=sub(read('../10/append'),n=ctx,bgcount=4)
    assert len(a)==28
    for r in a:
        times=[int(q.split('@')[1]) for q in r['issues'].split()]
        assert len(times)==36 and r['finish']==max(times)+34<=r['cycles'] and r['num_write_reqs']==36
    return a
def token(a,pol,ctx,rate,b,side,legacy=False,export=None):
    h=side=='host'
    z=part(a,pol,ctx,rate if h else 0,b)
    assert len(z)==len(set(map(key,z)))==142,(len(z),pol,ctx,rate,b,side)
    commands=[cmd(r,rate,legacy) for r in z]
    if export is not None:export.extend(dict(policy=pol,context=ctx,rate=rate,bridge=b,side=side,**r) for r in commands)
    stores=append(ctx)
    # steady state starts in greedy head mode. 28 x (P->A->P), P->H, H->P
    vector=(Vlayer*28+Vlast+int(legacy)*168*28)*5
    switch=(57 if legacy else 58)*16*5
    write=tot(stores,'finish')+28*(240+35*rate)
    dur=number(commands,'ticks')+vector+switch+write
    link=number(commands,'link')+28*35*64
    ddr=number(commands,'DDR')+28*36*64
    assert ddr==int(ddr) and link==int(link)
    bursts=number(commands,'bursts')
    result=dict(policy=pol,ctx=ctx,period=rate,link_GBps=76.8/rate,bridge=b,side=side,ms=dur/1.2e6,
        DDR_B=int(ddr),link_B=int(link),framed_B=int(link/64*66),bg_read_B=int(number(commands,'bg')+tot(stores,'num_read_reqs')*64),
        vector_ms=vector/1.2e6,switch_ms=switch/1.2e6,append_ms=write/1.2e6,pass_jobs=tot(commands,'passed'),
        max_p99=max(r['p99'] for r in commands),worst=max(r['worst'] for r in commands),late_pct=100*number(commands,'late')/bursts,
        max_late_pct=max(100*r['late']/r['bursts'] for r in commands),over_5pct=sum(r['late']*20>r['bursts'] for r in commands))
    for kind in ('projection','head','attention'):
        x=sub(commands,kind=kind)
        result[kind+'_ms']=number(x,'ticks')/1.2e6
        result[kind+'_GBps']=number(x,'DDR')*1.2/number(x,'ticks')
        result[kind+'_pass']=tot(x,'passed')
        result[kind+'_late_pct']=100*number(x,'late')/number(x,'bursts')
        result[kind+'_hit']=number(x,'hits')/number(x,'reads')
        result[kind+'_conflict']=number(x,'conflicts')/number(x,'reads')
        result[kind+'_queue']=number(x,'queue')/tot(x,'weight')
    return result
def prior():
    a=source('../12/primary')+source('../12/kv')
    out=[]
    for r in read('../12/tokens'):
        if r['slots']!=2 or r['location']=='PH':continue
        z=token(a,r['policy'],r['ctx'],8,0,'host' if r['location']=='host' else 'near',True)
        assert abs(z['ms']-r['ms'])<1e-9 and z['DDR_B']==r['DDR_B'] and z['link_B']==r['link_B']
        current=token(a,r['policy'],r['ctx'],8,0,z['side'])
        out.append(dict(policy=r['policy'],ctx=r['ctx'],side=z['side'],legacy_ms=z['ms'],corrected_ms=current['ms'],delta_us=1000*(current['ms']-z['ms']),DDR=z['DDR_B'],link=z['link_B']))
    dump('reconstruction',out)
    return a
def compare(a,pol,n,r,b,export):
    h,k=[token(a,pol,n,r,b,s,export=export) for s in ['host','near']]
    assert h['DDR_B']==k['DDR_B']
    save=(h['framed_B']-k['framed_B'])*8e-8
    for t in [h,k]:
        t.update(ratio=h['ms']/k['ms'],saved_mJ=save,extra_W=save/k['ms'])
    print(pol,n,r,b,*[round(x,5) for x in (h['ms'],k['ms'],h['ratio'],h['pass_jobs'],k['pass_jobs'],h['late_pct'],k['late_pct'],k['max_p99'],k['max_late_pct'])])
    return [h,k]
if __name__=='__main__':
    a=prior()
    print('prior totals verified')
    for b in [0]:
        print(token(a,'N40',4096,8,b,'near'))
