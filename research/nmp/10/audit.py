from analyze import *
import follow,append,hashlib,fresh
from concurrent.futures import ThreadPoolExecutor
def dimensions():
    main=read('full'); extra=read('follow')
    check(main,list(suite.full()));check(extra,list(follow.jobs()))
    z=[]
    for ctx,bs in sorted(set((r['n'],r['bs']) for r in main+extra)):
        a=sel(main+extra,n=ctx,bs=bs)
        h=sel(a,L=8);n=sel(a,L=0)
        assert len(n)==len(h)==28
        assert all(r['case']==q['case'] for r,q in zip(h,n))
        H=stats(h,8);N=stats(n,8)
        gain=(H['us']-N['us'])*28/1000
        passed=sum(r['p99']<=1.05*q['p99'] and r['late']*q['bursts']<=q['late']*r['bursts'] for r,q in zip(n,h))
        z.append(dict(ctx=ctx,block=bs,double_buffer=bs*4160,host_ms=H['us']*.028,near_ms=N['us']*.028,
            ratio=H['us']/N['us'],saved_ms=gain,tail_pass=passed,h99=H['p99'],n99=N['p99'],host_late=H['late'],nmp_late=N['late']))
    run.write('cross.csv',z)
    w=read('append')
    allrows=main+extra+read('stress')+read('fresh')+w
    print('jobs, reads, writes',len(allrows),total(allrows,'num_read_reqs'),total(allrows,'num_write_reqs'))
    print('stores recovery finish',*[mean(sel(w,bgcount=k),'finish') for k in [0,4]])
    for r in z:print(*[round(r[k],5) for k in ('ctx','block','host_ms','near_ms','ratio','saved_ms','tail_pass')])
    def cost(q):return q['saved_ms']
    a,b=z[3:5]
    assert (a['ctx'],b['ctx'])==(3072,3584)
    for diff in [24.843045833333335-21.50690333333333,16.437774166666667-12.997850416666669]:
        print('interpolated crossover',a['ctx']+512*(diff-cost(a))/(cost(b)-cost(a)))
def repeat():
    run.sim=append.sim=Path(sys.argv[1]).resolve()
    for name,jobs,step in [('full',suite.full(),13),('stress',suite.stress(),11),('follow',follow.jobs(),17),("fresh",fresh.jobs(),23)]:
        a=read(name)[::step]
        with ThreadPoolExecutor(4) as pool:
            for got,r in zip(pool.map(run.run,list(jobs)[::step]),a,strict=True):
                assert {k:parse(str(v)) for k,v in got.items()}==r
        print(name,len(a),'exact')
    a=read('append')[::19]
    for r in a:
        got=append.store((r['layer'],r['n'],r['bgcount']))
        assert {k:parse(str(v)) for k,v in got.items()}==r
    print('append',len(a),'exact')
if __name__=='__main__':
    dimensions()
    if len(sys.argv)>1:repeat()
