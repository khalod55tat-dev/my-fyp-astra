"""Matched payload ablation on the original Qwen3 snapshots. No network or model downloads."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(next(Path('sim').glob('*run20_*'))))
import gen_vectors as g
A=g.A

def unpack(img, lay, key):
    n,d=lay['n_tiles'],lay['d_in']
    raw=img[lay[key]:lay[key]+n*d*512].reshape(n,d,2,256)
    bits=((raw[...,None] >> np.arange(0,8,2,dtype=np.uint8))&3)
    return bits.reshape(n,d,2,1024).transpose(2,0,3,1).reshape(2,n*1024,d).astype(np.int16)

def compare(name):
    desc,mode,_,_,lay,x,bs,_,gold,img=g.run8_case(name)
    d,n=lay['d_in'],lay['n_tiles']
    p0,p1=unpack(img,lay,'N0_base')
    t=(1-2*(p0>>1))*(4*(p0&1)+p1)
    base=16*t
    r=np.zeros_like(base)
    if mode==A.M1:
        r0,r1=unpack(img,lay,'N1_base')
        r=4*r0+r1
        r[r>=8]-=16
    ng=d//128
    sc=img[lay['SC_base']:lay['SC_base']+1024*n*ng].reshape(n,ng,1024).transpose(0,2,1).reshape(n*1024,ng)
    def gemv(tiers):
        # Independent int64 GEMV in y_int units, before row super-scales.
        w=base*(tiers>0)+r*(tiers==2)
        z=(w.reshape(n*1024,ng,128)*x.reshape(1,ng,128)).sum(2)
        return (z*sc).sum(1)
    assert np.array_equal(gemv(bs),gold)
    target=gemv(np.full(d,2))
    # Exact magnitude threshold. Break ties at the kth value by increasing index.
    def threshold(k):
        if not k: return np.zeros(d,dtype=bool)
        v=np.abs(x); b=np.partition(v,d-k)[d-k]
        take=v>b
        take[np.flatnonzero(v==b)[:k-int(take.sum())]]=True
        return take
    exact=threshold(desc[7]>>16 & 8191).astype(int)+threshold(desc[7]&8191)
    assert np.array_equal(np.bincount(bs),np.bincount(exact))
    def traffic(tiers):
        plan=A.plan(tiers,mode,0)
        return n*sum(1024 if e[0]==A.REG_SC else e[2]*512 for e in plan),len(plan)
    assert traffic(bs)[0]==traffic(exact)[0]
    print(name, 'reference', 'all-refined' if mode==A.M1 else 'base-only', 'changed',np.sum(bs!=exact))
    for key,tiers in [('Astra',bs),('threshold',exact)]:
        total,entries=traffic(tiers)
        print(key,total,'bytes',entries,'entries','relative L2 %.7f'%(np.linalg.norm(gemv(tiers)-target)/np.linalg.norm(target)))

for case in ['real_L0_qkv_N30','real_L13_o_N35','real_L27_down_S25']: compare(case)
ids=[v>>40 & 0x3ffff for v in g.rd(next(Path('sim').glob('*run16*/vectors/tokA_head/topk.hex')))]
assert len(set(ids))==128 and max(ids)<151936
for stride in [1034,1040,1280]:
    beats=bursts=0
    for rid in ids:
        first=rid*stride//16
        stop=((rid+1)*stride+15)//16
        while first<stop:
            length=min(stop-first,16,256-first%256)
            beats+=length; bursts+=1; first+=length
    print('stride',stride,'storage',stride*151936,'transfer',beats*16,'bursts',bursts)
