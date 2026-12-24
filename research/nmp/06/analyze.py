from run import *
from statistics import mean
import math
def read(f):return list(csv.DictReader(open(f+'.csv')))
def load(f):
    rows=[{k:(v if k in ('case','mapping') else float(v) if '.' in v else int(v)) for k,v in r.items()} for r in read(f)]
    print(f,len(rows),sum(r['mapped'] for r in rows),max(r['max_age'] for r in rows))
    for r in rows:
        assert r['mapped']==r['num_read_reqs']==r['fg']+r['bg'] and r['fg']==4*cases[r['case']]['bursts']
        assert not r['pending'] and not r['num_write_reqs']
    return rows
def key(r):return tuple(r[k] for k in ['case','mapping','seed','depth','L','mode'])
def by(rows):return {key(r):r for r in rows}
def ratio(x,y):
    return sum(cost(r) for r in x)/sum(cost(r) for r in y)
def pct(v):return sorted(v)[math.ceil(len(v)*.95)-1]
raw=load('raw');extra=load('stress');first=load('raw_first')
assert len(raw)==1728 and len(extra)==192 and len(first)==192
I=by(raw+extra);assert len(I)==1920
def mode(r,q):return I[key(r)[:-1]+(q,)]
def change(rs,q):return [mode(r,q) for r in rs]
def metric(r):
    c=cases[r['case']]; B=r['fg']*64
    plan=0 if c['policy']=='D4' else (c['entries']+15)//16*64
    pay=128+(B+plan if r['L'] else c['input']+c['rows']*36//8)
    return dict(zip(('case','mapping','seed','depth','L','mode'),key(r)),us=cost(r)/1200,DDR_AXI_B=B,
            bg_B=r['bg']*64,host_link_B=pay,wire_B=pay*66//64,GBps=B*1.2/cost(r),link_uJ10=pay*66/64*8e-5)
write('metrics.csv',list(map(metric,raw+extra)))
old=read('../05/raw')+read('../05/controls')
count=0
for a in old:
    if a['case'] not in ('19_N30_off','19_D4_off'):continue
    k='D4_o' if 'D4' in a['case'] else 'L13_o'
    if int(a['L'])==4 and int(a['seed'])!=31:continue
    r=I[k,a['mapping'],int(a['seed']),int(a['depth']),int(a['L']),0]
    for field in set(a)&set(r)-{'case','link_wait'}:
        assert str(r[field])==a[field] or float(a[field])==r[field]
    count+=1
print('previous matched',count)
assert count==78
print('first/corrected',ratio(first,change(first,2)))
summ=[]
for p,loaded,d,l,m,q in itertools.product(['N30','D4'],[True,False],[4,8],[0,8],['all']+maps,[0,1,2]):
    a=[r for r in raw if cases[r['case']]['policy']==p and bool(r['seed'])==loaded and r['depth']==d and r['L']==l and r['mode']==q and (m=='all' or r['mapping']==m)]
    b=change(a,0)
    def tot(f):return sum(r[f] for r in a)
    v=[cost(r)/cost(t) for r,t in zip(a,b)]
    s=dict(policy=p,loaded=loaded,depth=d,L=l,mapping=m,mode=q,count=len(a),us=mean(map(cost,a))/1200,
         RR_over_mode=ratio(b,a),blind_over_mode=ratio(change(a,1),a),wins=sum(x<1 for x in v),
         p95_time_ratio=pct(v),worst_time_ratio=max(v),hit=tot('row_hits')/tot('mapped'),
         conflict=tot('row_conflicts')/tot('mapped'),fg_ticks=tot('fg_latency')/tot('fg'),
         bg_ticks=tot('bg_latency')/(tot('bg') or 1),queue=mean(r['read_queue_len_avg'] for r in a),
         predicted=tot('predicted')/tot('choices'),deviated=tot('deviated')/tot('choices'),forced=tot('forced')/tot('choices'))
    summ.append(s)
    if loaded and (m=='all' or (not l and d==4 and p=='N30')) and (q!=1 or p=='N30'):
        print(p,d,l,m,q,*[round(s[f],4) for f in ['us','RR_over_mode','wins','p95_time_ratio','worst_time_ratio','hit','conflict','fg_ticks','bg_ticks','queue','forced']])
write('summary.csv',summ)
for q in [0,1,2]:
    for d in (4,8):
        a=[r for r in raw if r['case'].startswith('L') and r['depth']==d and r['seed'] and r['mode']==q]
        print('N30 loaded H/N',d,q,ratio([r for r in a if r['L']],[r for r in a if not r['L']]))
for l in (0,8):
    a=[r for r in extra if r['L']==l and r['case'].startswith('L')]
    print('serial',l,'RR/serial,ideal/serial',ratio(change(a,0),a),ratio(change(a,2),a))
for q in [0,2]:
    a=[r for r in extra if r['L']==4 and r['mode']==q and r['case'].startswith('L')]
    print('fast H/N',q,sum(map(cost,a))/sum(cost(I[n,m,s,d,0,q])-4*(2+cases[n]['input']//64+cases[n]['rows']*36//512) for n,m,s,d,l,q in map(key,a)))
F=json.loads(Path('full_cases.json').read_text())
cases.update(F)
full=load('full_raw')+load('matched')
assert len(full)==len(by(full))==2016
write('full_metrics.csv',list(map(metric,full)))
ref=next(r for r in read('../05/tokens') if r['policy']=='N30' and r['idx']=='31')
heads=[r for r in read('../04/pairs') if r['mode']=='local' and r['case']=='I8' and r['seed']=='31' and r['link_GBps']=='9.6']
rows=[]
for name,hd,nd,q in [('rr4',4,4,0),('rr8',8,8,0),('tuned',8,4,0),('bank',8,4,2)]:
 for m in maps:
    a=[r for r in full if r['mapping']==m and r['mode']==q]
    h=[r for r in a if r['L'] and r['depth']==hd]
    n=[r for r in a if not r['L'] and r['depth']==nd]
    assert len(h)==len(n)==112
    assert sum(r['fg']*64 for r in h)==sum(r['fg']*64 for r in n)==int(ref['selected_B'])
    head=next(r for r in heads if r['mapping']==m and int(r['nmp_depth'])==nd)
    hms=float(head['host_ms']);hbg=int(head['host_bg_B'])
    if hd==4:
        hms=float(next(r['host4_ms'] for r in read('../04/equal') if r['mapping']==m and r['seed']=='31' and r['GBps']=='9.6'))
        hbg=64*int(next(r['bg'] for r in read('../04/host4') if r['mapping']==m and r['seed']=='31' and r['L']=='8'))
    hl=sum(map(cost,h))/1.2e6;nl=sum(map(cost,n))/1.2e6
    ht=hl+hms+1.8;nt=nl+float(head['nmp_ms'])+1.8
    def link(x):return sum(metric(r)['host_link_B'] for r in x)
    hw=link(h)+int(head['host_B']);nw=link(n)+int(head['nmp_B'])
    rows.append(dict(setting=name,mapping=m,H_layers_ms=hl,N_layers_ms=nl,layer_ratio=hl/nl,
        H_token_ms=ht,N_token_ms=nt,ratio=ht/nt,H_link_B=hw,N_link_B=nw,
        DDR_B=int(ref['selected_B'])+int(head['ddr_axi_B']),H_bg_B=sum(r['bg']*64 for r in h)+hbg,
        N_bg_B=sum(r['bg']*64 for r in n)+int(head['nmp_bg_B']),saved_mJ=(hw-nw)*66/64*8e-8,
        H_layer_B=link(h),N_layer_B=link(n),N_only_layers_ms=nl+hms+1.8,H_with_N_head_ms=hl+float(head['nmp_ms'])+1.8))
 a=rows[-3:]
 def av(k):return mean(r[k] for r in a)
 print(name,*[round(av(k),5) for k in ('H_layers_ms','N_layers_ms','H_token_ms','N_token_ms')],
       round(av('H_layers_ms')/av('N_layers_ms'),5),round(av('H_token_ms')/av('N_token_ms'),5),
       round(av('H_token_ms')/av('N_only_layers_ms'),5),round(av('H_token_ms')/av('H_with_N_head_ms'),5))
write('scenario.csv',rows)
allruns=raw+extra+first+full
print('total',len(allruns),sum(r['mapped'] for r in allruns),'max age',max(r['max_age'] for r in allruns))
