// Independent 4-port cycle test of the restored S04 bs_core. Little-endian host.
#include "Vbs_core.h"
#include "Vbs_core___024root.h"
#define REP(x) t.rootp->bs_core__DOT__u_eng__DOT__u_rep__DOT__##x
#define DISP(x) REP(u_disp__DOT__##x)
#include <array>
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
struct Req{uint32_t a; int due,beat;};
int main(int argc,char**argv){
    check(argc==4,"usage: Vbs_core case_path seed depth");
    string dir=string(argv[1])+"/"; int seed=stoi(argv[2]),depth=stoi(argv[3]);
    bool stress=seed==7;
    // Exogenous opportunities indexed by cycle, latency by port and accepted burst ordinal
    auto draw=[&](unsigned c,unsigned k){
        uint32_t x=c*0x9e3779b9u+k*0x85ebca6bu+unsigned(seed)*0x27d4eb2du;
        x^=x>>16; x*=0x7feb352du; x^=x>>15; x*=0x846ca68bu; return x^(x>>16);
    };
    unsigned seq[4]={}; uint64_t full=0,notdue=0,overlap=0; int first=-1,last=-1;
    auto sp=readfile<uint32_t>(dir+"sp.bin"), mem=readfile<uint32_t>(dir+"mem.bin");
    auto y=readfile<int64_t>(dir+"y.bin"); auto addr=readfile<uint32_t>(dir+"ar.bin");
    map<uint32_t,int> want; for(auto a:addr) want[a]++;
    vector<int> seen(y.size()); deque<Req> q[4]; bool held[4]={},waitar[4]={};uint64_t old[4]={};
    Vbs_core t;
    t.rst_n=0;t.cmd_cfg=t.cmd_run=t.cmd_addr=t.stat_sel=t.sa_rdata=t.rvalid=t.rresp=t.rlast=t.arready=0;
    t.g_seed=t.g_seed_load=t.g_tok=t.g_scale=t.g_sh=0;t.v_ready=0;t.sb_ready=1;
    for(int i=0;i<16;i++)t.rdata[i]=0;
    auto tick=[&](){t.clk=1;t.eval();t.clk=0;t.eval();};
    t.clk=0;t.eval();tick();tick();t.rst_n=1;t.cmd_cfg=1;tick();t.cmd_cfg=0;t.cmd_run=1;tick();t.cmd_run=0;
    int conflicts=0,scan=0,window=0,grants=0,early=0; int jobs=0,irq=0,beats=0,reads=0,high=0,cycles=0;
    uint64_t arstall=0, rstall=0, gap=0, sbstall=0;
    bool waitsb=false; array<uint64_t,5> saved{};
    for(int c=0;c<1000000;c++){
        t.arready=t.rvalid=t.rlast=0;t.sb_ready=draw(c,0)%100<(stress?40:100);
        for(int p=0;p<4;p++){
            if(draw(c,1+p)%100<(stress?40:70))t.arready|=1<<p;
            if(q[p].empty())continue;
            auto &r=q[p].front();
            if(held[p]||(c>=r.due && draw(c,5+p)%100<(stress?50:80))){
                t.rvalid|=1<<p; if(r.beat==15)t.rlast|=1<<p;
                for(int j=0;j<4;j++) t.rdata[4*p+j]=mem.at(r.a/4+r.beat*4+j);
            }
        }
        t.eval(); check(!t.err&&!t.sk_we&&!t.v_valid,"unexpected status");
        if(!t.busy){cycles=c;break;}
        jobs+=t.job_done;
        conflicts+=bool(REP(pr_req)&~REP(pr_gnt));
        grants+=bool(DISP(gnt));
        early+=DISP(gnt)&&!DISP(pdone);
        if(DISP(active)&&DISP(any)&&DISP(cu)<DISP(nu)&&DISP(ctau)<DISP(nt)){
            if(DISP(ctau)>t.rootp->bs_core__DOT__u_eng__DOT__u_red__DOT__tiles_done+1)window++;
            else if(DISP(pdone)&&!DISP(pk_ok))scan++;
        }
        uint32_t rd=t.sa_re?sp.at(t.sa_addr):0;
        for(int p=0;p<4;p++){
            int m=1<<p; auto a=bits(t.araddr,p*40,40); auto len=(t.arlen>>(8*p))&255;
            if(waitar[p])check((t.arvalid&m)&&a==old[p],"unstable AR");
            if(t.arvalid&m)check(a<1ULL<<32 && a%256==0 && len==15,"AR bounds/length");
            waitar[p]=(t.arvalid&m)&&!(t.arready&m);old[p]=a; arstall+=waitar[p]; gap+=!q[p].empty() && !(t.rvalid&m);
            full+=q[p].size()==depth;
            notdue+=!q[p].empty()&&q[p].front().due>c;
            overlap+=bool(t.arvalid&t.arready&m)&&bool(t.rvalid&t.rready&t.rlast&m);
            held[p]=(t.rvalid&m)&&!(t.rready&m);
            rstall+=held[p]; if(t.rvalid&t.rready&m){last=c;beats++;if(++q[p].front().beat==16)q[p].pop_front();}
            if(t.arvalid&t.arready&m){
                check(want[a]-->0,"unexpected or repeated burst"); reads++;
                auto l=draw(seq[p]++,9+p);
                int lat=stress?100+l%301:40+l%121;
                if(first<0)first=c;
                q[p].push_back({uint32_t(a),c+lat,0});
                high=max(high,int(q[p].size()));check(high<=depth,"outstanding overflow");
            }
        }
        array<uint64_t,5> now{t.sb_addr};
        for(int j=0;j<4;j++) now[j+1]=bits(t.sb_wdata,36*j,36);
        if(waitsb)check(t.sb_we&&now==saved,"unstable y");
        saved=now; waitsb=t.sb_we&&!t.sb_ready;
        sbstall+=waitsb; if(t.sb_we&&t.sb_ready)for(int j=0;j<4;j++){
            int a=t.sb_addr+16*j,r=a-int(sp[5]>>16);
            check(r>=0&&r<int(y.size())&&a<8192&&!seen[r]++,"row range/duplicate");
            uint64_t raw=now[j+1];int64_t value=int64_t(raw)-((raw>>35)?(1LL<<36):0);
            check(value==y[r],"row mismatch "+to_string(r));
            sp.at(a*2)=uint32_t(value);sp.at(a*2+1)=uint32_t(uint64_t(value)>>32);
        }
        tick();t.sa_rdata=rd;irq+=t.irq;
    }
    check(cycles>0&&jobs==1&&irq==1&&!waitsb,"timeout/completion");
    for(auto &port:q)check(port.empty(),"outstanding at completion");
    for(auto n:seen)check(n==1,"missing output");
    check(reads==int(addr.size())&&beats==16*reads,"transaction count");
    auto stat=[&](int n){t.stat_sel=n;t.eval();return t.stat_data;};
    check(stat(2)==beats&&stat(3)==beats&&stat(5)==reads&&stat(11)==1&&stat(0)==cycles,"counter error");
    cout<<seed<<","<<depth<<","<<y.size()<<","<<cycles<<","<<reads<<","<<beats*16<<","<<high<<","<<arstall<<","<<rstall<<","<<gap<<","<<sbstall; for(int i=0;i<12;i++)cout<<","<<stat(i); cout<<","<<full<<","<<notdue<<","<<overlap<<","<<first<<","<<last<<","<<conflicts<<","<<scan<<","<<window<<","<<grants<<","<<early<<",PASS\n";
    t.final();
}
