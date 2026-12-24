import sys,os,itertools,ast,subprocess,csv,json,hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
fixed=None
first=False
bg_lines=8192
cases=json.loads(Path('cases.json').read_text())
maps=['RoBaRaCoCh','ChRaBaRoCo','MOP4CLXOR']
def run(task):
    name,m,seed,D,L,Q=task
    p=Path('traces/'+name+'.bursts')
    c=cases[name]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==c['hash_trace']
    e=dict(os.environ,PYTHONPATH=str(sim/'python'),LD_LIBRARY_PATH=str(sim),BS_Q="1",BS_POLICY=str(Q),BS_MAP=str(maps.index(m)),BS_D=str(D),BS_L=str(L))
    e.pop('BS_BG',None)
    e.pop("BS_FIRST",None)
    if first: e["BS_FIRST"]="1"
    if seed: e['BS_BG']=(fixed or '../03/traces')+'/bg'+str(seed)
    if seed>=31000:
        e['BS_BG']='interference/bg'+str(seed)
        assert hashlib.sha256(Path(e['BS_BG']).read_bytes()).hexdigest()==c['bg_hash']
    proc=subprocess.run([sys.executable,'probe.py',str(p),m],env=e,capture_output=True,text=True,timeout=60)
    if proc.returncode: raise ValueError((task,proc.stderr))
    lines=proc.stdout.splitlines()
    st=ast.literal_eval(next(l for l in lines if l.startswith(str(p))).split(' ',2)[2])
    names='steps reduced fg bg used pending groups fg_last bg_last blocked refused drain_wait link_wait peak0 pe0 peak1 pe1 peak2 pe2 peak3 pe3 parity_wait fg_latency bg_latency choices deviated forced max_age bubbles mapped predicted fg_max bg_max'.split()
    v=dict(zip(names,map(int,next(l for l in lines if l.startswith('STREAM ')).split()[1:]),strict=True))
    assert v["mapped"]==st["num_read_reqs"] and v["choices"]==c["bursts"] and v["max_age"]<=10
    assert Q or v["deviated"]==0
    assert v['pending']==st['num_write_reqs']==0
    assert v['fg']==v['used']==4*c['bursts'] and v['groups']==c['groups']
    assert v['bg']==((bg_lines if fixed else 4*((v['reduced']+63)//64)) if seed else 0)
    assert v['fg']+v['bg']==st['num_read_reqs']==sum(st['row_'+i] for i in ('hits','misses','conflicts'))
    assert max(v['peak'+str(i)] for i in range(4))<=D
    assert v['steps']-1==st['cycles']>=max(v['reduced'],v['bg_last']) and v['reduced']>=v['fg_last']
    assert v['reduced']>=max(20*max(map(sum,zip(*c['per_tile_slice'])))*4,L*v['fg'])+259*5+260*5
    return dict(case=name,mapping=m,seed=seed,depth=D,L=L,mode=Q,**v,**st)
def write(file,rows):
    with open(file,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def cost(r):
    c=cases[r['case']]
    dense=c['policy']=='D4'
    plan=0 if dense else (c['entries']+15)//16
    setup=0 if dense else c['input']//2+8+c['entries']
    control=2+(plan if r['L'] else c['input']//64+c['rows']*36//512)
    return r['reduced']+240+setup*5+control*(r["L"] or 8)
def schedule(tasks,file):
    with ThreadPoolExecutor(7) as pool:
        rows=list(pool.map(run,tasks))
    write(file,rows)
    return rows
if __name__=='__main__':
    sim=Path(sys.argv[1]).resolve()
    tasks=[(n,m,seed,d,l,q) for n,m,seed,d,l,q in itertools.product(cases,maps,[0,31,97],[4,8],[0,8],[0,1,2])]
    if len(sys.argv)>2 and sys.argv[2]=='sample':
        tasks=[('L13_o',m,31,8,0,q) for m,q in itertools.product(maps,range(4))]
        schedule(tasks,'sample.csv')
    else:schedule(tasks,'raw.csv')
