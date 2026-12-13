`timescale 1ns/1ps
module tb_final;
  logic clk=0,rst_n=0,start=0,ready=1;
  always #2 clk=~clk;
  wire valid,done,busy,tr;
  wire [31:0] word_out;
  logic [31:0] saved;
  int sent=0;
  bs_planner dut(.clk,.rst_n,.start,.mode(2'd1),.theta(3'd0),.t_valid(sent<32 && !start),
    .t_ready(tr),.t_data(8'haa),.t_last(sent==31),.p_valid(valid),.p_ready(ready),.p_word(word_out),.busy,.done);
  always @(posedge clk) if(tr && sent<32) sent<=sent+1;
  initial begin
    repeat(3) @(negedge clk); rst_n=1; start=1; @(negedge clk); start=0;
    wait(valid && word_out[6]); @(negedge clk); ready=0; saved=word_out;
    repeat(100) begin
      if(done!==0 || valid!==1 || busy!==1 || word_out!==saved) $fatal(1,"last stalled");
      @(negedge clk);
    end
    ready=1; @(negedge clk);
    if(done!==1 || valid!==0 || busy!==0) $fatal(1,"not retired");
    @(negedge clk); if(done!==0) $fatal(1,"done width");
    $display("PASS planner last word held 100 cycles and retired once"); $finish;
  end
  initial begin #5000; $fatal(1,"timeout"); end
endmodule
