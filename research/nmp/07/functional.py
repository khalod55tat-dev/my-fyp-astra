"""Differential test the simulator transform and frozen beat-level A3.1."""
from pathlib import Path
import numpy as np,sys,json,hashlib,subprocess,tempfile
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
A=g.A
def pack(x,j):
    # Page number form, keeping the 13 row-offset bits.
    p=x//8192;u=p//16;b=p%16
    if j in [1,2]:
        b=b^(u%16 if j==2 else 0)
        p=(b%4*4+b//4)*32768+u
    if j==4:p=(p*40503+37)%131072
    return p*8192+x%8192
def unpack(a,j):
    p=a//8192
    if j in [1,2]:
        b=p//32768;u=p%32768
        p=u*16+((b%4*4+b//4)^(u%16 if j==2 else 0))
    if j==4:p=((p-37)*pow(40503,-1,131072))%131072
    return p*8192+a%8192
code=Path('streams.inc').read_text()
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'check.cpp';exe=src.with_suffix('')
    src.write_text('#include <stdexcept>\n#include <cstdio>\nint layout;long long offset=0;\n'+code[code.index('long long phys('):code.index('void load_streams')]+'''
int main(){for(int j:{0,1,2,4}){
    layout=j;
    for(long long x=0;x<1073741824;x+=8192){
        long long z=phys(x);
        if(phys(x+8191)!=z+8191)return 1;
        fwrite(&z,8,1,stdout);
    }
}}''')
    subprocess.run(['g++','-O1',str(src),'-o',str(exe)],check=True)
    raw=np.frombuffer(subprocess.check_output([str(exe)]),dtype=np.int64).reshape(4,-1)
x=np.arange(131072,dtype=np.int64)*8192
for j,z in zip([0,1,2,4],raw):
    assert np.array_equal(z,pack(x,j)) and np.array_equal(x,unpack(z,j))
    assert len(np.unique(z))==len(x) and np.all(z%8192==0)
    assert np.all(z<1<<32) and not np.any((z>=1<<30)&((z>>26&3)>0))
    print('layout',j,'unique pages',len(x))
*_,lay,oldx,oldt,e,y,img=g.run8_case('real_L13_o_N35')
X=np.load('../05/activations.npz')['13.o']
for n,c in (json.load(open('../06/cases.json'))|json.load(open('../06/full_cases.json'))).items():
    if n not in ['L13_o','full_13.o','D4_o']:continue
    xi=X[c['index'] if c['index']>=0 else 19].astype(np.int64)
    mode=A.M3 if n=='D4_o' else A.M1
    t=A.front_end(xi,*A.budgets(mode,4 if mode==A.M3 else 3,0 if mode==A.M3 else .05,len(xi)),mode)['tiers']
    ref,_=A.run_matrix(img,lay,mode,t,xi)
    reads=[int(l.split()[-1]) for l in Path('../06/traces/'+n+'.bursts').read_text().splitlines()]
    for j,o in [(1,4096),(2,0x1234000),(4,0xfffc000)]:
        base=c.get('base',0)+o
        # Loader uses page table built from C++, consumer uses independent Python equations.
        data={int(raw[[0,1,2,4].index(j),a//8192])+a%8192:img[a-base:a-base+256] for a in range(base,base+len(img),256)}
        rebuilt=np.full_like(img,0xa5)
        for a in reads:
            dst=a-c.get('base',0)
            rebuilt[dst:dst+256]=data[pack(a+o,j)]
        got,_=A.run_matrix(rebuilt,lay,mode,t,xi)
        assert np.array_equal(ref,got)
        print(n,j,len(got),hashlib.sha256(got.tobytes()).hexdigest())
