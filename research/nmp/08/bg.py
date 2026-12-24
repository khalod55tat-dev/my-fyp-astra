"""Disjoint address traces with paired page-local and concentrated cases."""
import random,hashlib,json
from pathlib import Path
out=Path('inputs');out.mkdir(exist_ok=True)
manifest={}
def save(seed,lines):
    path=out/f'bg{seed}'
    path.write_text(''.join(str(x)+'\n' for x in lines))
    manifest[str(seed)]=hashlib.sha256(path.read_bytes()).hexdigest()
for seed in (31,97,131,197,*range(31000,31112)):
    r=random.Random(seed);size=524288 if seed in (131,197) else 16384
    addresses=[]
    for i in r.sample(range(589824),size):
        q,pag=divmod(i,16384)
        a=((q//12+1)<<30)|((q//3%4)<<28)|((q%3+1)<<26)|(pag<<12)|(r.randrange(16)<<8)
        addresses.append(a)
    save(seed,addresses)
    if seed in (31,97):
        save(seed+500,[a//4096*4096+i*256 for a in addresses[:1024] for i in range(16)])
        # Same bank group and bank zero on ChRaBaRoCo. Distinct 8 KiB rows, all
        # above the XOR arena (64 MiB per bank). One burst per row.
        save(seed+700,[i*8192+r.randrange(32)*256 for i in r.sample(range(8192,32768),16384)])
for k,v in (json.load(open('../07/bg.json'))|json.load(open('../07/stream.json'))).items():
    assert manifest[k]==v
Path('bg.json').write_text(json.dumps(manifest,indent=1)+'\n')
