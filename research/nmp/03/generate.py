from pathlib import Path
import sys,json,hashlib,random
import numpy as np
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
p=Path(g.R19)
words=np.array(g.rd(p/'x.hex'),dtype='<u4').view(np.int8)
tiers=g.rd(p/'tiers.hex'); plans=g.rd(p/'plan.hex')
out=Path('traces');out.mkdir(exist_ok=True)
def save(name,lines):
    b=''.join(lines).encode()
    (out/name).write_bytes(b)
    return hashlib.sha256(b).hexdigest()
manifest={}
for c,w in zip(json.loads((p/'cases.json').read_text()),g.rd(p/'cases.hex'),strict=True):
    _,layer,op,_,policy=c['name'].split('.',4)
    if policy not in ('N3.0','D4'): continue
    key='L'+layer+'_'+op+'_'+policy
    d=c['d_in']; n={'qkv':4,'o':1,'gu':6,'down':1}[op]
    a=(w>>64)&0xffffffff; offset=(w>>96)&0xffffffff
    x=words[4*a:4*a+d]
    t=A.front_end(x,c['N_hi'],c['N_any'],c['mode'])['tiers']
    assert list(t)==[(tiers[a+i//4]>>(2*(i%4)))&3 for i in range(d)]
    e=A.plan(t,c['mode'])
    assert len(e)==c['entries']==w>>128
    assert [A.plan_word(v) for v in e]==plans[offset:offset+len(e)]
    us=A.units(e); assign,_=A.dispatch(us,n,4)
    size=n*d*512
    lay=dict(d_in=d,n_groups=d//128,n_tiles=n,N0_base=0,N1_base=size,SC_base=2*size)
    bursts=[]; seen=set(); counts=np.zeros((n,4),int)
    for v in g.reads_list(e,lay):
        tau,u,end,addr=v>>80,(v>>64)&65535,(v>>40)&1,v%2**40
        s=assign[tau][u]
        assert (v>>48)&255==15 and addr%256==0 and addr not in seen and addr<2**28
        counts[tau,s]+=1;seen.add(addr)
        bursts.append(f'{tau} {s} {end} {addr}\n')
    assert len(seen)*256==n*(512*int(t.sum())+1024*len(us))
    manifest[key]=dict(layer=int(layer),op=op,policy=policy,input=d,rows=n*1024,entries=len(e),
        groups=len(us)*n,bursts=len(bursts),per_tile_slice=counts.tolist(),hash_trace=save(key+'.bursts',bursts))
assert len(manifest)==24
for seed in (7,31,97):
    r=random.Random(seed)
    save('bg'+str(seed),[f'{p*4096+256*r.randrange(16)}\n' for p in r.sample(range(16384,1048576),16384)])
Path('cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
