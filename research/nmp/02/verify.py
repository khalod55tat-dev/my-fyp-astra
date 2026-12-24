"""Repeat credit and placement counterexamples and verify all raw counters."""
from pathlib import Path
import csv,sys
import run
run.sim=Path(sys.argv[1]).resolve()
raw=list(csv.DictReader(open('raw.csv')))
subset=[r for r in raw if r['case'] in ('L0_qkv_N30','L27_down_D4') and int(r['seed']) in (0,7)
        and int(r['depth']) in (4,8) and int(r['L']) in (0,8)]
assert len(subset)==48
def check(r):
    got=run.run((r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L'])))
    assert {k:str(v) for k,v in got.items()}==r
with run.ThreadPoolExecutor(5) as pool:
    list(pool.map(check,subset))
print('48 repeats matched all counters')
