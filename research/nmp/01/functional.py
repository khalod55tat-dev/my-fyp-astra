"""Compare host gather + independent NumPy GEMV to memory-side frozen A3.1."""
import sys,zipfile,hashlib,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(next(here.parents[2].glob('sim/*run20_*'))))
import gen_vectors as g
A=g.A
dw,mode,th,pe,lay,x,tiers,plan,gold,img=g.run8_case('real_L0_qkv_N30')
assert not th and not pe
def planes(image,key):
    a=lay[key]
    p=image[a:a+2**20].reshape(2,1024,2,256)
    codes=(p[...,None]>>np.arange(0,8,2))&3
    return codes.reshape(2,1024,2,1024).transpose(2,0,3,1).reshape(2,2048,1024)
def host(image,x,t):
    p,q=planes(image,'N0_base')
    b=(1-2*(p>>1))*(4*(p&1)+q)
    p,q=planes(image,'N1_base')
    r=(4*p+q+8)%16-8
    a=lay['SC_base']
    sc=image[a:a+16384].reshape(2,8,1024).transpose(0,2,1).reshape(2048,8)
    return A.reference_int(b,r,sc,x,t)
def wire(y):
    assert np.all(y>=-2**35) and np.all(y<2**35)
    b=b''.join(((int(a)%2**36)+((int(c)%2**36)<<36)).to_bytes(9,'little')
               for a,c in y.reshape(-1,2))
    assert len(b)==9216
    z=[(int.from_bytes(b[j:j+9],'little')>>shift)%2**36 for j in range(0,len(b),9) for shift in (0,36)]
    assert np.array_equal(np.array([(v+2**35)%2**36-2**35 for v in z]),y)
    return hashlib.sha256(b).hexdigest()
target=host(img,x,np.full(1024,2))
out={}
for name,m in [('N30',mode),('D4',A.M3)]:
    t=A.front_end(x,dw[7]&8191,(dw[7]>>16)&8191,m)['tiers']
    if name=='N30': assert np.array_equal(t,tiers)
    y,info=A.run_matrix(img,lay,m,t,x)
    if name=='N30': assert np.array_equal(y,gold)
    bursts=g.reads_list(info['entries'],lay)
    lines=[]
    gathered=np.full_like(img,0x55)
    for v in bursts:
        a=v%2**40
        size=16*(1+((v>>48)&255))
        assert a%64==0 and size==256 and a//4096==(a+size-1)//4096
        lines.extend(range(a,a+size,64))
        gathered[a:a+size]=img[a:a+size]
    assert len(lines)==len(set(lines))
    assert ''.join('LD %d\n'%i for i in lines).encode()==zipfile.ZipFile(here/'BitSieve_Ramulator.zip').read(name+'.trace')
    assert np.array_equal(host(gathered,x,t),y)
    out[name]=dict(tiers=np.bincount(t).tolist(),entries=len(info['entries']),bursts=len(bursts),
                   bytes=len(lines)*64,outputs=len(y),relative_L2=float(np.linalg.norm(y-target)/np.linalg.norm(target)),
                   sha256_y36=wire(y))
print(json.dumps(out,indent=2))
