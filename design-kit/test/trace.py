"""Usage: python trace.py /path/to/my-fyp /path/to/research/nmp/09 > trace.csv"""
import csv,sys,json
from pathlib import Path
import numpy as np
from bs_profile import select
src,data=map(Path,sys.argv[1:])
sys.path.insert(0,str(src/'model/golden'))
import bitsieve_a3 as A
X=np.load(data/'plans.npz')
labels=list(json.loads((data/'ids.json').read_text()))
writer=csv.writer(sys.stdout)
writer.writerow(['sample','layer','op','policy','cols','nnz','tiles','bytes','capped_bytes','words','capped_words'])
for i,label in enumerate(labels):
    for l in range(28):
        for op,nt in [('qkv',4),('o',1),('gu',6),('down',1)]:
            for policy in ('D4','N30','N40'):
                x=X[f'{policy}_{l}.{op}'][i]
                m,h,n,t=select(A,x,policy)
                c=select(A,x,policy,True)[3] if m!=3 else t
                if m!=3: np.testing.assert_array_equal(c,np.where(x==0,0,t))
                def metrics(a):
                    e=A.plan(a,m)
                    assert len(e)<=4128
                    return nt*(512*int(a.sum())+1024*len(A.units(e))),len(e)
                b,w=metrics(t); bc,wc=metrics(c)
                assert bc<=b
                writer.writerow([label,l,op,policy,len(x),np.count_nonzero(x),nt,b,bc,w,wc])
