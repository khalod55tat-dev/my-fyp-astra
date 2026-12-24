import sys, subprocess, concurrent.futures as cf
from pathlib import Path
work=Path(sys.argv[1]).resolve()
cases=sorted((work/'vectors').iterdir())
assert len(cases)==19
def run(job):
    p,d,s=job
    r=subprocess.run([str(work/f'build{d}/Vbs_core'),str(p),str(s),str(d)],capture_output=True,text=True,timeout=120)
    if r.returncode or not r.stdout.strip().endswith('PASS'): raise RuntimeError((job,r.stdout,r.stderr))
    return p.name+','+r.stdout.strip()
jobs=[(p,d,s) for p in cases for d in (8,16) for s in (1,2,3,7)]
print('case,seed,out,rows,cycles,requests,bytes,peak_per_port,status')
with cf.ThreadPoolExecutor(5) as ex:
    for row in ex.map(run,jobs): print(row,flush=True)
