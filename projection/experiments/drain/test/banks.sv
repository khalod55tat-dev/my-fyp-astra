// Only the projection write steering. The shell must separately enforce ownership,
// descriptor-specific tile limits and sticky errors. No RAM or host mux here.
module steering #(parameter bit DIRECT=0, parameter bit FAST=0)(
 input logic [15:0] a, input logic [143:0] d, input logic valid, ready,
 output logic bad, we, output logic [43:0] idx, output logic [255:0] data);
 wire [16:0] last={1'b0,a}+17'd48;
 assign bad=valid && (FAST ? ((|a[15:13]) || !(|a[12:11]) || (|a[5:4])) : (a<16'd2048 || last>=17'd8192 || a[5:4]!=2'b00));
 assign we=valid && ready && !bad;
 for(genvar k=0;k<4;k++) begin: port
    if(DIRECT) begin
       assign idx[11*k+:11]={a[12:6],a[3:0]};
       assign data[64*k+:64]={{28{d[36*k+35]}},d[36*k+:36]};
    end
 end
 if (!DIRECT) begin
    logic [10:0] wi [0:3];
    logic [63:0] wd [0:3];
    wire [16:0] yr [0:3];
    for(genvar b=0;b<4;b++) begin
       assign yr[b]={1'b0,a}+17'(16*b);
       assign idx[11*b+:11]=wi[b];
       assign data[64*b+:64]=wd[b];
    end
    always_comb begin
       for(int b=0;b<4;b++) begin wi[b]='0; wd[b]='0; end
       for(int k=0;k<4;k++) begin
          wi[yr[k][5:4]]={yr[k][12:6],yr[k][3:0]};
          wd[yr[k][5:4]]={{28{d[36*k+35]}},d[36*k+:36]};
       end
    end
 end
endmodule
module miter(input [15:0] a,input [143:0] d,input valid,ready,output mismatch);
 wire b0,b1,w0,w1; wire [43:0] i0,i1; wire [255:0] d0,d1;
 steering #(.DIRECT(0)) r(a,d,valid,ready,b0,w0,i0,d0);
 steering #(.DIRECT(1),.FAST(1)) t(a,d,valid,ready,b1,w1,i1,d1);
 assign mismatch=b0!=b1 || w0!=w1 || (w0 && ({i0,d0}!={i1,d1}));
endmodule
