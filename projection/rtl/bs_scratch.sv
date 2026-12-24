`timescale 1ns/1ps
// Single clock. Disjoint read and write regions by construction. No array reset.
// ra is a word address (32 bits), ya is a result address (64 bits).
module bs_scratch(
    input wire clk, re, input wire [13:0] ra, output wire [31:0] rd,
    input wire [13:0] wa, input wire [3:0] strobes, input wire [31:0] wd,
    input wire y_fire, input wire [15:0] ya, input wire [143:0] yd
);
    logic [2:0] sel;
    logic [63:0] q[0:3];
    always_ff @(posedge clk) if(re) sel<={ra[6:5],ra[0]};
    assign rd=sel[0] ? q[sel[2:1]][63:32] : q[sel[2:1]][31:0];
    for(genvar k=0;k<4;k++) begin: bank
        (* ram_style="block" *) logic [63:0] ram[0:2047];
        wire [10:0] wi=y_fire ? {ya[12:6],ya[3:0]} : {wa[13:7],wa[4:1]};
        wire [63:0] data=y_fire ? {{28{yd[36*k+35]}},yd[36*k+:36]} : {wd,wd};
        wire [7:0] en=y_fire ? 8'hff : wa[6:5]!=k ? 8'h00 :
                      wa[0] ? {strobes,4'b0} : {4'b0,strobes};
        always_ff @(posedge clk) begin
            if(re) q[k]<=ram[{ra[13:7],ra[4:1]}];
            for(int i=0;i<8;i++) if(en[i]) ram[wi][8*i+:8]<=data[8*i+:8];
        end
    end
endmodule
