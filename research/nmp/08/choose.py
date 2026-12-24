"""Select on fixed-work English N3.0, seed 31. Freeze before stress cases."""
from run import *
import run
names=[n for n in small if n.startswith('L13')]
def select(rows):
    assert len(rows)==4*16
    def stats(p,l):
        a=[r for r in rows if r['admit']==p and int(r['L'])==l]
        return dict(policy=p,L=l,p99=sum(int(r['p99']) for r in a)/len(a),
            late=sum(int(r['late']) for r in a),ticks=sum(int(r['reduced']) for r in a))
    tab=[stats(p,l) for p in policies if p!='solo' for l in (0,8)]
    ref=stats('open',8)
    for r in tab:r['ok']=int(r['p99']<=ref['p99']*1.05 and r['late']<=ref['late'])
    ok=[r for r in tab if r['ok'] and r['L']==0 and r['policy'].startswith('c')]
    assert ok
    winner=min(ok,key=lambda r:r['ticks'])['policy']
    write('calibration.csv',tab)
    Path('choice.txt').write_text(winner+'\n')
    print(winner)
if __name__=='__main__':
    run.sim=Path(sys.argv[1]).resolve()
    schedule('cal.csv',[(n,M,31,4,l,2,'fixed',64,p) for n,p,l in itertools.product(names,list(policies)[:-1],(0,8))],4)
    select(list(csv.DictReader(open('cal.csv'))))
