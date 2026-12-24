"""Dependency-ordered service assumptions. No free simultaneous vector passes."""
def phases(width=16,add_latency=4):
    assert width in (8,16) and add_latency>=1
    # 2 queries x 256 scores, one logical 16-lane ordered sum per query.
    p=512//width
    yield 'QK 128 MAC per cycle plus pipeline',512+8
    for name in ['int to FP','multiply sK','multiply query factor and track maximum']:
        yield name,p+16
    yield 'finish maximum and update running max',8
    yield 'subtract maximum',p+16
    yield 'exp2',p+16
    yield 'lane ordered sum and 4 levels',16*max(32//width,add_latency)+4*add_latency+8
    yield 'multiply sV and track maximum',p+16
    yield 'reduce peak and reciprocals',8+24
    yield 'multiply and round clamp U8',p+16
    yield 'AV 128 MAC per cycle plus pipeline',512+8
    yield '4 way partial sum',256//width+4
    yield 'alpha and running denominator',24
    for name in ['int to FP','multiply value scale','multiply previous numerator by alpha','sum numerator']:
        yield name,256//width+16
def cycles(width=16):return sum(v for k,v in phases(width))
if __name__=='__main__':
    for w in (16,8):
        print('width',w,'service',cycles(w))
        for k,v in phases(w):print(v,k)
    print('extra final normalization cycles, width 16',24+128+16)
