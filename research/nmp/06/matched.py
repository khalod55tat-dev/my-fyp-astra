from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
f=json.loads(Path('full_cases.json').read_text())
run.cases.update(f)
schedule([(n,m,c['seed'],d,l,0) for n,c in f.items() for m in maps
                      for d,l in [(4,8),(8,0)]],'matched.csv')
