from jobs import *
def held():
    # Reuse verified random streams disjoint in seed from the L13 kernel pilot.
    for seed in [31003,31019,31048,31085,31104,797]:
        for i in range(6):
            for L in (0,8,12):
                yield job(f'N40_{i}_13.o',seed,L,3,'pair','fixed')
if __name__=='__main__':
    setup(sys.argv[1]);simulate(list(held()),'held.csv')
