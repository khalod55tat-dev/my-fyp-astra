module compare(input signed [23:0] o,input signed [11:0] cs,input aid,neg,output ok);
localparam integer AW=24;
wire [23:0] lhs=aid ? o + {{(AW-12){cs[11]}}, cs} + {{(AW-1){1'b0}}, neg}
                              : o + {{(AW-16){cs[11]}}, cs, 4'b0000} + {{(AW-5){1'b0}}, neg, 4'b0000};
wire [23:0] rhs=o + (aid ? {{(AW-12){cs[11]}}, cs}
                                   : {{(AW-16){cs[11]}}, cs, {4{neg}}})
                            + {{(AW-1){1'b0}}, neg};
assign ok=(lhs==rhs);
endmodule
