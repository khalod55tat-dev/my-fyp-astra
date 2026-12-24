"""Repeat two full traces and compare every controller counter and tile time."""
import run,csv,sys
from pathlib import Path
run.sim=Path(sys.argv[1]).resolve()
def check(row):
    task=(row['case'],row['mapping'],int(row['seed']),int(row['depth']),int(row['L']),1)
    v=run.run(task)
    assert {k:str(val) for k,val in v.items()}==row
    print(task,'matched')
a=[r for r in csv.DictReader(open('raw.csv')) if r['mapping']=='MOP4CLXOR' and r['seed']=='31' and r['depth']=='4']
assert len(a)==2
with run.ThreadPoolExecutor(2) as pool:list(pool.map(check,a))
