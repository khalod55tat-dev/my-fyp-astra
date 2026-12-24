import subprocess as sp,csv,sys,concurrent.futures as cf
from pathlib import Path
d=Path(sys.argv[1]).resolve()
arm=sys.argv[2]
exe=d/(arm+'-bin')/'Vbs_projection'
v=d/'vectors'
def run(*args):
 return sp.check_output([exe,v,*args],text=True).splitlines()
def job(line):
 name,s,*vals=line.split(',')
 lines=run('metrics',name,s)
 assert len(lines)==7 and lines[0].startswith('PASS ') and lines[1]=='METRIC '+line.replace(',',' '),lines
 def extract(tag,n):
  rows=[list(map(int,l.split()[1:])) for l in lines if l.startswith(tag+' ')]
  assert len(rows)==n
  return [sum(x) for x in zip(*rows)]
 slots,op,dr,fresh,red,tx,ty,tr=extract('PROBE',4)
 ts,tv,blocked=extract('RED',1)
 assert slots==4*int(vals[0]) and red==4*tv==int(vals[4])
 assert op+dr//4==int(vals[7])
 gated=arm in ('ce','both','mask')
 return [name,s,slots,op,dr,fresh,red,op if gated else slots*4,4*(dr-fresh+red) if gated else slots*8,tx,ty,tr,ts,tv,blocked]
root=Path('logs/s05/S05-direct')
ref=root.with_suffix('.csv').read_text().splitlines()[1:]
assert len(ref)==76
with cf.ThreadPoolExecutor(3) as pool:rows=list(pool.map(job,ref))
keys='case seed slice_cycles operands drain first reduce x_reads y_reads x_flips y_flips rr_flips sum_flips valid_sum y_stall'.split()
with (d/(arm+'.csv')).open('w') as f:
 w=csv.writer(f);w.writerow(keys);w.writerows(rows)
print(arm,'PASS 76 exact comparisons to S05-direct.csv',dict(zip(keys[2:],map(sum,zip(*(r[2:] for r in rows))))),flush=True)
edge=run('boundary')
assert [x for x in edge if x.startswith('PASS ')]==root.with_suffix('.edge').read_text().splitlines()
with (d/(arm+'.log')).open('w') as f:
 for seq in (edge,run('chain',*[l.split(',')[0] for l in ref[::4]]),run('faults'),*[run('race',str(i)) for i in range(1,7)]):
  print(*seq,sep='\n',file=f)
print(arm,'PASS boundary chain faults race')
