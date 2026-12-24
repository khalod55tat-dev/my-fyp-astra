"""Can streaming provisional rows erase the fast-link loss? No feedback into DDR.
Use only cases with no stalls into the reducer. An overflow rejects this design point.
"""
from trial import *
import random
def send(fin,L,stall=0,test=False):
    # Four rows per 5 ticks. Last value may arrive at the tile finish itself.
    t=wire=bits=peak=frames=buf=0
    rng=random.Random(1401)
    raw=[];out=bytearray()
    for stop in fin:
        start=stop-255*5
        assert start>=t and start%5==0
        for t in range(start,stop+1,5):
            if test:
                vals=[rng.randrange(-(1<<35),1<<35) for _ in range(4)]
                raw.extend(vals)
                buf|=sum((v%2**36)<<(i*36) for i,v in enumerate(vals))<<bits
            bits+=144;peak=max(peak,bits)
            if bits>1024:return None
            if bits>=512:
                tx=max(t+1,wire,start+stall)
                if tx<t+6:
                    if test:
                        out.extend((buf%2**512).to_bytes(64,'little'));buf>>=512
                    bits-=512;frames+=1;wire=tx+L
        if bits:return None
    assert frames==72*len(fin)
    if test:
        for i in range(0,len(raw),2):
            v=int.from_bytes(out[9*i//2:9*i//2+9],'little')
            assert v==raw[i]%2**36+((raw[i+1]%2**36)<<36)
    return wire-fin[-1],peak
a=l.sub(l.read('../14/rate'),L=0)
o=[]
for L in range(12,7,-1):
    r,=l.sub(l.read('../14/comparison'),mode='rate',L=L)
    saved=old=peak=0
    for x in a:
        if l.classify(x)!='projection':continue
        t=list(map(int,str(x['tiles']).split()))
        ans=send(t,L,test=L==12)
        assert ans
        d,p=ans;peak=max(peak,p)
        pack=l.cmd(x,L)['packing'];old+=pack;saved+=pack-d
    adjusted=r['near']-saved/1.2e6
    assert send([1300],L,40)==None
    o.append(dict(L=L,old_ticks=old,recovered_ticks=saved,peak_bits=peak,adjusted_ms=adjusted,speed=r['host']/adjusted,zero_pack_ms=r['near']-old/1.2e6))
l.dump('../14/retire',o)
