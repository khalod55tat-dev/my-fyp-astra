import run,sys
from pathlib import Path
def primary():
    for n in [512,4096]:
        for order in ['stride','pair']:
            for cap in ['c8','c10','c11','c12']:
                for l in range(28):
                    for L in (8,0):
                        yield f'{l}_{n}_{order}',run.M,41000+l,8,L,2,'rate',64,cap,128,2
def stress():
    for m,j in [(run.M,2),*( (a,0) for a in run.maps)]:
        for seed in [31,97,731]:
            for order in ['pair','stride']:
                for mac,slots in ([(128,2),(64,2),(128,1)] if j else [(128,2)]):
                    for L in [8,4,0]:
                        yield f'13_4096_{order}',m,seed,8,L,j,'fixed',64,'c12',mac,slots
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    for f,js in [('primary',primary),('stress',stress)]:run.schedule(f+'.csv',list(js()),6)
