"""Recover the rejected narrow runs with a fixed capped release schedule."""
from pathlib import Path
import itertools,sys
import run
run.sim=Path(sys.argv[1]).resolve()
run.fixed='narrow'
run.bg_lines=65536
tasks=list(itertools.product(['L0_qkv_N3.0'],['ChRaBaRoCo'],[7],[4,8],[0,8],[1,4]))
run.schedule(tasks,'stress.csv')
