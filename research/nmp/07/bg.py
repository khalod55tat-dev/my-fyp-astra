import random,json,hashlib
from pathlib import Path
out=Path('inputs');out.mkdir(exist_ok=True)
manifest={}
for seed in [31,97,131,197,*range(31000,31112)]:
    r=random.Random(seed)
    size=524288 if seed in [131,197] else 16384
    p=out/f'bg{seed}'
    # 3 high quadrants x 3 allowed 64MiB blocks per 256MiB x 4 x 16384 pages.
    with p.open('w') as f:
        for i in r.sample(range(589824),size):
            q,pag=divmod(i,16384)
            a=((q//12+1)<<30)|((q//3%4)<<28)|((q%3+1)<<26)|(pag<<12)|(r.randrange(16)<<8)
            assert a<1<<32 and a>>30 and a>>26&3
            print(a,file=f)
    manifest[seed]=hashlib.sha256(p.read_bytes()).hexdigest()
Path('bg.json').write_text(json.dumps(manifest,indent=1)+'\n')
