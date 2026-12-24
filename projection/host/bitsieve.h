#ifndef BITSIEVE_H
#define BITSIEVE_H
#include <stdint.h>
#include <stddef.h>
/* Map a 128 KiB device aperture. Platform callbacks must implement ordered,
   little-endian MMIO and report bus errors through the platform fault handler.
   Synchronize the DDR image for device reads before calling bs_submit. */
typedef struct {
    void *ctx;
    uint32_t (*read)(void *, uint32_t);
    void (*write)(void *, uint32_t, uint32_t);
    void (*fence)(void *);
} bs_io;
enum { BS_OK=0, BS_ARGS=-1, BS_BUSY=-2, BS_WAIT=-3, BS_FATAL=-4,
       BS_SEQ=-5, BS_ACCOUNT=-6 };
static inline int bs_submit(const bs_io *io, const uint32_t desc[8], const int8_t *x,
                            size_t nx, uint32_t seq, uint32_t base, uint32_t bytes,
                            uint32_t timeout){
    if (!io || !io->read || !io->write || !io->fence || !desc || !x || !timeout || !bytes || (uint64_t)base+bytes>(1ULL<<32)
        || nx<128 || nx>4096 || (nx&127) || nx!=(desc[1]&65535u)) return BS_ARGS;
    void *c=io->ctx;
    uint32_t state=io->read(c,4);
    if(state&16) return BS_FATAL;
    if(state) return BS_BUSY;
    io->write(c,8,seq); io->write(c,16,base); io->write(c,20,bytes); io->write(c,24,timeout);
    for(unsigned i=0;i<8;i++) io->write(c,0x10000+4*i,desc[i]);
    for(unsigned i=0;i<nx;i+=4){
        uint32_t w=0;
        for(unsigned j=0;j<4;j++) w|=(uint32_t)(uint8_t)x[i+j]<<(8*j);
        io->write(c,0x11000+i,w);
    }
    io->fence(c); io->write(c,0,1); io->fence(c);
    return BS_OK;
}
/* Positive results report a drained hardware error. BS_WAIT allows another
   poll. BS_FATAL requires external isolation and a coordinated reset.
   Treat y and counts as provisional until this function returns BS_OK.
   MMIO callbacks must trap and abort on SLVERR, including during readback. */
static inline int bs_collect(const bs_io *io,uint32_t seq,uint32_t polls,
                            int64_t *y,size_t rows,uint64_t counts[12]){
    if(!io || !io->read || !io->write || !io->fence || !y || !counts || !rows || rows>6144 || rows%1024) return BS_ARGS;
    void *c=io->ctx;
    uint32_t s=0;
    while(polls--){ s=io->read(c,4); if(s&2) break; }
    if(!(s&2)) return BS_WAIT;
    if(s&16) return BS_FATAL;
    if(io->read(c,12)!=seq) return BS_SEQ;
    int rc=(int)io->read(c,28);
    if((rc!=0)!=((s&4)!=0) || rc<0 || rc>6 || (rc && (s&8)))
        return (io->read(c,4)&16) ? BS_FATAL : BS_ACCOUNT;
    for(unsigned i=0;i<12;i++){
        uint64_t lo=io->read(c,32+8*i);
        counts[i]=lo|((uint64_t)io->read(c,36+8*i)<<32);
    }
    if(!rc){
        if(!(s&8) || io->read(c,132)!=rows/4) return BS_ACCOUNT;
        for(unsigned i=0;i<rows;i++){
            uint64_t lo=io->read(c,0x14000+8*i);
            uint64_t v=lo|((uint64_t)io->read(c,0x14004+8*i)<<32);
            y[i]=(v>>63) ? -1-(int64_t)(~v) : (int64_t)v;
        }
    }
    // A late framing fault can invalidate a previously successful completion.
    io->fence(c);
    uint32_t final_state=io->read(c,4);
    if(final_state&16) return BS_FATAL;
    if(final_state!=s || io->read(c,12)!=seq) return BS_ACCOUNT;
    io->fence(c); io->write(c,0,2); io->fence(c);
    final_state=io->read(c,4);
    if(final_state&16) return BS_FATAL;
    if(final_state) return BS_ACCOUNT;
    return rc;
}
#endif
