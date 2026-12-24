from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
tasks=[(n,m,seed,d,l,1) for n,m,seed in itertools.product(cases,maps,[0,31,97]) for d,l in [(4,8),(8,4)]]
with ThreadPoolExecutor(5) as pool: rows=list(pool.map(run.run,tasks))
write('controls.csv',rows)
print('jobs',len(rows),'reads',sum(r['num_read_reqs'] for r in rows))
