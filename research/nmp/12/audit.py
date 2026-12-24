import random,sys,kv,run,experiments,csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
for f,module,gen,sim in [('primary',run,experiments.primary,1),('stress',run,experiments.stress,1),('kv',kv.r,kv.jobs,2)]:
    module.sim=Path(sys.argv[sim]).resolve()
    jobs=list(gen())
    old=list(csv.DictReader(open(f+'.csv')))
    ids=random.Random(1236).sample(range(len(old)),12)
    if f=='primary':ids+=[0,677]
    with ThreadPoolExecutor(5) as pool:
        for i,row in zip(ids,pool.map(module.run,[jobs[i] for i in ids])):
            assert {k:str(v) for k,v in row.items()}==old[i]
    print(f,len(ids),'exact',ids)
