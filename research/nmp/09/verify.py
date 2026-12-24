from ledger import *
import run
run.sim=Path(sys.argv[1]).resolve()
cases.update(read('manifest.json'))
def check(r):
    assert run.run(key(r))==r,key(r)
for f,stride in [('dense',17),('raw',23),('kernels',13)]:
    rows=data(f)[::stride]
    with ThreadPoolExecutor(5) as pool:list(pool.map(check,rows))
    print(f,len(rows),'exact',flush=True)
