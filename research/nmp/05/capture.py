"""Recreate teacher-forced FP32 activations and full INT8 head validation."""
from pathlib import Path
import numpy as np, json, sys, hashlib
from tokenizers import Tokenizer
root=Path('../../..')
sys.path[:0]=[str(root/'model'),str(root/'model/golden')]
import qwen3np as Q, bitsieve_a3 as A, vu_a3 as V
src=Path(sys.argv[1])
def hashed(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rd(name):
    p=next(root.glob('sim/*run16*/vectors/tokA_head/'+name+'.hex'))
    return [int(l,16) for l in p.read_text().splitlines() if l and not l.startswith('//')]
sha={f:hashed(src/f) for f in ['model.safetensors','config.json','tokenizer.json']}
assert sha['model.safetensors']=='f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b'
tok=Tokenizer.from_file(str(src/'tokenizer.json'))
if hasattr(tok,"compile"):tok=tok.compile()
ref=json.loads(next(root.glob('sim/*run9*/capture_info.json')).read_text())
prompts=ref['prompts']+[
 'When the train arrived at the coast, the engineer opened her notebook and wrote down the temperature of each battery cell. By sunset she had collected enough readings to draw a chart and compare the five packs.',
 'في صباح يوم الجمعة ذهب خالد إلى المكتبة ليقرأ كتابا عن تصميم الحاسوب. وبعد ساعات من الدراسة عاد إلى المنزل وكتب ملاحظاته باللغة العربية حتى يتذكر الأفكار المهمة في اليوم التالي.',
 'def merge_intervals(items):\n    merged = []\n    for left, right in sorted(items):\n        if not merged or left > merged[-1][1]:\n            merged.append([left, right])\n        else:\n            merged[-1][1] = max(merged[-1][1], right)\n    return merged\n']
Q.load(str(src));assert Q.W['tied_equal']
acts={}; records=[]; hs=[]
for pi,p in enumerate(prompts):
    ids=np.array(tok.encode(p).ids)
    if pi<2:assert len(ids)==ref['n_tokens'][pi]
    k=4 if pi<2 else 12
    # Same last four teacher-forced positions as Run 9 for calibration.
    def lin(x,w,name):
        a=x[-k:].astype(np.float64)
        xi=np.clip(np.rint(a/(np.abs(a).max(1,keepdims=True)/127)),-127,127).astype(np.int8)
        acts.setdefault(name,[]).append(xi)
        return x@w
    hs.append(Q.hidden(ids[None],lin)[0,-k:])
    records.append(dict(index=pi,prompt=p,ids=ids.tolist(),start=len(ids)-k,count=k))
    print(pi,len(ids),len(acts),flush=True)
assert len(acts)==112
xsets={name:np.vstack(a) for name,a in acts.items()}
hidden=np.vstack(hs)
np.savez_compressed('activations.npz',**xsets,hidden=hidden)
Path('prompts.json').write_text(json.dumps(dict(sha=sha,records=records),indent=1,ensure_ascii=False)+'\n')
# Reconstruct the full INT8 head in RAM only. Check independent stored rows.
x,sx=V.q8(hidden)
x=np.vstack([x,np.array(rd('xq'),np.uint8).view(np.int8)]).astype(np.int64)
sx=np.append(sx.reshape(-1),np.array(rd('sx'),np.uint32).view(np.float32))
nv=151936
ids=np.array(rd('topk'))>>40
q=np.array(rd('q8rows'),np.uint8).view(np.int8).reshape(128,1024)
s=np.array(rd('s8rows')).reshape(128,8)
S=np.array(rd('Srows'),np.uint16).view(np.float16)
z=np.zeros((len(x),nv),np.float32)
y_saved=np.zeros(nv,np.int64)
for a in range(0,nv,4096):
    b=min(nv,a+4096); w=Q.W['embed'][a:b].astype(np.float64)
    sc,ss,sh=A.hw_scales(w);t,r=A.quantise(w,sh); w8=16*t.astype(np.int16)+r
    which=np.flatnonzero((ids>=a)&(ids<b));ix=ids[which]-a
    assert np.array_equal(w8[ix],q[which]) and np.array_equal(sc[ix],s[which]) and np.array_equal(ss[ix],S[which])
    y=np.zeros((len(x),b-a),np.int64)
    for g in range(8):
        col=slice(128*g,128*(g+1))
        # Each integer group dot has magnitude below 2**24. FP32 accumulates exactly.
        y+=(x[:,col].astype(np.float32)@w8[:,col].astype(np.float32).T).astype(np.int64)*sc[:,g]
    assert abs(y).max()<2**35
    y_saved[a:b]=y[-1]
    z[:,a:b]=V.final_scale(y,sx,ss)
assert np.array_equal(z[-1,ids].view(np.uint32),rd('z'))
assert np.array_equal(y_saved[ids],np.array(rd('y2'),np.uint64).view(np.int64))
np.savez_compressed('head_reference.npz',y=y_saved,z=z[-1])
fp=hidden@Q.W['embed'].T
logp=Q.logsoftmax(fp.astype(np.float64));logz=Q.logsoftmax(z[:-1].astype(np.float64))
kl=np.sum(np.exp(logp)*(logp-logz),axis=1)
result=dict(saved_winner=int(z[-1].argmax()),stored_two_pass=rd('token')[0],raw_winner=int(y_saved.argmax()),
    full_top128=np.argsort(-z[-1],kind='stable')[:128].tolist(),
    positions=[dict(fp=int(a),i8=int(b),kl=float(c)) for a,b,c in zip(fp.argmax(1),z[:-1].argmax(1),kl)])
Path('head.json').write_text(json.dumps(result,indent=1)+'\n')
print('heldout',np.mean(kl[8:]),int(sum(fp[8:].argmax(1)==z[8:-1].argmax(1))),'saved',result['saved_winner'])
