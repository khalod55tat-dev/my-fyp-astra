"""Reproduce the first-line versus last-line control with the final software."""
from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
run.first=True
for f in ('sample','raw'):
    rows=[r for r in csv.DictReader(open(f+'.csv')) if r['mapping']==maps[2] and int(r['mode'])>=2]
    schedule([(r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L']),int(r['mode'])) for r in rows],f+'_first.csv')
