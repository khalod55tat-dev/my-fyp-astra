from pathlib import Path
s=Path('quality.py').read_text().replace('B,T=6,64','B,T=6,128').replace('pos=np.arange(T)','pos=np.arange(64,128)')
s=s[:s.index('variants=')]+"""variants={'FP':('FP',0),'Medium':('N40',64),'Long':('N40',256)}
"""+s[s.index('pols='):]
for n in ['scores.csv','plans.npz','drift.csv']:s=s.replace(n,'later_'+n)
Path('later.py').write_text(s)
