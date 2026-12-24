from jobs import *
def controls():
    for b in [4,5]:
        for pol in ['D4','N30']:
            for j in suite(b,[8,0],ctx=(),policy=pol):
                if j[0]!='I8':yield j
def short():
    for b in [4,5,6]:
        for j in suite(b,[8,0,4],ctx=(512,)):
            if 'stride' in j[0]:yield j
if __name__=='__main__':
    setup(sys.argv[1])
    for f in [controls,short]:simulate(list(f()),f.__name__+'.csv')
