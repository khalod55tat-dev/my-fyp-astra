from run import *
import statistics as st
def load(f):
    return [{k:(v if k in ('case','mapping','region') else float(v) if '.' in v else int(v)) for k,v in r.items()} for r in csv.DictReader(open(f))]
train,test,control,stress=[load(f+'.csv') for f in ('train','test','fixed','stress')]
assert list(map(len,(train,test,control,stress)))==[384,576,36,8]
print('jobs, reads',sum(map(len,(train,test,control,stress))),sum(r['num_read_reqs'] for r in train+test+control+stress))
for l in [0,8]:
    for d,q in itertools.product([4,8],[1,4]):
        a=[r for r in train if (r['L'],r['depth'],r['Q'])==(l,d,q)]
        print('train',l,d,q,sum(map(cost,a)),sum(r['row_conflicts'] for r in a))
idx={(r['case'],r['mapping'],r['seed'],r['L'],r['depth'],r['Q']):r for r in test}
assert len(idx)==len(test)
chosen=json.loads(Path('chosen.json').read_text())
pairs=[]
for name,m,seed in itertools.product([n for n,c in cases.items() if c['layer']!=0],maps,[0,31,97]):
    c=cases[name]
    for label in ('same4','same8','tuned'):
        def side(l):
            d,q=chosen[str(l)] if label=='tuned' else (int(label[-1]),1)
            return idx[name,m,seed,l,d,q]
        h,p=side(8),side(0)
        B=256*c['bursts']
        assert h['fg']==p['fg']==B//64
        hb=B+128+(0 if name.endswith('D4') else ((c['entries']+15)//16)*64)
        pb=128+c['input']+c['rows']*36//8
        pairs.append(dict(case=name,layer=c['layer'],op=c['op'],policy=c['policy'],mapping=m,seed=seed,setting=label,
            host_depth=h['depth'],nmp_depth=p['depth'],ddr_axi=B,host_bg=h['bg']*64,nmp_bg=p['bg']*64,
            host_B=hb,nmp_B=pb,host_framed=hb//64*66,nmp_framed=pb//64*66,
            saved_uJ_10pJbit=(hb-pb)//64*66*8e-5,host_us=cost(h)/1200,nmp_us=cost(p)/1200,
            speedup=cost(h)/cost(p),host_GBps=B*1.2/cost(h),nmp_GBps=B*1.2/cost(p)))
write('pairs.csv',pairs)
for pol,setting,loaded in itertools.product(['N3.0','D4'],['same4','same8','tuned'],[False,True]):
    a=[r for r in pairs if r['policy']==pol and r['setting']==setting and bool(r['seed'])==loaded]
    def ratio(b):return sum(r['host_us'] for r in b)/sum(r['nmp_us'] for r in b)
    print(pol,setting,loaded,len(a),sum(r['speedup']>1 for r in a),round(ratio(a),4),
        *[round(ratio([r for r in a if r['mapping']==m]),4) for m in maps])
for m in maps:
    for region in ('narrow','traces'):
        b=[r for r in control if r['mapping']==m and r['region']==region and r['L']==0]
        print('fixed',m,region,*(st.median(r[k] for r in b) for k in ['reduced','bg_latency','row_conflicts']))
# Repeat one held-out layer 28 times. Head stays at host and streams INT8 from the same memory.
# 149 padded tiles as in archived Run 9. Unchanged attention allowance. No NMP head.
r9=json.loads(next(Path('../../../sim').glob('*run9*/results.json')).read_text())['E1']['nominal']
head_B=int(round(r9['lm_int8']['MB']*1e6))
assert head_B==149*(1024*1024+8*1024)
head_floor=(head_B+128)/9.6e6
rows=[]
for layer,pol,m,seed in itertools.product([13,27],['N3.0','D4'],maps,[0,31,97]):
    a=[r for r in pairs if r['layer']==layer and r['policy']==pol and r['mapping']==m and r['seed']==seed and r['setting']=='tuned']
    assert len(a)==4
    total=lambda k:28*sum(r[k] for r in a)
    h=total('host_us')/1000; p=total('nmp_us')/1000
    hb=total('host_B');pb=total('nmp_B');ddr=total('ddr_axi')
    shared=head_floor+1.8
    rows.append(dict(repeat_layer=layer,policy=pol,mapping=m,seed=seed,layer_ddr=ddr,layer_host=hb,layer_nmp=pb,
        layer_host_ms=h,layer_nmp_ms=p,layer_ratio=h/p,head_ddr=head_B,head_link_floor_ms=head_floor,
        token_scenario_host_ms=h+shared,token_scenario_nmp_ms=p+shared,ratio=(h+shared)/(p+shared),
        host_floor_ms=hb/9.6e6+head_floor,nmp_floor_ms=ddr/15.36e6+pb/9.6e6+head_floor,
        link_saved_mJ_at10pJ=(hb-pb)*66/64*8e-8))
write('scenarios.csv',rows)
for pol in ('N3.0','D4'):
    for loaded in [False,True]:
        a=[r for r in rows if r['policy']==pol and bool(r['seed'])==loaded]
        print('scenario',pol,loaded,*(round(sum(r[k] for r in a)/len(a),4) for k in
            ['layer_ddr','layer_host','layer_nmp','layer_host_ms','layer_nmp_ms','host_floor_ms','nmp_floor_ms','link_saved_mJ_at10pJ']),
            'ratio',round(sum(r['token_scenario_host_ms'] for r in a)/sum(r['token_scenario_nmp_ms'] for r in a),4),
            'range',round(min(r['ratio'] for r in a),4),round(max(r['ratio'] for r in a),4))
