// Methods included inside Bench. Use only interface handshakes for stimulus.
// A passive selector tap locates the cycle immediately before completion.
void halves(bool aw,bool w,uint32_t a,uint32_t d,int mask=15){
    check((!aw||t.s_awready) && (!w||t.s_wready),"half not accepted");
    t.s_awaddr=a;t.s_wdata=d;t.s_wstrb=mask;
    t.s_awvalid=aw;t.s_wvalid=w;step();
    t.s_awvalid=t.s_wvalid=0;
    t.s_awaddr=0x1ffff;t.s_wdata=~d;t.s_wstrb=mask^15;
}
void finish_b(int code,int stalls){
    for(int i=0;i<6 && !t.s_bvalid;i++)step();
    check(t.s_bvalid && t.s_bresp==code,"wrong write response "+to_string(t.s_bresp));
    for(int i=0;i<stalls;i++){
        check(!t.s_awready && !t.s_wready,"accepted second write");
        step();check(t.s_bvalid && t.s_bresp==code,"B changed under stall");
    }
    t.s_bready=1;step();t.s_bready=0;
    check(!t.s_bvalid,"duplicate B");
}
void early_ack(string dir,int order){
    load(dir,7,0);
    for(unsigned i=0;i<(sp[1]&65535)/4;i++)write(0x11000+4*i,sp[1024+i]);
    write(0,1);
    if(order==0){
        for(int i=0;i<100000 && samples.size()<12;i++)step();
        check(!t.irq && samples.size()==12,"missed verify window");
        halves(true,true,0,2);
        check(t.irq,"missing done");
    }else{
        check(!t.irq,"already done");
        halves(order==1,order==2,0,2);
        wait_done();
        check(!t.s_bvalid,"unpaired B");
        halves(order==2,order==1,0,2);
    }
    step();
    check(t.irq,"pre-completion ACK erased result");
    finish_b(2,31);
    check(read(4)==10 && read(12)==0x13570007,"result lost");
    for(unsigned i=0;i<y.size();i++){
        uint64_t u=read(0x14000+8*i);u|=uint64_t(read(0x14004+8*i))<<32;
        check(u==uint64_t(y[i]),"early ACK data");
    }
    write(0,2);
    check(!t.irq && !read(4),"legitimate ACK failed");
    cout<<"PASS early ACK order="<<order<<" rows="<<y.size()<<endl;
}

// Independent byte-addressed mirror. No access to the RTL bank functions.
void address_map(){
    vector<uint8_t> ref(1<<17,0);
    auto rw=[](unsigned a){
        return a==8 || a==16 || a==20 || a==24 ||
            (a>=0x10000 && a<0x10020) || (a>=0x11000 && a<0x12000);
    };
    auto merge=[&](unsigned a,unsigned d,unsigned m){
        for(unsigned i=0;i<4;i++)if(m>>i&1)ref[a+i]=uint8_t(d>>(8*i));
    };
    auto word=[&](unsigned a){
        uint32_t v=0;
        for(unsigned i=0;i<4;i++)v|=uint32_t(ref[a+i])<<(8*i);
        return v;
    };
    // First fill every legal location. Illegal writes afterwards must not
    // alias into it, even when just the upper address bits are different.
    unsigned writable=0,ro=0;
    mt19937 rnd(0x20261221);
    for(unsigned a=0;a<ref.size();a+=4)if(rw(a)){
        auto d=rnd();write(a,d);merge(a,d,15);++writable;
    }
    for(unsigned a=0;a<ref.size();a+=4){
        if(!rw(a))write(a,a==0?3:rnd(),2);
        if(!rw(a) && a>=4 && a<=0x84)ro++;
        auto got=read(a,rw(a)||(a>=4&&a<=0x84)?0:2);
        check(got==word(a),"word decode "+to_string(a));
    }
    // Misalignments on either side of every window transition.
    unsigned bad=0;
    for(unsigned a:{0,4,8,24,132,136,0xfffc,0x10000,0x1001c,0x10020,0x10ffc,
                    0x11000,0x11ffc,0x12000,0x13ffc,0x14000,0x1fffc})
        for(int b=1;b<4;b++){write(a+b,rnd(),2);read(a+b,2);bad++;}
    for(unsigned a=0;a<ref.size();a+=4)if(rw(a))
        check(read(a)==word(a),"forbidden write alias");
    check(!t.irq && !na && !nr,"idle activity");
    cout<<"PASS decode aligned=32768 writable="<<writable<<" read_only="<<ro
        <<" unaligned_pairs="<<bad<<endl;

    unsigned masks=0,orders[3]={};
    for(unsigned a=0;a<ref.size();a+=4)if(rw(a)){
        for(unsigned m=0;m<16;m++){
            uint32_t d=~word(a); // Every enabled byte must actually change.
            int order=(a/4+m)%3;
            halves(order!=2,order!=1,a,d,m);
            if(order){
                for(int j=0;j<1+int(m%6);j++){
                    step();
                    check(!t.s_bvalid && t.s_awready==(order==2) && t.s_wready==(order==1),"half lost");
                }
                halves(order==2,order==1,a,d,m);
            }
            finish_b(0,m%4);merge(a,d,m);
            check(read(a)==word(a),"mask at "+to_string(a));
            ++masks;orders[order]++;
        }
    }
    cout<<"PASS strobes="<<masks<<" simultaneous="<<orders[0]<<" AW_first="<<orders[1]
        <<" W_first="<<orders[2]<<endl;
    // Stream independent AW, W, B, AR and R transactions. Model only
    // visible bus events. A B offer is the first observation of the commit.
    const int N=4096;
    struct Tx{uint32_t a,d,m;};
    vector<Tx> stream;
    for(int i=0;i<N;i++)stream.push_back({0x11000u+4u*uint32_t(rnd()%1024),uint32_t(rnd()),uint32_t(rnd()%16)});
    int aw=0,w=0,b=0,ar=0,r=0,overlap=0,stall_b=0,stall_r=0;
    uint32_t expected_r=0;
    bool applied=false;
    for(int cyc=0;cyc<300000 && (b!=N || r!=N);cyc++){
        if(aw<N && !t.s_awvalid && rnd()%4){t.s_awvalid=1;t.s_awaddr=stream[aw].a;}
        if(w<N && !t.s_wvalid && rnd()%3){t.s_wvalid=1;t.s_wdata=stream[w].d;t.s_wstrb=stream[w].m;}
        if(ar<N && !t.s_arvalid && rnd()%4){t.s_arvalid=1;t.s_araddr=stream[ar].a;}
        t.s_bready=rnd()%5==0;t.s_rready=rnd()%6==0;
        t.eval();
        bool fa=t.s_awvalid && t.s_awready,fw=t.s_wvalid && t.s_wready;
        bool fr=t.s_arvalid && t.s_arready,fb=t.s_bvalid && t.s_bready,fd=t.s_rvalid && t.s_rready;
        if(t.s_bvalid){
            check(b<aw && b<w && !t.s_bresp,"orphan B");
            if(!applied){auto v=stream.at(b);merge(v.a,v.d,v.m);applied=true;}
            if(!fb)stall_b++;
        }
        if(t.s_rvalid){
            check(r<ar && !t.s_rresp && t.s_rdata==expected_r,"R scoreboard");
            if(!fd)stall_r++;
        }
        if(fr){check(ar==r,"multiple reads");expected_r=word(t.s_araddr);}
        if(t.s_bvalid && t.s_rvalid)overlap++;
        step();
        if(fa){aw++;t.s_awvalid=0;}
        if(fw){w++;t.s_wvalid=0;}
        if(fr){ar++;t.s_arvalid=0;}
        if(fb){b++;applied=false;}
        if(fd)r++;
    }
    t.s_bready=t.s_rready=0;
    check(aw==N&&w==N&&b==N&&ar==N&&r==N&&overlap&&stall_b&&stall_r,"stream totals");
    for(int a=0x11000;a<0x12000;a+=4)check(read(a)==word(a),"final stream image");
    cout<<"PASS stream pairs="<<N<<" concurrent_BR_cycles="<<overlap
        <<" B_stalls="<<stall_b<<" R_stalls="<<stall_r<<endl;
}

