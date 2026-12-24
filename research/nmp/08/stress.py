from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
P=Path('choice.txt').read_text().strip()
if sys.argv[2]=='head':
    schedule('head.csv',[('I8',M,s,8,l,2,t,64,p) for s,l,t,p in itertools.product([131,197],[0,8],['fixed','rate'],['open',P])],4)
elif sys.argv[2]=='layers':
    schedule('layers.csv',[(n,M,c['seed'],8,l,2,'rate',64,p) for n,c in cases.items() if n.startswith('full') for l,p in itertools.product([0,8],['open',P])],6)
else:
    jobs=[]
    for n,s in itertools.product(small,[731,797]):
        jobs.append((n,M,s,4,0,2,'fixed',64,'solo'))
        for l,p in itertools.product([0,8],['open','c8','c12',P,'a96']):
            jobs.append((n,M,s,4,l,2,'fixed',64,p))
    schedule('bank.csv',jobs,5)
    jobs=[]
    for n in small:
        for m in [maps[0],maps[2]]:
            for l,p in itertools.product([0,8],['open',P]):
                jobs.append((n,m,97,4,l,0,'fixed',64,p))
        for pace in (48,96):
            for l,p in itertools.product([0,8],['open',P,'a96']):
                jobs.append((n,M,97,4,l,2,'fixed',pace,p))
        for l,p in itertools.product([0,8],['open',P]):
            jobs.append((n,M,0,4,l,2,'rate',64,p))
    schedule('extra.csv',jobs,6)
