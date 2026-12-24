"""Independent append microtrace. Verify final WR issues, not just accepted requests."""
from run import *
import gen
def store(t):
    l,n,bgcount=t
    seed=[31,97][l%2]
    z=Path('inputs/bg'+str(seed))
    assert hashlib.sha256(z.read_bytes()).hexdigest()==bg[str(seed)]
    other=[int(a)+offset for a in z.read_text().splitlines()[:bgcount] for offset in range(0,256,64)]
    addr=list(map(gen.phys,gen.stores(l,n)))
    assert not set(other)&set(addr) and len(set(addr))==36
    p=Path('traces',f'{l}_{n}_{bgcount}.store')
    p.write_text(''.join(f'LD {a}\n' for a in other)+''.join(f'ST {a}\n' for a in addr))
    env=dict(os.environ,KV_STORE='1',LD_LIBRARY_PATH=str(sim),PYTHONPATH=str(sim/'python'))
    env.pop('BS_L',None)
    s=subprocess.run([sys.executable,'probe.py',str(p),M],env=env,capture_output=True,text=True,check=True,timeout=60).stdout.splitlines()
    st=ast.literal_eval(next(x for x in s if x.startswith(str(p))).split(' ',2)[2])
    issued=[tuple(map(int,x.split()[1:])) for x in s if x.startswith('WRITE ')]
    assert sorted(a for a,c in issued)==sorted(addr)
    finish=max(c for a,c in issued)+12+4+18
    assert st['cycles']>=finish and st['num_write_reqs']==36 and st['num_read_reqs']==len(other)
    assert sum(st[k] for k in ('row_hits','row_misses','row_conflicts'))==36+len(other)
    return dict(layer=l,n=n,bgcount=bgcount,seed=seed,hash=hashlib.sha256(p.read_bytes()).hexdigest(),finish=finish,
        **st,issues=' '.join(f'{a}@{c}' for a,c in issued))
if __name__=='__main__':
    sim=Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(3) as pool:
        rows=list(pool.map(store,itertools.product(range(28),gen.contexts,[0,4])))
    write('append.csv',rows)
    print(len(rows),sum(r['num_write_reqs'] for r in rows),max(r['finish'] for r in rows))
