"""Quantized projections, floating transformer operations, paired next-token scores."""
from policy import *
import attn
import qwen3np as Q, vu_a3 as V
import json,csv,hashlib,time
src=Path(sys.argv[1])
for name,digest in json.load(open('../05/prompts.json'))['sha'].items():
    with (src/name).open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==digest
Q.load(str(src))
assert Q.W['tied_equal']
records=json.load(open('ids.json'))
ids=np.array(list(records.values()))
B,T=6,64
assert ids.shape==(B,129)
last=np.arange(B)*T+T-1
pos=np.arange(T)
targets=ids[:,pos+1].ravel()
variants={'FP':('FP',0),'D4':('D4',32),'N30':('N30',32),'N40':('N40',32),'Long':('N40',256),'FloatAtt':('N40',0)}
pols=list(variants)
h={p:Q.W['embed'][ids[:,:T]] for p in pols}
cs=Q.rope(T,128,Q.CFG['rope_theta'])
plans={}
lut=A.lod_bin(np.arange(128))
def linear(x,w,name):
    x=x.astype(np.float32,copy=False)
    if pol=='FP':
        plans[label+'_'+name]=V.q8(x[last])[0].astype(np.int8)
        return x@w
    xi,sx=V.q8(x)
    plans[label+'_'+name]=xi[last].astype(np.int8)
    if name not in cache:
        W=w.T.astype(np.float64)
        sc,ss,sh=A.hw_scales(W)
        t,r=A.quantise(W,sh)
        cache[name]=(sc,ss,t.astype('f'),r.astype('f'))
    sc,ss,t,r=cache[name]
    mode,b,ratio=menu[pol]
    high,any_n=A.budgets(mode,b,ratio,w.shape[0])
    tm=np.ones_like(xi,np.uint8)
    if high:
        ix=np.argsort(-lut[abs(xi)],axis=1,kind='stable')
        tm.fill(0)
        np.put_along_axis(tm,ix[:,:any_n],1,axis=1)
        np.put_along_axis(tm,ix[:,:high],2,axis=1)
    base=(xi*(tm>0)).astype('f')
    residual=(xi*(tm==2)).astype('f')
    y=np.zeros((len(xi),w.shape[1]),np.int64)
    for g in range(w.shape[0]//128):
        j=slice(g*128,g*128+128)
        u=(base[:,j]@t[:,j].T)*16
        if high:u+=residual[:,j]@r[:,j].T
        y+=u.astype(np.int64)*sc[:,g]
    assert abs(y).max()<2**35
    for i in last:
        assert np.array_equal(tm[i],tiers(xi[i],pol))
        ref=A.reference_int(t[:8],r[:8],sc[:8],xi[i],tm[i])
        assert np.array_equal(y[i,:8],ref)
    return V.final_scale(y,sx,ss)
start=time.time()
drift=[]
for l in range(28):
    cache={}
    for label,(pol,bs) in variants.items():
        h[label]=(attn.block(h[label],l,linear,cs,bs) if bs else Q.block(h[label],l,linear,cs)).astype('f')
        assert np.isfinite(h[label]).all()
        if pol!='FP':
            for k,key in enumerate(records):
                drift.append([label,key,l,float(np.linalg.norm(h[label][k]-h['FP'][k])/np.linalg.norm(h['FP'][k]))])
    print('layer',l,round(time.time()-start,2))
with open('drift.csv','w') as f:
    csv.writer(f,lineterminator='\n').writerows([['policy','passage','layer','rel_l2'],*drift])
np.savez_compressed('plans.npz',**plans)
H=np.vstack([Q.rms(h[p][:,pos],Q.W['norm']).reshape(-1,1024) for p in pols])
N=len(targets)
fp=H[:N]@Q.W['embed'].T
def rd(name):
    p=next(root.glob('sim/*run16*/vectors/tokA_head/'+name+'.hex'))
    return [int(l,16) for l in p.read_text().splitlines() if l and not l.startswith('//')]
x,sx=V.q8(H)
x=np.vstack([x,np.array(rd('xq'),np.uint8).view(np.int8)]).astype('f')
sx=np.append(sx,np.array(rd('sx'),np.uint32).view(np.float32))
gold=np.load('../05/head_reference.npz')
nv=151936
z=np.empty((len(x),nv),np.float32)
for a in range(0,nv,4096):
    b=min(nv,a+4096)
    w=Q.W['embed'][a:b].astype(np.float64)
    sc,ss,sh=A.hw_scales(w)
    t,r=A.quantise(w,sh)
    w8=16*t.astype('f')+r
    y=np.zeros((len(x),b-a),np.int64)
    for g in range(8):
        j=slice(128*g,128*g+128)
        y+=(x[:,j]@w8[:,j].T).astype(np.int64)*sc[:,g]
    assert abs(y).max()<2**35
    z[:,a:b]=V.final_scale(y,sx,ss)
    assert np.array_equal(y[-1],gold['y'][a:b])
    assert np.array_equal(z[-1,a:b].view('u4'),gold['z'][a:b].view('u4'))
print('head checked',round(time.time()-start,2))
with open('scores.csv','w') as f:
    out=csv.writer(f,lineterminator='\n')
    out.writerow('policy passage context target winner fpwin nll kl'.split())
    for a in range(0,N,8):
        P=Q.logsoftmax(fp[a:a+8].astype('d'))
        for k,p in enumerate(['FP','Head8',*pols[1:]]):
            i=(k-1)*N+a
            Z=P if k==0 else Q.logsoftmax(z[i:i+8].astype('d'))
            assert np.isfinite(Z).all()
            kl=(np.exp(P)*(P-Z)).sum(1)
            for j in range(8):
                u=a+j
                out.writerow([p,list(records)[u//len(pos)],pos[u%len(pos)]+1,targets[u],Z[j].argmax(),P[j].argmax(),-Z[j,targets[u]],kl[j]])
print('scores complete',round(time.time()-start,2))
