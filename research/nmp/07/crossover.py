import sys,csv
from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
M=maps[1]
small=[n for n in cases if n.startswith('L')]
schedule('cross.csv',[(n,M,seed,4,l,2,0) for n,seed,l in itertools.product(small,[31,97],range(4,8)) if (seed,l)!=(31,4)],5)
