`timescale 1ns/1ps
module tb_boundary;
  logic clk=0, rst_n=0, start=0, ready=0;
  always #2 clk=~clk;
  logic [255:0] desc=0;
  logic [39:0] base=0;
  logic [32:0] bytes=33'h100000000;
  wire busy,done,err,yv;
  wire [3:0] ar;
  wire [143:0] y;
  wire [15:0] tau;
  wire [9:0] row;
  wire [63:0] nbytes,trans,blocked;
  bs_matrix dut(.clk,.rst_n,.start,.desc,.region_base(base),.region_bytes(bytes),
    .x_rdata(32'h017f017f),.arready(4'b0),.arvalid(ar),.rvalid(4'b0),.rlast(4'b0),
    .rdata(512'b0),.rresp(8'b0),.y_valid(yv),.y_ready(ready),.y_tau(tau),
    .y_row(row),.y_data(y),.busy,.done,.err,.read_bytes(nbytes),.ar_count(trans),.blocked_y(blocked));
  task automatic send;
    @(negedge clk); start=1; @(negedge clk); start=0;
    if(!busy) $fatal(1,"missing busy");
  endtask
  task automatic reject;
    send();
    wait(done); @(negedge clk);
    if(err!==1 || busy!==0 || ar!==0 || nbytes!==0 || yv!==0) $fatal(1,"invalid command");
  endtask
  task automatic zero(input int tiles);
    int count,delay;
    count=0; delay=0;
    desc[63:48]=tiles;
    send();
    while(!done) begin
      ready=(count%256!=255 || delay>=19);
      if(ar!==0) $fatal(1,"empty plan read");
      if(yv) begin
        if(y!==0 || tau!==count/256 || row!==((count%256)/16)*64+count%16)
          $fatal(1,"zero output sequence");
        if(ready) begin count++; delay=0; end
        else delay++;
      end
      @(negedge clk);
    end
    if(err!==0 || busy!==0 || count!=256*tiles || nbytes!==0 || trans!==0 || blocked!==19*tiles)
      $fatal(1,"zero plan completion");
    ready=0;
  endtask
  int writes=0;
  logic [31:0] expected[0:4127];
  always @(posedge clk) if(dut.p_valid && dut.p_ready) begin
    expected[writes]=dut.p_word; writes++;
  end
  initial begin
    repeat(3) @(negedge clk); rst_n=1;
    desc[1:0]=1; desc[47:32]=4096; desc[63:48]=2;
    desc[127:96]='h400000; desc[159:128]='h800000;
    desc[236:224]=1; reject(); desc[236:224]=0;
    base=1; reject(); base=40'hfffffff000; reject(); base=0;
    bytes=4096; reject(); bytes=33'h100000000;
    desc[63:48]=0; reject(); desc[63:48]=2;
    desc[1:0]=2; reject(); desc[1:0]=1;
    zero(3); zero(1);
    desc[236:224]=2048; desc[252:240]=2048;
    send();
    wait(dut.pl.done); @(negedge clk);
    if(writes!=4128 || dut.p_valid!==0 || dut.eng.n_units!==32 || dut.eng.units_ok!==1 ||
       dut.eng.u_rep.pwa!==4128 || dut.eng.u_rep.p_ready!==0 || err!==0)
      $fatal(1,"plan depth or early done %d",writes);
    for(int k=0;k<4128;k++)
      if($isunknown(expected[k]) || dut.eng.u_rep.pram[k]!==expected[k]) $fatal(1,"overwritten word %d",k);
    $display("PASS six invalid descriptors, two empty commands, stalled final rows, 4128 resident words");
    $finish;
  end
  initial begin #150000; $fatal(1,"boundary timeout"); end
endmodule
