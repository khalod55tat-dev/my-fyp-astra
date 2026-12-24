from suite import *
def jobs():
    for n,b in [(3072,32),(3584,32),(4096,64),(4096,256)]:
        for l in range(28):
            for L in [8,0]:
                yield f'{l}_{n}_{b}',run.M,[31,97][l%2],8,L,2,'rate',64,'c12',128,2
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    run.schedule('follow.csv',list(jobs()),6)
