"""One captured position, non-overlapping endpoint allocation after the INT8 head."""
from pathlib import Path
import sys,json,hashlib,numpy as np,random
import run
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
def generate():
    X=np.load('../05/activations.npz');T=np.load('../05/tiers.npz')
    manifest={};base=157763584; index=31
    bg=Path('interference');bg.mkdir(exist_ok=True)
    for l in range(28):
      for op,n in dict(qkv=4,o=1,gu=6,down=1).items():
        key=f'{l}.{op}';name='full_'+key
        x=X[key][index];d=len(x)
        t=A.front_end(x,*A.budgets(A.M1,3,.05,d),A.M1)['tiers']
        assert np.array_equal(t,T[key][index])
        e=A.plan(t,A.M1);us=A.units(e);assign,_=A.dispatch(us,n,4)
        size=n*d*512
        lay=dict(d_in=d,n_groups=d//128,n_tiles=n,N0_base=base,N1_base=base+size,SC_base=base+2*size)
        end_addr=base+2*size+n*d*8
        bursts=[];seen=set();counts=np.zeros((n,4),int)
        for v in g.reads_list(e,lay):
            tau,u,end,addr=v>>80,(v>>64)&65535,(v>>40)&1,v%2**40
            s=assign[tau][u]
            assert (v>>48)&255==15 and addr%256==0 and addr not in seen and base<=addr<end_addr<=2**30
            counts[tau,s]+=1;seen.add(addr)
            bursts.append(f'{tau} {s} {end} {addr}\n')
        assert len(seen)*256==n*(512*int(t.sum())+1024*len(us))
        b=''.join(bursts).encode()
        Path('traces',name+'.bursts').write_bytes(b)
        seed=31000+len(manifest);r=random.Random(seed)
        stream=''.join(f'{p*4096+r.randrange(16)*256}\n' for p in r.sample(range(262144,1048576),16384)).encode()
        (bg/('bg'+str(seed))).write_bytes(stream)
        manifest[name]=dict(layer=l,index=index,op=op,policy='N30',input=d,rows=n*1024,entries=len(e),
            groups=len(us)*n,bursts=len(bursts),per_tile_slice=counts.tolist(),hash_trace=hashlib.sha256(b).hexdigest(),
            seed=seed,bg_hash=hashlib.sha256(stream).hexdigest(),base=base,end_addr=end_addr)
        base=end_addr
    Path('full_cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Full allocation',base,'selected',sum(c['bursts']*256 for c in manifest.values()),flush=True)
    return manifest
if __name__=='__main__':
    f=generate()
    if len(sys.argv)>1:
        run.sim=Path(sys.argv[1]).resolve()
        run.cases.update(f)
        run.schedule([(n,m,c['seed'],d,l,q) for n,c in f.items() for m in run.maps
                      for d,l in [(8,8),(4,0)] for q in [0,2]],'full_raw.csv')
