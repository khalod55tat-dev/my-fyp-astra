// Projection shell scoreboard. Clock the real core, four ordered memory ports and AXI-Lite host.
#include "Vbs_projection.h"
#include <array>
#include "bitsieve.h"
#include <deque>
#include <iostream>
#include <fstream>
#include <map>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;
void check(bool v,const string& why){ if(!v) throw runtime_error(why); }
template<class T> vector<T> readfile(const string& f){
    ifstream s(f,ios::binary|ios::ate); check(s.good(),f);
    size_t n=s.tellg(); check(n%sizeof(T)==0,"input size"); s.seekg(0);
    vector<T> a(n/sizeof(T)); if(n)check(bool(s.read((char*)a.data(),n)),f); return a;
}
template<class T> uint64_t bits(T& a,int i,int w){
    int s=i%32; uint64_t t=a[i/32]; if(s+w>32)t|=uint64_t(a[i/32+1])<<32;
    return (t>>s)&((1ULL<<w)-1);
}
// One DUT per process. Collect at the posedge, compare outside DPI.
static vector<pair<int,int64_t>> writes;
static vector<pair<int,uint64_t>> samples;
static int execution_cycles;
extern "C" void observe_store(int a,long long v){ writes.emplace_back(a,v); }
extern "C" void observe_stat(int i,long long v){ samples.emplace_back(i,v); }
extern "C" void observe_exec(){ ++execution_cycles; }
struct Req{uint32_t a; int due,beat;};
struct Bench {
    Vbs_projection t;
    deque<Req> q[4];
    uint32_t base=0x40000000;
    vector<uint32_t> sp,mem,addr;
    vector<int64_t> y;
    map<uint32_t,int> expected;
    mt19937 gen{123};
    int time=0, nr=0, na=0, peak[4]={}, scenario=0, seed=0;
    int edge_mode=-1, deadline=1300000, final_cycle=0;
    int ar_wait=0,r_wait=0;
    bool rogue=false;
    bool injection=false, hold[4]={};
    Bench(){
        t.clk=0; t.s_awvalid=t.s_wvalid=t.s_arvalid=t.s_bready=t.s_rready=0;
        t.s_awaddr=t.s_araddr=t.s_wdata=t.s_wstrb=0;
        for(int i=0;i<16;i++) t.m_rdata[i]=0;
        reset();
    }
    void reset(){
        // Model external isolation and queue disposal BEFORE resetting the master.
        for(auto& port:q) port.clear();
        for(auto& h:hold) h=false;
        rogue=false;scenario=0; t.rst_n=0; step(); step(); t.rst_n=1; step(); step(); step();
        check(!t.irq && !t.isolate,"reset");
    }
    void step(){
        time++; t.m_arready=t.m_rvalid=t.m_rlast=t.m_rid=t.m_rresp=0;
        t.store_ready=gen()%100<(seed==7?35:85);
        for(int p=0;p<4;p++){
            int bit=1<<p;
            if(gen()%100<(seed==7?38:78)) t.m_arready|=bit;
            if(scenario==9) t.m_arready=0;
            if(q[p].empty() || scenario==5 || (scenario==10 && nr)) continue;
            auto &r=q[p].front();
            if(hold[p] || (time>=r.due && gen()%100<(seed==7?48:85))){
                t.m_rvalid|=bit;
                if(r.beat==15) t.m_rlast|=bit;
                if(!injection && scenario==4){t.m_rlast|=bit;t.m_rresp|=2<<(2*p);injection=true;}
                if(!injection && scenario==7 && r.beat==15){t.m_rlast&=~bit;injection=true;}
                if(!injection && scenario==8){t.m_rid|=bit;injection=true;}
                for(int j=0;j<4;j++) t.m_rdata[4*p+j]=mem.at(r.a/4+r.beat*4+j);
            }
        }
        if(rogue)t.m_rvalid|=1;
        if(edge_mode>=0){
            // Exercise unconstrained sidebands while VALID is low.
            for(int p=0;p<4;p++)if(!(t.m_rvalid&(1<<p))){
                t.m_rid|=1<<p; t.m_rresp|=3<<(2*p);
                t.m_rlast|=((time+p)&1)<<p;
                for(int j=0;j<4;j++)t.m_rdata[4*p+j]=0xdead0000u+time+j;
            }
            if(edge_mode>=1 && edge_mode<=3 && !injection && execution_cycles+1==deadline){
                int p=0;
                while(p<4 && (hold[p] || !(t.m_rvalid&t.m_rlast&(1<<p))))p++;
                check(p<4,"no fresh final offer");
                if(edge_mode>=2)t.m_rresp|=2<<(2*p);
                if(edge_mode==3)t.m_rid|=1<<p;
                t.eval();
                check(t.m_rready&(1<<p),"final offer stalled");
                injection=true;
            }
        }
        t.eval();
        if(scenario==10 && !nr && t.m_rvalid){
            // Fail first response, then withhold the remainder until timeout.
            t.m_rresp=0xaa; t.eval();
            injection=bool(t.m_rvalid&t.m_rready);
        }
        if(scenario==3 && !injection && nr+1==int(addr.size()*16)){
            for(int p=0;p<4;p++) if(t.m_rvalid&(1<<p)){
                t.m_rresp|=2<<(2*p); t.eval(); injection=(t.m_rready>>p)&1; break;
            }
        }
        for(int p=0;p<4;p++){
            int bit=1<<p;
            ar_wait+=!!(t.m_arvalid & ~t.m_arready & bit);
            r_wait+=!!(t.m_rvalid & ~t.m_rready & bit);
            hold[p]=(t.m_rvalid&bit) && !(t.m_rready&bit);
            if(t.m_rvalid&t.m_rready&bit){
                check(!q[p].empty(),"response accepted without request");
                nr++;
                if(nr==int(addr.size()*16))final_cycle=execution_cycles+1;
                if(++q[p].front().beat==16) q[p].pop_front();
            }
            if(t.m_arvalid&t.m_arready&bit){
                auto a=bits(t.m_araddr,40*p,40);
                check(a>=base && a<0x100000000ULL && (a&255)==0 &&
                    ((t.m_arlen>>(8*p))&255)==15,"AR range/length");
                check(expected[uint32_t(a-base)]-->0,"unknown or duplicate AR");
                na++; q[p].push_back({uint32_t(a-base),time+20+int(gen()%130),0});
                peak[p]=max(peak[p],int(q[p].size())); check(peak[p]<=16,"credit overflow");
            }
        }
        t.clk=1; t.eval(); t.clk=0; t.eval();
    }
    void write(uint32_t a,uint32_t d,int error=0,int strb=15){
        t.s_awaddr=a;t.s_wdata=d;t.s_wstrb=strb;
        int order=gen()%3;
        t.s_awvalid=order!=1;t.s_wvalid=order!=2;
        check(t.s_awready && t.s_wready,"no write slot");
        step();t.s_awvalid=t.s_wvalid=0;
        if(order){
            if(gen()%3==0) step();
            t.s_awvalid=order==1;t.s_wvalid=order==2;
            step();t.s_awvalid=t.s_wvalid=0;
        }
        for(int n=0;!t.s_bvalid && n<8;n++)step();
        check(t.s_bvalid && t.s_bresp==error,"BRESP at "+to_string(a));
        if(gen()%4==0)step();
        t.s_bready=1;step();t.s_bready=0;
    }
    uint32_t read(uint32_t a,int error=0){
        check(t.s_arready,"no read slot");
        t.s_araddr=a;t.s_arvalid=1;step();t.s_arvalid=0;
        for(int n=0;!t.s_rvalid && n<8;n++) step();
        check(t.s_rvalid && t.s_rresp==error,"RRESP at "+to_string(a));
        auto v=t.s_rdata;
        if(error) check(!v,"leaked data");
        if(gen()%5==0) step();
        t.s_rready=1;step();t.s_rready=0;return v;
    }
    void wait_done(){
        for(int i=0;i<1500000 && !t.irq;i++) step();
        check(t.irq,"no completion");
    }
    void load(string dir,int s,int fault,bool preload=true){
        writes.clear();samples.clear();execution_cycles=0;seed=s;gen.seed(s);scenario=fault;injection=false;
        final_cycle=ar_wait=r_wait=nr=na=0;expected.clear();for(auto& v:peak)v=0;
        sp=readfile<uint32_t>(dir+"/sp.bin");mem=readfile<uint32_t>(dir+"/mem.bin");
        y=readfile<int64_t>(dir+"/y.bin");addr=readfile<uint32_t>(dir+"/ar.bin");
        for(auto a:addr)expected[a]++;
        base=(s==3)?uint32_t(0x100000000ULL-mem.size()*4):0x40000000;
        sp[2]+=base; if((sp[0]&3)==1)sp[3]+=base; sp[4]+=base;
        if(!preload)return;
        write(8,0x13570000+s);write(16,base);write(20,mem.size()*4);write(24,(fault==5||fault==9||fault==10)?4500:deadline);
        for(int i=0;i<8;i++) write(0x10000+4*i,sp[i]);
    }
#include "ownership.hpp"
#include "edges.hpp"
    void reject(string dir){
        load(dir,1,0);
        write(0,2,2);write(0,3,2);write(4,1,2);write(6,0,2);write(0x10020,1,2);
        write(0x12000,1,2);write(0x14000,1,2);read(0x14000,2);read(0x10020,2);read(5,2);
        write(0x11ffc,0x12345678);write(0x11ffc,0xabcdef01,0,5);
        check(read(0x11ffc)==0x12cd5601,"byte enables");
        // Simultaneous AW/W/AR at the same address. Read precedes write commit.
        t.s_awaddr=t.s_araddr=0x11ffc;t.s_wdata=42;t.s_wstrb=15;
        t.s_awvalid=t.s_wvalid=t.s_arvalid=1;step();
        t.s_awvalid=t.s_wvalid=t.s_arvalid=0;step();step();
        check(t.s_bvalid&&t.s_rvalid&&!t.s_bresp&&!t.s_rresp&&t.s_rdata==0x12cd5601,"concurrent access");
        t.s_bready=t.s_rready=1;step();t.s_bready=t.s_rready=0;
        check(read(0x11ffc)==42,"write lost");
        int count=0;
        auto bad=[&](uint32_t a,uint32_t d,int code){
            auto prev=read(a);write(a,d);write(0,1);wait_done();
            check(read(4)==6 && read(28)==uint32_t(code) && !na && !nr && writes.empty() && samples.empty() && !execution_cycles && read(12)==0x13570001,"rejection: "+to_string(count));
            for(int i=32;i<=132;i+=4) check(read(i)==0,"stale snapshot");
            write(0,1,2);read(0x14000,2);write(0,2);write(a,prev);count++;
        };
        for(auto v:{0u,0x01000002u,0x01000005u,0x03000001u,0x81000001u,0x01000003u,0x01000000u})bad(0x10000,v,1);
        for(auto v:{0x20000u,0x20401u,0x400u,0x70400u,0x21080u})bad(0x10004,v,1);
        bad(0x10014,0x08000401,1);bad(0x10018,1,1);bad(0x1001c,0x00010002,1);
        bad(0x1001c,0x04010000,1);bad(0x1001c,0x20000000,1);bad(24,0,1);
        bad(0x10008,base+1,2);bad(0x1000c,sp[2],2);bad(0x10010,sp[3],2);
        bad(0x10010,0xfffff000,2);bad(20,0,2);bad(20,0xffffffff,2);bad(16,base+4096,2);
        bad(0x10008,0xfffff000,2); bad(0x1000c,0xfffff000,2);
        bad(0x10010,sp[2]+4096,2);bad(0x1000c,sp[2]+4096,2);
        bad(0x1000c,sp[3]+1,2);bad(0x10010,sp[4]+16,2);
        bad(0x10004,0xffff0400,1);bad(0x10004,0x28080,1);
        bad(0x1001c,0x80000000,1);bad(0x1001c,0x01002000,1);
        check(!t.isolate,"unexpected quarantine");
        cout<<"PASS host, strobes, AW/W ordering, overlap, "<<count<<" command rejections"<<endl;
    }
    void driver(string dir,int s,int fault){
        // No host preload outside the public API.
        load(dir,s,fault,false);
        bs_io io{this,
            [](void* p,uint32_t a){return static_cast<Bench*>(p)->read(a);},
            [](void* p,uint32_t a,uint32_t v){static_cast<Bench*>(p)->write(a,v);},
            [](void* p){static_cast<Bench*>(p)->step();}};
        vector<int64_t> output(y.size(),-99);
        uint64_t counters[12]={};
        uint32_t seq=0xf0000000u+s;
        if(fault==1)sp[6]=1;
        auto x=reinterpret_cast<const int8_t*>(sp.data()+1024);
        check(bs_submit(&io,sp.data(),x,sp[1]&65535,seq,base,mem.size()*4,
                        fault==5?4500:1300000)==BS_OK,"driver submit");
        auto collect=[&](unsigned polls){
            return bs_collect(&io,seq,polls,output.data(),y.size(),counters);
        };
        if(!fault)check(collect(1)==BS_WAIT,"driver impatient poll");
        int rc=collect(500000);
        check(rc==(fault==5?BS_FATAL:fault),"driver rc "+to_string(rc));
        if(fault){
            for(auto v:output)check(v==-99,"driver copied bad result");
            if(fault==5){
                check(t.isolate && t.irq,"driver ACKed quarantine");
                reset();
            }else check(!t.irq,"driver failed to ACK");
        }else{
            check(!t.irq && output==y,"driver signed rows");
            check(samples.size()==12 && nr==int(addr.size()*16) && na*16==nr,"driver totals");
            for(unsigned i=0;i<12;i++)check(counters[i]==samples[i].second,"driver counters");
        }
        cout<<"PASS driver "<<dir.substr(dir.find_last_of('/')+1)<<" rc="<<rc
            <<" rows="<<(fault?0:y.size())<<endl;
    }
    void races(string dir,int id){
        load(dir,2,0);
        if(id!=1 && id!=6){
            for(unsigned i=0;i<(sp[1]&65535)/4;i++)write(0x11000+4*i,sp[1024+i]);
            write(0,1);wait_done();check(read(4)==10,"precondition");
        }
        if(id==1 || id==2 || id==6){
            // Unexpected RVALID on the exact AW+W commit edge.
            t.s_awaddr=id==6?8:0;t.s_wdata=id==6?77:id;t.s_wstrb=15;
            t.s_awvalid=t.s_wvalid=1;step();t.s_awvalid=t.s_wvalid=0;
            rogue=true;step();
            check(t.s_bvalid && t.s_bresp==2,"false OKAY during fatal commit");
            t.s_bready=1;step();t.s_bready=0;
            check(read(8)==0x13570002,"configuration changed");
        }else{
            // Inject before AR, during RAM latency or after RVALID.
            if(id==3)rogue=true;
            t.s_araddr=0x14000;t.s_arvalid=1;step();t.s_arvalid=0;
            if(id==4)rogue=true;
            step();rogue=true;
            for(int i=0;i<10;i++){
                step();
                check(t.s_rvalid,"lost response");
                if(id==5)check(!t.s_rresp && t.s_rdata==uint32_t(y[0]),"stalled R changed");
                else check(t.s_rresp==2 && !t.s_rdata,"result exposed on fault");
            }
            t.s_rready=1;step();t.s_rready=0;
        }
        check(read(4)==22 && read(28)==4 && t.isolate,"missed unsolicited response");
        read(0x14000,2);write(0,2,2);write(0,1,2);reset();
        cout<<"PASS quarantine race "<<id<<endl;
        run(dir,1);
    }
    // Only used with the separate, deliberately corrupted simulation build.
    void mutations(string dir){
        for(unsigned id=1;id<=5;id++){
            load(dir,2,0);
            for(unsigned i=0;i<(sp[1]&65535)/4;i++) write(0x11000+4*i,sp[1024+i]);
            write(8,0xbaad0000u+id);write(0,1);wait_done();
            check(read(12)==0xbaad0000u+id,"mutant sequence");
            read(0x14000,2);
            if(id==5){
                check(read(4)==6 && read(28)==6,"wide counter mismatch not caught");
                for(int k=11;k>=0;k--){
                    check(read(36+8*k)==0x8000abc0u+unsigned(k),"high half select");
                    check(read(32+8*k)==uint32_t(samples.at(k).second),"low half select");
                }
                write(0,2);
            }else if(id==1){
                check(t.isolate && read(28)==4 && !na,"uncontained AR");
                write(0,2,2);reset();
            } else {
                check(read(4)==6 && read(28)==6 && read(132)==1 && writes.size()==4,"bad store containment");
                for(auto& port:q)check(port.empty(),"mutant pending");
                write(0,2);
            }
            cout<<"PASS mutant "<<id<<endl;
            run(dir,1);
        }
    }
    void run(string dir,int s,int fault=0){
        load(dir,s,fault);
        int words=(sp[1]&65535)/4;
        for(int i=0;i<words;i++)write(0x11000+4*i,sp[1024+i]);
        write(0,1);check(read(4)&1,"busy never rose");
        write(0,1,2);write(0,2,2);write(8,0,2);write(0x11000,1,2);write(0x10000,0,2);
        read(0x14000,2);read(0x11000,2);
        if(fault==11){
            for(int i=0;i<50000 && na<8;i++)step();
            check(na>=8 && !t.irq,"mid-job activity");
            reset();read(0x14000,2);check(!read(4) && !read(132),"mid-job reset");
            cout<<"PASS coordinated mid-job reset"<<endl;return;
        }
        wait_done();
        int code=read(28),status=read(4);
        check(read(12)==uint32_t(0x13570000+s),"sequence");
        check(code==(fault==9?5:fault==10?3:fault>=7?4:fault),"fault "+to_string(code)+" vs "+to_string(fault));
        if(fault>=4){
            check(status==22 && t.isolate,"isolation");
            if(fault==5 || fault==9 || fault==10)
                check(execution_cycles==4500,"watchdog boundary");
            if(fault==9){
                auto mask=t.m_arvalid;check(mask && !na,"no stalled address");
                for(int i=0;i<20;i++){step();check(t.m_arvalid==mask,"offer withdrawn");}
                scenario=5;
                for(int i=0;i<100;i++)step();
                check(!t.m_arvalid && na==__builtin_popcount(mask),"quarantine reissue");
            } else check(na>0 && (injection||fault==5),"injection");
            write(0,2,2);write(0,1,2);read(0x14000,2);reset();
        }else{
            for(auto& queue:q)check(queue.empty(),"queue not drained");
            check(na==int(addr.size()) && nr==na*16,"read accounting");
            for(auto kv:expected)check(!kv.second,"missing AR");
            uint32_t pk=0;for(int p=0;p<4;p++) pk|=uint32_t(peak[p])<<(8*p);
            check(read(128)==pk && read(48)==uint32_t(nr) && read(56)==uint32_t(nr) &&
                read(72)==uint32_t(na) && read(120)==1 && read(32)>0,"counters");
            check(samples.size()==12,"snapshot length");
            for(int i=0;i<12;i++){
                uint64_t v=read(32+8*i);v|=uint64_t(read(36+8*i))<<32;
                check(samples[i].first==i && samples[i].second==v,"snapshot bus "+to_string(i));
                if(i==4 || i==9 || i==10)check(!v,"disabled counter");
            }
            check(writes.size()==4ull*read(132),"store count");
            vector<bool> seen(y.size());
            for(auto [a,v]:writes){
                unsigned row=a-2048;
                check(row<y.size() && !seen[row] && v==y[row],"duplicate/bad provisional row "+to_string(row));
                seen[row]=true;
            }
            if(fault==3){
                check(injection && status==6 && read(132)>0,"late error");
                read(0x14000,2);
            }else{
                check(status==10 && read(132)==y.size()/4,"status/store count");
                for(unsigned i=0;i<y.size();i++){
                    uint64_t v=read(0x14000+8*i);v|=uint64_t(read(0x14004+8*i))<<32;
                    check(v==uint64_t(y[i]),"wrong row "+to_string(i));
                }
                if(y.size()<6144)read(0x14000+8*y.size(),2);
            }
            check(t.irq && int(read(4))==status,"held done");write(0,1,2);write(0,2);
            check(read(4)==0,"ACK");read(0x14000,2);
        }
        cout<<"PASS "<<dir.substr(dir.find_last_of('/')+1)<<" seed="<<s<<" scenario="<<fault
            <<" exec="<<execution_cycles<<" bursts="<<na<<" R="<<nr<<" checked_rows="<<(fault?0:y.size())<<endl;
    }
};
int main(int argc,char**argv){
    try{
        check(argc>=3,"need vector directory and mode");
        Bench b; string root=string(argv[1])+"/";
        if(string(argv[2])=="boundary"){for(int s:{7,13,43,101})b.boundary(root+"few_cap",s);}
        else if(string(argv[2])=="metrics"){
            b.run(root+argv[3],stoi(argv[4]));
            cout<<"METRIC "<<argv[3]<<" "<<argv[4]<<" "<<execution_cycles<<" "<<b.ar_wait
                <<" "<<b.r_wait<<" "<<b.nr*16<<" "<<b.y.size();
            for(auto v:samples)cout<<" "<<v.second;
            cout<<endl;
        }
        else if(string(argv[2])=="map"){ b.address_map(); }
        else if(string(argv[2])=="ownership"){ b.ownership(root+"gu_syn_N30"); }
        else
        if(string(argv[2])=="early"){ b.early_ack(root+"few_cap",stoi(argv[3]));
        }else if(string(argv[2])=="faults"){
            b.reject(root+"qkv_N30");b.run(root+"qkv_N30",1);
            for(int f:{3,4,7,8,5,9,10,11}){b.run(root+"qkv_N30",2,f);b.run(root+"few_cap",3);}
        }else if(string(argv[2])=="driver"){
            for(int f:{1,3,5,0})b.driver(root+"qkv_N30",2,f);
            b.driver(root+"down_S25",3,0);
            b.driver(root+"gu_syn_D4",7,0);
            b.driver(root+"max_plan",1,0);
        }else if(string(argv[2])=="race"){
            b.races(root+"few_cap",stoi(argv[3]));
        }else if(string(argv[2])=="mutants"){
            b.mutations(root+"few_cap");
        }else if(string(argv[2])=="chain"){
            for(int i=3;i<argc;i++) b.run(root+argv[i],i);
            b.reject(root+"qkv_N30");
        }else b.run(root+argv[2],stoi(argv[3]));
        b.t.final();
    }catch(const exception& e){cerr<<"FAIL "<<e.what()<<endl;return 1;}
}
