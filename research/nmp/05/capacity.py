"""Streaming immutable 512 B records. No intra-token duplicate addresses."""
from trace import A,tiers,pin
import numpy as np, json,csv
from pathlib import Path
def write(p,rows):
    with open(p,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
X=np.load('activations.npz'); sets=json.load(open('prompts.json'))['records']
ops={'qkv':4,'o':1,'gu':6,'down':1}
tier={}; tx=[]; stats=[]; masks=json.load(open('mask.json'))
for l in range(28):
    for op,nt in ops.items():
        name=f'{l}.{op}'
        x=X[name]; n,d=x.shape
        t=np.stack([tiers(a) for a in x]);tier[name]=t
        assert n==44 and t.max()==2
        groups=(t.reshape(n,-1,128)>0).any(-1)
        # Flatten as one 512-byte record per column per output tile.
        for label,mask,reps in [('base',t>0,nt),('refine',t==2,nt),('scale',groups,2*nt)]:
            sel=mask.sum(1)
            tx.append((name,label,mask,reps))
            stats.append(dict(matrix=name,region=label,records_per_column=reps,
                mean_requested_B=sel[8:].mean()*reps*512,train_always=int(mask[:8].all(0).sum()),
                test_always=int(mask[8:].all(0).sum()),test_ever=int(mask[8:].any(0).sum())))
write('regions.csv',stats)
np.savez_compressed('tiers.npz',**tier)
tokens=[]
for policy in ['N30','D4']:
    # One record per tile/base column or refinement. Scale records always
    # correspond to disjoint group halves. Loading candidates is bypassable.
    regions=tx if policy=='N30' else [(k,l,np.ones_like(b),r) for k,l,b,r in tx if l!='refine']
    total=sum(b.sum(1)*r for k,l,b,r in regions)
    size_by_mat=np.array([sum(b.sum(1)*r for k,l,b,r in regions if k==name) for name in tier])
    min_gap=(size_by_mat.min(1).sum()-size_by_mat.min(1).max())*512
    # At least this many distinct bytes from the other 111 matrices intervene
    # on any reuse. A head or KV pressure would only increase this distance.
    assert min_gap>128*1024**2
    data=np.concatenate([np.repeat(b,r,axis=1) for k,l,b,r in regions],axis=1)
    scale=np.concatenate([np.full(b.shape[1]*r,l=='scale') for k,l,b,r in regions])
    assert np.array_equal(data.sum(1),total)
    for rec in sets:
        j=sum(r['count'] for r in sets[:rec['index']])
        for i in range(j,j+rec['count']):
            overlap=int((data[i]&data[i-1]).sum()) if i>j else 0
            tokens.append(dict(policy=policy,seq=rec['index'],pos=rec['start']+i-j,idx=i,
                selected_B=int(total[i]*512),prior_intersection_B=overlap*512,min_lru_gap_B=int(min_gap),
                scales_B=int(data[i,scale].sum()*512)))
    if policy=='N30':
        old=json.loads(next(Path('../../../sim').glob('*run9*/results.json')).read_text())
        print('archived training MB',old['E1']['nominal']['N3.0']['MB'],'recaptured MB',total[:8].mean()*512/1e6)
        rows=[]
    print(policy,'mean B',total[8:].mean()*512,'min LRU gap',min_gap)
    freq=data[:8].sum(0,dtype=np.int16)
    rnd=np.random.default_rng(55).permutation(data.shape[1])
    # Static frequency, scale-first, and random layouts. Stable ties by address.
    orders={'train':np.argsort(-freq,kind='stable'),
        'scales_first':np.lexsort((np.arange(len(freq)),-freq,~scale)),
        'random':rnd}
    for kb in [64,256,1024,4096,16384,65536,131072]:
        C=kb*1024; slots=C//520
        for method,order in orders.items():
            active=order[:slots]; a=data[8:,active].reshape(3,12,-1)
            # Prompt-local reset. Valid stays set until the next prompt.
            for pi,b in enumerate(a):
                hit=int(b.sum()-b.any(0).sum())*512
                warm=int(b.sum())*512
                fills=int(b.any(0).sum())*512
                need=int(total[8+pi*12:20+pi*12].sum()*512)
                rows.append(dict(policy=policy,prompt=pi+2,KiB=kb,method=method,slots=slots,
                    scale_slots=int(scale[active].sum()),traffic_B=need,avoided_B=hit,
                    cold_fraction=hit/need,warm_fraction=warm/need,fill_B=fills,
                    max_cold_fraction=11*slots*512/need,host_link_avoided_B=hit,nmp_link_avoided_B=0))
write('tokens.csv',tokens);write('capacity.csv',rows)
# Special-case small pinned table in L13.o. Count chronological compulsory fills.
rows=[]
for pi in range(3):
    start=8+pi*12
    t=tier['13.o'][start:start+12]
    for k,indices in masks.items():
        valid=np.zeros(2048,bool)
        for i,x in enumerate(t):
            picked=np.zeros(2048,bool);picked[indices]=True
            need=(x>0)&picked;hits=valid&need
            valid|=need
            rows.append(dict(seq=pi+2,step=i,mask=k,base_hits=int(hits.sum()),warm_hits=int(need.sum()),
                filled=int(valid.sum()),saved_B=int(hits.sum())*512))
write('warmup.csv',rows)
