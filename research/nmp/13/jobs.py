"""Reuse archived per-transaction assertions unchanged. Add ordered bridge counters."""
import sys,types,csv,hashlib,json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.append('../12')
import kv_cost
def load(k):
    m=types.ModuleType(k)
    d='../12' if k=='pair' else '../11'
    s=Path(d+'/run.py').read_text()
    changes=[("read('bg.json')",f"read('{d}/bg.json')"),("Path('inputs/bg'",f"Path('{d}/inputs/bg'"),("'traces'",f"'{d}/traces'"),("=t\n    c=cases","=t[:-1]\n    b=t[-1]\n    c=cases"),
    ('env=dict(os.environ,','env=dict(os.environ,BRIDGE=str(int(b>0)),SLOTS13=str(b),'),
    ('    v=dict(zip(keys', '''    br=dict(zip(('peak_b','done_b','port_ticks'),vals('BRIDGE'),strict=True))
    assert br['peak_b']<=b and br['done_b']==(c['bursts'] if b else 0) and br['port_ticks']==80*br['done_b']
    v=dict(zip(keys'''),
    ('**q,**v,','bridge=b,**br,**q,**v,')]
    if k=='pair':changes.append(("Path('inputs'","Path('../12/inputs'"))
    else:changes.extend([("read('cases.json')","read('../11/cases.json')"),('cost=512*bs//mac+6*bs//8+24+16+16','import kv_cost; cost=kv_cost.cycles(16)')])
    for a,y in changes:
        assert s.count(a)==1,a
        s=s.replace(a,y)
    exec(compile(s,k,'exec'),m.__dict__)
    if k=='pair':m.cases.update(m.read('../09/manifest.json'))
    return m
p=load('pair');v=load('kv')
def job(n,seed,L,b,kind='pair',mode='rate',pace=64):
    return (n,p.M,seed,8,L,2,mode,pace,'open' if b else 'c12',*((2,32,3) if kind=='pair' else (128,2)),b)
def suite(b,links,ctx=(4096,),policy='N40'):
    for L in links:
        for name,c in p.cases.items():
            if name=='I8':
                for seed in (131,197):yield job(name,seed,L,b)
            elif c.get('source')==policy and c['index']==1:
                yield job(name,c['seed'],L,b)
        for n in ctx:
            for l in range(28):yield job(f'{l}_{n}_stride',41000+l,L,b,'kv')
def pilot():
    for b in [3,4,5,6,8]:
        for n in ['N40_1_13.o','N40_1_13.qkv','N40_1_13.gu','N40_1_13.down','13_4096_stride']:
            for seed in (31,97,731):
                for L in (0,8,4):
                    yield job(n,seed,L,b,'kv' if 'stride' in n else 'pair','fixed')
def full():
    yield from suite(0,[4,6,7])
    for b in (4,5,6):yield from suite(b,[8,0,4])
def run(t):
    return (v if 'stride' in t[0] else p).run(t)
def simulate(ts,file):
    assert len(ts)==len(set(ts))
    with ThreadPoolExecutor(6) as pool,open(file,'w') as f:
        cols=None
        for i,r in enumerate(pool.map(run,ts)):
            if not cols:
                cols=list(r)+['mac','compute_cycles'] if 'mac' not in r else list(r)
                writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n')
                writer.writeheader()
            writer.writerow(r)
            if i%50==0:print(file,i,len(ts),flush=True);f.flush()
def setup(root):
    p.sim=Path(root,'pair').resolve();v.sim=Path(root,'kv').resolve()
if __name__=='__main__':
    setup(sys.argv[1])
    for name in sys.argv[2:]:simulate(list(globals()[name]()),name+'.csv')
