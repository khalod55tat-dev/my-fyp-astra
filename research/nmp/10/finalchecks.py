from analyze import *
import fresh
def interference():
    a=read('fresh')
    check(a,list(fresh.jobs()))
    allrows=sum([read(k) for k in ('full','stress','follow','append','fresh')],[])
    print('total jobs, reads, writes',len(allrows),total(allrows,'num_read_reqs'),total(allrows,'num_write_reqs'))
    out=[]
    for b in [32,64]:
        ref=sel(a,bs=b,L=8,admit='c12')
        for cap in ['c12','c8']:
            h=sel(a,bs=b,L=8,admit=cap);n=sel(a,bs=b,L=0,admit=cap)
            assert len(h)==len(n)==28
            def count(w):
                assert [r['seed'] for r in n]==[r['seed'] for r in w]
                return sum(x['p99']<=y['p99']*1.05 and x['late']*y['bursts']<=y['late']*x['bursts'] for x,y in zip(n,w))
            H=stats(h,8);N=stats(n,8)
            ratios=[timed(x,8)/timed(y,8) for x,y in zip(h,n)]
            out.append(dict(bs=b,cap=cap,host_ms=H['us']*.028,nmp_ms=N['us']*.028,ratio=H['us']/N['us'],lo=min(ratios),hi=max(ratios),vsC12=count(ref),vsSame=count(h),**{'host_'+k:v for k,v in H.items()},**{'near_'+k:v for k,v in N.items()}))
            print(b,cap,*[round(out[-1][k],5) for k in 'host_ms nmp_ms ratio lo hi vsC12 vsSame host_p99 near_p99 host_late near_late'.split()])
    run.write('distinct.csv',out)
def longer():
    a=read('later_scores')
    assert len(a)==len(set((r['policy'],r['passage'],r['context']) for r in a))==4*384
    out=[]
    for k in ['all',*run.read('ids.json')]:
        z=[r for r in a if k=='all' or r['passage']==k]
        for p in ['FP','Head8','Long','Medium']:
            b=sel(z,policy=p);u=sel(z,policy='Long')
            assert all((r['passage'],r['context'],r['target'])==(q['passage'],q['context'],q['target']) for r,q in zip(b,u))
            out.append(dict(passage=k,policy=p,count=len(b),nll=mean(b,'nll'),ppl=math.exp(mean(b,'nll')),kl=mean(b,'kl'),
              agree=sum(r['winner']==r['fpwin'] for r in b),correct=sum(r['winner']==r['target'] for r in b),
              delta_long=mean(b,'nll')-mean(u,'nll'),changed_long=sum(r['winner']!=q['winner'] for r,q in zip(b,u))))
    run.write('extended.csv',out)
    for r in out:
        if r['policy']=='Medium' or r['passage']=='all':print(r['passage'],r['policy'],*[round(r[k],6) for k in ('nll','kl','agree','correct','delta_long','changed_long')])
if __name__=='__main__':
    interference()
    longer()
