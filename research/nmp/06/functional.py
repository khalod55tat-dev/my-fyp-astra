"""Reconstruct a packed layer from streams under deliberately extreme interleaving."""
from pathlib import Path
import numpy as np,sys,json,hashlib
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
*_,lay,oldx,oldt,e,y,img=g.run8_case('real_L13_o_N35')
assert lay['N0_base']==0 and lay['SC_base']==2097152
X=np.load('../05/activations.npz')['13.o']
for name,c in (json.load(open('cases.json'))|json.load(open('full_cases.json'))).items():
    if name not in ['L13_o','full_13.o','D4_o']:continue
    x=X[c['index'] if c['index']>=0 else 19].astype(np.int64)
    mode=A.M3 if name=='D4_o' else A.M1
    t=A.front_end(x,*A.budgets(mode,4 if mode==A.M3 else 3,0 if mode==A.M3 else .05,len(x)),mode)['tiers']
    ref,info=A.run_matrix(img,lay,mode,t,x,want_trace=True)
    offset=c.get('base',0)
    reads=[list(map(int,l.split())) for l in Path('traces/'+name+'.bursts').read_text().splitlines()]
    result=np.full_like(img,0xA5)
    for k in [3,2,1,0]:
        stream=[a-offset for _,s,_,a in reads if s==k]
        golden=[a+i*16 for _,a,n,_ in info['trace']['axi'][k] for i in range(0,n,16)]
        assert stream==golden
        for a in stream:result[a:a+256]=img[a:a+256]
    got,_=A.run_matrix(result,lay,mode,t,x)
    assert np.array_equal(got,ref)
    print(name,len(reads),len(got),hashlib.sha256(got.tobytes()).hexdigest())
