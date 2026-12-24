"""Software equivalence and candidate output compression. No model downloads."""
from pathlib import Path
import numpy as np,sys,json,heapq
sim=Path('../../../sim')
sys.path.insert(0,str(Path('../../../model/golden').resolve()))
import bitsieve_a3 as A,vu_a3 as V
from filter import stripe
stripes={}
def read(p,key):
    return [int(l.split('//')[0],16) for l in (p/(key+'.hex')).read_text().splitlines() if l.split('//')[0].strip()]
def signed(seq,b):
    return np.array([(v+2**(b-1))%2**b-2**(b-1) for v in seq],np.int64)
def packet(rows,key):
    return [((int(i)<<40)|int(key[i])).to_bytes(8,'little') for i in rows]
def select(key,k,valid):
    # Packed pair comparison. Larger unsigned score key wins, ties favor smaller id.
    # A packed local tile may contain invalid rows. Suppress before ranking.
    h=[]; tiles=[]; exported=[]
    for base in range(0,len(key),1024):
        m=min(valid-base,1024); assert m>0
        a=key[base:base+m]
        # Freeze the bound for one tile. Every excluded pair is dominated by k
        # earlier pairs. A crowded tile sends dense values without explicit IDs.
        cutoff=h[0] if len(h)==k else (-1,0)
        hits=[(int(v),-i) for i,v in enumerate(a,base) if (int(v),-i)>cutoff]
        dense=(8*len(hits)>=4*m)
        emitted=[(int(v),-i) for i,v in enumerate(a,base)] if dense else hits
        exported.extend(emitted)
        updates=0
        for val in hits:
            if len(h)<k: heapq.heappush(h,val);updates+=1
            elif val>h[0]: heapq.heapreplace(h,val);updates+=1
        tiles.append(dict(valid=m,updates=updates,hits=len(hits),dense=dense))
    ids=[-i for _,i in sorted(h,reverse=True)]
    assert ids==[-i for _,i in heapq.nlargest(k,exported)]
    assert ids==list(np.lexsort((np.arange(valid),-key[:valid].astype(np.float64)))[:k])
    return ids,tiles
