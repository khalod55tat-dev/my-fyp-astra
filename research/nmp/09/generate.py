"""Build aligned requests from new activations with the frozen planner."""
from policy import *
import json,hashlib,run
def trace(x,c,p):
    t=tiers(x,p)
    e=A.plan(t,menu[p][0])
    us=A.units(e)
    n=c['rows']//1024
    assign,_=A.dispatch(us,n,4)
    base=c['base'];d=len(x);size=n*d*512
    assert base+2*size+n*d*8==c['end_addr']
    lay=dict(d_in=d,n_groups=d//128,n_tiles=n,N0_base=base,N1_base=base+size,SC_base=base+2*size)
    bursts=[];seen=set();counts=np.zeros((n,4),int)
    for tau in range(n):
        for ui,unit in enumerate(us):
            reads=[pair for ent in unit for pair in A.agu16(ent,tau,lay)]
            s=assign[tau][ui]
            for k,(addr,beats) in enumerate(reads):
                assert beats==16 and addr%256==0 and addr not in seen and base<=addr<c['end_addr']<=2**30
                counts[tau,s]+=1;seen.add(addr)
                bursts.append(f'{tau} {s} {int(k==len(reads)-1)} {addr}\n')
    assert len(seen)*256==n*(512*int(t.sum())+1024*len(us))
    b=''.join(bursts).encode()
    return b,dict(entries=len(e),groups=len(us)*n,bursts=len(bursts),per_tile_slice=counts.tolist(),hash_trace=hashlib.sha256(b).hexdigest())
def generate(dense=False):
    X=None if dense else np.load('plans.npz')
    Path('traces').mkdir(exist_ok=True)
    manifest={}
    for name,c in run.read('../06/full_cases.json').items():
        key=name[5:]
        for p,source in [(p,p) for p in menu]+[('N30','FP')]:
            if dense and p!='D4':continue
            for i in (range(6) if key=='13.o' else [1]):
                if p=='D4' and i!=1:continue
                n=f'{source}_{i}_{key}'
                b,desc=trace(np.zeros(c['input'],np.int8) if dense else X[source+'_'+key][i],c,p)
                Path('traces',n+'.bursts').write_bytes(b)
                manifest[n]=dict(c,**desc,policy=p,source=source,index=i,bg_hash=run.bg[str(c['seed'])])
    if not dense:Path('manifest.json').write_text(json.dumps(manifest,indent=1)+'\n')
    return manifest
def tasks(m):
    for n,c in m.items():
        if c['index']==1:
            for l in (0,8):
                for a in ['open','c12']:
                    yield n,run.M,c['seed'],8,l,2,'rate',64,a
def kernels(m):
    for n,c in m.items():
        if c['op']=='o' and c['layer']==13:
            for mapping in run.maps:
                for seed in (31,97):
                    for l in (0,8):
                        yield n,mapping,seed,8,l,2 if mapping==run.M else 0,'fixed',64,'c12'
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    if len(sys.argv)>2 and sys.argv[2]=='dense':
        m=generate(True)  # M3 ignores x. Validate against actual captured plans later.
        run.cases.update(m)
        run.schedule('dense.csv',list(tasks(m)),5)
    else:
        m=generate()
        run.cases.update(m)
        assert all(m[k]==v for k,v in generate(True).items())
        run.schedule('raw.csv',[t for t in tasks(m) if not t[0].startswith('D4_')])
        run.schedule('kernels.csv',list(kernels(m)))
