"""Independent byte interval oracle. Check both exact edges for every legal shape."""
from random import Random
rng=Random(20261221)
def oracle(w,lo,size,wd):
    f,shape,a,b,c,xy,chain,budget=w
    mode=f&3
    d,t=shape%65536,shape//65536
    h,n=budget%65536,budget//65536
    if not (f>>24==1 and f%256 in (0,1,3) and d in range(128,4097,128)
            and 1<=t<=6 and xy==0x08000400 and not chain and 0<=h<=n<=d
            and (mode==1 or (not h and not b)) and (mode!=3 or n==d) and wd):
        return 1
    spans=[(a,512*d*t),(c,8*d*t)]
    if mode==1: spans.append((b,512*d*t))
    end=lo+size
    if not lo<end<=2**32: return 2
    for addr,length in sorted(spans):
        if addr%4096 or addr<lo or addr+length>end: return 2
        lo=addr+length
    return 0

for d in range(128,4097,128):
    for t in range(1,7):
        for m in (0,1,3):
            length=d*t*512
            scales=d*t*8
            pad=(scales+4095)//4096*4096
            span=length*(1+(m==1))+pad
            for lo in (0,2**32-span):
                for reverse in (False,True):
                    a=lo+pad if reverse else lo
                    b=a+length if m==1 else 0
                    c=lo if reverse else lo+span-pad
                    w=[0x01000000+m+(rng.randrange(65536)<<8),t*65536+d,a,b,c,0x08000400,0,d*65536+(d if m==1 else 0)]
                    size=span if reverse else span-pad+scales
                    v=w+[lo,size,1]
                    assert oracle(w,lo,size,1)==0
                    def emit(z):
                        print(*z,oracle(z[:8],*z[8:]))
                    emit(v)
                    for j in range(11):
                        for delta in (-1,1,1<<rng.randrange(32),rng.getrandbits(32)):
                            z=v.copy()
                            z[j]=(z[j]+delta)%2**32
                            emit(z)
