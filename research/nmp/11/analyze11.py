import run,suite,sys,statistics
sys.path.append('../10')
from analyze import read,sel,total,stats,timed
def verify(name,jobs):
    a=read(name)
    assert len(a)==len(jobs)==len(set(jobs))
    for r,j in zip(a,jobs):
        assert tuple(r[k] for k in 'case mapping seed depth L layout traffic pace admit mac slots'.split())==j
        l,n,o=r['case'].split('_')
        r.update(layer=int(l),n=int(n),order=o)
        assert r['fg']==r['used']==int(n)*2080//64 and r['groups']==int(n)//8
        assert r['pending']==r['num_write_reqs']==0
        assert r['bg']==4*(r['quota'] or ((r['reduced']+63)//64))
        assert r['num_read_reqs']==r['checked']==r['fg']+r['bg']==sum(r['row_'+k] for k in ('hits','misses','conflicts'))
        assert r['cycles']>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
        assert r['peak_live']<=int(r['admit'][1:])
        assert r['compute_cycles']==131072//r['mac']+248
        assert len(r['tiles'].split())==int(n)//32
    print(name,len(a),total(a,'fg'),total(a,'bg'),total(a,'checked'))
    return a
def passed(h,n):
    assert len(h)==len(n) and [(r['layer'],r['seed']) for r in h]==[(r['layer'],r['seed']) for r in n]
    return sum(x['p99']*100<=y['p99']*105 and x['late']*y['bursts']<=y['late']*x['bursts'] for x,y in zip(n,h))
def table(a):
    out=[]
    for ctx in [512,4096]:
        for o in ['stride','pair']:
            r=sel(a,n=ctx,order=o)
            ref=sel(r,L=8,admit='c12')
            for cap in ['c8','c10','c11','c12']:
                h=sel(r,L=8,admit=cap);n=sel(r,L=0,admit=cap)
                assert len(h)==len(n)==28
                H=stats(h,8);N=stats(n,8)
                ratios=[timed(x,8)/timed(y,8) for x,y in zip(h,n)]
                d=dict(ctx=ctx,order=o,cap=cap,host_ms=H['us']*.028,nmp_ms=N['us']*.028,ratio=H['us']/N['us'],lo=min(ratios),hi=max(ratios),vsC12=passed(ref,n),vsSame=passed(h,n),**{'host_'+k:v for k,v in H.items()},**{'near_'+k:v for k,v in N.items()})
                out.append(d)
                print(ctx,o,cap,*[round(d[k],5) for k in 'host_ms nmp_ms ratio lo hi vsC12 vsSame host_p99 near_p99 host_late near_late'.split()])
    run.write('distinct.csv',out)
    return out
def stress(a):
    out=[]
    ks='mapping layout seed order mac slots'.split()
    for v in dict.fromkeys(tuple(r[k] for k in ks) for r in a):
        rows=sel(a,**dict(zip(ks,v)))
        assert len(rows)==3 and len(set(r['bg'] for r in rows))==1
        for L in [8,4]:
            h=sel(rows,L=L);n=sel(rows,L=0)
            H=stats(h,L);N=stats(n,L)
            d=dict(zip(ks,v),L=L,ratio=H['us']/N['us'],passed=passed(h,n),**{'host_'+k:v for k,v in H.items()},**{'near_'+k:v for k,v in N.items()})
            out.append(d)
            if d['seed']==31 and d['order']=='stride' or d['seed']==731 and d['layout']==2 and d['mac']==128 and d['slots']==2:
                print(*v,L,*[round(d[k],4) for k in 'host_us near_us ratio host_p99 near_p99'.split()])
    run.write('fixed.csv',out)
def tokens(a):
    old=read('../10/tokens')
    out=[]
    for d in a:
        for policy in ['D4','N30','N40']:
            rows=sel(old,context=d['ctx'],policy=policy)
            def get(loc):return sel(rows,location=loc)[0]
            def t(loc):
                v=get(loc)
                return v['ms']-v['att_ms']+d['nmp_ms' if 'A' in loc else 'host_ms']
            for loc in ['host','A','PH','PHA']:
                r=get(loc)
                saving=(get('host')['framed_B']-r['framed_B'])*8*1e-8
                out.append(dict(ctx=d['ctx'],order=d['order'],cap=d['cap'],policy=policy,location=loc,ms=t(loc),ratio=t('host')/t(loc),link_B=r['link_B'],DDR_AXI_B=r['DDR_AXI_B'],saved_mJ=saving,extra_W=saving/t(loc)))
    run.write('token.csv',out)
if __name__=='__main__':
    tokens(table(verify('primary',list(suite.primary()))))
    stress(verify('stress',list(suite.stress())))
