// Matched seeded replays. Use the actual final handshake time measured
// in a successful calibration run. No fabricated completion or forced state.
void boundary(string dir,int s){
    int last=0;
    for(int mode=0;mode<6;mode++){
        reset();
        edge_mode=mode; deadline=(mode>=1 && mode<=3)?last:1300000;
        load(dir,s,0);
        for(unsigned i=0;i<(sp[1]&65535)/4;i++)write(0x11000+4*i,sp[1024+i]);
        halves(true,true,0,1);
        step(); check(t.s_bvalid && !t.s_bresp,"start commit");
        t.s_bready=1;step();t.s_bready=0; // CHECK
        step(); // CFG
        if(mode==4) rogue=true; // LAUNCH
        step();
        if(mode==5){
            for(int n=0;n<20000 && samples.size()<12;n++)step();
            check(samples.size()==12 && !t.irq,"verify edge");
            rogue=true; // VERIFY -> HELD would occur here
            step();
        }
        wait_done();
        if(mode==0){
            last=final_cycle;
            check(last>0 && last<execution_cycles && read(4)==10,"calibrate");
            check(writes.size()==y.size(),"calibration rows");
            vector<bool> seen(y.size());
            for(auto [a,v]:writes){
                unsigned i=a-2048;
                check(i<y.size() && !seen[i] && v==y[i],"calibration value");
                seen[i]=true;
            }
            write(0,2);
            continue;
        }
        if(mode<=3)check(final_cycle==last && execution_cycles==last &&
            nr==int(addr.size()*16) && na==int(addr.size()) && injection,"target miss");
        if(mode==4)check(!na && !execution_cycles,"unexpected launch");
        int code=mode==1?5:mode==2?3:4;
        check(t.isolate && read(4)==22 && read(28)==unsigned(code),"priority");
        read(0x14000,2);write(0,2,2);write(0,1,2);
        check(t.irq && t.isolate && read(28)==unsigned(code),"isolation lost");
        cout<<"PASS boundary seed="<<s<<" mode="<<mode<<" exec="<<execution_cycles
            <<" final="<<final_cycle<<" code="<<code<<endl;
        edge_mode=-1;deadline=1300000;
        reset();check(!read(4)&&!read(132),"stale status");
        run(dir,s);
    }
    edge_mode=-1;
}
