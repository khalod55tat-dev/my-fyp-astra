"""Validate routing on the archived packed L13.o image with new x."""
from trace import *
sys.path.insert(0,'../04')
from filter import stripe
_,mode,th,pe,lay,x,t,e,y,img=g.run8_case('real_L13_o_N35')
assert lay['N0_base']==0 and lay['SC_base']==2097152
assert np.array_equal(A.run_matrix(img,lay,mode,t,x,promo_en=pe,theta=th)[0],y)
X=np.load('activations.npz')['13.o']
sets=json.load(open('mask.json'))
for name,c in json.load(open('cases.json')).items():
    i=c['position'];x=X[i].astype(np.int64)
    n=c['policy']=='N30'
    t=tiers(x) if n else np.ones(2048,np.uint8)
    m=A.M1 if n else A.M3
    if c['mask']=='off':
        ref=A.run_matrix(img,lay,m,t,x)[0]
    else:
        slots={k:j for j,k in enumerate(sets[c['mask']])}
        store=img.reshape(-1,512)[list(slots)].copy()
        cold=np.full_like(img,0xA5)
        for line in Path('traces/'+name+'.bursts').read_text().splitlines():
            _,s,flag,a=map(int,line.split())
            assert bool(flag&2)==(a//512 in slots)
            cold[a:a+256]=store[slots[a//512],a%512:a%512+256] if flag&2 else img[a:a+256]
        got=A.run_matrix(cold,lay,m,t,x)[0]
        assert np.array_equal(got,ref)
        print(name,len(got),hashlib.sha256(got.tobytes()).hexdigest())
z=np.load('head_reference.npz')['z']
assert np.isfinite(z).all()
z[z==0]=0
u=z.view(np.uint32)
key=np.where(z<0,~u,u^np.uint32(1<<31))
h=json.load(open('head.json'))
for k in [1,128]:
    r=stripe(key,k,32)
    assert r['top']==h['saved_winner']==h['stored_two_pass']
    print('stripe',k,r['top'],r['sent'],r['filtered_B'],r['dense_tiles'])
