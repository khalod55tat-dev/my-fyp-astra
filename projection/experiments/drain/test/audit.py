from pathlib import Path
import csv
def rows(file):
    return list(csv.reader(open('evidence/'+file)))[1:]
r=rows('base.csv')
assert len(r)==60 and len({tuple(x[:2]) for x in r})==60
assert all(row[-1]=='PASS' for row in r)
for v in ['idx24','narrow','indexed']:
    assert rows(v+'.csv')==r
kit=rows('kit_reference.csv')
assert sum(x[:8]+['PASS'] in kit for x in r)==20
assert 'row mismatch 0' in Path('evidence/negative.txt').read_text()
assert 'SAT proof finished - no model found: SUCCESS!' in Path('evidence/proof.log').read_text()
for v in ['base','idx24','narrow','indexed']:
    assert 'Found and reported 0 problems.' in Path('evidence/'+v+'.pre').read_text()
a=rows('activity.csv')
assert [x[:2] for x in a]==[x[:2] for x in r]
print('PASS: 240 simulations, 20 kit overlaps, negative control, bank proof, structural checks')
print('rows cycles bursts bytes ARwait Rwait pendingIdle SBwait per variant',*[sum(int(x[j]) for x in r) for j in (3,4,5,6,8,9,10,11)])
print('transitions old dropped remaining',*[sum(int(x[j]) for x in a) for j in (4,5,6)])
