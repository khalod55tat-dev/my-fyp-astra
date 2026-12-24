"""32-token slabs. Two KV heads per slice, one 256B scale block and 32 KV record pairs."""
import json,random,hashlib
from pathlib import Path
origin=608*1024**2
stride=9*1024**2
contexts=[128,512,2048,4096]
def base(layer):return origin+layer*stride
def address(layer,j,k):
    return base(layer)+(j*4+k)*16640
def phys(a):
    b=(a>>13&15)^(a>>17&15)
    return (b&3)<<30|(b>>2)<<28|(a>>17)<<13|(a&8191)
def stores(l,n):
    j,pos=divmod(n-1,32)
    for k in range(4):
        a=address(l,j,k)
        yield a+pos//8*64
        for t in range(8):yield a+256+pos*512+t*64
def save(p,b):
    p.write_bytes(b)
    return hashlib.sha256(b).hexdigest()
def generate():
    bg={};cases={}
    for d in ['inputs','traces']:Path(d).mkdir(exist_ok=True)
    for seed in [31,97,731,*range(41000,41028)]:
        r=random.Random(seed)
        z=[]
        for i in r.sample(range(589824),65536):
            q,pag=divmod(i,16384)
            a=((q//12+1)<<30)|((q//3%4)<<28)|((q%3+1)<<26)|(pag<<12)|(r.randrange(16)<<8)
            if seed==731:a=(1<<30)+r.randrange(8192,32768)*8192+r.randrange(32)*256
            z.append(str(a)+'\n')
        bg[seed]=save(Path('inputs/bg'+str(seed)),''.join(z).encode())
    for l in range(28):
        for n in contexts+[3072,3584]:
            for bs in ([32,64,128,256] if l==13 else ([32,64,256] if n==4096 else [32])):
                if n%bs:continue
                name=f'{l}_{n}_{bs}'
                assert base(l)+2080*n<base(l+1)<2**30
                b=[]
                for j in range(n//32):
                    for k in range(4):
                        a=address(l,j,k)
                        for h in range(65):
                            addr=a+256*h
                            assert addr%256==0 and phys(addr+255)==phys(addr)+255
                            end=int(h==64 and (j+1)*32%bs==0)
                            b.append(f'{j*32//bs} {k} {end} {addr}\n')
                assert len(b)*256==2080*n
                cases[name]=dict(layer=l,n=n,bs=bs,groups=4*n//bs,bursts=len(b),
                     hash_trace=save(Path('traces/'+name+'.bursts'),''.join(b).encode()),
                     per_tile_slice=[[65*bs//32]*4]*(n//bs))
            a=list(stores(l,n))
            assert len(set(a))==36 and all(base(l)<=v<base(l)+2080*n and v%64==0 for v in a)
    for f,z in [('bg',bg),('cases',cases)]:Path(f+'.json').write_text(json.dumps(z,indent=1)+'\n')
if __name__=='__main__':generate()
