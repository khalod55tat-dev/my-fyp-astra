// bs_reduce.sv -- BitSieve A3.1 tile-end reduce (A3 §6.3, §6.6), RTL block 6 (Run 21, 2026-12-13).
//
// Counts the slices' drain-done events per tile parity. When every unit of the next tile tau has been drained
// (count == units per tile, known once the planner has written the last entry), it reads the S partial-y buffers of
// parity tau mod 2 at 4 rows per cycle (256 cycles), adds them (S-way, 36 b) and streams y_tile out
// (4 rows per beat: rows 64*b + 16*k + m, k = 0..3, for address {b, m}). After the last address it clears the parity
// in every slice (rr_clr) and increments tiles_done, which opens the dispatcher's ping-pong window for tile tau + 2.
// Pipeline: R0 address -> R1 slice data (registered BRAM read) -> R2 sum registered -> y out.
// FAULT (verification only): 10 = the reduce starts one unit early (before the last drain of the tile is done).
`timescale 1ns/1ps
module bs_reduce #(
  parameter int S     = 4,     // the adder tree below is written for S = 4
  parameter int FAULT = 0
) (
  input  logic              clk,
  input  logic              rst_n,
  input  logic              start,
  input  logic [15:0]       n_tiles,
  input  logic [5:0]        n_units,       // units per tile (valid when units_ok)
  input  logic              units_ok,
  input  logic [S-1:0]      dd_valid,
  input  logic [S*12-1:0]   dd_tau,
  // read port to the slices
  output logic              rr_en,
  output logic              rr_par,
  output logic [7:0]        rr_addr,
  input  logic [S*144-1:0]  rr_data,
  output logic              rr_clr,
  // y_tile stream (to the scratchpad / top-K tracker)
  input  logic              y_ready,
  output logic              y_valid,
  output logic [15:0]       y_tau,
  output logic [9:0]        y_row,         // row of k = 0; the beat holds rows y_row + 16k
  output logic [4*36-1:0]   y_data,
  output logic [15:0]       tiles_done,
  output logic              done
);
  logic [6:0]  cnt [0:1];
  logic [15:0] rt;                          // tile being / next to be reduced
  logic        act, a1; logic [7:0] ra1; logic [15:0] rt1;
  // Reserve a slot at read issue. BRAM data arrives one cycle later,
  // including the last sample before the slice clears its parity.
  logic [169:0] queue [0:3];
  logic [1:0] wp, rp;
  logic [2:0] used;
  wire pop = y_valid && y_ready;
  logic [2:0]  nev [0:1];                  // drain events this cycle per parity
  always_comb begin
    nev[0] = '0; nev[1] = '0;
    for (int s = 0; s < S; s++) if (dd_valid[s]) begin
      if (dd_tau[12*s]) nev[1] = nev[1] + 3'd1; else nev[0] = nev[0] + 3'd1;
    end
  end
  wire [6:0] need = (FAULT == 10) ? {1'b0, n_units} - 7'd1 : {1'b0, n_units};
  wire       go   = !act && units_ok && (rt < n_tiles) && (cnt[rt[0]] == need);
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      cnt[0] <= '0; cnt[1] <= '0; rt <= '0; act <= 1'b0; rr_addr <= '0; rr_par <= 1'b0; rr_clr <= 1'b0; tiles_done <= '0;
    end else if (start) begin
      cnt[0] <= '0; cnt[1] <= '0; rt <= '0; act <= 1'b0; rr_addr <= '0; rr_clr <= 1'b0; tiles_done <= '0;
    end else begin
      rr_clr <= 1'b0;
      cnt[0] <= cnt[0] + {4'd0, nev[0]} - ((go && !rt[0]) ? need : 7'd0);
      cnt[1] <= cnt[1] + {4'd0, nev[1]} - ((go &&  rt[0]) ? need : 7'd0);
      if (go) begin act <= 1'b1; rr_addr <= '0; rr_par <= rt[0]; end
      else if (rr_en) begin
        rr_addr <= rr_addr + 8'd1;
        if (rr_addr == 8'd255) begin act <= 1'b0; rr_clr <= 1'b1; rt <= rt + 16'd1; tiles_done <= tiles_done + 16'd1; end
      end
    end
  end
  assign rr_en = act && ((used + {2'd0,a1}) < 3'd4);
  // the last read (address 255) is issued in the same cycle as rr_clr is registered; its data is captured at the
  // next edge (rr_data is masked with the slice's yval flag, cleared by rr_clr one cycle later -> still valid).
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin a1 <= 0; ra1 <= 0; rt1 <= 0; end
    else begin a1 <= rr_en && !start; ra1 <= rr_addr; rt1 <= rt; end
  end
  // R2: S-way sum of 4 rows
  logic [4*36-1:0] sum;
  // balanced adder tree (S = 4: (s0 + s1) + (s2 + s3), two adder levels; CARRY8 chains in Vivado)
  genvar gk;
  generate for (gk = 0; gk < 4; gk++) begin : g_k
    wire [35:0] v0 = rr_data[144*0 + 36*gk +: 36], v1 = rr_data[144*1 + 36*gk +: 36];
    wire [35:0] v2 = rr_data[144*2 + 36*gk +: 36], v3 = rr_data[144*3 + 36*gk +: 36];
    assign sum[36*gk +: 36] = (v0 + v1) + (v2 + v3);
  end endgenerate
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin used <= 0; wp <= 0; rp <= 0; end
    else if (start) begin used <= 0; wp <= 0; rp <= 0; end
    else begin
      used <= used + {2'b0,a1} - {2'b0,pop};
      if (a1) wp <= wp + 1'b1;
      if (pop) rp <= rp + 1'b1;
    end
  end
  always_ff @(posedge clk) if (a1)
    queue[wp] <= {rt1,ra1[7:4],2'b00,ra1[3:0],sum};
  assign y_valid = used != 0;
  assign {y_tau,y_row,y_data} = queue[rp];
  assign done = (tiles_done == n_tiles) && !act && !a1 && !y_valid;
endmodule
