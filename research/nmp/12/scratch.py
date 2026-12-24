"""Logical capacity and bank contract, prior O(1) tiling and full-size plan bounds."""
from run import write
regions=[
('response',4*8*256,'4 ordered queues; 8 burst slots each'),
('fifo',4*4*64,'4 x 4 lines; 16 B per slice per cycle'),
('control',4096,'tags, counters, unit boundaries and owner state'),
('vector',16384,'reserved for vector tables and scratch'),
('x',4096,'4 bytes/cycle on each of two passes'),
('plan',4128*4,'one 32-bit entry per cycle'),
('operand',4*4096*2,'per-slice replica with activation and tier'),
('group',4*2*1024*3,'32 x 24-bit 1R1W banks per copy; 22 live bits'),
('partial',4*2*1024*5,'4 x 40-bit 1R1W banks per copy; 36 live bits'),
('output',6144*36//8,'4 x 36-bit words/cycle; reused for greedy retirement'),
('scale',4*2*1024,'16 B writes and 4 B drain reads on different copies'),
('head_scale',2*2048,'FP16 scales; two tile parities'),
('planner',8192,'activation bins and allocation scratch'),
('pair',4*2*512,'per slot 2 x 256 B planes; 128-bit write or 2 x 64-bit read'),
('packing',128,'1024-bit elastic packer')]
off=0;rows=[]
for name,n,port in regions:
    off=(off+255)//256*256
    rows.append(dict(name=name,base=off,size=n,end_excl=off+n,port=port))
    off+=n
print('projected size, slack',off,262144-off)
assert off<=262144
write('scratch.csv',rows)
# A physical implementation still has to realize the ports. Check the proposed indexing.
for lanes in (32,4):
    assert all(len({r%lanes for r in range(i,i+lanes)})==lanes for i in range(0,1024,lanes))
    assert len({(r%lanes,r//lanes) for r in range(1024)})==1024
# Issue row block k once per pair. The next dependent update is >=32 cycles later.
for interval in (32,40,64):
    writes={};pres=[]
    for j in range(256):
        for i in range(32):
            t=j*interval+i
            if i in writes:assert writes[i]<t
            writes[i]=t+3
            pres.append(t)
    assert len(set(pres))==8192
print('bank coverage and read-after-write distance OK')
