"""Time-major groups, then KV heads. Every 256 B of the Run 10 cache exactly once."""
from pathlib import Path
import sys,json
sys.path.append('../10')
import gen
def records(l,n,order):
    for b in range(n//256):
        for h in range(8):
            t=8*b+h
            for k in range(4):
                line=[]
                for r in range(2):
                    j=8*b+(k+4*r if order=='stride' else 2*k+r)
                    a=gen.address(l,j,h//2)
                    if h%2==0:line.append(a)
                    line.extend(a+256*(1+2*i+h%2) for i in range(32))
                for i,a in enumerate(line):
                    yield t,k,int(i==len(line)-1),a
def build():
    # Regenerate prior stimuli in scratch. Exclude generated inputs from the checkpoint.
    gen.generate()
    assert Path('bg.json').read_bytes()==Path('../10/bg.json').read_bytes()
    cases={}
    for l in range(28):
        for n in (512,4096):
            for order in ('stride','pair'):
                name=f'{l}_{n}_{order}'
                rows=list(records(l,n,order))
                start=gen.base(l)
                assert sorted(x[3] for x in rows)==list(range(start,start+n*2080,256))
                assert len({gen.phys(a) for t,k,e,a in rows})==len(rows)
                sizes=[[66-(t%2)*2]*4 for t in range(n//32)]
                assert sum(map(sum,sizes))==len(rows)
                raw=''.join('%d %d %d %d\n'%x for x in rows).encode()
                cases[name]=dict(layer=l,n=n,bs=256,groups=n//8,bursts=len(rows),
                    hash_trace=gen.save(Path('traces/'+name+'.bursts'),raw),per_tile_slice=sizes)
    Path('cases.json').write_text(json.dumps(cases,sort_keys=True)+'\n')
if __name__=='__main__':build()
