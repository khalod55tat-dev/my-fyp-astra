"""Read-only audit from a freshly restored candidate root."""
from pathlib import Path
import csv,hashlib,subprocess,tempfile
def run(*cmd,**kw): subprocess.run(cmd,check=True,**kw)
def require(x,msg):
 if not x:raise SystemExit(msg)
run('sha256sum','--quiet','-c','SHA256SUMS')
run('sha256sum','--quiet','-c','../provenance/profile.sha256',cwd='core')
def hashes(f):
 return {p.removeprefix('./'):h for h,p in map(str.split,Path(f).read_text().splitlines())}
old=hashes('provenance/s05/profile.sha256')
new=hashes('provenance/profile.sha256')
require(old.keys()==new.keys() and [p for p in old if old[p]!=new[p]]==['rtl/bs_lanes.sv'],'unexpected profile delta')
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'bs_lanes.sv'
 run('patch','--batch','--fuzz=0','-R','-o',path,'core/rtl/bs_lanes.sv',stdin=open('provenance/lanes_20261223.patch'))
 require(hashlib.sha256(path.read_bytes()).hexdigest()==old['rtl/bs_lanes.sv'],'reverse patch failed')
 root=Path('experiments/lanes')
 for a in ['share','ce','both','mask']:
  dst=Path(d)/(a+'.sv')
  run('patch','--batch','--fuzz=0','-o',dst,path,stdin=open(root/(a+'.patch')))
  if a=='share':
   s=Path('core/rtl/bs_lanes.sv').read_text()
   require(s.split('`ifdef BS_ASSERT')[0]+s.split('`endif\n',1)[1]==dst.read_text(),'unexpected synthesis delta')
log=Path('logs/build_20261223')
for k in ['direct','pins']:
 for ext in ['csv','edge','smoke']:
  ref=log/f'base-{k}.{ext}'
  require(ref.read_bytes()==(log/f'new-{k}.{ext}').read_bytes(),str(ref))
  if ext!='smoke':require(ref.read_bytes()==Path(f'logs/s05/S05-{k}.{ext}').read_bytes(),'historical mismatch')
 r=list(csv.DictReader((log/f'new-{k}.csv').open()))
 require(len(r)==76 and len(set(x['case'] for x in r))==19 and len(set((x['case'],x['seed']) for x in r))==76 and {x['seed'] for x in r}=={'1','2','3','7'},'coverage')
 for x in r:require(int(x['bytes'])==16*int(x['stat2'])==16*int(x['stat3'])==256*int(x['stat5']),'accounting')
 print('PASS',k,len(r),'jobs',sum(int(x['rows']) for x in r),'rows')
require('PASS both interfaces' in (log/'regression.log').read_text(),'incomplete broad test')
require('PASS dropped carry' in (log/'lane.log').read_text(),'missing mutation')
require((log/'image.log').read_text().count('PASS ')==9,'incomplete host recovery')
print('PASS restored profile, reverse patch, isolated alternatives and archived comparisons')
