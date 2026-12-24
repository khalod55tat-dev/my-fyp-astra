"""Run 10 packed bytes -> two 64 KiB slots plus scale registers -> Run 11 output."""
import generate, numpy as np,hashlib,itertools
from policy import root
from vu_a3 import F32,fmul,fadd,fsub,rcp,exp2,i2f,f2i,KSCL,INV255,vsum,attn_decode,q8
def saved(l):
    path=next((root/'sim').glob(f'*run15*/vectors/token_L{l}_p299'))
    def rd(n,t,s):
        a=np.array([int(x,16) for x in (path/(n+'.hex')).read_text().splitlines() if x and not x.startswith('//')],dtype='u'+t[-1])
        return a.view(t).reshape(s)
    return (rd('qi','i1',(16,128)),rd('sq','f4',16),rd('K','i1',(8,300,128)),rd('sK','f2',(8,300)),
            rd('V','i1',(8,300,128)),rd('sV','f2',(8,300)),rd('att','f4',(16,128)))
def stream(l,order,q,sq,K,sk,V,sv):
    n=K.shape[1]; n1=(n+255)//256*256
    mem=np.full((n1//32,4,65,256),165,'u1')
    for i in range(n):
        j,r=divmod(i,32)
        mem[j,:,0,8*r:8*r+8]=np.stack([sk[:,i],sv[:,i]],1).view('u1').reshape(4,8)
        mem[j,:,1+2*r:3+2*r]=np.stack([K[:,i],V[:,i]],1).view('u1').reshape(4,2,256)
    data=np.empty((2,256,2,128),'i1')
    meta=np.empty((2,256,2,2),'f2')
    state=[None]*8
    for t,rows in itertools.groupby(generate.records(l,n1,order),lambda u:u[0]):
        b,h=divmod(t,8); slot=t%2; tag=(t//2)%2
        count=min(256,n-256*b)
        seen=set()
        for _,k,end,a in rows:
            j,r=divmod((a-generate.gen.base(l))//256,260)
            p,u=divmod(r,65)
            assert p==h//2 and j//8==b
            raw=mem[j,p,u]
            if u==0:
                assert slot==0
                meta[tag,32*(j%8):32*(j%8+1)]=raw.view('f2').reshape(32,2,2)
            else:
                assert (u-1)%2==slot
                i=32*(j%8)+(u-1)//2
                assert i not in seen
                data[slot,i]=raw.view('i1').reshape(2,128);seen.add(i)
        assert len(seen)==256
        z=slice(2*h,2*h+2)
        x,y=data[slot,:count].astype('i4').transpose(1,0,2)
        sx,sy=meta[tag,:count,slot].astype('f4').T
        dot=q[z].astype('i4')@x.T
        sc=fmul(fmul(i2f(dot),sx),fmul(sq[z],KSCL)[:,None])
        m=sc.max(1,keepdims=True)
        if b:old,d,o=state[h];m=np.maximum(old,m)
        prob=exp2(fsub(sc,m))
        den=vsum(prob)[:,None]
        w=fmul(prob,sy); peak=w.max(1,keepdims=True)
        safe=np.where(peak==0,F32(1),peak)
        u8=np.clip(f2i(fmul(w,fmul(rcp(safe),F32(255)))),0,255).astype('i4')
        out=fmul(i2f(u8@y),fmul(peak,INV255))
        if b:
            alpha=exp2(fsub(old,m))
            den=fadd(fmul(d,alpha),den);out=fadd(fmul(o,alpha),out)
        state[h]=m,den,out
    return np.concatenate([fmul(o,rcp(d)) for m,d,o in state])
def check(l,inputs,ref=None):
    g=attn_decode(*inputs,BS=256)
    if ref is not None:assert g.tobytes()==ref.tobytes()
    for order in ['stride','pair']:
        a=stream(l,order,*inputs)
        assert a.tobytes()==g.tobytes() and np.isfinite(a).all()
        assert q8(a.ravel())[0].tobytes()==q8(g.ravel())[0].tobytes()
    print(l,inputs[2].shape[1],g.size,hashlib.sha256(g.tobytes()).hexdigest())
if __name__=='__main__':
    for l in [0,13,27]:
        *inp,ref=saved(l);check(l,inp,ref)
    for seed in [103,201,456]:
        rng=np.random.default_rng(seed)
        for n in [1,31,32,33,255,256,257,511,512,513,4096]:
            x=lambda *s:rng.integers(-127,128,s,dtype='i1')
            s=lambda:rng.uniform(.001,.02,(8,n)).astype('f2')
            q,K,V=x(16,128),x(8,n,128),x(8,n,128)
            sk,sv=s(),s()
            if seed==201:sv[:,:256]=0
            if seed==456:q.fill(127); K.fill(-127); K[:,-1]=127; V.fill(-127)
            check(13,(q,s().ravel()[:16].repeat(2)[:16].astype('f4'),K,sk,V,sv))
