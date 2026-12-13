"""Traffic only, per 1024-row tile. Run 19 uses one activation sample per group."""
from pathlib import Path
import json,sys,csv
import numpy as np
sys.path.insert(0,str(next(Path('sim').glob('*run20_*'))))
import gen_vectors as g
A=g.A
p=Path(g.R19)
words=np.array(g.rd(p/'x.hex'),dtype='<u4').view(np.int8)
rows=[]
for c,w in zip(json.loads((p/'cases.json').read_text()),g.rd(p/'cases.hex'),strict=True):
    start=(w>>64)&0xffffffff
    x=words[4*start:4*start+c['d_in']]
    orig=A.front_end(x,c['N_hi'],c['N_any'],c['mode'])['tiers']
    mask=np.where(x==0,0,orig) if c['mode']!=A.M3 else orig
    assert np.array_equal(orig*x.astype(int),mask*x.astype(int))
    def cost(t):
        entries=A.plan(t,c['mode'])
        return sum(1024 if e[0]==A.REG_SC else 512*e[2] for e in entries),len(entries)
    b,e=cost(orig); m,f=cost(mask)
    assert 0<=m<=b
    rows.append([c['name'],len(x),int((x==0).sum()),b,m,e,f])
with open('sim/astra/results/zero_by_vector.csv','w',newline='') as fp:
    csv.writer(fp,lineterminator='\n').writerows([['name','d','zero_x','strict_bytes','elided_bytes','strict_entries','elided_entries']]+rows)
for mode in ['N3.0','N3.5','S2.5','D4']:
    group=[v for v in rows if v[0].endswith(mode)]
    b,m,e,f=np.asarray([v[3:] for v in group]).sum(0)
    print(mode,len(group),'snapshots',sum(v[3]>v[4] for v in group),'improved',
          b,m,'bytes',round(100*(1-m/b),3),'% saved',e,f,'entries')
