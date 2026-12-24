"""Sample EXEC, channel stalls and snapshots on the integrated testbench."""
import sys,subprocess,csv,concurrent.futures,pathlib
exe,vectors,out=sys.argv[1:]
cases=sorted(p.name for p in pathlib.Path(vectors).iterdir() if (p/'sp.bin').exists())
assert len(cases)==19
def job(args):
    name,s=args
    lines=subprocess.check_output([exe,vectors,'metrics',name,str(s)],text=True).splitlines()
    assert len(lines)==2 and lines[0].startswith('PASS ') and lines[1].startswith('METRIC ')
    fields=lines[1].split()[1:]
    assert fields[:2]==[name,str(s)] and len(fields)==19
    return fields
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    rows=list(pool.map(job,[(n,s) for n in cases for s in (1,2,3,7)]))
names='case seed exec ar_wait r_wait bytes rows'.split()+['stat'+str(i) for i in range(12)]
with open(out,'w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(names)
    w.writerows(rows)
print('PASS',len(rows),*(k+'='+str(sum(int(r[i]) for r in rows)) for i,k in enumerate(names) if i>1))
