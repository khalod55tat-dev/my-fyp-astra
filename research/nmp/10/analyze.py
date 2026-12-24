import sys,statistics as st,csv,itertools,math
from pathlib import Path
import run,gen,suite
sys.path.insert(0,'../../../model/cycle')
import bitsieve_vu as V
def parse(x):
    if "_" in x or " " in x:return x
    try:return int(x)
    except ValueError:
        try:return float(x)
        except ValueError:return x
def read(name):
    return [{k:parse(v) for k,v in r.items()} for r in csv.DictReader(open(name+'.csv'))]
def sel(rows,**kw):return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def total(a,k):return sum(r[k] for r in a)
def mean(a,k):return total(a,k)/len(a)
def check(a,jobs):
    assert len(a)==len(jobs)==len(set(jobs))
    for r,j in zip(a,jobs):
        assert tuple(r[k] for k in 'case mapping seed depth L layout traffic pace admit mac slots'.split())==j
        c=run.cases[r['case']]
        assert r['fg']==r['used']==4*c['bursts']==c['n']*2080//64
        assert r['pending']==r['num_write_reqs']==0
        assert r['fg']+r['bg']==r['checked']==r['num_read_reqs']==sum(r['row_'+k] for k in ('hits','misses','conflicts'))
        assert r['bg']==4*(r['quota'] or ((r['reduced']+63)//64))
        assert r['cycles']>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
        assert r['groups']==4*c['n']//c['bs']
        assert r['admit']=='open' or r['peak_live']<=12
        r.update(n=c['n'],bs=c['bs'],layer=c['layer'])
def timed(r,rate):
    # Command and completion. Remote sends Q with scales, returns quantized O input and scale.
    frames=2+(66 if r['L']==0 else 0)
    return r['reduced']+240+5+rate*frames
def stats(a,L):
    t=sum(timed(r,L) for r in a)
    return dict(us=t/1200/len(a),GBps=total(a,'fg')*64*1.2/t,p99=mean(a,'p99'),queue=mean(a,'read_queue_len_avg'),
        hit=total(a,'row_hits')/total(a,'checked'),conflict=total(a,'row_conflicts')/total(a,'checked'),
        late=total(a,'late')/total(a,'bursts'),stall=mean(a,'parity_wait'),bg_B=total(a,'bg')*64)
def compare(rows):
    out=[]
    keys='n bs mapping layout depth admit mac slots'.split()
    for k in dict.fromkeys(tuple(r[i] for i in keys) for r in rows):
        part=sel(rows,**dict(zip(keys,k)))
        for bank in [0,1]:
            a=[r for r in part if (r['seed']==731)==bank]
            if not a: continue
            for L in sorted(set(r['L'] for r in a)-{0}):
                h=sel(a,L=L);n=sel(a,L=0)
                assert [(r['seed'],r['fg'],r['bg']) for r in h]==[(r['seed'],r['fg'],r['bg']) for r in n]
                H=stats(h,L);N=stats(n,L)
                out.append(dict(zip(keys,k),bank=bank,L=L,ratio=H['us']/N['us'],pairs=len(n),
                    **{'H_'+u:v for u,v in H.items()},**{'N_'+u:v for u,v in N.items()}))
    run.write('sweep.csv',out)
    for r in out:
        if r['n']==2048 or (r['depth']==8 and r['admit']=='c12' and (r['L']==8 or r['layout']==2)):
            print('kernel',*[r[k] for k in ('n','bs','mac','slots','mapping','layout','bank','L')],*[round(r[k],4) for k in ('H_us','N_us','ratio','H_p99','N_p99')])
def token(rows,stores):
    old=sel(read('../09/token'),admit='c12')
    v=dict(V.VU_KV260,f=240e6,p2_K=0)
    phases=[(p,n,int(c)) for p,n,c,_ in V.vu_steps(v) if not n.startswith(('KV append','attention '))]
    norm=V.passes(2048,1,v,red=True)
    vec=(sum(t[2]+40 for t in phases)+norm+4*40)*28+V.head_steps(v)[0][2]+40
    print('element cycles per layer, norm, total incl firmware, ms',sum(x[2] for x in phases),norm,vec,vec/240000)
    run.write('vector.csv',[dict(phase=p,operation=n,cycles=c) for p,n,c in phases])
    out=[];kv=[]
    for ctx in gen.contexts:
        w=sel(stores,n=ctx,bgcount=4)
        assert len(w)==28
        # One 64B descriptor, 33 payload frames for 2080 B, one completion
        append_ticks=total(w,'finish')+28*(240+35*8)
        for L in [8,0]:
            a=sel(rows,n=ctx,L=L)
            assert len(a)==28
            q=stats(a,8)
            att=q['us']*28/1000
            link=28*64*(35+2+(66 if not L else ctx*2080//64))
            kv.append(dict(context=ctx,L=L,att_ms=att,store_ms=append_ticks/1200000,link_B=link,
                read_B=ctx*2080*28,write_B=2304*28,**q))
        for p in ['D4','N30','N40']:
            def prev(loc):return sel(old,source=p,L=0 if loc else 8)[0]
            for proj,head,att,chain in [(*x,0) for x in itertools.product([0,1],repeat=3)]+[(1,1,1,1)]:
                u,b=prev(proj),prev(head)
                k=kv[-1 if att else -2]
                head_bytes=lambda local:1216 if local else 157763712
                drop=chain*28*64*65
                payload=u['link_B']-head_bytes(proj)+head_bytes(head)+k['link_B']-drop
                ddr=u['DDR_AXI_B']+k['read_B']+k['write_B']
                t=u['proj_ms']+b['head_ms']+vec/240000+k['store_ms']+k['att_ms']-drop/9600000
                wire=payload*66//64
                if not (proj or head or att):t0=t;wire0=wire;ddr0=ddr
                assert ddr0==ddr
                energy=(wire0-wire)*8e-8
                out.append(dict(context=ctx,policy=p,location='P'*proj+'H'*head+'A'*att+'C'*chain or 'host',
                    ms=t,speed=t0/t,link_B=payload,framed_B=wire,DDR_AXI_B=ddr,saved_mJ=energy,extra_W=energy/t,
                    proj_ms=u['proj_ms'],head_ms=b['head_ms'],att_ms=k['att_ms'],vec_ms=vec/240000,store_ms=k['store_ms']))
    run.write('attention.csv',kv);run.write('tokens.csv',out)
    for k in gen.contexts:
        a=sel(out,context=k,policy='N40')
        print(k,*[r['location']+' '+str(round(r['ms'],4)) for r in a])
def main():
    f=read('full');s=read('stress');w=read('append')
    check(f,list(suite.full()));check(s,list(suite.stress()))
    for r in w:
        z=[tuple(map(int,v.split('@'))) for v in r['issues'].split()]
        assert sorted(x for x,c in z)==sorted(gen.phys(x) for x in gen.stores(r['layer'],r['n']))
        assert r['cycles']>=r['finish']==max(c for x,c in z)+34
        assert r['num_write_reqs']==len(z)==36 and r['num_read_reqs']==4*r['bgcount']
    print('jobs read write',len(f+s+w),total(f+s+w,'num_read_reqs'),total(w,'num_write_reqs'))
    token(f,w);compare(s)
if __name__=='__main__':main()
