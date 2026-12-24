import gen,run,sys
from pathlib import Path
def full():
    for n in gen.contexts:
        for l in range(28):
            for L in (8,0):
                yield f'{l}_{n}_32',run.M,[31,97][l%2],8,L,2,'rate',64,'c12',128,2
def stress():
    for seed in [31,97]:
        for b in [32,64,128,256]:
            for L in [8,0]:
                for mac,slots in [(128,2),(128,1),(64,2),(256,2)]:
                    yield f'13_2048_{b}',run.M,seed,8,L,2,'fixed',64,'c12',mac,slots
    for seed in [31,97,731]:
        for m in run.maps:
            for j in ([0,2] if m==run.M else [0]):
                for cap in ('open','c12'):
                    for L in (0,4,8,16):
                        for d in [4,8]:
                            yield '13_512_32',m,seed,d,L,j,'fixed',64,cap,128,2
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    run.schedule('full.csv',list(full()),6)
    run.schedule('stress.csv',list(stress()),6)
