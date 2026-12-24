from experiments import primary,stress
import sys,kv,kv_cost
sys.path.append('../09')
from ledger import *
# Additional output staging time beyond the serialized 64 B link frames.
wire={(int(r['rows']),int(r['rate'])):int(r['finish'])-int(r['wire_only']) for r in csv.DictReader(open('link.csv')) if int(r['blocked'])==0}
def adjust(r,rate):
    c=cases[r['case']]
    if r['L']==0 and c['policy']!='I8':
        r['ticks']+=wire[(c['rows'],rate)]
def check(name,gen,keys):
    a=data(name)
    jobs=list(gen())
    assert len(a)==len(jobs)==len(set(jobs))
    for r,j in zip(a,jobs):
        assert tuple(r[k] for k in ('case mapping seed depth L layout traffic pace admit '+keys).split())==j
        assert r['pending']==r['num_write_reqs']==0
        assert r['cycles']==r['steps']-1>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
        assert r['checked']==r['num_read_reqs']==r['bg']+r['fg']==sum(r['row_'+k] for k in ('hits','misses','conflicts'))
        assert r['bg']==4*(r['quota'] or (r['reduced']+63)//64) and r['peak_live']<=12
        assert r['used']==r['fg']
        if name=='kv':
            l,n,o=r['case'].split('_')
            assert r['fg']*64==2080*int(n) and r['groups']==int(n)//8
            assert r['compute_cycles']==kv_cost.cycles(r['width'])
            r.update(ctx=int(n),ticks=r['reduced']+245+8*(2+66*(not r['L'])))
        else:
            c=cases[r['case']]
            assert r['fg']==4*c['bursts']==8*r['pairs']+r['scale_lines']+r['header_lines']
            assert r['groups']==c['groups']==r['scale_lines']//16
            assert r['reduced']%5==0
            r.update(details(r))
            if name=="primary":adjust(r,8)
            # Kernel stress link uses 4 or 8 ticks/frame, correct rate when comparing.
    print(name,len(a),*[tot(a,k) for k in ['fg','bg','checked','num_write_reqs']])
    return a
def passes(a,b):
    assert [(r['case'],r['seed']) for r in a]==[(r['case'],r['seed']) for r in b]
    return sum(y['p99']*100<=105*x['p99'] and y['late']*x['bursts']<=x['late']*y['bursts'] for x,y in zip(a,b))
def metrics(a):
    return dict(ms=tot(a,'ticks')/1200000,GBps=tot(a,'fg')*64*1.2/tot(a,'ticks'),bg_B=64*tot(a,'bg'),
         hit=tot(a,'row_hits')/tot(a,'checked'),conflict=tot(a,'row_conflicts')/tot(a,'checked'),q=mean(a,'read_queue_len_avg'),p99=mean(a,'p99'),late=tot(a,'late')/tot(a,'bursts'))
def summary(a,b,**kwargs):
    A=metrics(a);B=metrics(b)
    assert tot(a,'fg')==tot(b,'fg')
    return dict(kwargs,speed=A['ms']/B['ms'],passed=passes(a,b),count=len(a),**{'H_'+k:v for k,v in A.items()},**{'N_'+k:v for k,v in B.items()})
def ledger(a,b):
    out=[];costs=[];timings=[];prev=[{k:v if k in ('policy','location') else float(v) for k,v in row.items()} for row in csv.DictReader(open('../10/tokens.csv'))]
    for w,ctx in [(16,4096),(16,512),(8,4096)]:
        y=get(b,ctx=ctx,width=w)
        h=get(y,L=8);n=get(y,L=0)
        assert len(h)==len(n)==28
        d=summary(h,n,width=w,ctx=ctx)
        costs.append(d)
        print('kv',w,ctx,d['H_ms'],d['N_ms'],d['speed'],d['passed'])
    write('attention.csv',costs)
    for slots in (2,1):
        for p in ['N40','D4','N30','I8']:
            z=get(a,slots=slots,policy=p)
            h=get(z,L=8);n=get(z,L=0)
            assert len(h)==len(n)==(2 if p=='I8' else 112)
            d=summary(h,n,slots=slots,policy=p)
            for k,t in [('H',h),('N',n)]:
                for j in ['slot_wait','bank_wait','wait_issue','drain_wait','pairs','fg']:
                    d[k+'_'+j]=tot(t,j)
                if p=='I8':d[k+'_ms']/=2
            timings.append(d)
            print('core',slots,p,d['H_ms'],d['N_ms'],d['speed'],d['passed'])
    write('core.csv',timings)
    for ctx in [512,4096]:
        for slots in [2,1]:
            for p in ['N40','D4','N30']:
                for loc in ['host','PH','PHA']:
                    r=get(prev,context=ctx,policy=p,location=loc)[0]
                    side='H_ms' if loc=='host' else 'N_ms'
                    proj=get(timings,policy=p,slots=slots)[0][side]
                    head=get(timings,policy='I8',slots=slots)[0][side]
                    att=get(costs,ctx=ctx,width=16)[0]['N_ms' if loc=='PHA' else 'H_ms']
                    # 56 attention transitions, one final head transition if sharing. Dedicated host attention in hybrid.
                    switch=(1 if loc=='PH' else 57)*16/240000
                    norm=28*168/240000
                    ms=proj+head+att+r['vec_ms']+r['store_ms']+norm+switch
                    if loc=='host':ref=ms
                    out.append(dict(ctx=ctx,slots=slots,policy=p,location=loc,ms=ms,speed=ref/ms,proj=proj,head=head,att=att,vec=r['vec_ms'],append=r['store_ms'],norm=norm,switch=switch,DDR_B=r['DDR_AXI_B'],link_B=r['link_B'],saved_mJ=r['saved_mJ'],extra_W=r['saved_mJ']/ms))
    write('tokens.csv',out)
def sensitivity(z):
    out=[]
    for slots,period,tail in [(2,32,3),(1,32,3),(2,40,3),(2,64,3),(2,32,12)]:
        for bank in [0,1]:
            for L in [8,4]:
                a=[r.copy() for r in get(z,slots=slots,period=period,tail=tail) if (r['seed']==731)==bank and r['L'] in (L,0)]
                for r in a:
                    adjust(r,L)
                    r['ticks']-=(8-L)*(r['link_B']-int(r['L']>0)*r['DDR_AXI_B'])//64
                h=get(a,L=L);n=get(a,L=0)
                assert [r['bg'] for r in h]==[r['bg'] for r in n]
                d=summary(h,n,slots=slots,period=period,tail=tail,bank=bank,L=L)
                d.update(host_us=d['H_ms']*1000/len(h),local_us=d['N_ms']*1000/len(n))
                out.append(d)
    write('stress_summary.csv',out)
if __name__=='__main__':
    a=check('primary',primary,'slots period tail')
    b=check('kv',kv.jobs,'mac slots width')
    c=check('stress',stress,'slots period tail')
    print('all',len(a+b+c),tot(a+b+c,'checked'))
    ledger(a,b);sensitivity(c)
