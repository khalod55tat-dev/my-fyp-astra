import sys, json
from pathlib import Path
import numpy as np
from bs_profile import command, select
src,out=map(Path,sys.argv[1:3])
sys.path.insert(0,str(src/'model/golden'))
import bitsieve_a3 as A
base=src/'sim/2026-12-06_run8_golden_vectors/vectors'
def words(f):
    return [int(l.split('//')[0],16) for l in f.read_text().splitlines() if l.split('//')[0].strip()]
def saved(name):
    p=base/name
    lay=json.loads((p/'expected.json').read_text())['layout']
    x=np.array(words(p/'x.hex'),np.uint8).view(np.int8)
    mem=np.frombuffer(b''.join(int(v).to_bytes(16,'little') for v in words(p/'ddr.hex')),np.uint8)
    return lay,x,mem,np.array([v-2**48 if v>=2**47 else v for v in words(p/'y.hex')],np.int64)

def make(name,policy,lay,x,mem,expected=None,cap=False):
    d=out/name;d.mkdir(parents=True,exist_ok=True)
    desc,tiers=command(A,x,policy,lay,(0,len(mem)),cap)
    mode=desc[0]&3
    entries=A.plan(tiers,mode)
    ar=[a for tau in range(lay['n_tiles']) for e in entries for a,n in A.agu16(e,tau,lay) if n==16]
    assert len(entries)<=4128 and len(ar)*256==lay['n_tiles']*(512*int(tiers.sum())+1024*len(A.units(entries)))
    y=A.run_matrix(mem,lay,mode,tiers,x)[0]
    if expected is not None: np.testing.assert_array_equal(y,expected)
    sp=np.zeros(16384,'<u4'); sp[:8]=desc; sp[1024:1024+len(x)//4]=x.view('<u4')
    for k,v in dict(sp=sp,mem=mem,ar=np.array(ar,'<u4'),y=y.astype('<i8')).items(): v.tofile(d/(k+'.bin'))
    print(name,len(ar),len(entries),desc[7]&8191,desc[7]>>16,flush=True)
    return y

# Exercise the real six-tile scratch limit with deterministic synthetic inputs.
rng=np.random.default_rng(55)
shape=(6144,1024); x=rng.integers(-128,128,1024,dtype=np.int8)
t=rng.integers(-7,8,shape,dtype=np.int8); r=rng.integers(-8,8,shape,dtype=np.int8)
s=rng.integers(1,256,(6144,8),dtype=np.uint8)
mem,lay=A.pack_image(t,r,s,A.M1)
for pol in ('N30','D4'):
    ref=A.reference_int(t,r,s,x,select(A,x,pol)[3])
    make('gu_syn_'+pol,pol,lay,x,mem,ref)
# Full QKV geometry with synthetic weights and a matched INT8 vector.
t,r,s=t[:4096],r[:4096],s[:4096]
mem,lay=A.pack_image(t,r,s,A.M1)
for pol in ('N30','D4'):
    make('qkv_full_syn_'+pol,pol,lay,x,mem,A.reference_int(t,r,s,x,select(A,x,pol)[3]))
# 32 groups, alternating high and skipped columns = 4,128 plan entries.
shape=(2048,4096)
x=np.tile(np.array([-128,1],np.int8),2048)
mem,lay=A.pack_image(np.full(shape,-7,np.int8),np.full(shape,-8,np.int8),np.full((2048,32),255,np.uint8),A.M1)
from bs_profile import MENU
MENU['test_only']=(1,4,1)
make('max_plan','test_only',lay,x,mem,np.full(2048,(-128)*(-120)*255*2048,np.int64))
# All-high stress is legal M1, but not a deployment policy.
MENU['allhi']=(1,8,1)
shape=(1024,4096)
x=np.full(4096,-128,np.int8)
t=np.full(shape,-7,np.int8); r=np.full(shape,-8,np.int8)
t[1::2]=7; r[1::2]=7
s=np.full((1024,32),255,np.uint8)
mem,lay=A.pack_image(t,r,s,A.M1)
for p in ['allhi','N40','S25','D4']:
    make('ext_'+p,p,lay,x,mem,A.reference_int(t,r,s,x,select(A,x,p)[3]))
for z in ['zero','few','mixed']:
    x[:]=0
    if z=='few': x[::128]=-128
    if z=='mixed': x[::2]=rng.integers(-128,128,2048,dtype=np.int8)
    ref=make(z,'N30',lay,x,mem,A.reference_int(t,r,s,x,select(A,x,'N30')[3]))
    make(z+'_cap','N30',lay,x,mem,ref,True)
