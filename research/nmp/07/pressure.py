"""Lockstep slice windows are an address diagnostic, independent of issue timing."""
from run import *
import numpy as np
rows=[]
for n in ['I8','D4_qkv','L13_qkv','L21_qkv','L27_qkv','D4_o','L13_o']:
    a=np.loadtxt('../04/inputs/I8.bursts' if n=='I8' else '../06/traces/'+n+'.bursts',dtype=np.int64)
    # Slice-local windows, dropping an incomplete tail at each tile.
    for w in [4,8]:
        pos=[]
        for tile in range(int(a[-1,0])+1):
            t=a[a[:,0]==tile]
            lanes=[t[t[:,1]==k,3] for k in range(4)]
            size=min(map(len,lanes))//w*w
            pos.append(np.stack([x[:size].reshape(-1,w) for x in lanes],axis=1).reshape(-1,4*w))
        z=np.concatenate(pos)
        for j in [0,1,2]:
            p=z>>13; r=p>>4; b=p&15
            if j==0:b=z>>28;r=p&32767
            if j==2:b^=r&15
            def distinct(x):return (np.diff(np.sort(x,axis=1),axis=1)!=0).sum(1)+1
            banks=distinct(b); addresses=distinct(16*r+b)
            rows.append(dict(case=n,credits=w,layout=j,windows=len(z),coverage=z.size/len(a),banks=banks.mean(),rows=addresses.mean(),excess=(addresses-banks).mean()))
write('pressure.csv',rows)
