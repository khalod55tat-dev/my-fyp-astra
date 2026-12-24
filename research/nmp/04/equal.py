import run,sys,itertools
from pathlib import Path
run.sim=Path(sys.argv[1]).resolve()
tasks=[('I8',m,seed,4,L,1) for m,seed in itertools.product(run.maps,[0,31,97]) for L in ([4,8] if seed==0 else [8])]
with run.ThreadPoolExecutor(5) as pool:
    rows=list(pool.map(run.run,tasks))
run.write('host4.csv',rows)
