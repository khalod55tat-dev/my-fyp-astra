"""Use identical serialized ports with Run 12 line credits. 32 slots is the physical maximum."""
import sys,subprocess
from pathlib import Path
from jobs import setup,simulate,suite
def ports():
    for t in suite(32,[8,0]):
        yield t[:8]+('c12',)+t[9:]
def build(root):
    for v in ('pair','kv'):
        d=Path('line',v);d.mkdir(exist_ok=True,parents=True)
        s=Path(v,'streams.inc').read_text()
        a='bridge ? (booked>=limit) : (bound && live+4>bound)'
        assert s.count(a)==1
        (d/'streams.inc').write_text(s.replace(a,'(bridge && booked>=limit) || (bound && live+4>bound)'))
        subprocess.run([sys.executable,'-B','../../../12/relink.py',str(root),str(root/'line'/v)],cwd=d,check=True)
if __name__=='__main__':
    root=Path(sys.argv[1]).resolve()
    (root/'line').mkdir(exist_ok=True)
    build(root)
    setup(root/'line')
    simulate(list(ports()),'ports.csv')
