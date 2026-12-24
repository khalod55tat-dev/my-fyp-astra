"""Same floating residual, RoPE and norms as Run09. Optional golden INT8 KV path."""
from policy import *
import vu_a3 as V, qwen3np as Q
def block(x,l,linear,cs,bs):
    B,T,D=x.shape
    h=Q.rms(x,Q.W[f"{l}.input_layernorm"]).reshape(B*T,D)
    z=linear(h,Q.W[f"{l}.qkv"],f"{l}.qkv")
    q,k,v=[a.reshape(B,T,-1,128) for a in np.split(z,[2048,3072],1)]
    def rotate(a,n):
        return Q._rot(Q.rms(a,Q.W[f"{l}.self_attn.{n}_norm"]).transpose(0,2,1,3),*cs)
    q=rotate(q,'q')
    k=rotate(k,'k')
    v=v.transpose(0,2,1,3)
    outputs=[]
    for i in range(B):
        qi,sq=V.q8(q[i])
        ki,sk=V.q8_kv(k[i])
        vi,sv=V.q8_kv(v[i])
        y=V.attn_prefill(qi,sq,ki,sk,vi,sv,BS=bs)
        if i==0:
            for t in (1,32,33,T):
                yf=V.attn_decode(qi[:,t-1],sq[:,t-1],ki[:,:t],sk[:,:t],vi[:,:t],sv[:,:t],BS=bs)
                assert np.array_equal(yf.view('u4'),y[:,t-1].view('u4'))
        outputs.append(y)
    o=np.stack(outputs).transpose(0,2,1,3).reshape(B*T,2048)
    x=x+linear(o,Q.W[f"{l}.o"],f"{l}.o").reshape(B,T,D)
    h=Q.rms(x,Q.W[f"{l}.post_attention_layernorm"]).reshape(B*T,D)
    gu=linear(h,Q.W[f"{l}.gu"],f"{l}.gu").reshape(B,T,-1)
    g,u=np.split(gu,2,axis=-1)
    with np.errstate(over='ignore'):
        a=g/(1+np.exp(-g))*u
    return x+linear(a.reshape(B*T,-1),Q.W[f"{l}.down"],f"{l}.down").reshape(B,T,D)
