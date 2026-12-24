from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,ast,hashlib,subprocess,sys,os,json,itertools
def read(p):return json.loads(Path(p).read_text())
cases=read('../06/cases.json')|read('../06/full_cases.json')
head=read('../04/cases.json')['I8']
cases['I8']=dict(hash_trace=head['hash'],groups=head['groups'],bursts=head['bursts'],per_tile_slice=[head['per_slice_tile']]*149,policy='I8',entries=0,input=1024,rows=151936)
bg=read('bg.json')
maps=['RoBaRaCoCh','ChRaBaRoCo','MOP4CLXOR']
sim=Path('../../../../ram07').resolve()
def run(t):
    n,m,seed,d,l,j,o=t
    p=Path('../04/inputs' if n=='I8' else '../06/traces')/(n+'.bursts')
    c=cases[n]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==c['hash_trace']
    env=dict(os.environ,PYTHONPATH=str(sim/'python'),LD_LIBRARY_PATH=str(sim),BS_Q='1',BS_D=str(d),BS_L=str(l),BS_LAYOUT=str(j),BS_OFF=str(o),BS_M=str(maps.index(m)))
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
    assert v['pending']==st['num_write_reqs']==0
    assert v['fg']==v['used']==4*c['bursts'] and v['groups']==c['groups']
    assert v['bg']==(4*((v['reduced']+63)//64) if seed else 0)
    assert v['fg']+v['bg']==v['checked']==st['num_read_reqs']==sum(st['row_'+i] for i in ('hits','misses','conflicts'))
    assert max(v['peak'+str(i)] for i in range(4))<=d
    assert v['steps']-1==st['cycles']>=max(v['reduced'],v['bg_last']) and v['reduced']>=v['fg_last']
    assert v['reduced']>=max(20*max(map(sum,zip(*c['per_tile_slice'])))*4,l*v['fg'])+259*5+260*5
    times=vals('TILES')
    assert len(times)==len(c['per_tile_slice']) and times[-1]==v['reduced'] and all(y-x>=1300 for x,y in zip(times,times[1:]))
    return dict(case=n,mapping=m,seed=seed,depth=d,L=l,layout=j,offset=o,**v,**st,tiles=' '.join(map(str,times)))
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
    small=[n for n in cases if not n.startswith('full') and n!='I8']
    M=maps[1]
    if 'test' in sys.argv:
        schedule('test.csv',[('L13_o',m,31,4,0,j,0) for m,j in itertools.product(maps,[0,1,2,4])])
        quit()
    schedule('head.csv',[('I8',M,seed,d,l,j,0) for seed,d,l,j in itertools.product([131,197],[4,8],[0,8],[0,1,2])],5)
    schedule('kernel.csv',[(n,m,s,4,l,j,0) for n,m,s,l,j in itertools.product(small,maps,[0,31,97],[0,8],[0,1,2,4])])
    schedule('offset.csv',[(n,M,31,d,l,j,o) for n,d,l,j,o in itertools.product(small,[4,8],[0,8],[0,1,2],[4096,0x1234000,0xfffc000])])
    schedule('layers.csv',[(n,M,c['seed'],d,l,j,0) for n,c in cases.items() if n.startswith('full') for d,l,j in itertools.product([4,8],[0,8],[0,1,2])])
