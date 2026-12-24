import csv,statistics as s,sys
from pathlib import Path
out=Path(sys.argv[1])
R=list(csv.DictReader(open(out/'rtl.csv')))
assert len(R)==152 and all(x['status']=='PASS' for x in R)
print('152 PASS. Rows checked',sum(int(x['rows']) for x in R))
print('case, AXI B, nominal median cycles OUT8, OUT16, stress OUT8, OUT16')
for k in sorted({x['case'] for x in R}):
    v=[x for x in R if x['case']==k]
    print(k,v[0]['bytes'],*[s.median(int(x['cycles']) for x in v if int(x['out'])==d and (x['seed']=='7')==st) for st in (False,True) for d in (8,16)])
if (out/'trace.csv').exists():
    T=list(csv.DictReader(open(out/'trace.csv')))
    assert len(T)==2016
    for policy in ['D4','N30','N40']:
        v=[x for x in T if x['policy']==policy]
        a,b=[sum(int(x[key]) for x in v) for key in ('bytes','capped_bytes')]
        print(policy,'mean bytes',a/6,b/6,'reduction %',100*(1-b/a),'affected',sum(x['bytes']!=x['capped_bytes'] for x in v))
        for op in ('qkv','o','gu','down'):
            print(op,sum(int(x['bytes'])-int(x['capped_bytes']) for x in v if x['op']==op)/6)
        for i in sorted({x['sample'] for x in v}):
            print(i,*[sum(int(x[key]) for x in v if x['sample']==i) for key in ('bytes','capped_bytes')])
