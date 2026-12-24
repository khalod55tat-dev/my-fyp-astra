"""Rerun a deterministic stratified subset on the sustained frontend."""
import run,sys,csv
from pathlib import Path
run.sim=Path(sys.argv[1]).resolve()
a=[r for r in csv.DictReader(open('raw.csv')) if r['case'] in ['19_D4_hot','31_N30_random','43_N30_hot'] and int(r['seed']) in (0,97)]
assert len(a)==54
def verify(r):
    got=run.run((r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L']),int(r['Q'])))
    assert {k:str(v) for k,v in got.items()}==r
with run.ThreadPoolExecutor(5) as pool: list(pool.map(verify,a))
print('54 matches')
