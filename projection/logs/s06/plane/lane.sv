module plane(input [9:0] xr,input [1:0] s1_d,s1_pt,input sign_saved,wfresh,promo_en,
  input [23:0] aold,output ok);
  localparam integer AW=24, FAULT=0,gl=0;
  logic [23:0] anew;
  logic [0:0] snew;
  wire  signed [7:0]  x8   = xr[7:0];
  wire         [1:0]  tier = xr[9:8];
  wire  signed [9:0]  x1   = {{2{x8[7]}},x8};
  wire  signed [9:0]  x2   = {x8[7], x8, 1'b0};
  wire  signed [9:0]  x3   = x1 + x2;     // the only adder of the operand bus
  wire  keep = (s1_pt[1] == 1'b0) ? ((tier != 2'd0) || promo_en) : (tier == 2'd2);
  wire  aid  = s1_pt[1];                  // P0/P1 -> acc0, R0/R1 -> acc1
    logic [1:0] code, sel; logic neg, shl2; logic signed [9:0] v; logic signed [11:0] c, cs; logic signed [AW-1:0] o;
    always_comb begin
      code = s1_d[2*gl +: 2];
      snew[gl] = sign_saved;
      case (s1_pt)
        2'd0: begin sel = {1'b0, code[0]}; neg = code[1]; shl2 = 1'b1; snew[gl] = code[1]; end          // P0 {sign, m2}
        2'd1: begin sel = code; neg = (FAULT == 7) ? 1'b0 : sign_saved; shl2 = 1'b0; end              // P1 {m1, m0}
        2'd2: begin sel = (code == 2'd2) ? 2'd2 : {1'b0, code != 2'd0}; neg = code[1]; shl2 = 1'b1; end  // R0 {0,x,-2x,-x}<<2
        default: begin sel = code; neg = 1'b0; shl2 = 1'b0; end                                          // R1 {0,x,2x,3x}
      endcase
      case (sel) 2'd0: v = '0; 2'd1: v = x1; 2'd2: v = x2; default: v = x3; endcase
      c  = shl2 ? {v, 2'b00} : {{2{v[9]}}, v};
      cs = c ^ {12{neg}};                                   // -c = ~c + 1: the +1 enters as the adder's carry-in
      o  = wfresh ? $signed(aold[AW*gl +: AW]) : '0;
      // P planes weigh 16 (a = 16*acc0 + acc1): their contribution enters 4 bits up, the carry-in at bit 4
      // For negative P, low nibble 15 + carry 1 advances bit 4 and preserves o[3:0].
      anew[AW*gl +: AW] = o + (aid ? {{(AW-12){cs[11]}}, cs}
                                   : {{(AW-16){cs[11]}}, cs, {4{neg}}})
                            + {{(AW-1){1'b0}}, neg};
    end

  // Signed integer coefficients from the external plane definitions.
  integer coeff;
  always_comb case(s1_pt)
    0: coeff = s1_d[0] ? (s1_d[1] ? -64 : 64) : 0;
    1: coeff = (sign_saved ? -16 : 16) * integer'({1'b0,s1_d});
    2: coeff = 4 * $signed(s1_d);
    default: coeff = integer'({1'b0,s1_d});
  endcase
  wire signed [31:0] ref_sum = (wfresh ? $signed({{8{aold[23]}},aold}) : 32'sd0)
                                + coeff * $signed(xr[7:0]);
  wire want_keep = (s1_pt<2) ? (promo_en || xr[9:8]!=0) : (xr[9:8]==2);
  assign ok = (anew==ref_sum[23:0]) && (want_keep==keep) &&
              (snew[0]==((s1_pt==0)?s1_d[1]:sign_saved));
endmodule
