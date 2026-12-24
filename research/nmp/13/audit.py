from ledger import *
import jobs,extra,follow,isolate,sys,random,validate_fixed,precision
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sets=[jobs.pilot,jobs.full,extra.controls,extra.short,follow.additional,follow.lower,isolate.ports,validate_fixed.held,precision.precision]
def validate(replay=None):
    seen=set();aud=[];N=0;records=[]
    for f in sets:
        ts=list(f());name=f.__name__;rows=read(name)
        assert len(rows)==len(ts),(name,len(rows),len(ts))
        if replay:
            jobs.setup(Path(replay)/'line' if f==isolate.ports else replay)
            ids=random.Random(1337).sample(range(len(ts)),6)
            if f==jobs.full:ids.append(426)
            with ThreadPoolExecutor(4) as pool:
                for i,r in zip(ids,pool.map(jobs.run,[ts[i] for i in ids])):
                    diff={k:(rows[i][k],v) for k,v in r.items() if str(rows[i][k])!=str(v)}
                    assert not diff,(name,i,diff)
            print(name,ids,'exact')
        for t,r in zip(ts,rows):
            assert t not in seen
            seen.add(t)
            ks='case mapping seed depth L layout traffic pace admit '
            ks+=('mac slots' if 'stride' in t[0] else 'slots period tail')+' bridge'
            assert tuple(r[k] for k in ks.split())==t
            d=jobs.v if 'stride' in t[0] else jobs.p
            c=d.cases[t[0]]
            assert r['fg']==r['used']==c['bursts']*4 and r['groups']==c['groups']
            assert r['pending']==r['num_write_reqs']==0
            assert r['steps']-1==r['cycles']>=max(r['bg_last'],r['reduced']) and r['reduced']>=r['fg_last']
            assert r['checked']==r['num_read_reqs']==r['fg']+r['bg']==r['row_hits']+r['row_conflicts']+r['row_misses']
            assert r['bg']==4*r['bursts']==4*(r['quota'] or ceil(r['reduced']/r['pace']))
            assert r['peak_b']<=r['bridge']
            assert r['done_b']==(c['bursts'] if r['bridge'] else 0) and r['port_ticks']==r['done_b']*80
            assert r['peak_live']<=(12 if r['admit']=='c12' else 4*r['bridge'])
            assert r['p99']<=r['worst'] and r['late']<=r['bursts']
            assert int(str(r['tiles']).split()[-1])==r['reduced']
            if d==jobs.p:assert r['fg']==8*r['pairs']+16*r['groups']+r['header_lines']
        aud.append(dict(suite=name,jobs=len(ts),foreground=tot(rows,'fg'),background=tot(rows,'bg'),reads=tot(rows,'checked'),writes=tot(rows,'num_write_reqs'),ordered_bursts=tot(rows,'done_b')))
        records+=rows
    dump('counts',aud)
    print('total',len(seen),tot(aud,'reads'),tot(aud,'ordered_bursts'),tot(aud,'writes'))
    return records
if __name__=='__main__':validate(sys.argv[1] if len(sys.argv)>1 else None)
