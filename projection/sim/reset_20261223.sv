`timescale 1ns/1ps
module bs_reset_watch(input logic clk, resetn, rst_n, irq, isolate,
                      input logic [3:0] m_arvalid);
  integer released=0;
  always @(posedge clk or negedge resetn)
    if(!resetn) released<=0;
    else if(released<2) released<=released+1;
  always @(negedge clk) begin
    assert (rst_n == (released==2)) else $fatal(1,"board reset release");
    if(!rst_n) assert (!(irq || isolate || |m_arvalid)) else $fatal(1,"reset traffic");
  end
endmodule
bind bs_kv260 bs_reset_watch reset_watch(.clk,.resetn,.rst_n,.irq,.isolate,.m_arvalid);