def check(name,key,expected,k=128,bytes_per_score=4):
    stripes[name]=stripe(key,k,int(bytes_per_score*8))
    n=len(key)
    padded=np.pad(key.astype(np.uint64),(0,(-n)%1024),constant_values=2**40-1)
    ids,tiles=select(padded,k,n)
    unpack=[int.from_bytes(b,'little') for b in packet(ids,key)]
    if expected is not None: assert unpack==expected
    # One tile record header (64 B) if nonempty, implicit ids for dense mode.
    for r in tiles:
        r['dense']=8*r['hits']>=bytes_per_score*r['valid']
        # Actual round-trip over the chosen sparse or dense encoding below.
    received=[]
    for j,r in enumerate(tiles):
        base=1024*j
        cutoff=heapq.nlargest(k,received)[-1] if len(received)>=k else (-1,0)
        a=[(int(v),-i) for i,v in enumerate(key[base:base+r['valid']],base)]
        hits=[v for v in a if v>cutoff]
        assert len(hits)==r['hits']
        if r['dense']:
            bits=36 if bytes_per_score==4.5 else 32
            # Dense keys in row order, packed little endian with implicit IDs.
            raw=sum(v<<(i*bits) for i,(v,_) in enumerate(a)).to_bytes(len(a)*bits//8,'little')
            word=int.from_bytes(raw,'little')
            received.extend(((word>>(i*bits))%2**bits,-base-i) for i in range(len(a)))
        else:
            raw=b''.join(packet([-i for _,i in hits],key))
            for offset in range(0,len(raw),8):
                w=int.from_bytes(raw[offset:offset+8],'little')
                received.append((w%(2**40),-(w>>40)))
        r['frames']=1+(len(raw)+63)//64 if raw else 0
    assert ids==[-i for _,i in heapq.nlargest(k,received)]
    data[name]=dict(rows=n,k=k,top=ids[0],updates=sum(v['updates'] for v in tiles),
      passes=sum(v['hits'] for v in tiles),dense_tiles=sum(v['dense'] for v in tiles),
      filtered_B=64*sum(v['frames'] for v in tiles),tiles=tiles)
data={}
p=next(sim.glob('*run16*/vectors/tokA_head'))
y=signed(read(p,'y'),48)
key=y+2**35
check('screen16',key,read(p,'topk'),bytes_per_score=4.5)
assert len(y)==151936
for name in ['real','ties','real_rowS','ties_rowS']:
    d=next(sim.glob('*run12*/vectors/topk_'+name))
    yy=signed(read(d,'y'),48)
    per=name.endswith('rowS')
    S=np.array(read(d,'S'),np.uint16).view(np.float16) if per else None
    f,ok=A.topk_key(yy,S)
    if per: assert np.array_equal(f.view(np.uint32),read(d,'key'))
    exp=read(d,'topk')
    check(name,ok,exp,len(exp),4 if per else 4.5)
x=signed(read(p,'xq'),8)
q=signed(read(p,'q8rows'),8).reshape(128,1024)
sc=np.array(read(p,'s8rows'),np.uint8).reshape(128,8)
S=np.array(read(p,'Srows'),np.uint16).view(np.float16)
sx=np.array(read(p,'sx'),np.uint32).view(np.float32)[0]
# Reconstruct a valid equivalent pair of nibbles from each archived INT8 row.
t=np.clip((q+8)//16,-7,7)
r=q-16*t
assert r.min()>=-8 and r.max()<=7
def pad(a):return np.pad(a,((0,896),(0,0)))
im,lay=A.pack_image(pad(t),pad(r),pad(sc),A.M1)
rep,_=A.run_matrix(im,lay,A.M1,np.full(1024,2),x)
direct=((q*x).reshape(128,8,128).sum(2)*sc).sum(1)
assert np.array_equal(rep[:128],direct) and np.all(rep[128:]==0)
assert np.array_equal(direct,signed(read(p,'y2'),64))
z=V.final_scale(direct,sx,S)
assert np.array_equal(z.view(np.uint32),read(p,'z'))
ids=np.array(read(p,'topk'))>>40
winner=lambda v:int(ids[np.lexsort((ids,-v))[0]])
assert winner(z)==read(p,'token')[0]
# Construct a near tie where omitting the common multiplier during comparison
# changes the FP32 tie decision under the archived order of operations.
rng=np.random.default_rng(99)
a=rng.integers(2**24,2**29,100000,dtype=np.int64)
s=np.full(a.shape,S[0],np.float16)
f=A.topk_key(a,s)[0];g=A.topk_key(a+1,s)[0]
u=V.final_scale(a,sx,s);v=V.final_scale(a+1,sx,s)
i=int(np.flatnonzero((f<g)!=(u<v))[0])
detail=dict(int8_rows=128,token=winner(z),winner_unscaled=winner(direct),sx=float(sx),
    counterexample=dict(y=[int(a[i]),int(a[i]+1)],S=float(S[0]),proxy=[float(f[i]),float(g[i])],
    final=[float(u[i]),float(v[i])]))
for name,k in [('ascending',np.arange(len(y))),('descending',np.arange(len(y))[::-1]),
               ('ties_all',np.ones(len(y),int)),('random99',rng.permutation(len(y)))]:
    check(name,k,None)
cluster=np.full(len(y),7,dtype=np.int64)
cluster[::128]=0
check('weak_stripe',cluster,None)
# All columns but a single stripe have a constant higher score.
for name,row in stripes.items(): print('stripes',name,{k:v for k,v in row.items() if k!='tiles'})
Path('stripe.json').write_text(json.dumps(stripes,indent=1)+'\n')
for name,row in data.items(): print(name,{k:v for k,v in row.items() if k!='tiles'})
print(detail)
Path('functional.json').write_text(json.dumps(dict(refined=detail,tests=data),indent=1)+'\n')
