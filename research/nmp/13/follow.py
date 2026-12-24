from jobs import *
# Follow-up. Is a narrower host link necessary? Does a fourth outstanding burst cost isolation?
def lower():
    yield from suite(3,[0,8,12])
    yield from suite(4,[12])
    yield from suite(5,[7])
def additional():
    for b in [3,4,5,6]:
        for i in [0,2,3,4,5]:
            for seed in (31,97,731):
                for L in (0,8):
                    yield job(f'N40_{i}_13.o',seed,L,b,'pair','fixed')
if __name__=='__main__':
    setup(sys.argv[1])
    for f in [additional,lower]:simulate(list(f()),f.__name__+'.csv')
