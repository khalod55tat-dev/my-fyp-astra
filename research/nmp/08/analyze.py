from ledger import *
sets={'main':2112,'bank':352,'extra':384,'layers':448,'head':16,'guard':576,'fallback':228,'guardcheck':356}
D={};summary=[];allrows=[]
for name,size in sets.items():
    assert Path(name+'.csv').exists()
    rows=data(name)
    assert len(rows)==len(set(map(key,rows)))==size,(name,len(rows))
    for r in rows:r.update(details(r))
    D[name]=rows
    allrows.extend(rows)
    print(name,len(rows),tot(rows,'checked'))
print('total',len(allrows),tot(allrows,'checked'))
write('metrics.csv',[dict(zip(('case','mapping','seed','depth','L','layout','traffic','pace','admit'),key(r)),**details(r)) for r in allrows])
if 'guard' in D:
    D['main'].extend(r for r in D['guardcheck'] if r['case'] in small)
    D['head'].extend(r for r in D['guardcheck'] if r['case']=='I8')
    D['layers'].extend(r for r in D['guardcheck'] if r['case'].startswith('full'))
    D['main'].extend(r for r in D['guard'] if r['seed']<700)
    D['bank'].extend(r for r in D['guard'] if r['seed']>=700)
    D['head'].extend(r for r in D['fallback'] if r['case']=='I8')
    D['layers'].extend(r for r in D['fallback'] if r['case']!='I8')
def sub(label,a):
    summary.extend(compare(label,a))
if 'main' in D:
    raw=D['main']
    calibrate=data('cal')
    assert all(any(all(r[k]==v for k,v in a.items()) for r in raw) for a in calibrate)
    for p,t,b in itertools.product(['N30','D4'],['fixed','rate'],['random','train']):
        a=[r for r in get(raw,policy=p,traffic=t) if (r['seed']<500)==(b=='random') and not (r['case'].startswith('L13') and r['seed']==31)]
        sub(p+'_'+t+'_'+b,a)
    # Completely unseen combinations, exclude both the calibration layer and seed.
    sub('holdout',[r for r in get(raw,policy='N30',traffic='fixed',seed=97) if not r['case'].startswith('L13')])
    sub('prior',[r for r in get(raw,policy='N30',traffic='rate') if r['seed']<500])
if 'bank' in D:
    for p in ['N30','D4']:sub('bank_'+p,get(D['bank'],policy=p))
if 'extra' in D:
    for p in ['N30','D4']:
        a=get(D['extra'],policy=p)
        for m in [maps[0],maps[2]]:sub(m+'_'+p,get(a,mapping=m))
        for z in (48,96):sub('pace'+str(z)+'_'+p,get(a,pace=z))
        sub('quiet_'+p,get(a,seed=0))
if 'head' in D:
    for t in ['fixed','rate']:sub('head_'+t,get(D['head'],traffic=t))
if 'layers' in D:sub('layers',D['layers'])
if summary:write('trade.csv',summary)
for r in summary:
    if r['side']=='N' and (r['admit']=='c16' or r['sample']=='holdout'):
        print(r['sample'],r['admit'],*[round(r[k],4) for k in ('us','p99','late_pct','paired','open_host_over_time','pass_test')])
if 'layers' in D and 'head' in D:
    out=[]
    for p in ('open','c16','c12','g96'):
        for l in (0,8):
            a=get(D['layers'],admit=p,L=l);b=get(D['head'],traffic='rate',admit=p,L=l)
            assert len(a)==112 and len(b)==2
            out.append(dict(admit=p,L=l,proj_ms=tot(a,'us')/1000,head_ms=mean(b,'us')/1000,
                token_ms=(tot(a,'us')+mean(b,'us'))/1000+1.8,**{k:tot(a,k)+mean(b,k) for k in ['link_B','framed_B','DDR_AXI_B','background_B']}))
    write('token.csv',out)
# Same data path with admission disabled must agree with Session 07.
def oldkey(r):
    return tuple(r[k] for k in ('case','mapping','seed','depth','L','layout'))
prev={oldkey(r):r for f in ('kernel','stream','layers','head') for r in data('../07/'+f) if r['offset']==0}
oldcount=0
for r in allrows:
    if r['traffic']!='rate' or r['admit']!='open':continue
    old=prev[oldkey(r)]
    assert all(r[k]==old[k] for k in old if k!='offset'),key(r)
    oldcount+=1
print('session 07 controls reproduced',oldcount)
# Quantify masking by averages. For the joint target compare every case
# against its own unrestricted host with identical traffic and mapping.
idx={key(r):r for r in allrows}
assert len(idx)==len(allrows)
pair=[]
for r in allrows:
    if r['L'] or r['admit']=='solo':continue
    k=key(r);ref=idx[k[:4]+(8,)+k[5:-1]+('open',)]
    match=idx[k[:4]+(8,)+k[5:]]
    assert ref['DDR_AXI_B']==r['DDR_AXI_B']==match['DDR_AXI_B']
    if r['traffic']=='fixed':
        assert ref['bg']==r['bg']==match['bg']
        assert (r['bursts']-1)*r['pace']<r['reduced']
    def test(a):return int(r['p99']<=1.05*a['p99'] and r['frac256']<=a['frac256'])
    pair.append(dict(mapping=r['mapping'],depth=r['depth'],layout=r['layout'],case=r['case'],seed=r['seed'],policy=r['admit'],traffic=r['traffic'],pace=r['pace'],
        ratio=match['us']/r['us'],ratio_open=ref['us']/r['us'],open_target=test(ref),matched_target=test(match),
        open_p99=ref['p99'],matched_p99=match['p99'],near_p99=r['p99'],late_delta_pp=100*(r['frac256']-ref['frac256'])))
write('pairs.csv',pair)
for p in ('open','c16','c12','g96'):
    a=[r for r in pair if r['case'].startswith('full') and r['policy']==p]
    print('individual layers',p,tot(a,'open_target'),tot(a,'matched_target'),len(a))
