"""Projection-only, fixed scratch map. Always count zeros AFTER INT8 quantization."""
import numpy as np

MENU = {"D4": (3,4,0), "N30":(1,3,.05), "N40":(1,4,.15), "S25":(0,2.5,0)}

def select(A, x, policy, cap=False):
    if x.dtype!=np.int8 or x.ndim!=1 or not 128<=len(x)<=4096 or len(x)%128:
        raise ValueError("expected a vector of 128..4096 signed bytes, multiple of 128")
    mode,b,r=MENU[policy]
    hi,any_n=A.budgets(mode,b,r,len(x))
    if cap:
        if mode==3: raise ValueError("dense baseline stays dense")
        nz=int(np.count_nonzero(x))
        hi,any_n=min(nz,hi),min(nz,any_n)
    tiers=A.front_end(x,hi,any_n,mode)['tiers']
    return mode,hi,any_n,tiers

def command(A,x,policy,lay,aperture,cap=False):
    mode,hi,n,tiers=select(A,x,policy,cap)
    d=len(x); t=int(lay['n_tiles']); lo,end=map(int,aperture)
    if not (0<=lo<end<=2**32 and d==lay['d_in'] and d//128==lay['n_groups'] and 1<=t<=6):
        raise ValueError('unsupported shape or address window')
    spans=[]
    for key,size in [('N0_base',512*d*t),('N1_base',512*d*t if mode==1 else 0),('SC_base',8*d*t)]:
        b=int(lay[key])
        if not size: continue
        if b%4096 or not lo<=b<b+size<=end or any(b<v and u<b+size for u,v in spans):
            raise ValueError('bad DDR range '+key)
        spans.append((b,b+size))
    desc=A.descriptor(mode,d,t,lay,hi,n,x_src=1024,y_dst=2048)
    desc[0]|=1<<24
    if mode!=1: desc[3]=0
    return desc,tiers