void ownership(string dir){
    for(int i=0;i<2;i++){
        halves(i==0,i==1,8,0xdeadbeef);
        for(int k=0;k<37;k++)step();
        reset();check(!t.s_bvalid && t.s_awready && t.s_wready,"reset half");
        write(8,41+i);check(read(8)==unsigned(41+i),"pairing across reset");
    }
    halves(true,true,8,33);step();check(t.s_bvalid,"no B");reset();
    t.s_araddr=8;t.s_arvalid=1;step();t.s_arvalid=0;check(t.s_rvalid,"no R");reset();
    check(!t.s_rvalid && !t.s_bvalid && read(8)==0,"reset responses");
    write(0,1,2,0);write(0,1,2,14);write(0,0x101,2);
    load(dir,3,0);
    for(unsigned i=0;i<(sp[1]&65535)/4;i++)write(0x11000+4*i,sp[1024+i]);
    // Accept a final activation read alongside START. The registered read
    // response may stay stalled through execution, with B stalled as well.
    t.s_arvalid=1;t.s_araddr=0x11000;
    halves(true,true,0,0xffff0001,1);t.s_arvalid=0;
    step();check(t.s_rvalid && !t.s_bvalid,"read overtaken");
    step();check(t.s_bvalid && !t.s_bresp,"start response");
    for(int i=0;i<211;i++){
        check(t.s_rvalid && t.s_bvalid && !t.s_rresp && t.s_rdata==sp[1024],"stalled x");
        step();
    }
    t.s_bready=t.s_rready=1;step();t.s_bready=t.s_rready=0;
    check(read(4)==1,"busy lock");
    for(unsigned a:{8,16,20,24,0x10000,0x1001c,0x11000,0x11ffc,0x14000,0x1fffc})
        write(a,0,2);
    wait_done();
    check(read(4)==10 && read(132)==y.size()/4,"result ownership");
    for(unsigned a:{0x10000,0x1001c,0x11000,0x11ffc}){read(a,2);write(a,0,2);}
    check(y.size()==6144,"need six tiles");
    t.s_araddr=0x1fffc;t.s_arvalid=1;
    halves(true,true,0,0xfeed0002,1);t.s_arvalid=0;step();
    check(t.irq && !t.s_bvalid && t.s_rvalid && !t.s_rresp,"ACK overtook y");
    finish_b(0,43);
    check(!t.irq,"ACK did not unlock");
    write(0x11ffc,0x42);
    check(t.s_rvalid && t.s_rdata==uint32_t(uint64_t(y.back())>>32),"held last y");
    t.s_rready=1;step();t.s_rready=0;
    read(0x1fffc,2);check(read(0x11ffc)==0x42,"x ownership did not return");
    cout<<"PASS reset_partial=2 reset_responses=2 START_read ACK_read busy_lock last_word=0x1fffc"<<endl;
}
