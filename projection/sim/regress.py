"""Run full integrated transactions in separate Verilator processes."""
import concurrent.futures, pathlib, subprocess, sys
exe, vectors = sys.argv[1:]
cases = sorted(p.name for p in pathlib.Path(vectors).glob('*') if (p/'sp.bin').exists())
assert len(cases)==19, cases
def run(task):
    args=[exe,vectors,*task]
    p=subprocess.run(args,capture_output=True,text=True)
    if p.returncode or not p.stdout.startswith("PASS"):
        raise RuntimeError(f"{args[2:]} {p.stdout} {p.stderr}")
    return p.stdout
tasks=[(name, str(seed)) for name in cases for seed in (1,2,3,7)]
with concurrent.futures.ThreadPoolExecutor(4) as pool:
    logs=list(pool.map(run,tasks))
for log in logs: print(log,end='')
print('Independent policy runs:',len(logs),'rows:',sum(int(line.split('checked_rows=')[1]) for line in logs))
print(run(('faults',)),end='')
print('Continuous session without reset')
print(run(('chain',*cases)),end='')
for i in range(1,7): print(run(('race',str(i))),end='')
print(run(('driver',)),end='')
