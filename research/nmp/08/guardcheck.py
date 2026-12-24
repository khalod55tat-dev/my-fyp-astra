"""Check G96 with sustained traffic, then reuse same programming for all layers."""
from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
tasks=[(n,M,s,4,l,2,'rate',64,'g96') for n,s,l in itertools.product(small,[31,97,531,597],[0,8])]
tasks += [(n,M,c['seed'],8,l,2,'rate',64,'g96') for n,c in cases.items() if n.startswith('full') for l in [0,8]]
tasks += [('I8',M,s,8,l,2,'rate',64,'g96') for s,l in itertools.product([131,197],[0,8])]
schedule('guardcheck.csv',tasks,6)
