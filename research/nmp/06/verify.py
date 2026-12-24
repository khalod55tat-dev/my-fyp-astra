from run import *
import run
run.sim=Path(sys.argv[1]).resolve()
run.cases.update(json.loads(Path('full_cases.json').read_text()))
def replay(r):
    got=run.run((r['case'],r['mapping'],int(r['seed']),int(r['depth']),int(r['L']),int(r['mode'])))
    assert {k:str(v) for k,v in got.items()}==r
for file,step in [('raw',29),('full_raw',31),('stress',11),('matched',19),('sample',1),('raw_first',13),('sample_first',1)]:
    r=list(csv.DictReader(open(file+'.csv')))[::step]
    run.first='first' in file
    with ThreadPoolExecutor(7) as pool:list(pool.map(replay,r))
    print(file,len(r),'matched')
