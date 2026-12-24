#ifndef BS_RELOCATE_H
#define BS_RELOCATE_H
#include "bitsieve.h"
/* Input offsets refer to byte zero of the DDR image. Only relocation and
   region geometry are checked here. Shape/flags/budgets still go to RTL.
   In-place use is supported. Failure never changes the destination. */
static inline int bs_relocate(uint32_t *dst,const uint32_t *src,uint32_t base,uint32_t bytes){
    if(!src || !dst || (base&4095u) || !bytes || (uint64_t)base+bytes>(1ULL<<32))return BS_ARGS;
    unsigned mode=src[0]&3u,d=src[1]&65535u,t=src[1]>>16;
    if(mode==2 || d<128 || d>4096 || (d&127) || !t || t>6 || (mode!=1 && src[3]))return BS_ARGS;
    uint32_t tmp[8];
    for(unsigned j=0;j<8;j++)tmp[j]=src[j];
    uint64_t end[5]={0};
    for(unsigned j=2;j<=4;j++){
        if(j==3 && mode!=1)continue;
        uint64_t start=src[j];
        end[j]=start+(uint64_t)d*t*(j==4?8:512);
        if((start&4095u)||end[j]>bytes)return BS_ARGS;
        for(unsigned i=2;i<j;i++)
            if(start<end[i] && src[i]<end[j])return BS_ARGS;
        tmp[j]=(uint32_t)(base+start);
    }
    for(unsigned j=0;j<8;j++)dst[j]=tmp[j];
    return BS_OK;
}
#endif
