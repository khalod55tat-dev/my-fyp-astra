"""Precommitted target L13 O. Select immutable base columns on eight calibration positions."""
import numpy as np,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
def tiers(x):
    return A.front_end(x,*A.budgets(A.M1,3,.05,len(x)),A.M1)['tiers']
def pin(a,n=504):
    # Distribute capacity by 128-column group, ties by lower index.
    ans=[]
    for j in range(16):
        lo=128*j
        ans.extend((lo+np.argsort(-a[lo:lo+128],kind='stable')[:n//16+(j<n%16)]).tolist())
    return np.sort(ans)
if __name__=='__main__':
    out=Path('traces');out.mkdir(exist_ok=True)
    xs=np.load('activations.npz')['13.o']
    train=np.array([tiers(x) for x in xs[:8]])
    hot=pin((train>0).sum(0));rand=pin(np.random.default_rng(55).random(2048))
    Path('mask.json').write_text(json.dumps(dict(hot=hot.tolist(),random=rand.tolist())))
    lay=dict(d_in=2048,n_tiles=1,n_groups=16,N0_base=0,N1_base=2**20,SC_base=2**21)
    manifest={}
    for i in [19,31,43]:
        for pol in ['N30','D4']:
            if pol=='D4' and i!=19:continue
            t=tiers(xs[i]) if pol=='N30' else np.ones(2048,np.uint8)
            ent=A.plan(t,A.M1 if pol=='N30' else A.M3)
            units=A.units(ent)
            assign,_=A.dispatch(units,1,4)
            for cache,mask in [('off',[]),('hot',hot),('random',rand)]:
                name=f'{i}_{pol}_{cache}'
                active=set(mask);seen=set();lines=[];counts=[0]*4;hits=0
                for v in g.reads_list(ent,lay):
                    u,end,a=(v>>64)&65535,(v>>40)&1,v%2**40
                    assert (v>>48)&255==15 and a%256==0 and a not in seen
                    seen.add(a);s=assign[0][u]; counts[s]+=1
                    hit=int(a//512 in active)
                    hits+=hit
                    lines.append(f'0 {s} {end+2*hit} {a}\n')
                assert hits==2*sum(t[j]>0 for j in active)
                assert len(lines)*256==int(t.sum())*512+len(units)*1024
                b=''.join(lines).encode()
                (out/(name+'.bursts')).write_bytes(b)
                manifest[name]=dict(hash_trace=hashlib.sha256(b).hexdigest(),bursts=len(lines),groups=len(units),
                    entries=len(ent),per_tile_slice=[counts],hit_bursts=int(hits),policy=pol,position=i,mask=cache)
    Path('cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
