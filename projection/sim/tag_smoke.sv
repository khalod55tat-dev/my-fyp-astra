`timescale 1ns/1ps
// Common event-driven smoke test. No DPI, FPGA primitives or generated hierarchy.
module tag_smoke;
  logic clk=0, rst_n=0, start=0, tq_push=0, rvalid=0, rlast=0, o_ready=0;
  logic [37:0] tq_tag=0;
  logic [127:0] rdata=0;
  wire tq_full,rready,r_done,o_valid,o_gend,err;
  wire [1:0] o_kind,o_pt;
  wire [127:0] o_data;
  wire [11:0] o_col,o_tau;
  wire [3:0] o_beat;
  wire [9:0] o_row;
  bs_router dut(.*);
  always #5 clk=~clk;
  initial begin
    repeat(2) @(negedge clk);
    rst_n=1; start=1;
    @(negedge clk); start=0; tq_push=1;
    for(int n=0;n<16;n++) begin
      tq_tag={12'(n%6),1'b1,5'd16,2'd1,13'(n),5'd0};
      @(negedge clk);
    end
    tq_push=0;
    if(tq_full!==1'b1) $fatal(1,"expected full");
    rvalid=1; o_ready=1;
    for(int n=0;n<16;n++) for(int b=0;b<16;b++) begin
      rdata=128'(16*n+b); rlast=b==15;
      if(rlast) begin
        o_ready=0;
        repeat(3) begin
          @(negedge clk);
          if({rready,r_done,o_valid,o_beat}!=={3'b001,4'd14}) $fatal(1,"stalled RLAST");
        end
        o_ready=1;
      end
      #1;
      if({rready,r_done}!=={1'b1,rlast}) $fatal(1,"handshake");
      @(negedge clk);
      if({err,o_valid,o_kind,o_pt,o_data,o_tau,o_col,o_beat,o_gend} !==
         {1'b0,1'b1,2'd1,2'd0,rdata,12'(n%6),12'(n),4'(b),rlast}) $fatal(1,"label");
    end
    rvalid=0;rlast=0;
    @(negedge clk);
    if({o_valid,rready,tq_full,err}!==0) $fatal(1,"not drained");
    $display("PASS shared SV smoke 16 tags, 256 beats, 48 stalled cycles");
    $finish;
  end
endmodule
