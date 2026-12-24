from pathlib import Path
s=Path('../09/quality.py').read_text()
s=s.replace('from policy import *','from policy import *\nimport attn').replace('B,T=6,128','B,T=6,64').replace('ids.shape==(B,T+1)','ids.shape==(B,129)')
s=s.replace('np.concatenate([np.arange(j,j+16) for j in [16,56,112]])','np.arange(T)')
s=s.replace("pols=['FP',*menu]","variants={'FP':('FP',0),'D4':('D4',32),'N30':('N30',32),'N40':('N40',32),'Long':('N40',256),'FloatAtt':('N40',0)}\npols=list(variants)")
s=s.replace('plans[pol+', 'plans[label+').replace('    for pol in pols:', '    for label,(pol,bs) in variants.items():').replace('h[pol]','h[label]').replace('drift.append([pol,','drift.append([label,')
s=s.replace('Q.block(h[label],l,linear,cs).astype', '(attn.block(h[label],l,linear,cs,bs) if bs else Q.block(h[label],l,linear,cs)).astype')
s=s.replace("['FP','Head8',*menu]","['FP','Head8',*pols[1:]]")
Path('quality.py').write_text(s)
