from pathlib import Path
s=Path('../09/run.py').read_text()
s=s[:s.index('cases=')]+"""cases=read('cases.json')
"""+s[s.index('bg='):]
s=s.replace('ram09','ram10').replace('pace,policy=t','pace,policy,mac,slots=t').replace("    bound=20",'''    # Full block available before dependent QK, softmax and AV. Conservative serial service.
    bs=c['bs']
    cost=4096*bs//mac+6*bs+24+128+16
    bound=20''').replace('env=dict(BS_COUNT','env=dict(KV_COST=str(cost),KV_SLOTS=str(slots),BS_COUNT')
s=s.replace('+259*5+260*5','+cost*5').replace('y-x>=1300','y-x>=cost*5').replace('return dict(case=n','return dict(mac=mac,slots=slots,compute_cycles=cost,case=n')
s=s.replace('if len(rows)%100','if len(rows)%50')
Path('run.py').write_text(s)
