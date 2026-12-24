from trial import *
from collections import Counter
import math
def out(n,rows):l.dump('../14/'+n,rows)
def rows(mode):
    a=l.read('../14/'+mode)
    ts=list(jobs(mode))
    assert len(a)==len(ts)==len(set(ts))
    for r,t in zip(a,ts,strict=True):
        keys='case mapping seed depth L layout traffic pace admit '
        keys+=('mac slots' if 'stride' in t[0] else 'slots period tail')+' bridge'
        assert tuple(r[k] for k in keys.split())==t
        m=(j.v if 'stride' in t[0] else j.p).cases[t[0]]
        assert r['fg']==r['used']==4*m['bursts']==4*r['done_b']
        assert r['groups']==m['groups'] and r['peak_b']<=3 and r['peak_live']<=12
        assert r['port_ticks']==80*r['done_b']
        assert r['pending']==r['num_write_reqs']==0
        assert r['bg']==r['bursts']*4==4*(r['quota'] or math.ceil(r['reduced']/64))
        assert r['checked']==r['fg']+r['bg']==r['num_read_reqs']==r['row_conflicts']+r['row_misses']+r['row_hits']
        assert r['steps']==1+r['cycles'] and r['cycles']>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
        assert r['reduced']==int(str(r['tiles']).split()[-1])
        if 'stride' not in t[0]:assert r['fg']==8*r['pairs']+16*r['groups']+r['header_lines']
    return a
def tally(a,tag):
    print(tag,len(a),'foreground lines',l.tot(a,'fg'),'background',l.tot(a,'bg'),'checked',l.tot(a,'checked'),'bg ends after reduction',sum(r['bg_last']>r['reduced'] for r in a))
# Rebuild foreground byte counts from shapes, independent of Ramulator manifest.
P=28*(1024*(4096+6144)+2048*1024+3072*1024)
ddr=P//2+P//128+149*(1024**2+10240)+4096*8*260*28+28*2304
assert ddr==620020736
near=28*(4*128+7168+(4096+1024+6144+1024)*36//8+68*64+35*64)+19*64
assert near==1949120
totals=[];commands=[];deltas=[];audit=[]
for mode in ['rate','fixed']:
    a=rows(mode)
    if mode=='rate':
        replica=[r for r in a if r['L'] in (0,8,12)]
        old=[r for r in l.read('lower') if r['bridge']==3]
        order=lambda r:(r['case'],r['seed'],r['L'])
        replica.sort(key=order)
        old.sort(key=order)
        assert len(replica)==len(old)==426 and all(x==y for x,y in zip(replica,old))
        tally(replica,'reproduced')
        tally([r for r in a if r['L'] in (9,10,11)],'new rates')
    else:tally(a,'new fixed')
    for L in ([12,11,10,9,8] if mode=='rate' else [12,8]):
        pair=[]
        for side in ['host','near']:
            trace=[]
            r=l.token(a,'N40',4096,L,3,side,export=trace)
            assert r['DDR_B']==ddr and r['link_B']==(620206528 if side=='host' else near)
            assert len(trace)==142
            # second sum in controller ticks including both head samples at half weight
            app=l.append(4096)
            cycles=104688+58*16
            cost=sum(q['ticks']*(1 if q['case']=='I8' else 2) for q in trace)/2+5*cycles+sum(t['finish']+240+35*L for t in app)
            assert abs(cost-r['ms']*1200000)<1e-5
            commands.extend(dict(mode=mode,**q) for q in trace)
            pair.append(r)
        h,n=pair
        if mode=='fixed':assert h['bg_read_B']==n['bg_read_B']
        for k in ['projection','head','attention']:
            hh,nn=[{(r['case'],r['seed']):r for r in commands if (r['mode'],r['rate'],r['side'],r['kind'])==(mode,L,s,k)} for s in ['host','near']]
            assert hh.keys()==nn.keys()
            assert all(hh[i]['DDR']==nn[i]['DDR'] and (mode!='fixed' or hh[i]['bg']==nn[i]['bg']) for i in hh)
            deltas.append(dict(mode=mode,L=L,kind=k,jobs=len(hh),faster=sum(hh[i]['ticks']>nn[i]['ticks'] for i in hh),saved_ms=h[k+'_ms']-n[k+'_ms']))
        delta=h['ms']-n['ms']
        z=dict(mode=mode,L=L,GBps=76.8/L,host=h['ms'],near=n['ms'],speed=h['ms']/n['ms'],host_ok=h['pass_jobs'],near_ok=n['pass_jobs'],gain_ms=delta,extra_us_per_command=1000*delta/141,host_bg=h['bg_read_B'],near_bg=n['bg_read_B'],wire_floor_ms=h['link_B']*L/64/1.2e6)
        audit.append(z)
        for r in pair:totals.append(dict(mode=mode,**r))
        print(mode,L,*[round(v,6) for v in list(z.values())[2:]])
out('tokens',totals);out('commands',commands);out('delta',deltas);out('comparison',audit)
