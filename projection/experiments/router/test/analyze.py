import csv,pathlib
root=pathlib.Path('out/evidence')
def read(a):
    return [{k:int(v) if k not in ('case','status') else v for k,v in r.items()} for r in csv.DictReader((root/(a+'.csv')).open())]
b=read('base')
fields='rows cycles ar bytes ar_wait r_wait pending_idle sb_wait stat7 stat8 full notdue simul conflicts scan window grants early'.split()
print(*fields,'bytes/cycle rows/kcycle faster tied slower')
def show(name,x,y):
    f=lambda k:sum(i[k] for i in x)
    d=[i['cycles']-j['cycles'] for i,j in zip(x,y)]
    print(name,*(f(k) for k in fields),round(f('bytes')/f('cycles'),4),round(1000*f('rows')/f('cycles'),4),sum(a<0 for a in d),d.count(0),sum(a>0 for a in d))
for arm in ['base','compact','d8','d32','pf1','pf2','split','both']:
    if not (root/(arm+'.csv')).exists(): continue
    a=read(arm)
    if len(a)!=76: continue
    assert all(i[k]==j[k] for i,j in zip(a,b) for k in ['case','seed','ar','bytes','rows','status'])
    if arm in ('compact','split','both'): assert a==b
    show(arm,a,b)
    for seed in (2,7):
        show(str(seed),[i for i in a if i['seed']==seed],[i for i in b if i['seed']==seed])
    if arm in ('base','d8','d32','pf1','pf2'):
        for name in ['gu_syn_N30','few_cap','max_plan','qkv_N30']:
            for seed in (2,7):
                pick=lambda x:[i for i in x if i['case']==name and i['seed']==seed]
                show(name+str(seed),pick(a),pick(b))
