from trial import *
a=l.read('../14/bank')
ref=l.sub(l.read('held'),seed=797)
out=[]
assert len(a)==144
for g in [64,72,80,96,112,128,160,192]:
    for pol,L,site in [('solo',0,'alone'),('open',0,'near'),('open',12,'host')]:
        u=l.sub(a,pace=g,admit=pol,L=L)
        assert len(u)==len(set(r['case'] for r in u))==6
        for r in u:
            old,=l.sub(ref,L=L,case=r['case'])
            assert r['bg']==old['bg']==r['bursts']*4==r['quota']*4
            assert r['fg']==r['used']==4*r['done_b']==(0 if pol=='solo' else 16640)
            assert r['port_ticks']==r['done_b']*80 and r['peak_b']<=3
            assert r['pending']==r['num_write_reqs']==0
            assert r['checked']==r['fg']+r['bg']==r['num_read_reqs']==sum(r[k] for k in ['row_hits','row_misses','row_conflicts'])
            assert r['steps']==1+r['cycles'] and r['cycles']>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
            if g==64 and pol=='open':
                assert all(r[k]==old[k] for k in r)
        out.append(dict(gap=g,GBps=307.2/g,site=site,pass6=sum(l.ok(r) for r in u),late=100*l.tot(u,'late')/l.tot(u,'bursts'),p99=max(r['p99'] for r in u),max_late=max(r['late']*100/r['bursts'] for r in u),checked=l.tot(u,'checked'),unique_counts=len(set(r['quota'] for r in u))))
l.dump('../14/service',out)
print('bank new',132,'reads',sum(r['checked'] for r in a if r['pace']!=64 or r['admit']=='solo'))
