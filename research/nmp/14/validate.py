"""Independent checks of final outputs, counts and summary numbers. Run after paper.py."""
import csv, pathlib, hashlib, fitz,xml.etree.ElementTree as ET
from math import isclose
def read(n):return list(csv.DictReader(open(n+'.csv')))
def f(a,k):return float(a[k])
def unique(r):return tuple(r[k] for k in 'case seed L bridge traffic pace admit'.split())
base=set()
for n in 'full controls pilot additional lower ports short held precision'.split():
    base.update(map(unique,read('../13/'+n)))
seen=set();new=rd=ref=0
for n in ('fixed','rate','bank'):
    for a in read(n):
        u=unique(a)
        assert u not in seen
        seen.add(u)
        if u in base:ref+=1
        else:new+=1;rd+=int(a['checked'])
assert (ref,new,rd)==(438,984,110989832)
print('Prior matches / new configurations / new 64 B reads',ref,new,rd)
T=read('tokens')
for n in read('comparison'):
    pair=[x for x in T if x['mode']==n['mode'] and x['period']==n['L']]
    assert len(pair)==2 and f(pair[0],'DDR_B')==f(pair[1],'DDR_B')==620020736
    assert isclose(f(n,'speed'),f(pair[0],'ms')/f(pair[1],'ms'))
    for x in pair:
        assert f(x,'pass_jobs')==142 and f(x,'max_p99')<=512 and f(x,'max_late_pct')<=4
        assert isclose(sum(f(x,k+'_ms') for k in 'vector switch projection head attention append'.split()),f(x,'ms'))
    assert int(pair[0]['framed_B'])-int(pair[1]['framed_B'])==637577952
assert len(ET.parse('../13/BitSieve_B3.drawio').getroot().findall('diagram'))==3
doc=fitz.open('BitSieve_Design_Review.pdf')
assert len(doc)==len(doc.get_toc())==14 and len(doc[12].get_links())==10
for i,p in enumerate(doc):
    assert '\ufffd' not in p.get_text()
    for x,y,u,v,*_ in p.get_text('words'):
        assert x>24 and u<571 and y>10 and v<825
        assert y>790 or v<789
for i,v in [(0,'1.141×'),(3,'7.680'),(4,'223,825,472'),(5,'2.743'),(10,'211,938'),(13,'110,989,832')]:
    assert v in doc[i].get_text()
print('Paired traffic, service and stage totals verified. 3 editable pages, 14 PDF pages, 10 links.')
