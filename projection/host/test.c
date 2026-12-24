#include "bitsieve.h"
#include <assert.h>
#include <stdio.h>
static uint32_t mm[32768];
static int late,ack_fault;
static uint32_t rd(void *c,uint32_t a){(void)c; assert(a<sizeof mm); if(late && a==0x15ffc)mm[1]=22;return mm[a/4];}
static void wr(void *c,uint32_t a,uint32_t d){(void)c; assert(a<sizeof mm); mm[a/4]=d;if(a==0 && d==2)mm[1]=ack_fault?22:0;}
static void fence(void *c){(void)c;}
int main(void){
    bs_io io={NULL,rd,wr,fence};
    uint32_t desc[8]={0x1000003,0x10080,0,0,0x10000,0x08000400,0,0x00800000};
    int8_t x[128]={-128,1,-1,127}; int64_t y[1024]; uint64_t counters[12];
    assert(bs_submit(&io,desc,x,128,9,0,0x10400,90000)==0);
    assert(mm[0]==1 && mm[0x11000/4]==0x7fff0180);
    assert(bs_collect(&io,9,2,y,1024,counters)==BS_WAIT);
    mm[1]=22; assert(bs_collect(&io,9,1,y,1024,counters)==BS_FATAL && mm[0]==1);
    mm[1]=10; mm[3]=9; mm[33]=256; mm[8]=42;
    mm[0x14000/4]=0xffffff80;mm[0x14004/4]=0xffffffff;
    assert(bs_collect(&io,8,1,y,1024,counters)==BS_SEQ);
    assert(bs_collect(&io,9,1,y,1024,counters)==0 && y[0]==-128 && mm[0]==2 && counters[0]==42);
    mm[1]=10;mm[0]=1;late=1;
    assert(bs_collect(&io,9,1,y,1024,counters)==BS_FATAL && mm[0]==1);
    assert(bs_submit(&io,desc,x,128,9,0,0x10400,90000)==BS_FATAL);
    late=0;mm[1]=10;ack_fault=1;
    assert(bs_collect(&io,9,1,y,1024,counters)==BS_FATAL);
    ack_fault=0;mm[1]=6;mm[7]=3; y[0]=123;
    assert(bs_collect(&io,9,1,y,1024,counters)==3 && y[0]==123);
    puts("PASS mocked MMIO, packed INT8, wait, isolation, sequence, readback, late quarantine, ACK isolation, fault");
}
