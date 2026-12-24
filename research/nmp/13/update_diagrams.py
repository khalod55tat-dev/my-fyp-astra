from pathlib import Path
import csv
rows=list(csv.DictReader(open('tokens.csv')))
def value(period,side):
    r,=[r for r in rows if (r['policy'],r['ctx'],r['period'],r['bridge'],r['side'])==('N40','4096',str(period),'3',side)]
    return f"{float(r['ms']):.3f}"
s=Path('../12/diagrams.py').read_text()
for a,b in [
 ('Matched N4.0 decode scenario   /   4,096 positions   /   one active cluster   /   9.6 GB/s payload','Modeled N4.0 decode   /   4,096 positions   /   one active cluster   /   three outstanding bursts (B3)'),
 ('67.011 ms',value(12,'host')+' ms at 6.4 GB/s     ·     '+value(8,'host')+' ms at 9.6 GB/s'),
 ('60.404 ms',value(12,'near')+' ms at 6.4 GB/s     ·     '+value(8,'near')+' ms at 9.6 GB/s'),
 ('text(50,y-50,1000','text(50,y-50,1340'),
 ('C12 admission','B3 admission'),
 ('12 foreground lines','3 bursts globally'),
 ('Full slots stop FIFO consumption. Outstanding bursts retain their credits until the last response is forwarded.','Release global credit on the final ordered beat. Keep the local slot until its data has been forwarded.'),
 ('BitSieve.drawio','BitSieve_B3.drawio')]:
    assert a in s
    s=s.replace(a,b)
exec(compile(s,'B3_diagrams','exec'))
