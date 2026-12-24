`timescale 1ns/1ps
// Validate the immutable command before any bus activity. End addresses are exclusive.
module bs_validate(
    input wire [255:0] desc,
    input wire [31:0] window_base, window_bytes, timeout_cycles,
    output wire [2:0] failure
);
    wire [31:0] flags=desc[31:0], shape=desc[63:32], budget=desc[255:224];
    wire [1:0] mode=flags[1:0];
    wire [15:0] d=shape[15:0], tiles=shape[31:16];
    wire [15:0] hi=budget[15:0], any_n=budget[31:16];
    wire nested=(mode==1);
    wire invalid=(flags & 32'hff00_00fc)!=32'h0100_0000 || mode==2 ||
        d<128 || d>4096 || d[6:0]!=0 || tiles<1 || tiles>6 ||
        desc[191:160]!=32'h0800_0400 || desc[223:192]!=0 ||
        hi>any_n || any_n>d || (!nested && (hi!=0 || desc[127:96]!=0)) ||
        (mode==3 && any_n!=d) || timeout_cycles==0;
    // D/128 <= 32, T <= 6. Truncated inputs used only after shape check.
    wire [7:0] groups=d[12:7]*tiles[2:0];
    wire [32:0] lo={1'b0,window_base}, lim=lo+{1'b0,window_bytes};
    wire [32:0] a={1'b0,desc[95:64]}, b={1'b0,desc[127:96]}, c={1'b0,desc[159:128]};
    wire [32:0] ae=a+{9'd0,groups,16'd0}, be=b+{9'd0,groups,16'd0};
    wire [32:0] ce=c+{15'd0,groups,10'd0};
    wire bad_range=lim>33'h1_0000_0000 || window_bytes==0 ||
        a[11:0]!=0 || a<lo || ae>lim || c[11:0]!=0 || c<lo || ce>lim ||
        (a<ce && c<ae) ||
        (nested && (b[11:0]!=0 || b<lo || be>lim || (a<be && b<ae) || (b<ce && c<be)));
    assign failure=invalid ? 3'd1 : bad_range ? 3'd2 : 3'd0;
endmodule
