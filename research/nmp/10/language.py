from analyze import *
a=read('scores')
labels=['FP','Head8','D4','N30','N40','Long','FloatAtt']
assert len(a)==len(set((r['policy'],r['passage'],r['context']) for r in a))==len(labels)*384
out=[]
for left,right in [(1,64),(1,1),(2,4),(5,16),(17,32),(33,64)]:
    for k in ['all',*run.read('ids.json')]:
        z=[r for r in a if left<=r['context']<=right and (k=='all' or k==r['passage'])]
        for p in labels:
            b=sel(z,policy=p)
            u=sel(z,policy='Long')
            assert all((r['passage'],r['context'],r['target'])==(q['passage'],q['context'],q['target']) for r,q in zip(b,u))
            if p=='N40' and right<=32:assert all(r['nll']==q['nll'] for r,q in zip(b,u))
            out.append(dict(first=left,last=right,passage=k,policy=p,count=len(b),nll=mean(b,'nll'),ppl=math.exp(mean(b,'nll')),
                kl=mean(b,'kl'),fpwin=sum(r['winner']==r['fpwin'] for r in b),correct=sum(r['winner']==r['target'] for r in b),
                delta_long=mean(b,'nll')-mean(u,'nll'),changed_long=sum(r['winner']!=q['winner'] for r,q in zip(b,u))))
run.write('language.csv',out)
for r in sel(out,passage='all'):
    if r['first'] in [1,33] or r['policy']=='N40':
        print(r['first'],r['last'],r['policy'],*[round(r[k],5) for k in ['nll','ppl','kl','fpwin','correct','changed_long']])
