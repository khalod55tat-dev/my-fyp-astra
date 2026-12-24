import run,sys,itertools
from pathlib import Path
run.sim=Path(sys.argv[1]).resolve()
# Factor the selection penalty separately from the base scheduler.
jobs=[(n,m,31,8,l,q) for n,m in itertools.product(run.cases,run.maps)
      for l,q in [(0,3),(8,3),(4,0),(4,2)]]
run.schedule(jobs,'stress.csv')
