// Independent FIFO scoreboard. Deliberately decouple producer from return progress.
#include "Vbs_router.h"
#include <deque>
#include <cstdint>
#include <stdexcept>
#include <iostream>
using namespace std;
void ck(bool ok,const char* what){if(!ok)throw runtime_error(what);}
int main(){
 Vbs_router d;
 deque<uint64_t> q;
 unsigned bi=0,issued=0,beats=0,returned=0,simul=0,blocked=0,full=0,errors=0;
 auto tick=[&]{d.clk=1;d.eval();d.clk=0;d.eval();};
 auto reset=[&]{
   d.clk=0;d.rst_n=0;d.tq_push=d.rvalid=d.rlast=d.o_ready=d.start=0;d.eval();tick();
   q.clear();bi=0;
   ck(!d.err&&!d.o_valid&&!d.tq_full&&!d.rready,"stale reset");
   d.rst_n=1;d.start=1;tick();d.start=0;
 };
 auto step=[&](bool push,bool valid,bool ready,int bad=-1){
   unsigned n=issued;
   uint64_t tag=(uint64_t(n%6)<<26)|((n&1)<<25)|(16u<<20)|((n%3)<<18)|((n*113u&16383u)<<4);
   d.tq_push=push; d.tq_tag=tag;d.o_ready=ready;d.rvalid=valid;
   d.rlast=valid&&(bad<0?bi==15:bad==1);
   for(int j=0;j<4;j++)d.rdata[j]=beats*4+j;
   d.eval();
   ck(d.tq_full==(q.size()==16)&&(!push||!d.tq_full),"credits");
   bool take=valid&&d.rready, last=take&&d.rlast;
   ck(d.rready==(!q.empty()&&(!d.o_valid||ready))&&d.r_done==last,"return");
   bool fault=(valid&&q.empty())||(take&&(bool(d.rlast)!=(bi==15)));
   bool expected_valid=take||(d.o_valid&&!ready);
   uint64_t h=q.empty()?0:q.front();
   if(valid&&d.rlast&&!take)blocked++;
   if(push&&last)simul++;
   if(d.tq_full)full++;
   tick();
   ck(d.err==fault&&d.o_valid==expected_valid,"status");
   if(fault)errors++;
   if(take){
     unsigned off=(h&0x3ffff)+bi,reg=(h>>18)&3;
     ck(d.o_kind==(reg?1:0)&&d.o_tau==(h>>26)&&d.o_gend==(((h>>25)&1)&&bi==15),"metadata");
     ck(d.o_pt==((reg==2)*2+((off>>4)&1))&&d.o_col==((off>>(reg?5:6))&4095)
         &&d.o_row==((off&63)<<4)&&d.o_beat==(off&15),"offset");
     for(unsigned j=0;j<4;j++)ck(d.o_data[j]==beats*4+j,"payload");
     beats++;bi++;
     if(last){q.pop_front();bi=0;returned++;}
   }
   if(push){issued++;q.push_back(tag);}
 };
 reset();
 for(int i=0;i<16;i++)step(true,false,true);
 step(false,false,true);
 reset(); // coordinated discard of all outstanding tags
 for(int i=0;i<15;i++)step(true,false,true);
 for(int n=0;n<256;n++){
   for(int b=0;b<15;b++)step(false,true,true);
   for(int k=0;k<1+n%13;k++)step(false,true,false);
   step(true,true,true);
 }
 step(true,false,true); // 15 -> 16
 while(!q.empty())step(false,true,true);
 step(false,false,true);
 ck(!d.o_valid&&!d.rready&&simul==256&&returned==272,"drain");
 // Inject early RLAST, absent RLAST, and a response with no request.
 reset();step(true,false,true);step(false,true,true,1);
 reset();step(true,false,true);for(int i=0;i<16;i++)step(false,true,true,0);
 reset();step(false,true,true);reset();
 ck(errors==3,"injection");
 cout<<"PASS legal bursts=272 simultaneous="<<simul<<" stalled_last="<<blocked
     <<" full_cycles="<<full<<" injected="<<errors<<" reset_full=1\n";
 d.final();
}
