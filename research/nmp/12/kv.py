"""Use Run 11 SHA-verified stride traces and the separate Run 10 / 11 simulator."""
import sys,types
from pathlib import Path
import kv_cost
base=Path('../11')
s=(base/'run.py').read_text()
for key,val in [('cases.json','../11/cases.json'),('bg.json','../11/bg.json'),("'traces'","'../11/traces'"),("'inputs/bg'","'../11/inputs/bg'"),('mac,slots=t','mac,slots,width=t'),('cost=512*bs//mac+6*bs//8+24+16+16','import kv_cost; cost=kv_cost.cycles(width)'),('return dict(mac=mac','return dict(width=width,mac=mac')]:
    assert s.count(key)==1
    s=s.replace(key,val)
r=types.ModuleType('kv_timing')
exec(compile(s,'kv_timing','exec'),r.__dict__)
def jobs():
    for n,w in [(4096,16),(4096,8),(512,16)]:
        for l in range(28):
            for L in [8,0]:
                yield f'{l}_{n}_stride',r.M,41000+l,8,L,2,'rate',64,'c12',128,2,w
if __name__=='__main__':
    r.sim=Path(sys.argv[1]).resolve()
    r.schedule('kv.csv',list(jobs()),4)
