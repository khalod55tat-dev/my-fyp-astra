// Model the scratchpad in logical 32-bit words, independent of the bank mapping.
#include "Vbs_scratch.h"
#include <array>
#include <cstdint>
#include <iostream>
#include <random>
#include <stdexcept>
int main(){
    Vbs_scratch t;
    std::array<uint32_t,16384> ref{};
    std::mt19937 rng(0xbee5);
    unsigned clocks=0,collisions=0,parallel=0;
    uint32_t old=0;
    bool known=false;
    auto step=[&](){
        t.clk=0;t.eval();
        if(known && t.rd!=old)throw std::runtime_error("asynchronous read or hold violation");
        if(t.re){old=ref[t.ra];known=true;}
        if(t.y_fire){
            ++parallel;
            for(int k=0;k<4;k++){
                unsigned q=t.ya+16*k;
                int b=36*k;
                uint64_t bits=uint64_t(t.yd[b/32]) | (uint64_t(t.yd[b/32+1])<<32);
                uint64_t v=(bits>>(b%32))&((1ULL<<36)-1);
                if(v&(1ULL<<35)) v|=~((1ULL<<36)-1);
                ref[2*q]=uint32_t(v);ref[2*q+1]=uint32_t(v>>32);
            }
        }else{
            if(t.re && t.ra==t.wa && t.strobes)++collisions;
            for(int i=0;i<4;i++)if(t.strobes>>i&1){
                uint32_t mask=255u<<(8*i);
                ref[t.wa]=(ref[t.wa]&~mask)|(t.wd&mask);
            }
        }
        t.clk=1;t.eval();++clocks;
        if(known && t.rd!=old)throw std::runtime_error("unexpected synchronous data at "+std::to_string(clocks));
    };
    t.re=0;t.y_fire=0;t.strobes=15;
    for(unsigned i=0;i<16384;i++){t.wa=i;t.wd=rng();step();}
    for(unsigned i=0;i<50000;i++){
        t.wa=rng()%16384;t.wd=rng();t.re=(rng()%8!=0);
        t.ra=i%4==0?t.wa:rng()%16384;
        t.y_fire=i%5==1;t.strobes=t.y_fire?0:rng()%16;
        t.ya=2048+64*(rng()%96)+rng()%16;
        for(int j=0;j<5;j++)t.yd[j]=rng();
        t.yd[4]&=65535;
        step();
    }
    t.re=1;t.y_fire=0;t.strobes=0;
    for(unsigned i=0;i<16384;i++){t.ra=i;step();}
    std::cout<<"PASS scratch model cycles="<<clocks<<" coincident word reads/writes="<<collisions
             <<" four-lane stores="<<parallel<<" final words=16384\n";
}
