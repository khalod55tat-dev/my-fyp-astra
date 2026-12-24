"""Deterministic, redistributable 1024x128 bring-up image for three policies."""
from pathlib import Path
import numpy as np
import sys
from bs_profile import command
sys.path.insert(0,'core/model/golden')
import bitsieve_a3 as A

out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
row=np.arange(1024)[:,None]
col=np.arange(128)[None,:]
x=((np.arange(128)*73+11)%256-128).astype('i1')
x[:6]=[-128,127,0,0,-1,1]
t=((3*row+7*col+row*col%11)%15-7).astype('i1')
r=((5*row+9*col)%16-8).astype('i1')
s=((row*31)%255+1).astype('u1')
mem,lay=A.pack_image(t,r,s,A.M1)
for policy in ('D4','N30','N40'):
    d=out/policy
    d.mkdir(exist_ok=True)
    desc,tiers=command(A,x,policy,lay,(0,len(mem)))
    mode=desc[0]&3
    ref=A.reference_int(t,r,s,x,tiers)
    np.testing.assert_array_equal(A.run_matrix(mem,lay,mode,tiers,x)[0],ref)
    ar=[]
    for entry in A.plan(tiers,mode):
        for a,n in A.agu16(entry,0,lay):
            assert n==16 and a+256<=len(mem)
            ar.append(a)
    sp=np.zeros(16384,dtype='<u4')
    sp[:8]=desc
    sp[1024:1056]=x.view('<u4')
    for name,data in [('mem',mem),('sp',sp),('y',ref.astype('<i8')),('ar',np.array(ar,'<u4'))]:
        data.tofile(d/(name+'.bin'))
    print(policy,'bytes',len(mem),'bursts',len(ar),'beats',16*len(ar),'rows',len(ref),
          'min',ref.min(),'max',ref.max(),'first4',*ref[:4])
