"""Regenerate paired D4 from identical stored weights and a two-tile 4128-entry stress case."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(next(Path('sim').glob('*run20_*'))))
import gen_vectors as g
A=g.A

def save(name,mode,lay,x,img,hi,any_count,y=None):
    n=len(x)
    tiers=A.front_end(x,hi,any_count,mode)['tiers']
    desc=A.descriptor(mode,n,lay['n_tiles'],lay,hi,any_count)
    ent=A.plan(tiers,mode)
    if y is None:
        y=A.run_matrix(img,lay,mode,tiers,x)[0]
    g.write_case('work/astra/'+name,desc,x,img,lay,tiers,ent,y,name)

_,_,_,_,lay,x,_,_,_,img=g.run8_case('real_L0_qkv_N30')
save('D4',A.M3,lay,x,img,0,len(x))
# Two tiles with all coefficients -120, including the residual. Selected
# activations alternate -128 and +127 by test. Force maximal scale 255.
for name,n,nt,sign in [('maxplan',4096,2,-128),('negative',128,1,127)]:
    shape=(nt*1024,n)
    t=np.full(shape,-7,np.int8)
    r=np.full(shape,-8,np.int8)
    sc=np.full((nt*1024,n//128),255,np.uint8)
    img,lay=A.pack_image(t,r,sc,A.M1)
    x=np.tile([sign,1],n//2)
    y=np.full(nt*1024,sign*(-120)*255*(n//2),np.int64)
    save(name,A.M1,lay,x,img,n//2,n//2,y)

# Reuse the original y.hex as the oracle. Only read addresses and tiers change.
for case in ['real_L0_qkv_N30','real_L13_o_N35','real_L27_down_S25']:
    desc,mode,th,pe,lay,x,tiers,ent,y,img=g.run8_case(case)
    assert th==pe==0
    masked=np.where(x==0,0,tiers)
    plan=A.plan(masked,mode,0)
    assert np.array_equal(y,A.run_matrix(img,lay,mode,masked,x)[0])
    g.write_case('work/astra/zero_'+case,desc,x,img,lay,masked,plan,y,'exact zero elision')
