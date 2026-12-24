"""Same competing burst count and client stream as 13/held, varied inter-arrival gap."""
from trial import *
import types
s=Path('jobs.py').read_text()
mark='    exec(compile(s,k,\'exec\'),m.__dict__)'
assert s.count(mark)==1
s=s.replace(mark,'''    if k=='pair':
        for a,z in [('quota=bound//pace','quota=bound//64'),('assert z["pairs"]','assert alone or z["pairs"]')]:
            assert s.count(a)==1
            s=s.replace(a,z)
    exec(compile(s,k,'exec'),m.__dict__)''')
m=types.ModuleType('isotest')
exec(compile(s,'test','exec'),m.__dict__)
m.setup(sys.argv[1])
cases=[]
for gap in (64,72,80,96,112,128,160,192):
    for i in range(6):
        for L in (-1,0,12):
            t=m.job(f'N40_{i}_13.o',797,max(0,L),3 if L>=0 else 0,'pair','fixed',gap)
            if L<0:t=(*t[:8],'solo',*t[9:])
            cases.append(t)
m.simulate(cases,here/'bank.csv')
