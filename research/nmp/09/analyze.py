"""Paired projection, token and fixed-work kernel analysis."""
from metrics import *
import generate
def validated(rows,jobs):
    assert len(rows)==len(set(map(key,rows)))==len(jobs)
    assert set(map(key,rows))==set(jobs)
    for r in rows:
        c=cases[r['case']]
        assert r['fg']==r['used']==c['bursts']*4 and r['groups']==c['groups']
        assert r['checked']==sum(r['row_'+k] for k in ('hits','misses','conflicts'))
        assert r['cycles']==r['steps']-1>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
        assert r['admit']=='open' or r['peak_live']<=12
        assert r['quota'] or r['bursts']==(r['reduced']+63)//64
        r.update(details(r),source=c['source'])
    print('jobs, 64B completed, foreground, background',len(rows),tot(rows,'checked'),tot(rows,'fg'),tot(rows,'bg'))
def head(a,l):
    rows=get(data('../08/'+('head' if a=='open' else 'fallback')),case='I8',traffic='rate',admit=a,L=l)
    assert sorted(r['seed'] for r in rows)==[131,197]
    return [details(r) for r in rows]
def tokens(rows,names):
    out=[]
    for p,a in itertools.product(names,['open','c12']):
        pair=[]
        for l in (8,0):
            group=get(rows,source=p,admit=a,L=l)
            assert len(group)==112
            b=head(a,l)
            proj=tot(group,'us')/1000
            last=mean(b,'us')/1000
            t=proj+last+1.8
            z=desc(group)
            pair.append(dict(source=p,admit=a,L=l,proj_ms=proj,head_ms=last,total_ms=t,
                **{k:tot(group,k)+int(mean(b,k)) for k in ('DDR_AXI_B','background_B','link_B','framed_B')},
                **{k:z[k] for k in ('GBps','queue','hit','conflict','p99','late_pct','fg_ticks','bg_ticks')},
                plan_entries=max(cases[r['case']]['entries'] for r in group)))
        h,n=pair
        assert h['DDR_AXI_B']==n['DDR_AXI_B']
        e=(h['framed_B']-n['framed_B'])*8e-8
        # Head location and projection location form a 2x2 factorial. The
        # 1.8 ms term includes the common host-side post-processing.
        assert n['link_B']==1764544 and h['link_B']>=h['DDR_AXI_B']
        for r in pair:
            r['host_head_ms_total']=r['proj_ms']+h['head_ms']+1.8
            r['local_head_ms_total']=r['proj_ms']+n['head_ms']+1.8
            r['proj_placement']=h['proj_ms']/n['proj_ms']
            r['head_fraction_saved']=(h['head_ms']-n['head_ms'])/(h['total_ms']-n['total_ms'])
            r['additional_common_ms_to_1p1x']=(h['total_ms']-1.1*n['total_ms'])/.1
            r['NMP_overhead_us_per_projection_to_tie']=(h['proj_ms']-n['proj_ms'])*1000/112
            r.update(placement=h['total_ms']/n['total_ms'],saved_mJ_10pJ=e,breakeven_W=e/n['total_ms'])
        out.extend(pair)
        print(p,a,'H N ratio DDR linkH linkN link_mJ',round(h['total_ms'],5),round(n['total_ms'],5),
            round(n['placement'],5),n['DDR_AXI_B'],h['link_B'],n['link_B'],round(e,3))
    write('token.csv',out)
def matched(a):
    tests=[]
    for n in get(a,L=0):
        h,=get(a,L=8,case=n['case'],admit=n['admit'])
        o,=get(a,L=8,case=n['case'],admit='open')
        def ok(r):return int(n['p99']<=r['p99']*1.05 and n['frac256']<=r['frac256'])
        tests.append(dict(case=n['case'],source=n['source'],admit=n['admit'],near_us=n['us'],host_us=h['us'],
                   ratio=h['us']/n['us'],vs_open=ok(o),vs_same=ok(h),near_p99=n['p99'],host_p99=h['p99']))
    write('paired.csv',tests)
    for p in [*menu,'FP']:
        t=get(tests,source=p,admit='c12')
        print(p,'c12 passes open/same, slower, min ratio',tot(t,'vs_open'),tot(t,'vs_same'),sum(r['ratio']<1 for r in t),round(min(r['ratio'] for r in t),4))
    for a0 in ['open','c12']:
        for l in (0,8):
            r=get(a,source='N30',admit=a0,L=l)
            f=get(a,source='FP',admit=a0,L=l)
            z=[abs(x['us']/y['us']-1) for x,y in zip(r,f)]
            assert all(x['case'][3:]==y['case'][2:] for x,y in zip(r,f))
            print('N30 vs FP trace',a0,l,'mean,max abs relative change',round(st.mean(z),5),round(max(z),5))
def kernel(a):
    out=[]
    for p,m in itertools.product([*menu,'FP'],maps):
        k=get(a,source=p,mapping=m)
        h=get(k,L=8);n=get(k,L=0)
        assert len(h)==len(n)==(2 if p=='D4' else 12)
        assert all((x['case'],x['seed'],x['fg'],x['bg'])==(y['case'],y['seed'],y['fg'],y['bg']) for x,y in zip(h,n))
        ratios=[x['us']/y['us'] for x,y in zip(h,n)]
        for l,q in [(8,h),(0,n)]:
            out.append(dict(source=p,mapping=m,L=l,ratio=tot(h,'us')/tot(n,'us'),minimum=min(ratios),
                maximum=max(ratios),losses=sum(v<1 for v in ratios),**desc(q)))
        print('13.o',p,m,*[round(out[-1][k],4) for k in ['ratio','minimum','maximum','losses']])
    write('mapping.csv',out)
if __name__=='__main__':
    if 'dense' in sys.argv:
        m=generate.generate(True)
        cases.update(m)
        d=data('dense')
        validated(d,list(generate.tasks(m)))
        tokens(d,['D4'])
    else:
        score();churn()
        m=read('manifest.json')
        cases.update(m)
        d=data('dense')+data('raw')
        k=data('kernels')
        validated(d,list(generate.tasks(m)))
        validated(k,list(generate.kernels(m)))
        print('total',len(d+k),tot(d+k,'checked'))
        tokens(d,[*menu,'FP'])
        matched(d)
        kernel(k)
