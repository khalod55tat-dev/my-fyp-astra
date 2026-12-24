from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
bg.update(read('stream.json'))
def verify(r):
    t=(r['case'],r['mapping'],*(int(r[k]) for k in ['seed','depth','L','layout','offset']))
    g=run.run(t)
    assert {k:str(v) for k,v in g.items()}==r,t
for f,step in [('kernel',23),('offset',29),('layers',31),('stream',13),('fast',7),('head',11),('adversary',13),('cross',9)]:
    r=list(csv.DictReader(open(f+'.csv')))[::step]
    with ThreadPoolExecutor(5) as pool:list(pool.map(verify,r))
    print(f,len(r),'exact')
