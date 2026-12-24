#include "relocate.h"
#include <stdio.h>
#include <assert.h>
#include <string.h>
int main(int argc,char **argv){
    assert(argc==4);
    for(int k=1;k<4;k++){
        FILE *f=fopen(argv[k],"rb");assert(f);
        uint32_t x[8],y[8],old[8];assert(fread(x,4,8,f)==8);fclose(f);
        uint32_t span=135168,base=0u-span;
        assert(!bs_relocate(y,x,base,span));
        assert(y[2]==base+x[2] && y[4]==base+x[4] && y[3]==((x[0]&3)==1?base+x[3]:0));
        memcpy(old,y,sizeof y);
        assert(bs_relocate(y,x,base+4096,span)==BS_ARGS);
        assert(bs_relocate(y,x,1,span)==BS_ARGS);
        assert(bs_relocate(y,x,0,1)==BS_ARGS);
        assert(!bs_relocate(x,x,base,span)&&!memcmp(x,old,sizeof x));
        x[4]=x[2]=0;x[3]=0;
        assert(bs_relocate(y,x,0,span)==BS_ARGS && !memcmp(y,old,sizeof y));
    }
    puts("PASS relocation D4 N30 N40, exact 4 GiB end, overflow, alignment, bounds, alias, in-place and preserved destination");
}
