import sys,os,itertools,ast,subprocess,csv,json,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
fixed=None
bg_lines=8192
cases=json.loads(Path('cases.json').read_text())
maps=['RoBaRaCoCh','ChRaBaRoCo','MOP4CLXOR']
def run(task):
    name,m,seed,D,L,Q=task
    p=Path('traces/'+name+'.bursts')
    c=cases[name]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==c['hash_trace']
    e=dict(os.environ,PYTHONPATH=str(sim/'python'),LD_LIBRARY_PATH=str(sim),BS_Q=str(Q),BS_D=str(D),BS_L=str(L))
    e.pop('BS_BG',None)
    if seed: e['BS_BG']='../03/traces/bg'+str(seed)
    proc=subprocess.run([sys.executable,'probe.py',str(p),m],env=e,capture_output=True,text=True,timeout=120)
    if proc.returncode: raise ValueError((task,proc.stderr))
    lines=proc.stdout.splitlines()
    st=ast.literal_eval(next(l for l in lines if l.startswith(str(p))).split(' ',2)[2])
    names='steps reduced fg bg used pending groups fg_last bg_last blocked refused drain_wait link_wait peak0 pe0 peak1 pe1 peak2 pe2 peak3 pe3 parity_wait fg_latency bg_latency hits port_stalls'.split()
    v=dict(zip(names,map(int,next(l for l in lines if l.startswith('STREAM ')).split()[1:]),strict=True))
    assert v['pending']==st['num_write_reqs']==0
    assert v['hits']==4*c['hit_bursts']
    assert v['fg']+v['hits']==v['used']==4*c['bursts'] and v['groups']==c['groups']
    assert v['bg']==((bg_lines if fixed else 4*((v['reduced']+63)//64)) if seed else 0)
    assert v['fg']+v['bg']==st['num_read_reqs']==sum(st['row_'+i] for i in ('hits','misses','conflicts'))
    assert max(v['peak'+str(i)] for i in range(4))<=D
    assert v['steps']-1==st['cycles']>=max(v['reduced'],v['bg_last']) and v['reduced']>=v['fg_last']
    assert v['reduced']>=max(20*max(map(sum,zip(*c['per_tile_slice'])))*4,L*v['fg'])+259*5+260*5
    return dict(case=name,mapping=m,seed=seed,depth=D,L=L,Q=Q,**v,**st)
def write(file,rows):
    with open(file,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader(); w.writerows(rows)
if __name__=='__main__':
    sim=Path(sys.argv[1]).resolve()
    tasks=[(n,m,seed,d,l,1) for n,m,seed in itertools.product(cases,maps,[0,31,97]) for d,l in [(8,8),(4,0),(8,0)]]
    with ThreadPoolExecutor(5) as pool: rows=list(pool.map(run,tasks))
    write('raw.csv',rows)
    print('jobs',len(rows),'reads',sum(r['num_read_reqs'] for r in rows))
