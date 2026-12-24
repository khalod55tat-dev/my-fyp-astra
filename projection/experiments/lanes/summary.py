import csv,sys
from pathlib import Path
d=Path(sys.argv[1])
def read(a):
 with (d/(a+'.csv')).open() as f:return list(csv.DictReader(f))
base=read('base')
for a in ['base','share','ce','both','mask']:
 rows=read(a)
 assert len(rows)==len(base)==76 and all((r['case'],r['seed'])==(b['case'],b['seed']) for r,b in zip(rows,base))
 for seed in ('all','1','2','3','7'):
  for k in ('x_reads','y_reads','x_flips','y_flips','rr_flips','sum_flips'):
   pairs=[(int(b[k]),int(r[k])) for b,r in zip(base,rows) if seed=='all' or b['seed']==seed]
   before=sum(p for p,q in pairs); after=sum(q for p,q in pairs)
   print(a,seed,k,before,after,round(100*(after/before-1),2),sum(q<p for p,q in pairs),sum(q==p for p,q in pairs),sum(q>p for p,q in pairs))
