from run import *
import statistics as st
def data(name):
    with open(name+'.csv') as f:
        return [{k:(v if k in ['case','mapping','tiles'] else float(v) if k in ['read_queue_len_avg','avg_read_latency'] else int(v)) for k,v in r.items()} for r in csv.DictReader(f)]
def measure(r,rate=8):
    c=cases[r['case']]; H=r['L']!=0
    if H:assert rate==r['L']
    I=c['policy']=='I8'; N=c['policy']=='N30'; j=r['layout']
    setup=c['input']//2+8+c['entries'] if N else 0
    plan=(c['entries']+15)//16 if N else 0
    frames=2+(plan if H else c['input']//64+(1 if I else c['rows']*36//512))
    B=64*r['fg']; link=64*frames+B*H
    ticks=r['reduced']+240+5*(setup+int(j!=0))+rate*frames
    if I:
        t=list(map(int,r['tiles'].split()))
        assert len(t)==149 and t[-1]==r['reduced'] and min(v-u for u,v in zip(t,t[1:]))>=1300+5*(8+1024)
        ticks+=5*(8+384)
    assert B==256*c['bursts'] and r['checked']==r['fg']+r['bg']==r['num_read_reqs']
    assert not r['pending'] and not r['num_write_reqs']
    return dict(case=r['case'],policy=c['policy'],mapping=r['mapping'],seed=r['seed'],depth=r['depth'],L=r['L'],layout=j,offset=r['offset'],
        ticks=ticks,us=ticks/1200,serialized_us=(ticks+5*r['moves']*(j!=0))/1200,DDR_AXI_B=B,background_B=64*r['bg'],link_B=link,framed_B=link*66//64,
        useful_GBps=B*1.2/ticks,banks=r['mask'].bit_count(),fg_latency=r['fg_latency']/r['fg'],bg_latency=r['bg_latency']/max(r['bg'],1),
        hit=r['row_hits']/r['checked'],conflict=r['row_conflicts']/r['checked'],queue=r['read_queue_len_avg'],page_runs=r['moves'])
def mean(a,k):return st.mean(r[k] for r in a)
def tot(a,k='us'):return sum(r[k] for r in a)
def filt(rows,**kw):return [r for r in rows if all(r[k]==v for k,v in kw.items())]
def key(r):return tuple(r[k] for k in ['case','mapping','seed','depth','L','layout','offset'])
def report(groups):
    out=[]
    for keyvals,a in groups:
        z=filt(a,L=0);h=filt(a,L=8)
        assert len(z)==len(h)>0
        b=dict(**keyvals,n=len(z),host_us=mean(h,'us'),near_us=mean(z,'us'),placement=tot(h)/tot(z),
            host_B=mean(h,'link_B'),near_B=mean(z,'link_B'),DDR_AXI_B=mean(z,'DDR_AXI_B'),host_GBps=tot(h,'DDR_AXI_B')/tot(h)/1000,near_GBps=tot(z,'DDR_AXI_B')/tot(z)/1000)
        assert tot(h,'DDR_AXI_B')==tot(z,'DDR_AXI_B')
        for prefix,rs in [('H',h),('N',z)]:
            for k in ['hit','conflict','queue','fg_latency','bg_latency','background_B','banks','serialized_us']:
                b[prefix+'_'+k]=mean(rs,k)
        out.append(b)
    return out
M=maps[1]
A={};R={}
# All saved series must be present for the report.
for n,expected in [('head',24),('kernel',1152),('offset',576),('layers',1344),('adversary',17),('fast',48),('stream',192),('cross',84)]:
    assert Path(n+'.csv').exists()
    r=data(n)
    assert len(r)==len(set(map(key,r)))==expected
    R[n]=r;A[n]=[measure(x,x['L'] or 8) for x in r]
    print(n,len(r),tot(r,'checked'))
print('jobs',sum(map(len,R.values())),'reads',sum(tot(a,'checked') for a in R.values()))
write('metrics.csv',sum(A.values(),[]))
if 'head' in A:
    h=report((dict(d=d,j=j),filt(A['head'],depth=d,layout=j)) for d,j in itertools.product([4,8],[0,1,2]))
    write('head_summary.csv',h)
    for r in h: print('head',r['d'],r['j'],*[round(r[k],5) for k in ['host_us','near_us','placement','N_hit','N_conflict','N_fg_latency','N_queue']])
if 'kernel' in A:
    ix={key(r):r for r in R['kernel']}
    eq=0
    for r in filt(R['kernel'],layout=1,mapping=M,seed=0):
        y=ix[r['case'],maps[0],0,4,r['L'],0,0]
        assert all(r[k]==y[k] for k in r if k not in ('layout','mapping'))
        eq+=1
    print('exact Ro quiet matches',eq)
    groups=[]
    for p,m,loaded,j in itertools.product(['N30','D4'],maps,[True,False],[0,1,2,4]):
        groups.append((dict(policy=p,map=m,loaded=loaded,j=j),[r for r in filt(A['kernel'],policy=p,mapping=m,layout=j) if bool(r['seed'])==loaded]))
    k=report(groups);write('kernel_summary.csv',k)
    for r in k:
        if r['loaded'] and (r['map']==M or r['policy']=='N30'): print('kernel',r['policy'],r['map'],r['j'],*[round(r[f],4) for f in ['host_us','near_us','placement','N_banks','N_hit','N_conflict','N_fg_latency','N_queue']])
if 'offset' in A:
    o=report((dict(p=p,d=d,o=o,j=j),filt(A['offset'],policy=p,depth=d,offset=o,layout=j)) for p,d,o,j in itertools.product(['N30','D4'],[4,8],[4096,0x1234000,0xfffc000],[0,1,2]))
    write('offset_summary.csv',o)
    for j in [0,1,2]:
        b=[r['placement'] for r in filt(o,j=j,p='N30')]
        print('offset range N30',j,min(b),max(b))
if 'layers' in A:
    tok=[]
    for hd,nd,j in itertools.product([4,8],[4,8],[0,1,2]):
        H=filt(A['layers'],depth=hd,L=8,layout=j);N=filt(A['layers'],depth=nd,L=0,layout=j)
        assert len(H)==len(N)==112 and tot(H,'DDR_AXI_B')==tot(N,'DDR_AXI_B')==168591360
        h=filt(A['head'],depth=hd,L=8,layout=j);z=filt(A['head'],depth=nd,L=0,layout=j)
        def service(m,v,k='us'):return tot(m,k)+mean(v,k)
        ht=service(H,h)/1000+1.8;nt=service(N,z)/1000+1.8
        w=service(H,h,'link_B');u=service(N,z,'link_B')
        b=dict(hd=hd,nd=nd,layout=j,host_layers=tot(H)/1000,nmp_layers=tot(N)/1000,layer_ratio=tot(H)/tot(N),
            host_ms=ht,nmp_ms=nt,ratio=ht/nt,host_link=w,nmp_link=u,DDR_AXI_B=service(H,h,'DDR_AXI_B'),
            H_bg=service(H,h,'background_B'),N_bg=service(N,z,'background_B'),H_serial_ms=service(H,h,'serialized_us')/1000+1.8,
            N_serial_ms=service(N,z,'serialized_us')/1000+1.8,link_mJ10=(w-u)*66/64*8e-8,onebank=sum(r['banks']==1 for r in N),
            allbanks=sum(r['banks']==16 for r in N),page_runs=service(N,z,'page_runs'))
        tok.append(b)
        if hd>=nd:print('token',hd,nd,j,*[round(b[f],5) for f in ['host_layers','nmp_layers','layer_ratio','host_ms','nmp_ms','ratio','N_serial_ms','onebank','allbanks']])
    write('token.csv',tok)
if 'adversary' in A:
    o=report((dict(o=o,j=j),filt(A['adversary'],offset=o,layout=j)) for o,j in [*itertools.product([4096,0xfffc000],[0,1,2]),(0,4)])
    write('head_offset.csv',o)
    for r in o:print('head offset',r['o'],r['j'],round(r['near_us'],2),round(r['placement'],5))
if 'fast' in A:
    for group,p in [('head','I8'),('kernel','N30'),('kernel','D4')]:
        for j in (0,1,2):
            h=filt(A['adversary' if group=='head' else 'fast'],L=4,policy=p,layout=j)
            z=[measure(r,4) for r in filt(R[group],mapping=M,layout=j,seed=131 if p=='I8' else 31,L=0,depth=8 if p=='I8' else 4) if cases[r['case']]['policy']==p]
            assert len(h)==len(z)>0
            print('fast',p,j,tot(h)/tot(z))
if 'stream' in A:
    a=report((dict(p=p,j=j),filt(A['stream'],policy=p,layout=j)) for p,j in itertools.product(['N30','D4'],[0,1,2]))
    write('stream_summary.csv',a)
    for r in a:print('train',r['p'],r['j'],r['host_us'],r['near_us'],r['placement'],r['N_bg_latency'])
if 'cross' in A:
    out=[]
    for l in range(4,9):
        h=filt(A['kernel']+A['fast']+A['cross'],policy='N30',layout=2,L=l,mapping=M)
        h=[r for r in h if r['seed']]
        z=[measure(r,l) for r in filt(R['kernel'],layout=2,L=0,mapping=M) if r['case'].startswith('L') and r['seed']]
        assert len(h)==len(z)==24
        out.append(dict(ticks_per_line=l,payload_GBps=76.8/l,host_us=mean(h,'us'),near_us=mean(z,'us'),ratio=tot(h)/tot(z)))
    write('crossover.csv',out)
