import run,sys,itertools
from pathlib import Path
run.sim=Path(sys.argv[1]).resolve()
tasks=list(itertools.product(['L0_qkv_N3.0'],run.maps,[7,31,97],[4],[0,8],[1]))
rows=[]
for folder in ('narrow','traces'):
    run.fixed=folder
    with run.ThreadPoolExecutor(5) as pool:
        for row in pool.map(run.run,tasks): rows.append(dict(region=folder,**row))
run.write('fixed.csv',rows)
