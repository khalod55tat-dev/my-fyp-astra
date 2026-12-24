`timescale 1ns/1ps
// Drive complete labelled groups at the router/lanes boundary, no vendor libraries.
module lane_20261223;
  logic clk=0,rst_n=0,start=0,promo_en=0,x_we=0,x_we4=0;
  logic [11:0] x_wa=0,i_col=0,i_tau=0;
  logic [9:0] x_wd=0,x_wa4=0,i_row=0;
  logic [39:0] x_wd4=0;
  logic i_valid=0,i_gend=0,rr_en=0,rr_par=0,rr_clr=0;
  logic [1:0] i_kind=0,i_pt=0;
  logic [127:0] i_data=0;
  logic [3:0] i_beat=0;
  logic [7:0] rr_addr=0;
  wire i_ready,dd_valid,busy;
  wire [11:0] dd_tau;
  wire [143:0] rr_data;
  wire [31:0] stall_cnt,beat_cnt;
  bs_lanes dut(.*);
  always #5 clk=~clk;
  function automatic integer scale(input integer row);
    case(row>>8)
      0:return 0;
      1:return 1;
      2:return 127;
      default:return 255;
    endcase
  endfunction
  initial begin
    repeat(3) @(negedge clk);
    rst_n=1;
    for (int x=-128;x<=127;x++) begin
      start=1; @(negedge clk);start=0;
      x_we=1;x_wa=0;x_wd={2'd2,x[7:0]};@(negedge clk);
      x_wa=1;x_wd={2'd1,8'd1};@(negedge clk);x_we=0;
      i_valid=1;i_kind=0;
      for(int b=0;b<64;b++) begin
        i_row=10'(b*16);
        i_data={16{8'(scale(b*16))}};
        @(negedge clk);
        if(!i_ready)$fatal(1,"scale stalled");
      end
      // P0,P1,R0,R1 for x, then P0,P1 for +1 with t=-7 over all low nibbles.
      i_kind=1;
      for(int p=0;p<6;p++) for(int b=0;b<16;b++) begin
        i_col=12'(p/4);i_pt=p[1:0];i_beat=b[3:0];i_gend=(p==5 && b==15);
        for(int j=0;j<64;j++) begin
          int row;
          row=64*b+j;
          case(p)
            0:i_data[2*j+:2]=row[7:6];
            1:i_data[2*j+:2]=row[5:4];
            2:i_data[2*j+:2]=row[3:2];
            3:i_data[2*j+:2]=row[1:0];
            default:i_data[2*j+:2]=3;
          endcase
        end
        @(negedge clk);
      end
      i_valid=0;i_gend=0;
      repeat(270) begin @(negedge clk);if(dd_valid)break;end
      if(!dd_valid || dd_tau!=0 || beat_cnt!=160 || stall_cnt!=0)$fatal(1,"drain accounting");
      rr_en=1;
      for(int a=0;a<256;a++) begin
        rr_addr=a[7:0];@(negedge clk);
        for(int k=0;k<4;k++) begin
          int row,t,r,want;
          row=64*(a>>4)+16*k+(a&15);
          t=(row>>4)&7;if(row[7])t=-t;
          r=row&15;if(r>=8)r-=16;
          want=(x*(16*t+r)-112)*scale(row);
          if(rr_data[k*36+:36]!==36'(want))$fatal(1,"x=%d row=%d expected=%d got=%d",x,row,want,$signed(rr_data[k*36+:36]));
        end
      end
      rr_en=0;rr_clr=1;@(negedge clk);rr_clr=0;
    end
    $display("PASS 262144 rows, all INT8 x, 16 P codes, 16 R codes, s8=0/1/127/255");
    $finish;
  end
endmodule
