from ledger import *
from audit import validate
def trials(rows):
    ab=[]
    for b in (3,4,5,6,8):
        for adv in [0,1]:
            for L in (8,4):
                a=[r for r in rows if r['bridge']==b and r['traffic']=='fixed' and (r['seed']==731)==adv and r['L'] in (L,0) and (L==8 or r['case'].startswith('N40_1_') or 'stride' in r['case'])]
                for kind in ['projection','attention']:
                    h,k=[[r for r in a if r['L']==l and classify(r)==kind] for l in (L,0)]
                    assert len(h)==len(k) and [(key(r),r['bg']) for r in h]==[(key(r),r['bg']) for r in k]
                    du,dv=[sum(cmd(r,L)['ticks'] for r in x)/1200/len(x) for x in [h,k]]
                    d=dict(bridge=b,bank=adv,period=L,kind=kind,pairs=len(h),host_us=du,near_us=dv,speed=du/dv,
                        relative_pass=sum(y['p99']*100<=x['p99']*105 and y['late']<=x['late'] for x,y in zip(h,k)))
                    for m,x in [('H',h),('N',k)]:
                        d.update({m+'_pass':sum(ok(r) for r in x),m+'_late':100*tot(x,'late')/tot(x,'bursts'),m+'_p99':max(r['p99'] for r in x),m+'_peak':max(r['peak_live'] for r in x)})
                    ab.append(d)
    dump('fixed',ab)
def main():
    raw=validate()
    trials([r for r in raw if r['seed'] in (31,97,731)])
    held=[]
    for bank in (0,1):
        for L in (8,12):
            z=[r for r in raw if r['traffic']=='fixed' and r['seed'] not in (31,97,731) and (r['seed']==797)==bank]
            h,n=sub(z,L=L),sub(z,L=0)
            assert [(key(r),r['bg']) for r in h]==[(key(r),r['bg']) for r in n]
            u,v=[sum(cmd(r,L)['ticks'] for r in a)/len(a)/1200 for a in (h,n)]
            held.append(dict(bank=bank,period=L,pairs=len(h),host_us=u,near_us=v,speed=u/v,
                host_pass=sum(ok(r) for r in h),near_pass=sum(ok(r) for r in n),host_late=100*tot(h,'late')/tot(h,'bursts'),
                near_late=100*tot(n,'late')/tot(n,'bursts'),host_max99=max(r['p99'] for r in h),near_max99=max(r['p99'] for r in n)))
    dump('held_summary',held)
    data=prior()+sub(raw,traffic='rate')
    allrows=[];log=[]
    for pol,n,b,rates in [('N40',4096,0,[8,7,6,4]),('N40',4096,32,[8]),('N40',4096,3,[12,8]),('N40',4096,4,[12,8,4]),('N40',4096,5,[8,7,4]),('N40',4096,6,[8,4])]+[(p,n,b,[8]) for p,n in [('N30',4096),('D4',4096),('N40',512)] for b in (4,5)]+[('N40',512,6,[8]),('D4',4096,3,[8,12]),('N30',4096,3,[8,12])]:
        for l in rates:allrows+=compare(data,pol,n,l,b,log)
    dump('tokens',allrows);dump('commands',log)
    # For a fixed 4,096 scenario compare the fastest variant meeting the service constraint per placement.
    front=[]
    z=sub(allrows,policy='N40',ctx=4096,period=8)
    for limit in [3.75,4,4.25,4.5,5,6,10]:
        for side in ['host','near']:
            feasible=[r for r in z if r['side']==side and r['bridge'] in (3,4,5,6) and r['max_p99']<=512 and r['max_late_pct']<=limit]
            best=min(feasible,key=lambda r:r['ms']) if feasible else {}
            front.append(dict(allowed_pct=limit,side=side,eligible=len(feasible),bridge=best.get('bridge','none'),ms=best.get('ms','')))
    dump('frontier',front)
if __name__=='__main__':main()
