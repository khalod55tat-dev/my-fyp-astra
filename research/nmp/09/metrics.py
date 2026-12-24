from policy import *
from ledger import *
import math
def score():
    rows=list(csv.DictReader(open('scores.csv')))
    assert len(rows)==len(set((r['policy'],r['passage'],r['context']) for r in rows))==6*288
    out=[]
    def subset(part,k):
        for p in ['FP','Head8',*menu]:
            a=get(part,policy=p)
            v=st.mean(float(r['nll']) for r in a)
            ref=get(part,policy='D4')
            assert [(r['passage'],r['context'],r['target']) for r in a]==[(r['passage'],r['context'],r['target']) for r in ref]
            out.append(dict(test=k,policy=p,n=len(a),NLL=v,PPL=math.exp(v),KL=st.mean(float(r['kl']) for r in a),
                    fp_top=sum(r['winner']==r['fpwin'] for r in a),correct=sum(r['winner']==r['target'] for r in a),
                    delta_D4=v-st.mean(float(r['nll']) for r in ref)))
    subset(rows,'all')
    for j in [17,57,113]:subset([r for r in rows if j<=int(r['context'])<j+16],str(j))
    for passage in read('ids.json'):
        subset(get(rows,passage=passage),passage)
        subset([r for r in rows if r['passage']!=passage],'omit_'+passage)
    write('quality.csv',out)
    for r in out[:6]:
        print(r['policy'],*[round(r[k],6) for k in ('NLL','PPL','KL','fp_top','correct','delta_D4')])
    for p in menu:
        a=[r['delta_D4'] for r in out if r['policy']==p and r['test'].startswith('omit_')]
        print('LOO delta D4',p,min(a),max(a))
def churn():
    X=dict(np.load('plans.npz'))
    out=[]
    for p in ['N30','N40','R425']:
        for name,c in read('../06/full_cases.json').items():
            key=name[5:]
            for i,(x,y) in enumerate(zip(X['FP_'+key],X[p+'_'+key])):
                a,b=tiers(x,p),tiers(y,p)
                assert a.sum()==b.sum()
                out.append(dict(policy=p,case=key,layer=c['layer'],op=c['op'],position=i,
                    changed=int((a!=b).sum()),cols=len(a),hi=int((a==2).sum()),lost_hi=int(((a==2)&(b!=2)).sum()),
                    planes=int(a.sum()),lost_planes=int(np.maximum(a.astype(int)-b,0).sum()),
                    entries=len(A.plan(b,A.M1)),fp_entries=len(A.plan(a,A.M1))))
    write('churn.csv',out)
    for p in ['N30','N40','R425']:
        a=get(out,policy=p)
        print(p,'tier change, residual replacement, plane replacement, max entries',
              *[round(tot(a,k)/tot(a,n),6) for k,n in [('changed','cols'),('lost_hi','hi'),('lost_planes','planes')]],max(r['entries'] for r in a))
if __name__=='__main__': score();churn()
