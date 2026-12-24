"""Cross-check selected bursts against an independent packed layer image."""
from policy import *
import json,hashlib
sys.path.insert(0,str(next((root/'sim').glob('*run20_*')).resolve()))
import gen_vectors as g
def phys(a):
    page,byte=divmod(a,8192)
    row,bank=divmod(page,16)
    bank^=row%16
    return (bank%4*4+bank//4)*2**28+row*8192+byte
def matrix(path):
    with path.open('rb') as fd:
        info=json.loads(fd.read(int.from_bytes(fd.read(8),'little')))
        item=info['model.layers.13.self_attn.o_proj.weight']
        a,b=item['data_offsets']
        fd.seek(a,1)
        w=(np.frombuffer(fd.read(b-a),np.uint16).astype(np.uint32)<<16).view(np.float32)
        w=w.reshape(item['shape']).astype('d')
        sc,ss,sh=A.hw_scales(w)
        return *A.quantise(w,sh),sc
*_,lay,x0,t0,e0,y0,img=g.run8_case('real_L13_o_N35')
t,r,sc=matrix(Path(sys.argv[1])/'model.safetensors')
assert np.array_equal(A.reference_int(t,r,sc,x0,t0),y0)
print('stored N35 OK',lay,len(img),flush=True)
X=np.load('plans.npz')
cases=json.load(open('manifest.json'))
base=cases['N30_1_13.o']['base']
# Preload the image at the transformed physical addresses. Independent equation from Run 07.
packed={phys(a+base):img[a:a+256] for a in range(0,len(img),256)}
for p in menu:
    for i,x in enumerate(X[p+'_13.o']):
        name=f"{p}_{1 if p=='D4' else i}_13.o"
        b=Path('traces',name+'.bursts').read_bytes()
        assert hashlib.sha256(b).hexdigest()==cases[name]['hash_trace']
        rebuilt=np.full_like(img,0xa5)
        for line in b.splitlines():
            a=int(line.split()[-1])
            d=a-base
            q=a>>17
            bank=(a>>13&15)^(q&15)
            addr=(bank&3)<<30|(bank>>2)<<28|q<<13|(a&8191)
            rebuilt[d:d+256]=packed[addr]
        tm=tiers(x,p)
        got,_=A.run_matrix(rebuilt,lay,menu[p][0],tm,x.astype(np.int64))
        ref=A.reference_int(t,r,sc,x,tm)
        assert np.array_equal(got,ref)
        print(p,i,len(got),hashlib.sha256(got.tobytes()).hexdigest())
