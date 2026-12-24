"""Reconstruct ordered AXI bursts from frozen A3.1. Run inside 02."""
from pathlib import Path
import sys,json,hashlib,random,zipfile
import numpy as np
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
out=Path('traces')
out.mkdir(exist_ok=True)
def store(name,lines):
    b=''.join(lines).encode()
    (out/name).write_bytes(b)
    return hashlib.sha256(b).hexdigest()
def ref(im,lay,x,t,has_r):
    d,n=lay['d_in'],lay['n_tiles']
    def planes(k):
        a=lay[k]
        raw=im[a:a+n*d*512].reshape(n,d,2,256)
        return ((raw[...,None]>>np.arange(0,8,2,dtype=np.uint8))&3).reshape(n,d,2,1024).transpose(2,0,3,1).reshape(2,n*1024,d).astype(np.int16)
    p,q=planes('N0_base')
    base=(1-2*(p>>1))*(4*(p&1)+q)
    residual=np.zeros_like(base)
    if has_r:
        p,q=planes('N1_base')
        residual=(4*p+q+8)%16-8
    a=lay['SC_base']
    sc=im[a:a+n*d*8].reshape(n,d//128,1024).transpose(0,2,1).reshape(n*1024,d//128)
    return A.reference_int(base,residual,sc,x,t)
manifest={}
for case in ('L0_qkv_N30','L13_o_N35','L27_down_S25'):
    dw,m,th,pe,lay,x,t0,plan,gold,img=g.run8_case('real_'+case)
    assert not th and not pe
    d,n=lay['d_in'],lay['n_tiles']
    target=ref(img,lay,x,np.full(d,2),m==A.M1)
    for mode in (m,A.M3):
        key=case if mode==m else case.rsplit('_',1)[0]+'_D4'
        t=A.front_end(x,dw[7]&8191,(dw[7]>>16)&8191,mode)['tiers']
        y,info=A.run_matrix(img,lay,mode,t,x)
        if mode==m:
            assert np.array_equal(t,t0) and np.array_equal(y,gold)
        assert np.max(abs(y))<2**35
        entries=info['entries']
        data=[]; lines=[]; stream=[]; counts=np.zeros((n,4),int)
        selected=np.full_like(img,0x55)
        for v in g.reads_list(entries,lay):
            tau,u,end,a=v>>80,(v>>64)&65535,(v>>40)&1,v%2**40
            s=info['assign'][tau][u]
            assert (v>>48)&255==15 and a%256==0 and a//4096==(a+255)//4096
            counts[tau,s]+=1
            data.append(f'{tau} {s} {end} {a}\n')
            selected[a:a+256]=img[a:a+256]
            lines.extend(range(a,a+256,64))
        assert len(lines)==len(set(lines))==info['stats']['beats']//4
        assert np.array_equal(y,ref(selected,lay,x,t,m==A.M1))
        b=''.join(f'LD {a}\n' for a in lines).encode()
        if case.startswith('L0'):
            assert b==zipfile.ZipFile('../01/BitSieve_Ramulator.zip').read(key.split('_')[-1]+'.trace')
        manifest[key]=dict(input=d,rows=n*1024,entries=len(entries),groups=len(info['units'])*n,
            bursts=len(data),per_tile_slice=counts.tolist(),relL2=float(np.linalg.norm(y-target)/np.linalg.norm(target)),
            hash_y=hashlib.sha256(y.astype('<i8').tobytes()).hexdigest(),hash_trace=store(key+'.bursts',data))
for seed in [7,31,97]:
    r=random.Random(seed)
    # Independent, disjoint 4 KiB pages. One 256 B burst per page.
    store(f'bg{seed}',[f'{2**28+p*4096+256*r.randrange(16)}\n' for p in r.sample(range(32768),512)])
Path('cases.json').write_text(json.dumps(manifest,indent=2)+'\n')
