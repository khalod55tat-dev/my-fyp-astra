from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,ast,hashlib,subprocess,sys,os,json,itertools
def read(p):return json.loads(Path(p).read_text())
cases=read('../06/cases.json')|read('../06/full_cases.json')
head=read('../04/cases.json')['I8']
cases['I8']=dict(hash_trace=head['hash'],groups=head['groups'],bursts=head['bursts'],per_tile_slice=[head['per_slice_tile']]*149,policy='I8',entries=0,input=1024,rows=151936)
bg=read('bg.json')
maps=['RoBaRaCoCh','ChRaBaRoCo','MOP4CLXOR']
sim=Path('../../../../ram08').resolve()
M=maps[1]
small=[n for n in cases if n!='I8' and not n.startswith('full')]
policies={'open':(0,0),'c8':(8,0),'c12':(12,0),'c16':(16,0),'c20':(20,0),'c24':(24,0),'a96':(24,96),'a160':(24,160),'solo':(0,0)}
def run(t):
    variants={'g96':(16,-96),'g64':(16,-64),'c4':(4,0)}
    n,m,seed,d,l,j,mode,pace,policy=t
    c=cases[n];alone=policy=='solo'
    bound=20*max(map(sum,zip(*c['per_tile_slice'])))*4
    quota=bound//pace if mode=='fixed' else 0
    assert not alone or quota
    cap,cut=(policies|variants)[policy]
    env=dict(BS_COUNT=str(quota),BS_ALONE=str(int(alone)),BS_LIMIT=str(cap),BS_CUT=str(cut),BS_PACE=str(pace))
    p=Path('../04/inputs' if n=='I8' else '../06/traces')/(n+'.bursts')
    c=cases[n]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==c['hash_trace']
    env=dict(os.environ,**env,PYTHONPATH=str(sim/'python'),LD_LIBRARY_PATH=str(sim),BS_Q='1',BS_D=str(d),BS_L=str(l),BS_LAYOUT=str(j),BS_OFF="0",BS_M=str(maps.index(m)))
    env.pop('BS_BG',None)
    if seed:
        a=Path('inputs/bg'+str(seed))
        assert hashlib.sha256(a.read_bytes()).hexdigest()==bg[str(seed)]
        env['BS_BG']=str(a)
    proc=subprocess.run([sys.executable,'probe.py',str(p),m],capture_output=True,text=True,env=env,timeout=180)
    if proc.returncode:raise ValueError(t,proc.stderr[-1200:])
    lines=proc.stdout.splitlines()
    st=ast.literal_eval(next(x for x in lines if x.startswith(str(p))).split(' ',2)[2])
    keys='steps reduced fg bg used pending groups fg_last bg_last blocked refused drain_wait link_wait peak0 pe0 peak1 pe1 peak2 pe2 peak3 pe3 parity_wait fg_latency bg_latency checked mask moves'.split()
    def vals(k):return list(map(int,next(x for x in lines if x.startswith(k+' ')).split()[1:]))
    v=dict(zip(keys,vals('STREAM'),strict=True))
    q=dict(zip("bursts sum_delay p50 p95 p99 worst late peak_live watch throttled urgent".split(),vals("QOS"),strict=True))
    assert 4*q["bursts"]==v["bg"] and q["p50"]<=q["p95"]<=q["p99"]<=q["worst"]
    assert not cap or q["peak_live"]<=cap
    assert v['pending']==st['num_write_reqs']==0
    assert v['fg']==v['used']==(0 if alone else 4*c["bursts"]) and v["groups"]==(0 if alone else c["groups"])
    assert v['bg']==4*(quota or ((v["reduced"]+pace-1)//pace if seed else 0))
    assert v['fg']+v['bg']==v['checked']==st['num_read_reqs']==sum(st['row_'+i] for i in ('hits','misses','conflicts'))
    assert max(v['peak'+str(i)] for i in range(4))<=d
    assert v['steps']-1==st['cycles']>=max(v['reduced'],v['bg_last']) and v['reduced']>=v['fg_last']
    assert alone or v["reduced"]>=max(20*max(map(sum,zip(*c['per_tile_slice'])))*4,l*v['fg'])+259*5+260*5
    times=vals('TILES')
    assert alone or len(times)==len(c['per_tile_slice']) and times[-1]==v['reduced'] and all(y-x>=1300 for x,y in zip(times,times[1:]))
    return dict(case=n,mapping=m,seed=seed,depth=d,L=l,layout=j,traffic=mode,pace=pace,admit=policy,quota=quota,**q,**v,**st,tiles=' '.join(map(str,times)))
def write(f,rows):
    with open(f,'w') as file:
        w=csv.DictWriter(file,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def schedule(f,tasks,workers=7):
    with ThreadPoolExecutor(workers) as pool:
        rows=[]
        for r in pool.map(run,tasks):
            rows.append(r)
            if len(rows)%100==0:print(f,len(rows),flush=True)
        write(f,rows)
if __name__=='__main__':
    sim=Path(sys.argv[1]).resolve()
    def jobs():
        for n,s,mode in itertools.product(small,[31,97,531,597],['fixed','rate']):
            for p in policies:
                if p=='solo':
                    if mode=='fixed':yield n,M,s,4,0,2,mode,64,p
                else:
                    for l in [0,8]: yield n,M,s,4,l,2,mode,64,p
    if len(sys.argv)>2:schedule('test.csv',list(jobs())[:18])
    else:schedule('main.csv',list(jobs()))
