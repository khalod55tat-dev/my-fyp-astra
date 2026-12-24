"""Audit the S06 evidence. The scripts that actually run the RTL are separate."""
from pathlib import Path
import csv,hashlib,subprocess,sys
root=Path('logs/s06') if len(sys.argv)==1 else Path(sys.argv[1])
def check(cond,label):
 if not cond:raise SystemExit('failed '+str(label))
def run(*args,**kw):subprocess.run(args,check=True,**kw)
if len(sys.argv)==1:
 run('sha256sum','--quiet','-c','SHA256SUMS')
 run('sha256sum','--quiet','-c','../provenance/profile.sha256',cwd='core')
 run('python3','sim/audit_20261223.py')
for tag in ['direct','pins']:
 for rev in ['S04','S05','new']:
  prefix=rev+'-'+tag
  for ext in ['csv','stats','edge','host','faults','smoke','extreme']:
   p=root/(prefix+'.'+ext)
   check(p.read_bytes()==(root/('S05-'+tag+'.'+ext)).read_bytes(),p)
  rows=list(csv.DictReader((root/(prefix+'.csv')).open()))
  extra=[l.split()[1:] for l in (root/(prefix+'.extreme')).read_text().splitlines() if l.startswith('METRIC ')]
  check(len(rows)==76 and len(extra)==15 and len(set((a[0],a[1]) for a in extra))==15,'counts')
  check(set(a[1] for a in extra)=={'7','23','20261223'},'extra seeds')
  check(len(set((r['case'],r['seed']) for r in rows))==76,'unique')
  check(sum(l.startswith('PASS boundary') for l in (root/(prefix+'.edge')).read_text().splitlines())==20,'boundary')
  for group,data in [('standard',rows),('extra',[dict(zip(rows[0],e,strict=True)) for e in extra])]:
   check(all(int(r['bytes'])==16*int(r['stat2'])==16*int(r['stat3'])==256*int(r['stat5']) and r['stat11']=='1' for r in data),'counts')
   print(prefix,group,len(data),*[k+'='+str(sum(int(r[k]) for r in data)) for k in ('rows','exec','bytes','ar_wait','r_wait','stat7')])
for rev in ['S04','S05','new']:
 text=(root/(rev+'.hierarchy')).read_text()
 check(text.count('Found and reported 0 problems')==2 and 'End of script' in text,rev)
for name,needle,n in [('plane/lane.log','no model found: SUCCESS!',4),('plane/wrong_sign.log','model found: FAIL!',1),('lane.log','PASS 262144',2),('image.log','PASS ',9),('clean_regression.log','PASS both interfaces',1),('bd.log','PASS generated',1),('clock_after.log','PASS 7 invalid',1),('tag_mutant.log','PASS scoreboard',1)]:
 check((root/name).read_text().count(needle)==n,name)
print('PASS matched logs, structural checks, directed coverage and negative controls')
