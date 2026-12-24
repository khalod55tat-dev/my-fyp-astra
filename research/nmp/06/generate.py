from pathlib import Path
import sys,json,hashlib,numpy as np
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
X=np.load('../05/activations.npz')
T=np.load('../05/tiers.npz')
out=Path('traces');out.mkdir(exist_ok=True)
manifest={}
for l,i in [(13,19),(21,31),(27,43),(13,-1)]:
 for op,n in dict(qkv=4,o=1,gu=6,down=1).items():
    key=f'{l}.{op}'
    d=X[key].shape[1]
    if i==-1:
        mode=A.M3; t=np.ones(d,np.uint8);name='D4_'+op
    else:
        mode=A.M1; t=A.front_end(X[key][i],*A.budgets(mode,3,.05,d),mode)['tiers']
        assert np.array_equal(t,T[key][i])
        name=f'L{l}_{op}'
    e=A.plan(t,mode); us=A.units(e); assign,_=A.dispatch(us,n,4)
    size=n*d*512
    lay=dict(d_in=d,n_groups=d//128,n_tiles=n,N0_base=0,N1_base=size,SC_base=2*size)
    bursts=[]; seen=set(); counts=np.zeros((n,4),int)
    for v in g.reads_list(e,lay):
        tau,u,end,addr=v>>80,(v>>64)&65535,(v>>40)&1,v%2**40
        s=assign[tau][u]
        assert (v>>48)&255==15 and addr%256==0 and addr not in seen and addr<2**26
        counts[tau,s]+=1;seen.add(addr)
        bursts.append(f'{tau} {s} {end} {addr}\n')
    assert len(seen)*256==n*(512*int(t.sum())+1024*len(us))
    b=''.join(bursts).encode()
    if op=='o' and l==13:
        old='19_'+('D4' if i==-1 else 'N30')+'_off.bursts'
        assert b==Path('../05/traces',old).read_bytes()
    (out/(name+'.bursts')).write_bytes(b)
    manifest[name]=dict(layer=l,index=i,op=op,policy='D4' if i==-1 else 'N30',input=d,rows=n*1024,entries=len(e),
        groups=len(us)*n,bursts=len(bursts),per_tile_slice=counts.tolist(),hash_trace=hashlib.sha256(b).hexdigest())
Path('cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
