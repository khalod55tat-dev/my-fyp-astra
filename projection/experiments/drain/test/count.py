import csv,subprocess
print('case,seed,writes,revisits,changed24,removed,changed22')
for r in list(csv.reader(open('evidence/base.csv')))[1:]:
    k,s=r[:2]
    lines=subprocess.check_output(['build/mon/Vbs_core','cases/'+k,s,'16'],text=True).splitlines()
    assert ','.join(r[1:]) in lines
    acts=[list(map(int,l.split(',')[1:])) for l in lines if l.startswith('ACT,')]
    assert len(acts)==4
    w,n,c,u=map(sum,zip(*acts))
    print(k,s,w,n,c,u,c-u,sep=',')
