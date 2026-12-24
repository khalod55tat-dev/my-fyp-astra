"""Causal lower bound on kth largest observed pair with k disjoint stripes."""
from heapq import nlargest,heappush,heapreplace
import numpy as np

def stripe(key,k,bits):
    assert bits in (32,36) and len(key)%16==0 and k>0
    winners=[-1]*k
    bound=-1
    recv=[]; tiles=[]; host=[]; full=[]
    def insert(heap,v):
        if len(heap)<k: heappush(heap,v)
        elif v>heap[0]: heapreplace(heap,v)
        else: return 0
        return 1
    for base in range(0,len(key),1024):
        vals=key[base:base+1024]
        hits=[]; full_updates=0; host_updates=0
        for i,x in enumerate(vals,base):
            assert 0<=int(x)<(1<<bits)
            v=(int(x)<<18)|(262143-i)
            full_updates+=insert(full,v)
            winners[i%k]=max(winners[i%k],v)
            if v>bound: hits.append((i,int(x)))
        # Fixed 64 B header for every nonempty tile. For dense, order implies IDs.
        dense=64*len(hits)>=bits*len(vals)
        if dense:
            raw=sum(int(v)<<(j*bits) for j,v in enumerate(vals)).to_bytes(bits*len(vals)//8,'little')
            word=int.from_bytes(raw,'little')
            decoded=[(base+j,(word>>(j*bits))%(1<<bits)) for j in range(len(vals))]
        else:
            raw=b''.join(((i<<40)|x).to_bytes(8,'little') for i,x in hits)
            decoded=[(v>>40,v%(1<<40)) for v in np.frombuffer(raw,dtype='<u8').tolist()]
        for i,x in decoded:
            v=(x<<18)|(262143-i)
            host_updates+=insert(host,v);recv.append(v)
        assert sorted(host)==sorted(full)
        prev=bound; bound=min(winners)
        assert bound>=prev and (len(full)<k or bound<=full[0])
        tiles.append(dict(valid=len(vals),hits=len(hits),dense=bool(dense),sent=len(decoded),
          frames=(1+(len(raw)+63)//64 if raw else 0),full_updates=full_updates,host_updates=host_updates))
    ids=[262143-(v&262143) for v in nlargest(k,recv)]
    assert ids==np.lexsort((np.arange(len(key)),-key.astype(np.float64)))[:k].tolist()
    return dict(k=k,bits=bits,rows=len(key),top=ids[0],filtered_B=sum(t['frames']*64 for t in tiles),
        sent=sum(t['sent'] for t in tiles),dense_tiles=sum(t['dense'] for t in tiles),tiles=tiles)
