"""Byte bounds for the proposed time-shared scratch. No physical RAM rounding."""
import run
shared=dict(response=4*8*256,fifo=4*4*64,control_tags=4096,vector_ROM_scratch=16384)
gemv=dict(x=4096,plan=4128*4,operands=4*4096*2,group=4*2*1024*4,
    partial=4*2*1024*5,output=6144*36//8,scales=2*1024*2,planner=8192)
attention=dict(KV=2*256*256,scales=2*8*256,query=2112,state=16*128*4+16*8,
    scores=2*256*4*3,u8=512,partials=4*2*128*4,output=2112)
small=dict(KV=2*32*2048,scales=2*32*32,query=2112,state=16*128*4+16*8,
    scores=16*32*4*3,u8=512,partials=16*128*4,output=2112)
rows=[]
for mode,s in [('projection_or_head',gemv),('one_head_256',attention),('all_heads_32',small)]:
    off=0
    for k,b in (shared|s).items():
        off=(off+255)//256*256
        rows.append(dict(mode=mode,region=k,base=off,size=b,end_excl=off+b))
        off+=b
    print(mode,off,'spare',262144-off)
    assert off<=262144
run.write('scratch.csv',rows)
