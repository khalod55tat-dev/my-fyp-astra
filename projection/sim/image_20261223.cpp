// Reuse S05 MMIO callbacks, clocks, DDR model and scoreboards.
#include "image_20261223.h"
int main(int argc,char** argv){
 try {
    check(argc==2,"supply smoke root");
    Bench b;
    bs_io io{&b,
        [](void* p,uint32_t a){return static_cast<Bench*>(p)->read(a);},
        [](void* p,uint32_t a,uint32_t v){static_cast<Bench*>(p)->write(a,v);},
        [](void* p){static_cast<Bench*>(p)->step();}};
    uint32_t seq=0x23aa0000;
    for(string policy:{"D4","N30","N40"})for(int seed:{1,3,7}){
        string path=string(argv[1])+"/"+policy;
        auto raw=readfile<uint32_t>(path+"/sp.bin");
        auto original=raw;
        auto x=reinterpret_cast<const int8_t*>(raw.data()+1024);
        for(int f:{5,8,3,0}){
            b.load(path,seed,f,false);
            uint32_t n=b.mem.size()*4;
            ++seq;
            int before=b.time;
            check(bs_submit_image(&io,raw.data(),x,128,seq,b.base+1,n,4500)==BS_ARGS,"alignment");
            check(bs_submit_image(&io,raw.data(),x,128,seq,b.base,n-4096,4500)==BS_ARGS,"bounds");
            auto alias=raw;alias[4]=alias[2];
            check(bs_submit_image(&io,alias.data(),x,128,seq,b.base,n,4500)==BS_ARGS,"aliased scale");
            check(bs_submit_image(&io,raw.data(),x,128,seq,0xfffff000u,n,4500)==BS_ARGS,"32-bit wrap");
            check(bs_submit_image(&io,raw.data(),x,256,seq,b.base,n,4500)==BS_ARGS,"length disagreement");
            check(bs_submit_image(&io,raw.data(),x,128,seq,b.base,n,0)==BS_ARGS,"disabled watchdog");
            check(b.time==before,"MMIO on rejected image");
            check(bs_submit_image(&io,raw.data(),x,128,seq,b.base,n,f==5?4500:1300000)==BS_OK,"submit");
            check(raw==original,"source descriptor modified");
            vector<int64_t> got(b.y.size(),-99);
            uint64_t c[12]={};
            int rc=bs_collect(&io,seq,500000,got.data(),got.size(),c);
            if(f==3){
                check(rc==3 && b.injection && !b.t.irq && !b.t.isolate && !b.read(4),"drained failure");
                for(auto k:got)check(k==-99,"late RRESP exposed results");
                check(b.nr==int(b.addr.size()*16),"partial drain");
            }else if(f){
                check(rc==BS_FATAL && b.t.isolate && b.read(28)==(f==5?5u:4u),"quarantine");
                check(bs_submit_image(&io,raw.data(),x,128,seq,b.base,n,4500)==BS_FATAL,"fatal retry");
                for(auto k:got)check(k==-99,"read invalid results");
                b.reset(); // external queue disposal before reset is part of the model
            } else {
                check(rc==BS_OK && got==b.y && !b.t.irq && !b.t.isolate,"recovery mismatch");
                check(c[5]==b.addr.size() && c[2]==16*c[5] && c[3]==c[2] && c[11]==1,"counts");
                for(auto kv:b.expected)check(kv.second==0,"missing burst");
                cout<<"PASS "<<policy<<" seed="<<seed<<" watchdog, bad RID, isolation, reset, late RRESP, re-submit, rows="<<got.size()<<" bursts="<<c[5]<<endl;
            }
        }
    }
    b.t.final();
 } catch(const exception& e){cerr<<"FAIL "<<e.what()<<endl;return 1;}
}
