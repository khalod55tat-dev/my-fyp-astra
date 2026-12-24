"""Projection result packing, overlapping retirements and mode changes in software."""
import csv,random
from pathlib import Path
from collections import deque
from itertools import chain
import sys
sys.path.append("../09")
import run
from ledger import data,get,write
MASK=(1<<36)-1
def pack(vals):
    return sum((a&MASK)<<(36*i) for i,a in enumerate(vals))
def emit(rows,seed,blocked):
    r=random.Random(seed)
    y=[-2**35,2**35-1,-5965714,0]+[r.randrange(-2**35,2**35) for _ in range(rows-4)]
    # Read four 36-bit words per accelerator cycle from staging. Ready before launch.
    n=0;bits=0;buf=0;t=0;stall=0;peak=0;out=bytearray();held=None
    while n<rows or bits:
        if t>=100000:raise RuntimeError('no progress')
        if bits>=512:
            frame=buf&((1<<512)-1)
            if held is not None:assert held==frame
            if t<blocked or (seed and r.random()<.5):
                held=frame;stall+=1
            else:
                out+=frame.to_bytes(64,'little');bits-=512;buf>>=512;held=None
        if n<rows and bits+144<=1024:
            buf|=pack(y[n:n+4])<<bits;bits+=144;n+=4
        peak=max(peak,bits)
        t+=1
    assert len(out)*8==36*rows
    for i in range(0,rows,128):
        z=int.from_bytes(out[i//128*576:(i//128+1)*576],'little')
        rec=[(((z>>(36*j))&MASK)^2**35)-2**35 for j in range(128)]
        assert rec==y[i:i+128]
    return dict(rows=rows,seed=seed,blocked=blocked,cycles=t,stall=stall,peak_bits=peak,frames=len(out)//64)
def pack_link(rows,rate,blocked):
    # Serializer takes 8 ticks or 4 ticks per frame, producer 4 words per 5 ticks.
    n=0;bits=0;t=0;wire=0;peak=0;stalls=0
    while n<rows or bits:
        if t>=wire and t>=blocked and bits>=512:
            bits-=512;wire=t+rate
        if n<rows and t%5==0:
            if bits+144<=1024:bits+=144;n+=4
            else:stalls+=1
        peak=max(peak,bits)
        t+=1
    return dict(rows=rows,rate=rate,blocked=blocked,finish=wire,wire_only=rows*36//512*rate,stalled=stalls,peak=peak)
def ctrl(seed,fault):
    # Abstract completion queues. Epoch advances only after all owners retire.
    r=random.Random(seed)
    q=[];epoch=0;clock=0;wait=0;discard=0;count=0
    for cmd,mode in enumerate(['P','A','P','P','P']*28+['H']):
        if cmd and mode!=last:
            assert not q
            assert epoch<65535
            epoch+=1;clock+=16
        last=mode
        n=r.randrange(1,13)
        q=[(clock+r.randint(1,400),epoch,j) for j in range(n)]
        err=False
        if fault and cmd==70:q[0]=(clock+2,epoch,0)
        while q:
            assert all(ep==epoch for t,ep,j in q)
            for t,ep,j in q.copy():
                if t<=clock:
                    q.remove((t,ep,j))
                    if cmd==70 and fault and j==0:err=True
            clock+=1
        if err:discard+=1
        else:
            # Backpressured commit. Synthetic drain events, not included in service times.
            while r.randrange(4)!=0:wait+=1;clock+=1
            count+=1
    assert epoch==57 and discard==int(fault) and count+discard==141
    return clock,wait
if __name__=='__main__':
    jobs=[emit(n,s,d) for n in [1024,4096,6144] for s in range(16) for d in [0,128,2048]]
    write('pack.csv',jobs)
    tests=[pack_link(n,l,d) for n in [1024,4096,6144] for l in [8,4] for d in [0,128,2048]]
    write('link.csv',tests)
    print('pack tests and max bits',len(jobs),max(r['peak_bits'] for r in jobs))
    trials=[ctrl(i,f) for i in range(64) for f in [False,True]]
    print('command sequences / commands / fault drains',len(trials),141*len(trials),64)
    a=get(data('primary'),slots=2,case='I8')
    for row in a:
        t=list(map(int,row['tiles'].split()))
        # Last winner captured after reduction. Two alternating row-scale buffers.
        assert min(v-u for u,v in zip(t,t[1:]))>5*1032
    print('min head tile finish gap ticks',min(v-u for r in a for t in [list(map(int,r['tiles'].split()))] for u,v in zip(t,t[1:])))
    for n in [16,128,512,3076,4096]:
        print('switch cycles, total us, marginal attention saving us',n,n*57/240,28.34-n*56/240)
