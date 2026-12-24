"""Exploratory follow-up. Do not retune the main c16 decision."""
from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
if sys.argv[2]=='guard':
    schedule('guard.csv',[(n,M,s,4,l,2,'fixed',64,p) for n,s,l,p in itertools.product(small,[31,97,531,597,731,797],[0,8],['g96','g64','c4'])],5)
else:
    schedule('fallback.csv',[(n,M,c['seed'],8,l,2,'rate',64,'c12') for n,c in cases.items() if n.startswith('full') for l in [0,8]]+
        [('I8',M,s,8,l,2,'rate',64,'c12') for s,l in itertools.product([131,197],[0,8])],5)
