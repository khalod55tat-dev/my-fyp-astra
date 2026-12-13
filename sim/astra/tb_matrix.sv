`timescale 1ns/1ps
module tb_matrix;
  parameter bit REUSE_X=1, ZERO_ELIDE=0;
  parameter int OUT=16;
  logic [127:0] mem[0:1048575];
  `include "axi_rd_bfm.svh"
  logic clk=0,rst_n=0,start=0,ready=0;
  always #2 clk=~clk;
  logic [31:0] words[0:7],plan[0:4127],xr;
  logic [7:0] x[0:4095];
  logic [3:0] tiers[0:4095];
  logic [47:0] ey[0:8191];
  logic [95:0] reads[0:65535];
  logic [255:0] cmd;
  localparam logic [39:0] BASE=40'h0201200000;
  wire [3:0] av,rr;
  logic [3:0] ar=0,rv=0,rl=0;
  logic [7:0] resp=0;
  wire [159:0] aa;
  wire [31:0] al;
  logic [511:0] rd=0;
  wire [143:0] y;
  wire [15:0] tau;
  wire [9:0] row,xa;
  wire yv,xre,done,err,busy;
  wire [63:0] cycles,bytes,scales,useful,transactions,blocked;
  bs_matrix #(.ZERO_ELIDE(ZERO_ELIDE),.REUSE_X(REUSE_X),.OUT(OUT)) dut(.clk,.rst_n,.start,.desc(cmd),.region_base(BASE),.region_bytes(33'h1000000),
    .x_re(xre),.x_addr(xa),.x_rdata(xr),.arvalid(av),.arready(ar),.araddr(aa),.arlen(al),
    .rvalid(rv),.rready(rr),.rdata(rd),.rlast(rl),.rresp(resp),.y_valid(yv),.y_ready(ready),
    .y_tau(tau),.y_row(row),.y_data(y),.busy,.done,.err,.cycles,.read_bytes(bytes),.scale_bytes(scales),
    .useful_bytes(useful),.ar_count(transactions),.blocked_y(blocked));
  always @(posedge clk) if(xre) xr<={x[4*xa+3],x[4*xa+2],x[4*xa+1],x[4*xa]};
  int misses[0:3],ops[0:3];
  for(genvar j=0;j<4;j++) begin
    always @(posedge clk) begin
      if(start) begin misses[j]<=0; ops[j]<=0; end
      else begin
        if(dut.eng.g_l[j].u_l.packed_x.refill) misses[j]<=misses[j]+1;
        if(dut.eng.g_l[j].u_l.operand_rd) ops[j]<=ops[j]+1;
      end
    end
  end
  string dir,expdir;
  bit [7:0] want [0:1048575];
  bit seen[0:8191];
  int ncol=0,nplan=0,nread=0,nrow=0,nb=0,ns=0,nu=0,waits=0;
  int num=0,npw=0,depth=0,py=100,inject=0,saved_seed;
  bit hold=0;
  logic [169:0] held;
  bit [3:0] ah=0;
  logic [159:0] saved_a;
  logic [31:0] saved_l;
  initial begin
    bfm_args(); saved_seed=seed; max_out=OUT;
    void'($value$plusargs("PY=%d",py));
    void'($value$plusargs("ERR=%d",inject));
    if (!$value$plusargs("CASE=%s",dir) || !$value$plusargs("EXP=%s",expdir)) $fatal(1,"missing vectors");
    $readmemh({dir,"/desc.hex"},words);
    $readmemh({dir,"/x.hex"},x);
    $readmemh({dir,"/tiers.hex"},tiers);
    $readmemh({dir,"/plan.hex"},plan);
    $readmemh({dir,"/ddr.hex"},mem);
    $readmemh({dir,"/y.hex"},ey);
    $readmemh({expdir,"/reads.hex"},reads);
    for(int i=0;i<8;i++) cmd[32*i+:32]=words[i];
    depth=words[1][31:16];
    for(int i=0;i<words[1][15:0];i++) nu+=512*tiers[i]*depth;
    while(npw<4128 && !$isunknown(plan[npw])) npw++;
    while(num<65536 && !$isunknown(reads[num])) begin
      int a,len;
      a=reads[num][23:4]; len=reads[num][55:48]+1;
      if(want[a]!=0) $fatal(1,"duplicate golden AR");
      want[a]=len; nb+=16*len;
      if(reads[num][57:56]==0) ns+=16*len;
      num++;
    end
    repeat(3) @(negedge clk); rst_n=1;
    @(negedge clk); start=1; @(negedge clk); start=0; cmd='x;
    bfm_reset();
    while(!done && cyc<300000) begin
      if(dut.tv && dut.tr) begin
        if(dut.ta!==ncol/4) $fatal(1,"tier address");
        for(int j=0;j<4;j++) begin
          if(dut.x_word[j*10+:10]!=={tiers[ncol][1:0],x[ncol]}) $fatal(1,"tier pair %0d",ncol);
          ncol++;
        end
      end
      if(dut.p_valid && dut.p_ready) begin
        if(dut.p_word!==plan[nplan]) $fatal(1,"plan %0d",nplan);
        nplan++;
      end
      for(int s=0;s<4;s++) begin
        arvalid[s]=av[s]; araddr[s]=aa[s*40+:40]-BASE; arlen[s]=al[s*8+:8];
        if(ah[s] && (!av[s] || aa[s*40+:40]!==saved_a[s*40+:40] || al[8*s+:8]!==saved_l[8*s+:8]))
          $fatal(1,"unstable AR");
      end
      bfm_drive();
      // Preserve a stalled response across randomized gaps in the legacy BFM.
      for(int s=0;s<4;s++) begin
        ar[s]=arready[s];
        if(rv[s] && !rready[s]) begin
          rvalid[s]=1; rlast[s]=rl[s]; rdata[s]=rd[128*s+:128];
        end
        rv[s]=rvalid[s]; rl[s]=rlast[s]; rd[128*s+:128]=rdata[s];
        resp[2*s+:2]=(inject && s==0 && q_h[s]==0 && beat_i[s]==0) ? 2 : 0;
      end
      ready=(py==100) || (rnd100()<py);
      #0.5;
      for(int s=0;s<4;s++) begin
        rready[s]=rr[s];
        if(av[s] && ar[s]) begin
          if($isunknown(araddr[s]) || araddr[s]<0 || araddr[s]>=16777216 ||
             want[araddr[s]>>4]!==arlen[s]+1) $fatal(1,"AR port %0d addr %h",s,araddr[s]);
          want[araddr[s]>>4]=0; nread++;
        end
      end
      ah=av & ~ar; saved_a=aa; saved_l=al;
      if(hold && (yv!==1 || held!=={tau,row,y})) $fatal(1,"unstable y");
      hold=yv&&!ready; held={tau,row,y};
      if(hold) waits++;
      if(yv && ready) begin
        if($isunknown(y) || $isunknown(tau) || $isunknown(row) ||
           tau!==nrow/1024 || row!==((nrow%1024)/64)*64+(nrow/4)%16) $fatal(1,"beat %0d",nrow/4);
        for(int k=0;k<4;k++) begin
          int r; r=tau*1024+row+16*k;
          if(seen[r] || $isunknown(ey[r]) || $signed(y[36*k+:36])!=$signed(ey[r])) $fatal(1,"row %0d",r);
          seen[r]=1; nrow++;
        end
      end
      @(posedge clk); bfm_update(); cyc++; @(negedge clk);
    end
    if(done!==1 || busy!==0 || err!==inject[0] || bfm_err || ncol!=words[1][15:0] ||
       nrow!=1024*depth || nread!=num || nplan!=npw || bytes!==nb || scales!==ns ||
       useful!==nu || transactions!==num || blocked!==waits || cycles!==cyc)
      $fatal(1,"done=%b err=%b ncol=%d rows=%d reads=%d plan=%d bytes=%d scales=%d useful=%d waits=%d cycles=%d",done,err,ncol,nrow,nread,nplan,bytes,scales,useful,blocked,cycles);
    if ((ops[0]+ops[1]+ops[2]+ops[3])*16!=nb-ns) $fatal(1,"bad operand count");
    if (REUSE_X && 32*(misses[0]+misses[1]+misses[2]+misses[3])>(nb-ns)/16) $fatal(1,"reuse bound");
    $display("PASS %s seed=%0d out=%0d py=%0d inject=%0d rows=%0d reads=%0d bytes=%0d scales=%0d useful=%0d blocked=%0d cycles=%0d xreads=%0d operands=%0d",dir,saved_seed,OUT,py,inject,nrow,nread,bytes,scales,useful,blocked,cycles,misses[0]+misses[1]+misses[2]+misses[3],ops[0]+ops[1]+ops[2]+ops[3]);
    $finish;
  end
endmodule
