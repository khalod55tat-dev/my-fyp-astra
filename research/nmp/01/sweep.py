"""Invoke from any directory with the patched simulator root as argument."""
import ast,csv,hashlib,itertools,os,subprocess,sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
maps=['RoBaRaCoCh','ChRaBaRoCo','MOP4CLXOR']
depths=[8,16,32,64,128,256]
intervals=[5,6,7,8,10,12,16,20,32]
def dump(name,rows):
    with open(here/name,'w') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def sweep():
    sim=Path(sys.argv[1]).resolve()
    rows=[]
    z=zipfile.ZipFile(here/'BitSieve_Ramulator.zip')
    for policy,m,d,i in itertools.product(['D4','N30'],maps,depths,intervals):
        name=policy+'.trace'
        b=(sim/name).read_bytes()
        assert b==z.read(name)
        n=len(b.splitlines())
        assert n==dict(D4=16640,N30=12544)[policy]
        env=dict(os.environ,PYTHONPATH=str(sim/'python'),LD_LIBRARY_PATH=str(sim),
                 BS_DEPTH=str(d),BS_INTERVAL=str(i))
        s=subprocess.run([sys.executable,str(here/'probe.py'),name,m],cwd=sim,env=env,
                         capture_output=True,text=True,check=True,timeout=20).stdout
        stats=ast.literal_eval(next(l for l in s.splitlines() if l.startswith(name)).split(' ',2)[2])
        end,last,count,pending,blocked,rejected,peak=map(int,next(l for l in s.splitlines()
                                                if l.startswith('FLOW ')).split()[1:])
        assert stats['cycles']==end-1>=last and peak<=d
        assert n==count==stats['num_read_reqs']==sum(stats['row_'+k] for k in ['hits','misses','conflicts'])
        assert pending==0 and end-1>=37+(n-1)*i
        rows.append(dict(policy=policy,mapping=m,depth=d,interval=i,**stats,
          last_callback=last,retired=count,pending=pending,blocked=blocked,rejected=rejected,
          peak=peak,sha256=hashlib.sha256(b).hexdigest()))
    dump('raw.csv',rows)
if __name__=='__main__': sweep()
