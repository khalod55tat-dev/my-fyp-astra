from jobs import *
def precision():
    for pol in ['D4','N30']:
        for t in suite(3,[0,8,12],ctx=(),policy=pol):
            if t[0]!='I8':yield t
if __name__=='__main__':
    setup(sys.argv[1]);simulate(list(precision()),'precision.csv')
