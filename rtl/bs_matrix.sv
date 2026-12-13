// Astra matrix command interface. All addresses in desc are 32-bit offsets
// relative to a 4 KiB aligned region. One outstanding matrix, four AXI HP ports.
// Use one ordered ID per port, INCR bursts, ARSIZE=4. Output is valid only
// for successful commands. A bus error is sticky while outstanding reads drain.
`timescale 1ns/1ps
module bs_matrix #(
  parameter bit REUSE_X = 1,
  parameter bit ZERO_ELIDE = 0, // optional, only at theta=0 for M0/M1
  parameter int OUT=16
)(
  input logic clk, rst_n, start,
  input logic [255:0] desc,
  input logic [39:0] region_base,
  input logic [32:0] region_bytes,
  output logic x_re,
  output logic [9:0] x_addr,
  input logic [31:0] x_rdata,
  output logic [3:0] arvalid, rready,
  input logic [3:0] arready, rvalid, rlast,
  input logic [7:0] rresp,
  output logic [159:0] araddr,
  output logic [31:0] arlen,
  input logic [511:0] rdata,
  output logic y_valid,
  input logic y_ready,
  output logic [15:0] y_tau,
  output logic [9:0] y_row,
  output logic [143:0] y_data,
  output logic busy, done, err,
  output logic [63:0] cycles, read_bytes, scale_bytes, useful_bytes, ar_count, blocked_y,
  output logic [31:0] pr_wait,
  output logic [127:0] stall_cnt, beat_cnt
);
  typedef enum logic [1:0] {IDLE,CHECK,LAUNCH,RUN} state_t;
  state_t state;
  logic [255:0] cfg;
  logic [39:0] base;
  logic [32:0] size;
  wire [1:0] mode = cfg[1:0];
  wire [15:0] d = cfg[47:32], nt = cfg[63:48];
  wire [12:0] nh = cfg[236:224], na = cfg[252:240];
  wire [31:0] n0=cfg[95:64], n1=cfg[127:96], sc=cfg[159:128];
  wire [31:0] columns = d * nt;
  wire [40:0] span = {columns,9'b0};
  wire [40:0] limit = {8'b0,size};
  // Validate entire tile regions, even for sparse selections. Constrain the
  // old AGU's internal offsets to [0,2^32) and its tag to 12 tile bits.
  wire invalid = mode==2 || d==0 || d>4096 || d[6:0]!=0 || nt==0 || nt>4096 ||
    (mode!=3 && (nh>na || na>d || (mode==0 && nh!=0))) ||
    base[11:0]!=0 || size>33'h100000000 || ({1'b0,base}+limit)>41'h10000000000 ||
    n0[3:0]!=0 || sc[3:0]!=0 || ({9'b0,n0}+span)>limit ||
    ({9'b0,sc}+(span>>6))>limit ||
    (mode==1 && (n1[3:0]!=0 || ({9'b0,n1}+span)>limit));
  wire launch = state==LAUNCH;
  wire engine_done, engine_err;
  assign busy = state!=IDLE;
  wire tv,tr,tl,p_valid,p_ready,empty;
  wire [31:0] tx,p_word;
  wire [9:0] ta;
  wire [7:0] td,raw_tier;
  // Preserve the logical budget and tie order. An exact-zero operand
  // contributes nothing. Remove its physical request after selection.
  wire elide = ZERO_ELIDE && (mode!=3) && (cfg[5:3]==0);
  logic [13:0] physical_cols;
  wire [3:0] increments = {2'd0,td[1:0]} + {2'd0,td[3:2]} +
                          {2'd0,td[5:4]} + {2'd0,td[7:6]};
  wire [39:0] x_word;
  wire [159:0] offsets;
  wire [15:0] tiles_done;
  bs_frontend fe(.clk,.rst_n,.start(launch),.mode,.d_in(d[12:0]),.n_hi(nh),.n_any(na),
    .x_re,.x_addr,.x_rdata,.t_valid(tv),.t_ready(tr),.t_data(raw_tier),.t_last(tl),.t_x(tx),.t_addr(ta));
  bs_planner pl(.clk,.rst_n,.start(launch),.mode,.theta(cfg[5:3]),
    .t_valid(tv),.t_ready(tr),.t_data(td),.t_last(tl),.p_valid,.p_ready,.p_word,.empty);
  for (genvar k=0;k<4;k++) begin : ports
    assign td[2*k+:2]=(elide && tx[8*k+:8]==0) ? 2'd0 : raw_tier[2*k+:2];
    assign x_word[10*k+:10]={td[2*k+:2],tx[8*k+:8]};
    assign araddr[40*k+:40]=base+offsets[40*k+:40];
  end
  bs_engine #(.REUSE_X(REUSE_X),.X4(1),.OUT(OUT)) eng(
    .clk,.rst_n,.start(launch),.mode,.promo_en(cfg[2]),.d_in(d),.n_tiles(nt),
    .n0_base(n0),.n1_base(n1),.sc_base(sc),.st_start(32'b0),.st_nreads(32'b0),
    .x_we(tv && tr),.x_wa({ta,2'b0}),.x_wd(x_word),.plan_empty(empty),.p_valid,.p_ready,.p_word,
    .arvalid,.arready,.araddr(offsets),.arlen,.rvalid,.rready,.rdata,.rlast,
    .v_valid(),.v_ready(1'b1),.v_data(),.y_valid,.y_ready,.y_tau,.y_row,.y_data,
    .tiles_done,.done(engine_done),.err(engine_err),.pr_wait,.stall_cnt,.beat_cnt);

  // Atomic per-command snapshot: freeze counters after done until next start.
  // Useful = activation-selected bytes only, excluding gaps even if promoted.
  logic [2:0] nr,nar;
  logic bus_error;
  always_comb begin
    nr=0; nar=0; bus_error=0;
    for (int s=0;s<4;s++) begin
      if (arvalid[s] && arready[s]) nar=nar+1'b1;
      if (rvalid[s] && rready[s]) begin
        nr=nr+1'b1;
        if (rresp[2*s+:2]!=0) bus_error=1;
      end
    end
  end
  wire [13:0] selected = (mode==3) ? d[13:0] : {1'b0,na}+{1'b0,nh};
  wire [29:0] useful_columns = (elide ? physical_cols : selected) * nt;
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) physical_cols<=0;
    else if (launch) physical_cols<=0;
    else if (tv && tr && elide) physical_cols<=physical_cols+{10'b0,increments};
  end
  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state<=IDLE; cfg<=0; base<=0; size<=0; done<=0; err<=0;
      cycles<=0; read_bytes<=0; ar_count<=0; blocked_y<=0; scale_bytes<=0; useful_bytes<=0;
    end else begin
      done<=0;
      if (busy) cycles<=cycles+1'b1;
      case(state)
        IDLE: if (start) begin
          cfg<=desc; base<=region_base; size<=region_bytes; state<=CHECK; err<=0;
          cycles<=0; read_bytes<=0; ar_count<=0; blocked_y<=0; scale_bytes<=0; useful_bytes<=0;
        end
        CHECK: if (invalid) begin err<=1; done<=1; state<=IDLE; end
               else begin state<=LAUNCH; useful_bytes<={25'b0,useful_columns,9'b0}; end
        LAUNCH: state<=RUN;
        RUN: begin
          if (engine_err || bus_error) err<=1;
          read_bytes<=read_bytes+{57'b0,nr,4'b0};
          ar_count<=ar_count+{61'b0,nar};
          if (p_valid && p_ready && p_word[31:30]==0)
            scale_bytes<=scale_bytes+{38'b0,nt,10'b0};
          if (y_valid && !y_ready) blocked_y<=blocked_y+1'b1;
          if (engine_done) begin
            useful_bytes<={25'b0,useful_columns,9'b0};
            done<=1; state<=IDLE;
          end
        end
        default: state<=IDLE;
      endcase
    end
  end
endmodule
