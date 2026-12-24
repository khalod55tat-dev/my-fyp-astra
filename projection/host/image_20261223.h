#ifndef BS_IMAGE_20261223_H
#define BS_IMAGE_20261223_H
#include "relocate.h"
/* One owner, resident device-synchronized image, relative descriptor.
   This helper never retries, acknowledges a fault, or initiates a reset.
   The caller must supply all eight words and nx signed bytes. */
static inline int bs_submit_image(const bs_io *io,const uint32_t rel[8],
        const int8_t *x,size_t nx,uint32_t seq,uint32_t base,
        uint32_t bytes,uint32_t watchdog){
    uint32_t desc[8];
    int rc=bs_relocate(desc,rel,base,bytes);
    if(rc!=BS_OK)return rc;
    return bs_submit(io,desc,x,nx,seq,base,bytes,watchdog);
}
#endif
