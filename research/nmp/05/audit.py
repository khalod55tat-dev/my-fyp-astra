"""Reconcile counts with actual golden plan entries, independently of the mask ledger."""
from trace import *
import csv
rows=list(csv.DictReader(open('tokens.csv')))
tt=dict(np.load('tiers.npz'))
n=0
for r in rows:
    i=int(r['idx']); data=0
    for name,x in tt.items():
        tiles={'o':1,'down':1,'qkv':4,'gu':6}[name.split('.')[1]]
        m=A.M1 if r['policy']=='N30' else A.M3
        t=x[i] if m==A.M1 else np.ones_like(x[i])
        d=len(t)
        lay=dict(d_in=d,n_tiles=tiles,n_groups=d//128,N0_base=0,N1_base=d*512*tiles,SC_base=d*1024*tiles)
        ent=A.plan(t,m)
        size=sum(16*nb for e in ent for _,nb in A.agu16(e,0,lay))
        data+=size*tiles
        n+=1
    assert data==int(r['selected_B'])
for k in ['31','97']:
    addr=list(map(int,Path('../03/traces/bg'+k).read_text().split()))
    assert min(addr)>2113536 and all(a%256==0 for a in addr) and len(addr)==16384
old=json.loads(next(Path('../../../sim').glob('*run9*/results.json')).read_text())
assert int(rows[7]['selected_B'])==round(old['E1']['nominal']['N3.0']['MB']*1e6)
print(n,'plans validated by tile symmetry, matching final calibration position',rows[7]['selected_B'])
