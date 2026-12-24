from confirm import *
from concurrent.futures import ThreadPoolExecutor
import random
if len(sys.argv)>1:run.sim=run.Path(sys.argv[1]).resolve()
allrows=[]
for f,gen in [('primary',suite.primary),('stress',suite.stress),('confirm',jobs)]:
    ts=list(gen())
    a=verify(f,ts)
    allrows+=a
    ix=random.Random(119).sample(range(len(ts)),12)
    if len(sys.argv)>1:
        with ThreadPoolExecutor(6) as pool:
            for i,r in zip(ix,pool.map(run.run,[ts[i] for i in ix])):
                assert all(a[i][k]==v for k,v in r.items())
        print(f,'exact',ix)
print('jobs fg bg reads writes',len(allrows),*[total(allrows,k) for k in ['fg','bg','checked','num_write_reqs']])
