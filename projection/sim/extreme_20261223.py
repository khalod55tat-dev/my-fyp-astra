"""Integrated directed corners using the unchanged packed and int64 models."""
from pathlib import Path
import sys,numpy as np
from bs_profile import command
sys.path.insert(0,'core/model/golden')
import bitsieve_a3 as A
root=Path(sys.argv[1]); root.mkdir()
def save(name,t,r,scale,x,policy,cap=False):
 mem,layout=A.pack_image(t,r,scale,A.M1)
 if policy=='full':
  # Verification-only legal M1 shape with both budgets set to D.
  tiers=np.full(len(x),2,np.uint8)
  desc=A.descriptor(A.M1,len(x),layout['n_tiles'],layout,len(x),len(x),x_src=1024,y_dst=2048)
  desc[0]|=1<<24
 else:desc,tiers=command(A,x,policy,layout,(0,len(mem)),cap)
 mode=desc[0]&3
 vec=A.reference_int(t,r,scale,x,tiers)
 got=A.run_matrix(mem,layout,mode,tiers,x)[0]
 np.testing.assert_array_equal(got,vec)
 if policy=='full':
  np.testing.assert_equal(vec[0],4096*128*120*255)
  np.testing.assert_equal(vec[1],-4096*128*119*255)
  assert vec.max()<(1<<35) and vec.min()>=-(1<<35)
 entries=A.plan(tiers,mode)
 ar=[a for tile in range(layout['n_tiles']) for e in entries for a,n in A.agu16(e,tile,layout) if n==16]
 assert len(ar)*256==layout['n_tiles']*(512*int(tiers.sum())+1024*len(A.units(entries)))
 sp=np.zeros(16384,'<u4');sp[:8]=desc;sp[1024:1024+len(x)//4]=x.view('<u4')
 p=root/name;p.mkdir()
 for k,v in dict(sp=sp,mem=mem,ar=np.array(ar,'<u4'),y=vec.astype('<i8')).items():v.tofile(p/(k+'.bin'))
 print(name,'min/max',vec.min(),vec.max(),'burst count',len(ar),'rows',len(vec),flush=True)
 return vec
# Alternate extreme signs and drive maximum scale through all 32 groups.
rows=np.arange(1024)[:,None]
t=np.broadcast_to(np.where(rows%2,7,-7).astype('i1'),(1024,4096))
r=np.broadcast_to(np.where(rows%2,7,-8).astype('i1'),t.shape)
save('full_m1',t,r,np.full((1024,32),255,'u1'),np.full(4096,-128,'i1'),'full')
# Vary all residual nibbles before subsequent P planes. Reuse both parities.
i=np.arange(6144)[:,None]; j=np.arange(256)[None,:]
t=((i*7+j*11)%15-7).astype('i1');r=((i+3*j)%16-8).astype('i1')
s=np.array([0,255,1,127],dtype='u1')[(i+np.arange(2)[None,:])%4]
x=np.arange(-128,128,dtype='i1')
save('six_n40',t,r,s,x,'N40')
x[:]=0;x[[0,1,127,128,254,255]]=[-128,127,-1,1,126,-127]
a=save('six_sparse',t,r,s,x,'N30')
b=save('six_clip',t,r,s,x,'N30',True)
np.testing.assert_array_equal(a,b)
x[:]=0
assert not save('six_empty',t,r,s,x,'N30',True).any()
