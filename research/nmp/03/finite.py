"""Generate the fixed count control. All requests drain, including late arrivals."""
from pathlib import Path
import random,sys
sim=Path(sys.argv[1])
p=sim/'src/ramulator/frontend/impl/memory_trace/streams.inc'
s=Path('streams.inc').read_text().replace('long horizon=end_tick ? std::min(now,end_tick-1) : now;', 'long horizon=std::min(now,2048L*pace-1);')
s=s.replace('if (!end || now<=end','if (now<2048L*pace || !end || now<=end')
if len(sys.argv)>2: s=s.replace("2048L*pace","16384L*pace")
p.write_text(s)
Path('narrow').mkdir(exist_ok=True)
for seed in [7,31,97]:
    r=random.Random(seed)
    Path('narrow/bg'+str(seed)).write_text(''.join(f'{2**28+p*4096+256*r.randrange(16)}\n' for p in r.sample(range(32768),16384)))
