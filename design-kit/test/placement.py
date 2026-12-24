"""Filter the archived B3 ledger to projections only. No fresh Ramulator jobs."""
import csv, sys
from pathlib import Path
rows=list(csv.DictReader(open(Path(sys.argv[1])/'commands.csv')))
w=csv.writer(sys.stdout)
w.writerow(['GBps','side','commands','DDR_B','link_B','ms','near_faster_calls'])
for rate in (12,11,10,9,8):
    def select(side):
        r={x['case']:x for x in rows if x['kind']=='projection' and x['side']==side and x['mode']=='rate' and int(x['rate'])==rate}
        assert len(r)==112 and all(x['policy']=='N40' and x['bridge']=='3' for x in r.values())
        return r
    h,n=select('host'),select('near')
    assert all(h[k]['DDR']==n[k]['DDR'] for k in h)
    wins=sum(int(n[k]['ticks'])<int(h[k]['ticks']) for k in h)
    for side,d in [('host',h),('near',n)]:
        def total(key):return sum(int(x[key]) for x in d.values())
        w.writerow([round(76.8/rate,4),side,len(d),total('DDR'),total('link'),round(total('ticks')/1.2e6,6),wins])
