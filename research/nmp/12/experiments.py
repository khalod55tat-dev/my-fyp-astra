import run,sys
from pathlib import Path
run.cases.update(run.read('../09/manifest.json'))
def primary():
    for stages in (2,1):
        for n,c in run.cases.items():
            if n=='I8':seeds=(131,197)
            elif c.get('source') in ('D4','N30','N40') and c['index']==1:seeds=[c['seed']]
            else:continue
            for seed in seeds:
                for l in [8,0]:
                    yield n,run.M,seed,8,l,2,'rate',64,'c12',stages,32,3
def stress():
    for i in range(6):
        for s in (31,97,731):
            for stages,period,tail in [(2,32,3),(1,32,3),(2,40,3),(2,64,3),(2,32,12)]:
                for L in [8,4,0]:
                    yield f'N40_{i}_13.o',run.M,s,8,L,2,'fixed',64,'c12',stages,period,tail
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    for name,f in [('primary',primary),('stress',stress)]:
        a=list(f())
        assert len(a)==len(set(a))
        print(name,len(a),flush=True)
        run.schedule(name+'.csv',a,6)
