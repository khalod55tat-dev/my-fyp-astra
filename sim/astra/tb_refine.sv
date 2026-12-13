`timescale 1ns/1ps
module tb_refine;
  logic clk=0,rst_n=0,valid=0,ready=0;
  always #2 clk=~clk;
  logic [17:0] id;
  logic [63:0] ids[0:127];
  wire [39:0] addr;
  wire [7:0] len;
  wire ir,av,last,bad;
  localparam logic [39:0] BASE=40'h0300010000;
  bs_refine_agu dut(.clk,.rst_n,.in_base(BASE),.in_id(id),.in_valid(valid),
    .in_ready(ir),.araddr(addr),.arlen(len),.arvalid(av),.arready(ready),.row_end(last),.bad_id(bad));
  int count=0,seed=45;
  task automatic row_test(input int rid);
    int beats,requests,n;
    logic [39:0] a;
    a=BASE+1040*rid; beats=0; requests=0;
    id=rid; valid=1; @(negedge clk); valid=0;
    while(!ir) begin
      ready=($urandom(seed)%5)!=0; #0.5;
      n=65-beats; if(n>16) n=16;
      if(n>(4096-a[11:0])/16) n=(4096-a[11:0])/16;
      if(av!==1 || addr!==a || len!==n-1 || last!==(ready && beats+n==65) || bad!==0)
        $fatal(1,"row %d address %h expected %h",rid,addr,a);
      if(ready) begin a+=16*n; beats+=n; requests++; end
      @(negedge clk);
    end
    if(beats!=65 || requests!=5) $fatal(1,"wrong cost");
    count++;
  endtask
  initial begin
    $readmemh("sim/2026-12-10_run16_whole_token/vectors/tokA_head/topk.hex",ids);
    repeat(3) @(negedge clk); rst_n=1;
    for(int i=0;i<128;i++) row_test(ids[i][57:40]);
    for(int i=0;i<256;i++) row_test(i);
    row_test(151935);
    id=151936; valid=1; @(negedge clk);
    if(bad!==1 || av!==0) $fatal(1,"bad ID");
    $display("PASS %0d rows incl. 128 stored winners and all 256 page phases, 5 bursts and 1040 bytes each",count);
    $finish;
  end
  initial begin #300000; $fatal(1,"timeout"); end
endmodule
