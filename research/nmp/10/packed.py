"""Independent byte-addressed KV image and reference cache round trip."""
from policy import *
import vu_a3 as V,gen,hashlib
def case(l):
    path=next((root/'sim').glob(f'*run15*/vectors/token_L{l}_p299'))
    def rd(n,t):
        a=np.array([int(x,16) for x in (path/(n+'.hex')).read_text().splitlines() if x and not x.startswith('//')],dtype='u'+t[-1])
        return a.view(t)
    q=rd('qi','i1').reshape(16,128);sq=rd('sq','f4')
    K,U=[rd(n,'i1').reshape(8,300,128) for n in ['K','V']]
    sk,su=[rd(n,'f2').reshape(8,300) for n in ['sK','sV']]
    ref=rd('att','f4').reshape(16,128)
    mem={}
    for i in range(300):
        writes=list(gen.stores(l,i+1))
        for k in range(4):
            rows=slice(2*k,2*k+2)
            meta=np.stack([sk[rows,i],su[rows,i]],axis=1).tobytes()
            data=np.stack([K[rows,i],U[rows,i]],axis=1).tobytes()
            for j,a in enumerate(writes[9*k:9*k+9]):
                line=gen.phys(a)
                if not j:
                    dst=mem.setdefault(line,bytearray([165]*64))
                    off=i%8*8
                    assert dst[off:off+8]==bytes([165]*8)
                    dst[off:off+8]=meta
                else:
                    assert line not in mem
                    mem[line]=data[(j-1)*64:j*64]
    # Gather full slabs into preallocated local storage. Invalid suffix is ignored.
    k1,v1=np.zeros((2,8,300,128),np.int8)
    sk1,sv1=np.zeros((2,8,300),np.float16)
    for j in range(10):
        for k in range(4):
            start=gen.base(l)+j*66560+16640*k
            b=bytearray()
            for a in range(start,start+16640,64):
                page,byte=divmod(a,8192)
                row,bank=divmod(page,16)
                bank^=row%16
                b+=mem.get((bank%4*4+bank//4)*2**28+row*8192+byte,bytes([165]*64))
            for i in range(min(32,300-j*32)):
                r=slice(k*2,k*2+2);t=j*32+i
                sk1[r,t],sv1[r,t]=np.frombuffer(b,'<f2',4,8*i).reshape(2,2).T
                k1[r,t],v1[r,t]=np.frombuffer(b,'i1',512,256+i*512).reshape(2,2,128).transpose(1,0,2)
    assert all(np.array_equal(a,b) for a,b in zip((K,U,sk,su),(k1,v1,sk1,sv1)))
    for bs in [256,128,64,32]:
        host=V.attn_decode(q,sq,K,sk,U,su,bs)
        local=V.attn_decode(q,sq,k1,sk1,v1,sv1,bs)
        assert host.tobytes()==local.tobytes()
        if bs==256:assert host.tobytes()==ref.tobytes()
        x,s=V.q8(local.ravel());x0,s0=V.q8(ref.ravel())
        assert np.array_equal(V.q8(host.ravel())[0],x)
        print(l,bs,len(mem),np.linalg.norm(local-ref)/np.linalg.norm(ref),int((x!=x0).sum()),hashlib.sha256(local.tobytes()).hexdigest())
for l in [0,13,27]:case(l)
