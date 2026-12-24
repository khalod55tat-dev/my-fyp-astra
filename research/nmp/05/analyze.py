from run import cases,csv,json,maps,write,itertools
from statistics import mean
def load(f):return list(csv.DictReader(open(f+'.csv')))
raw=load('raw')+load('controls')
assert len(raw)==540
print('jobs',len(raw),'reads',sum(int(r['num_read_reqs']) for r in raw),'local',sum(int(r['hits']) for r in raw))
rows=[]
for a in raw:
    r={k:(v if k in ('case','mapping') else float(v) if '.' in v else int(v)) for k,v in a.items()}
    c=cases[r['case']]; H=bool(r['L'])
    dense=c['policy']=='D4'
    policy=c['policy'];mask=c['mask']
    plan=0 if dense else (c['entries']+15)//16
    setup=0 if dense else 1024+8+c['entries']
    ctrl=2+(plan if H else 32+72)
    time=r['reduced']+240+setup*5+ctrl*(r['L'] or 8)+5*(mask!='off')
    host=(ctrl+(r['fg'] if H else 0))*64
    W=r['used']*64;D=r['fg']*64;B=r['bg']*64
    assert W==D+r['hits']*64==c['bursts']*256
    assert r['pending']==r['num_write_reqs']==0 and (D+B)==64*r['num_read_reqs']
    rows.append(dict(case=r['case'],mapping=r['mapping'],seed=r['seed'],place=('fast' if r['L']==4 else 'host4' if r['depth']==4 else 'host') if H else 'near'+str(r['depth']),
        policy=policy,mask=mask,us=time/1200,useful_B=W,DDR_AXI_B=D,local_B=W-D,bg_B=B,link_B=host,wire_B=host*66//64,
        useful_GBps=W*1.2/time,DDR_GBps=D*1.2/time,
        row_hit=r['row_hits']/r['num_read_reqs'],conflicts=r['row_conflicts']/r['num_read_reqs'],
        latency=r['fg_latency']/r['fg'],queue=r['read_queue_len_avg'],port_denials=r['port_stalls']))
write('metrics.csv',rows)
for p,loadflag in itertools.product(['N30','D4'],[True,False]):
    print(p,'loaded' if loadflag else 'quiet','hitB DDR hostB | host near4 near8 ratios H/N4 H/N8 effective BW H,N4')
    base={}
    for k in ['off','hot','random']:
        a=[r for r in rows if r['policy']==p and bool(r['seed'])==loadflag and r['mask']==k]
        def avg(field,place='host',m=None):return mean(r[field] for r in a if r['place']==place and (not m or r['mapping']==m))
        h,n,e=[avg('us',place) for place in ['host','near4','near8']]
        print(k,*(round(x,4) for x in [avg('local_B'),avg('DDR_AXI_B'),avg('link_B'),h,n,e,h/n,h/e,avg('useful_B')/h/1000,avg('useful_B')/n/1000]))
        if p=='N30' and loadflag:
            for m in maps:
                print(m,*[round(avg('us',place,m),3) for place in ['host','near4','near8']],
                    *[round(avg(f,'near4',m),4) for f in ['row_hit','conflicts','latency','queue','port_denials']])
            if k=='hot':print('link saving 10pJ/bit uJ',(avg('wire_B')-avg('wire_B','near4'))*8*10e-6)
cap=load('capacity')
for p in ['N30','D4']:
    ts=[r for r in load('tokens') if r['policy']==p and int(r['seq'])>=2]
    x=[r for r in ts if int(r['prior_intersection_B'])]
    print(p,'mean selected B',mean(int(r['selected_B']) for r in ts),'adjacent overlap',mean(int(r['prior_intersection_B'])/int(r['selected_B']) for r in x))
    for k in ('64','256','1024','4096','16384','65536','131072'):
        print(k,'train scales random upper (%)',*[round(100*mean(float(r[f]) for r in cap if r['policy']==p and r['KiB']==k and r['method']==m),5) for m,f in [('train','cold_fraction'),('scales_first','cold_fraction'),('random','cold_fraction'),('train','max_cold_fraction')]])
for k in ['hot','random']:
    a=[r for r in load('warmup') if r['mask']==k]
    print(k,'cold B',mean(int(r['saved_B']) for r in a),'warm B',mean(int(r['warm_hits'])*512 for r in a))
z=json.load(open('head.json'))
h=z['positions'][8:]
print('heldout',sum(r['i8']==r['fp'] for r in h),len(h),mean(r['kl'] for r in h),max(r['kl'] for r in h))
for p,k,loaded in itertools.product(['N30','D4'],['off','hot','random'],[True,False]):
    a=[r for r in rows if r['policy']==p and r['mask']==k and bool(r['seed'])==loaded]
    def avg(place):return mean(r['us'] for r in a if r['place']==place)
    h4=avg('host4'); n4=avg('near4')
    fast=avg('fast'); nfast=avg('near8')-106*4/1200
    print('matched',p,k,loaded,'H4 N4 ratio, fastH8 fastN8 ratio',*(round(t,5) for t in [h4,n4,h4/n4,fast,nfast,fast/nfast]))
