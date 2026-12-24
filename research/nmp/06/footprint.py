from pathlib import Path
import json,collections
F=json.load(open('full_cases.json'))
hist=collections.Counter()
for k,c in F.items():
    banks=collections.Counter(int(l.split()[-1])>>28 for l in Path('traces/'+k+'.bursts').read_text().splitlines())
    assert sum(banks.values())==c['bursts']
    hist[len(banks)]+=1
    if len(banks)>1: print(k,banks)
print(hist)
