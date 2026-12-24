"""Count address-level opportunities. Independent of controller scheduling."""
from run import *
def decode(a,m):
    if m==maps[0]:
        return a//8192%16,a//131072
    if m==maps[1]:
        return a//268435456,a//8192%32768
    col=(a//64)%4+4*(a//4096%32)
    return (a//256%16)^(col%16),a//131072^(col//16)
out=[]
for n,c in cases.items():
    bursts=[list(map(int,l.split())) for l in Path('traces/'+n+'.bursts').read_text().splitlines()]
    for m in maps:
        bankrows=[decode(a+j,m) for _,_,_,a in bursts for j in range(0,256,64)]
        assert all(len(set(bankrows[j:j+4]))==(4 if m==maps[2] else 1) and len(set((b//4,r) for b,r in bankrows[j:j+4]))==1 for j in range(0,len(bankrows),4))
        shares=[sum(b==i for b,_ in bankrows)/len(bankrows) for i in range(16)]
        out.append(dict(case=n,mapping=m,banks=sum(s>0 for s in shares),largest=max(shares),
            unique_rows=len(set(bankrows)),bursts=len(bursts),**{'b'+str(i):s for i,s in enumerate(shares)}))
write('banks.csv',out)
