from analyze11 import *
def jobs():
    for mode,cap in [('fixed','c12'),('fixed','c9'),('rate','c9')]:
        for l in range(28):
            for L in [8,0]:
                yield f'{l}_4096_stride',run.M,41000+l,8,L,2,mode,64,cap,128,2
def report():
    a=verify('confirm',list(jobs()))
    for mode in ['rate','fixed']:
        rows=sel(a,traffic=mode)
        if mode=='rate':rows+=sel(read('primary'),admit='c12')
        for cap in ['c9','c12']:
            def each(L,c):
                z=sel(rows,L=L,admit=c)
                for r in z:r.update(layer=int(r['case'].split('_')[0]))
                return [r for r in z if r['case'].endswith('4096_stride')]
            h=each(8,cap);n=each(0,cap);ref=each(8,'c12')
            assert len(h)==len(n)==len(ref)==28
            if mode=='fixed':assert all(r['bg']==41600 for r in h+n+ref)
            print(mode,cap,'vsSame and C12',passed(h,n),passed(ref,n))
            for k in [h,n]:
                s=stats(k,8)
                print('ms, late fraction, p99, total late, total bursts',s['us']*.028,s['late'],s['p99'],total(k,'late'),total(k,'bursts'))
if __name__=='__main__':
    if len(sys.argv)>1:
        run.sim=run.Path(sys.argv[1]).resolve()
        run.schedule('confirm.csv',list(jobs()),6)
    report()
