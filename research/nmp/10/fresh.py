"""Distinct streams across layers. Compare endpoint caps to the same C12 host."""
from suite import *
def jobs():
    for l in range(28):
        for b in [32,64]:
            for L,cap in [(8,'c12'),(0,'c12'),(0,'c8'),(8,'c8')]:
                yield f'{l}_4096_{b}',run.M,41000+l,8,L,2,'rate',64,cap,128,2
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    run.schedule('fresh.csv',list(jobs()),6)
