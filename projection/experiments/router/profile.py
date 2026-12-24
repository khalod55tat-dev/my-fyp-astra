import subprocess as sp,sys,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
def run(task):
    i,p,s=task
    d={'d8':8,'d32':32}.get(i,16)
    r=sp.check_output([''+i+'-obj/Vbs_core',p,str(s),str(d)],text=True).strip()
    assert r.endswith(',PASS')
    return p.name+','+r
with ThreadPoolExecutor(4) as pool:
    for i in ['base','new']:
        with open(''+i+'.csv','w') as f:
            print('case,seed,depth,rows,cycles,ar,bytes,peak,ar_wait,r_wait,pending_idle,sb_wait,'+','.join('stat'+str(j) for j in range(12))+',full,notdue,simul,first,last,conflicts,scan,window,grants,early,status',file=f)
            for line in pool.map(run,[(i,p,s) for p in sorted(Path('cases').iterdir()) for s in [1,2,3,7]]):
                print(line,file=f,flush=True)
assert Path('base.csv').read_bytes()==Path('new.csv').read_bytes()
a=list(csv.DictReader(open('new.csv')))
assert len(a)==76
for k in 'cycles rows ar bytes ar_wait r_wait pending_idle sb_wait stat7 full notdue simul conflicts scan window grants early'.split():
 print(k,sum(int(x[k]) for x in a))
print('PASS all fields identical in 76 pairs')
