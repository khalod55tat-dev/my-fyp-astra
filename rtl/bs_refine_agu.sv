// Standalone pass-2 address source for a future VU read path.
// One row = 1024 q8 bytes, eight s8 bytes, FP16 S and six reserved bytes.
// 65 aligned beats require five INCR bursts, including at 4 KiB boundaries.
// in_base must be a validated 16-byte aligned allocation for 151936 rows.
// row_end marks final ADDRESS acceptance, not return-data completion.
`timescale 1ns/1ps
module bs_refine_agu(
  input logic clk, rst_n,
  input logic [39:0] in_base,
  input logic [17:0] in_id,
  input logic in_valid,
  output logic in_ready,
  output logic [39:0] araddr,
  output logic [7:0] arlen,
  output logic arvalid,
  input logic arready,
  output logic row_end, bad_id
);
  logic [6:0] left;
  wire [8:0] page_left=9'd256-{1'b0,araddr[11:4]};
  wire [4:0] want=left>16 ? 5'd16 : left[4:0];
  wire [4:0] beats=page_left<{4'd0,want} ? page_left[4:0] : want;
  assign arvalid=left!=0;
  assign in_ready=!arvalid;
  assign arlen={3'd0,beats}-8'd1;
  assign row_end=arvalid && arready && (left=={2'd0,beats});
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin araddr<=0; left<=0; bad_id<=0; end
    else begin
      bad_id<=0;
      if(in_ready && in_valid) begin
        if(in_id>=18'd151936 || in_base[3:0]!=0) bad_id<=1;
        else begin
          araddr<=in_base+{12'd0,in_id,10'b0}+{18'd0,in_id,4'b0};
          left<=65;
        end
      end else if(arvalid && arready) begin
        left<=left-{2'b0,beats};
        araddr<=araddr+{31'd0,beats,4'b0};
      end
    end
  end
endmodule
