from pathlib import Path
import sys,subprocess,os,json,hashlib
import numpy as np
sys.path.append('../09')
import generate as g
import run
subprocess.run([sys.executable,'-B','../08/bg.py'],check=True)
assert run.read('bg.json')==run.read('../08/bg.json')
# Run 04 generates a head in inputs, and cases.json locally. Restore Run 08 BG31,97.
if not Path('inputs/I8.bursts').exists():
    for n in ('31','97'):Path('inputs/bg'+n).rename('keep'+n)
    subprocess.run([sys.executable,'-B','../04/generate.py'],check=True)
    assert run.read('cases.json')==run.read('../04/cases.json')
    for n in ('31','97'):Path('keep'+n).replace('inputs/bg'+n)
X=np.load('../09/plans.npz')
Path('traces').mkdir(exist_ok=True)
for name,c in run.read('../09/manifest.json').items():
    if c['source'] not in ('D4','N30','N40'):continue
    key=name.split('_',2)[2]
    b,d=g.trace(X[c['source']+'_'+key][c['index']],c,c['policy'])
    assert all(c[k]==v for k,v in d.items())
    Path('traces',name+'.bursts').write_bytes(b)
