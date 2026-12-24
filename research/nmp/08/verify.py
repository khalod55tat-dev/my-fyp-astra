from ledger import *
import run
run.sim=Path(sys.argv[1]).resolve()
def check(r):
    got=run.run(key(r))
    assert got==r,key(r)
for f,step in [('main',41),('bank',23),('extra',25),('head',13),('layers',17),('guard',23),('fallback',17),('guardcheck',19)]:
    rows=data(f)[::step]
    with ThreadPoolExecutor(5) as pool:list(pool.map(check,rows))
    print(f,len(rows),'exact',flush=True)
