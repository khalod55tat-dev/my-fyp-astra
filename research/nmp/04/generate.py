"""Full-width projection addresses from the frozen golden software and Run 16 x."""
from pathlib import Path
import json,hashlib,sys,random
import numpy as np
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
p=next(Path('../../../sim').glob('*run16*/vectors/tokA_head'))
x=np.array(g.rd(p/'xq.hex'),np.uint8).view(np.int8)
assert len(x)==1024
out=Path('inputs');out.mkdir(exist_ok=True)
def save(name,lines):
    h=hashlib.sha256()
    with (out/name).open('wb') as f:
        for line in lines:
            b=line.encode(); h.update(b); f.write(b)
    return h.hexdigest()
nt=149; size=nt*1024*512
lay=dict(d_in=1024,n_tiles=nt,n_groups=8,N0_base=0,N1_base=size,SC_base=2*size)
manifest={}
for key in ['I8','N30']:
    hi,anycol=(1024,1024) if key=='I8' else A.budgets(A.M1,3,.05,1024)
    t=A.front_end(x,hi,anycol,A.M1)['tiers']
    if key=='N30': assert np.array_equal(t,g.rd(p/'tiers.hex'))
    ent=A.plan(t,A.M1); units=A.units(ent)
    assign,_=A.dispatch(units,nt,4)
    counts=np.zeros((nt,4),int)
    seen=set()
    def emit(tau,s,end,a):
        assert a%256==0 and a+256<2**29 and a not in seen
        seen.add(a); counts[tau,s]+=1
        return f'{tau} {s} {end} {a}\n'
    def trace():
        for tau in range(nt):
            if key=='I8':
                for j in range(8):
                    yield emit(tau,j%4,0,2*size+nt*8192+tau*2048+j*256)
            for i,u in enumerate(units):
                pieces=[piece for e in u for piece in A.agu16(e,tau,lay)]
                for j,(a,nb) in enumerate(pieces):
                    assert nb==16
                    yield emit(tau,assign[tau][i],int(j==len(pieces)-1),a)
    sha=save(key+'.bursts',trace())
    assert np.all(counts==counts[0]) and len(seen)*256==nt*(int(t.sum())*512+8192+(2048 if key=='I8' else 0))
    manifest[key]=dict(hash=sha,bursts=len(seen),entries=len(ent),groups=len(units)*nt,
        hi=int(sum(t==2)),selected=int(sum(t>0)),per_slice_tile=counts[0].tolist())
for seed in (31,97):
    r=random.Random(seed)
    # 3 GiB of disjoint, random pages starting at 1 GiB, one burst/page.
    manifest['bg'+str(seed)]=save('bg'+str(seed),(f'{p*4096+256*r.randrange(16)}\n' for p in r.sample(range(262144,1048576),786432)))
Path('cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
