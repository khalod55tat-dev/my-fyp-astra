from run import *
import statistics as st
def data(f):
    with open(f+'.csv') as src:
        return [{k:(v if k in ['case','mapping','tiles','admit','traffic'] else float(v) if k in ['avg_read_latency','read_queue_len_avg'] else int(v)) for k,v in r.items()} for r in csv.DictReader(src)]
def details(r):
    c=cases[r['case']]; H=r['L']>0; I=c['policy']=='I8'; N=c['policy']!='D4' and not I
    setup=c['input']//2+8+c['entries'] if N else 0
    plan=(c['entries']+15)//16 if N else 0
    frames=2+(plan if H else c['input']//64+(1 if I else c['rows']*36//512))
    B=64*r['fg']; link=64*frames+B*H
    ticks=r['reduced']+240+5*(setup+int(r['layout']!=0))+8*frames
    if I:
        t=list(map(int,r['tiles'].split()))
        assert len(t)==149 and t[-1]==r['reduced'] and min(v-u for u,v in zip(t,t[1:]))>=1300+5*(8+1024)
        ticks+=5*(8+384)
    if r['admit']=='solo':ticks=link=0;assert not B
    else:assert B==c['bursts']*256
    assert r['checked']==r['num_read_reqs']==r['bg']+r['fg'] and r['bg']==4*r['bursts']
    assert r['pending']==r['num_write_reqs']==0
    if r['traffic']=='fixed':assert r['bursts']==r['quota']
    a=r['bursts'] or 1
    return dict(policy=c['policy'],ticks=ticks,us=ticks/1200,DDR_AXI_B=B,background_B=64*r['bg'],link_B=link,framed_B=link*66//64,
        useful_GBps=B*1.2/max(ticks,1),fg_mean=r['fg_latency']/max(1,r['fg']),bg_mean=r['sum_delay']/a,frac256=r['late']/a,
        hit=r['row_hits']/r['checked'],conflict=r['row_conflicts']/r['checked'])
def tot(a,k):return sum(r[k] for r in a)
def mean(a,k):return tot(a,k)/len(a)
def get(a,**kw):return [r for r in a if all(r[k]==v for k,v in kw.items())]
def key(r):return tuple(r[k] for k in ['case','mapping','seed','depth','L','layout','traffic','pace','admit'])
def desc(a):
    b=tot(a,'bursts') or 1
    return dict(n=len(a),us=mean(a,'us'),bg_ticks=tot(a,'sum_delay')/b,p95=mean(a,'p95'),p99=mean(a,'p99'),
        max99=max(r['p99'] for r in a),worst=max(r['worst'] for r in a),late_pct=100*tot(a,'late')/b,
        fg_ticks=mean(a,'fg_mean'),queue=mean(a,'read_queue_len_avg'),hit=mean(a,'hit'),conflict=mean(a,'conflict'),
        watch=max(r['watch'] for r in a),peak=max(r['peak_live'] for r in a),GBps=tot(a,'DDR_AXI_B')/max(tot(a,'us'),1)/1000,
        link_B=mean(a,'link_B'),DDR_B=mean(a,'DDR_AXI_B'),bg_B=mean(a,'background_B'))
