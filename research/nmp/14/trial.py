"""Run from 14. All stimuli and the Ramulator frontend are unchanged from 13."""
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here.parent/'13')
sys.path.insert(0,'.')
import jobs as j
import ledger as l
def jobs(mode):
    for t in j.suite(3,[0,12,8,11,10,9] if mode=='rate' else [0,12,8]):
        yield (*t[:6],mode,*t[7:])
if __name__=='__main__':
    j.setup(sys.argv[1])
    for mode in ('rate','fixed'):
        j.simulate(list(jobs(mode)),here/(mode+'.csv'))
