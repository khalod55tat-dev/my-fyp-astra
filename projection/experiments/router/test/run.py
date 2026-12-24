import subprocess as sp,sys,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def run(task):
    i,p,s=task
    d={'d8':8,'d32':32}.get(i,16)
    r=sp.check_output(['work/'+i+'-obj/Vbs_core',p,str(s),str(d)],text=True).strip()
    assert r.endswith(',PASS')
    return p.name+','+r
with ThreadPoolExecutor(4) as pool:
    for i in sys.argv[1:]:
        with open('out/evidence/'+i+'.csv','w') as f:
            print('case,seed,depth,rows,cycles,ar,bytes,peak,ar_wait,r_wait,pending_idle,sb_wait,'+','.join('stat'+str(j) for j in range(12))+',full,notdue,simul,first,last,conflicts,scan,window,grants,early,status',file=f)
            for line in pool.map(run,[(i,p,s) for p in sorted(Path('cases').iterdir()) for s in [1,2,3,7]]):
                print(line,file=f,flush=True)
