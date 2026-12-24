import sys
from pathlib import Path
import numpy as np
root=Path('../../..')
sys.path[:0]=[str(root/'model'),str(root/'model/golden')]
import bitsieve_a3 as A
menu={'D4':(A.M3,4,0),'N30':(A.M1,3,.05),'N40':(A.M1,4,.15),'R425':(A.M1,4.25,.0625)}
def tiers(x,pol):
    mode,B,r=menu[pol]
    return A.front_end(x,*A.budgets(mode,B,r,len(x)),mode)['tiers']
