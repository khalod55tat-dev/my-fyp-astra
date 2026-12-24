"""Matched, correlated 4 KiB read trains vs random one-burst-per-page traffic."""
import run,random
from run import *
run.sim=Path(sys.argv[1]).resolve()
m=maps[1]
sha={}
for seed in (31,97):
    p=Path('inputs/bg'+str(500+seed))
    # Same order of source pages as the corresponding random stream.
    pages=[int(l)//4096 for l in Path('inputs/bg'+str(seed)).read_text().splitlines()[:1024]]
    assert len(set(pages))==1024
    p.write_text(''.join(f'{a*4096+256*i}\n' for a in pages for i in range(16)))
    sha[str(500+seed)]=hashlib.sha256(p.read_bytes()).hexdigest()
Path('stream.json').write_text(json.dumps(sha,indent=1)+'\n')
bg.update(sha)
if len(sys.argv)==2:
    small=[n for n in cases if not n.startswith('full') and n!='I8']
    schedule('stream.csv',[(n,m,s,4,l,j,0) for n,s,l,j in itertools.product(small,[531,597],[0,8],[0,1,2])],4)
