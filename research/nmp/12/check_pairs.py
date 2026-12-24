"""Independent decoder for packed projection images. No HDL or hardware testbench."""
import sys,hashlib,json
from pathlib import Path
import numpy as np
sys.path.append('../09')
from policy import A,tiers,menu
sys.path.insert(0,str(next(Path('../../../sim').glob('*run20_*')).resolve()))
import gen_vectors as g
*_,layout,x0,t0,e0,y0,img=g.run8_case('real_L13_o_N35')
manifest=json.load(open('../09/manifest.json'))
plans=np.load('../09/plans.npz')
def phys(a):
    b=(a>>13&15)^(a>>17&15)
    return (b&3)<<30|(b>>2)<<28|(a>>17)<<13|(a&8191)
def unpack(z):
    # 32 cycles x 32 rows, one 8-byte read from each of two planes.
    u=z.reshape(2,32,8).astype('i8')
    d=((u[:,:,:,None]>>np.array([0,2,4,6]))&3).reshape(2,32,32)
    return 4*d[0]+d[1]
def fold(bits,residual):
    if residual:return (bits^8)-8
    return np.where(bits>=8,-1,1)*(bits&7)*16
def replay(p,i):
    n=f"{p}_{1 if p=='D4' else i}_13.o"; c=manifest[n]
    x=plans[p+'_13.o'][i].astype('i8')
    tier=tiers(x.astype('i1'),p)
    trace=Path('traces/'+n+'.bursts').read_bytes()
    assert hashlib.sha256(trace).hexdigest()==c['hash_trace']
    rows=[tuple(map(int,line.split())) for line in trace.splitlines()]
    memory={phys(c['base']+a):img[a:a+256] for a in range(0,len(img),256)}
    def rd(a):return memory[phys(a)]
    parts=np.zeros((4,1024),'i8'); done=set(); peak=0
    work=p=='N40' and i==1
    if work:print('tier counts',np.bincount(tier),'matrix',c['base'],'scales',rows[0][3],phys(rows[0][3]))
    while rows:
        j=next(k for k,r in enumerate(rows) if r[2])
        group=rows[:j+1];del rows[:j+1]
        s=group[0][1]
        assert all(t==0 and k==s for t,k,e,a in group)
        scale=np.concatenate([rd(a) for _,_,_,a in group[:4]]).astype('i8')
        g=(group[0][3]-c['base']-layout['SC_base'])//1024
        acc=np.zeros((32,32),'i8')
        for k in range(4,len(group),2):
            a,b=group[k][3],group[k+1][3]
            assert b==a+256
            r,off=divmod(a-c['base'],layout['N1_base'])
            col=off//512
            assert off%512==0 and r in [0,1] and col//128==g and tier[col]>r
            assert (col,r) not in done
            done.add((col,r))
            coeff=fold(unpack(np.concatenate([rd(a),rd(b)])),r)
            acc+=coeff*x[col]
            peak=max(peak,int(abs(acc).max()))
            assert peak<2**21
            if work and len(done)==1:print('first pair logical',a,b,'physical',phys(a),phys(b),'x index, x, row0 coefficient, contribution',col,x[col],coeff[0,0],acc[0,0])
        parts[s]+=acc.ravel()*scale
        if work:print('group, slice, pairs, row0 dot, scale, partial',g,s,(len(group)-4)//2,acc[0,0],scale[0],parts[s,0])
    assert len(done)==tier.sum()
    y=parts.sum(0)
    assert np.max(abs(parts))<2**35 and max(abs(y))<2**35
    digest=hashlib.sha256(y.tobytes()).hexdigest()
    assert f'{p} {i} 1024 {digest}' in Path('../09/packed.txt').read_text().splitlines()
    if work:print('row0 reduction',parts[:,0],y[0])
    print(p,i,'peak',peak,digest)
if __name__=='__main__':
    for p in ('D4','N30','N40'):
        for i in range(6):replay(p,i)
    for r in (0,1):
        for code in range(16):
            z=np.repeat(np.array([code//4,code%4],dtype='u1')*85,256)
            v=fold(unpack(z),r)
            for x in range(-128,128):
                hi=A.lane_decode(A.PT_R0 if r else A.PT_P0,code//4,x,0)
                lo=A.lane_decode(A.PT_R1 if r else A.PT_P1,code%4,x,hi[2])
                assert np.all(v*x==(hi[0]+lo[0])*(1 if r else 16))
    print('8192 signed activation x code cases OK')
