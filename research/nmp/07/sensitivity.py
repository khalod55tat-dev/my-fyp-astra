from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
M=maps[1]
# Stress two starts (4 KiB and 16 KiB below a bank boundary for the latter).
tasks=[('I8',M,131,8,l,j,o) for o,l,j in itertools.product([4096,0xfffc000],[0,8],[0,1,2])]
tasks+=[('I8',M,131,8,4,j,0) for j in [0,1,2]]
tasks+=[('I8',M,131,8,l,4,0) for l in [0,8]]
schedule('adversary.csv',tasks,3)
small=[n for n in cases if not n.startswith('full') and n!='I8']
schedule('fast.csv',[(n,M,31,4,4,j,0) for n,j in itertools.product(small,[0,1,2])],4)
