"""Extract the actual AXI-Lite write control. Abstract the phase and RAM port.
Use a shadow transaction, tracked from the pins through the B handshake.
"""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def part(a,b):
    assert s.count(a)==1 and s.count(b)==1,(a,b)
    return s[s.index(a):s.index(b,s.index(a))]
print("""module ack_check(input wire clk,rst_n,rd_mem,s_awvalid,s_wvalid,s_bready,
    input wire [16:0] s_awaddr,input wire [31:0] s_wdata,input wire [3:0] s_wstrb,
    input wire [3:0] phase,m_rvalid,output wire bad,output wire matched);
    wire s_awready,s_wready,s_arready;
    wire s_arvalid=0;
    logic s_bvalid,s_rvalid;
    logic [1:0] s_bresp,s_rresp;
    logic [31:0] s_rdata;
    logic [31:0] seq,base,span,timeout_cycles;
    logic [255:0] descriptor;
""")
print(part('    typedef enum','    phase_t phase;'))
print(part('    wire stray_r=', '    wire good='))
print(part('    logic have_aw,have_w,read_ram;', '    wire [7:0] offset='))
print(part('    always_ff @(posedge clk or negedge rst_n) begin\n        if(!rst_n) begin\n            '+('aw_saw_done' if 'aw_saw_done' in s else 'have_aw'), '            if(s_rvalid && s_rready)'))
print("""            read_ram<=rd_mem;
        end
    end
    logic seen_a,seen_d,ok_a,ok_d,cmd_a,cmd_d,last_blocked;
    logic [1:0] last_b;
    always @(posedge clk) begin
        if(!rst_n) begin
            seen_a<=0; seen_d<=0; last_blocked<=0;
        end else begin
            last_blocked<=s_bvalid && !s_bready;
            last_b<=s_bresp;
            if(s_bready && s_bvalid) begin seen_a<=0; seen_d<=0; end
            if(s_awvalid && s_awready) begin
                seen_a<=1; ok_a<=phase==HELD; cmd_a<=s_awaddr==0;
            end
            if(s_wvalid && s_wready) begin
                seen_d<=1; ok_d<=phase==HELD;
                cmd_d<=s_wstrb[0] && s_wdata[7:0]==2 &&
                    (!s_wstrb[1] || s_wdata[15:8]==0) &&
                    (!s_wstrb[2] || s_wdata[23:16]==0) &&
                    (!s_wstrb[3] || s_wdata[31:24]==0);
            end
        end
    end
    assign matched=seen_a && seen_d && !s_bvalid && !read_ram &&
                   cmd_a && cmd_d && ok_a && ok_d && phase==HELD && m_rvalid==0;
    // Strengthen the induction hypothesis with queue occupancy and
    // correspondence between the shadow transaction and the real latches.
    wire invariant_error=(seen_a!=(have_aw || s_bvalid)) ||
        (seen_d!=(have_w || s_bvalid)) || (s_bvalid && (have_aw || have_w)) ||
        (have_aw && (cmd_a!=(aw==0))) || (have_w && (cmd_d!=(payload==2))) ||
        """ + ("(have_aw && ok_a!=aw_saw_done) || (have_w && ok_d!=w_saw_done) ||" if 'aw_saw_done' in s else "") + """
        1'b0;
    assign bad=rst_n && (invariant_error || (ack!=matched) || (s_bvalid && !(seen_a && seen_d)) ||
        (last_blocked && (!s_bvalid || last_b!=s_bresp)) ||
        (seen_a && s_awready) || (seen_d && s_wready) ||
        (s_bvalid && cmd_a && cmd_d && (!ok_a || !ok_d) && s_bresp!=2));
endmodule""")
