`timescale 1ns/1ps
module bs_pins(
    input wire clk, rst_n, output wire irq, isolate,
    input wire [16:0] s_awaddr, input wire s_awvalid, output wire s_awready,
    input wire [31:0] s_wdata, input wire [3:0] s_wstrb, input wire s_wvalid, output wire s_wready,
    output wire [1:0] s_bresp, output wire s_bvalid, input wire s_bready,
    input wire [16:0] s_araddr, input wire s_arvalid, output wire s_arready,
    output wire [31:0] s_rdata, output wire [1:0] s_rresp, output wire s_rvalid, input wire s_rready,
    output wire [3:0] m_arvalid, input wire [3:0] m_arready,
    output wire [159:0] m_araddr, output wire [31:0] m_arlen,
    input wire [3:0] m_rvalid, output wire [3:0] m_rready, input wire [511:0] m_rdata,
    input wire [3:0] m_rlast, input wire [7:0] m_rresp, input wire [3:0] m_rid,
    input wire store_ready

);
    wire [2:0] m0_axi_arsize;
    always @(posedge clk) if(rst_n) assert (m0_axi_arsize==3'd4);
    wire [2:0] m1_axi_arsize;
    always @(posedge clk) if(rst_n) assert (m1_axi_arsize==3'd4);
    wire [2:0] m2_axi_arsize;
    always @(posedge clk) if(rst_n) assert (m2_axi_arsize==3'd4);
    wire [2:0] m3_axi_arsize;
    always @(posedge clk) if(rst_n) assert (m3_axi_arsize==3'd4);
    wire [1:0] m0_axi_arburst;
    always @(posedge clk) if(rst_n) assert (m0_axi_arburst==2'b01);
    wire [1:0] m1_axi_arburst;
    always @(posedge clk) if(rst_n) assert (m1_axi_arburst==2'b01);
    wire [1:0] m2_axi_arburst;
    always @(posedge clk) if(rst_n) assert (m2_axi_arburst==2'b01);
    wire [1:0] m3_axi_arburst;
    always @(posedge clk) if(rst_n) assert (m3_axi_arburst==2'b01);
    wire m0_axi_arid;
    always @(posedge clk) if(rst_n) assert (m0_axi_arid==1'b0);
    wire m1_axi_arid;
    always @(posedge clk) if(rst_n) assert (m1_axi_arid==1'b0);
    wire m2_axi_arid;
    always @(posedge clk) if(rst_n) assert (m2_axi_arid==1'b0);
    wire m3_axi_arid;
    always @(posedge clk) if(rst_n) assert (m3_axi_arid==1'b0);
    wire m0_axi_arlock;
    always @(posedge clk) if(rst_n) assert (m0_axi_arlock==1'b0);
    wire m1_axi_arlock;
    always @(posedge clk) if(rst_n) assert (m1_axi_arlock==1'b0);
    wire m2_axi_arlock;
    always @(posedge clk) if(rst_n) assert (m2_axi_arlock==1'b0);
    wire m3_axi_arlock;
    always @(posedge clk) if(rst_n) assert (m3_axi_arlock==1'b0);
    wire [3:0] m0_axi_arcache;
    always @(posedge clk) if(rst_n) assert (m0_axi_arcache==4'b0011);
    wire [3:0] m1_axi_arcache;
    always @(posedge clk) if(rst_n) assert (m1_axi_arcache==4'b0011);
    wire [3:0] m2_axi_arcache;
    always @(posedge clk) if(rst_n) assert (m2_axi_arcache==4'b0011);
    wire [3:0] m3_axi_arcache;
    always @(posedge clk) if(rst_n) assert (m3_axi_arcache==4'b0011);
    wire [2:0] m0_axi_arprot;
    always @(posedge clk) if(rst_n) assert (m0_axi_arprot==3'b010);
    wire [2:0] m1_axi_arprot;
    always @(posedge clk) if(rst_n) assert (m1_axi_arprot==3'b010);
    wire [2:0] m2_axi_arprot;
    always @(posedge clk) if(rst_n) assert (m2_axi_arprot==3'b010);
    wire [2:0] m3_axi_arprot;
    always @(posedge clk) if(rst_n) assert (m3_axi_arprot==3'b010);
    wire [3:0] m0_axi_arqos;
    always @(posedge clk) if(rst_n) assert (m0_axi_arqos==4'b0);
    wire [3:0] m1_axi_arqos;
    always @(posedge clk) if(rst_n) assert (m1_axi_arqos==4'b0);
    wire [3:0] m2_axi_arqos;
    always @(posedge clk) if(rst_n) assert (m2_axi_arqos==4'b0);
    wire [3:0] m3_axi_arqos;
    always @(posedge clk) if(rst_n) assert (m3_axi_arqos==4'b0);
    bs_kv260 board(.resetn(rst_n),.s_awprot(3'b0),.s_arprot(3'b0),
        .m0_axi_araddr(m_araddr[0 +: 40]),
        .m1_axi_araddr(m_araddr[40 +: 40]),
        .m2_axi_araddr(m_araddr[80 +: 40]),
        .m3_axi_araddr(m_araddr[120 +: 40]),
        .m0_axi_arlen(m_arlen[0 +: 8]),
        .m1_axi_arlen(m_arlen[8 +: 8]),
        .m2_axi_arlen(m_arlen[16 +: 8]),
        .m3_axi_arlen(m_arlen[24 +: 8]),
        .m0_axi_arvalid(m_arvalid[0 +: 1]),
        .m1_axi_arvalid(m_arvalid[1 +: 1]),
        .m2_axi_arvalid(m_arvalid[2 +: 1]),
        .m3_axi_arvalid(m_arvalid[3 +: 1]),
        .m0_axi_arready(m_arready[0 +: 1]),
        .m1_axi_arready(m_arready[1 +: 1]),
        .m2_axi_arready(m_arready[2 +: 1]),
        .m3_axi_arready(m_arready[3 +: 1]),
        .m0_axi_arsize(m0_axi_arsize),
        .m1_axi_arsize(m1_axi_arsize),
        .m2_axi_arsize(m2_axi_arsize),
        .m3_axi_arsize(m3_axi_arsize),
        .m0_axi_arburst(m0_axi_arburst),
        .m1_axi_arburst(m1_axi_arburst),
        .m2_axi_arburst(m2_axi_arburst),
        .m3_axi_arburst(m3_axi_arburst),
        .m0_axi_arid(m0_axi_arid),
        .m1_axi_arid(m1_axi_arid),
        .m2_axi_arid(m2_axi_arid),
        .m3_axi_arid(m3_axi_arid),
        .m0_axi_arlock(m0_axi_arlock),
        .m1_axi_arlock(m1_axi_arlock),
        .m2_axi_arlock(m2_axi_arlock),
        .m3_axi_arlock(m3_axi_arlock),
        .m0_axi_arcache(m0_axi_arcache),
        .m1_axi_arcache(m1_axi_arcache),
        .m2_axi_arcache(m2_axi_arcache),
        .m3_axi_arcache(m3_axi_arcache),
        .m0_axi_arprot(m0_axi_arprot),
        .m1_axi_arprot(m1_axi_arprot),
        .m2_axi_arprot(m2_axi_arprot),
        .m3_axi_arprot(m3_axi_arprot),
        .m0_axi_arqos(m0_axi_arqos),
        .m1_axi_arqos(m1_axi_arqos),
        .m2_axi_arqos(m2_axi_arqos),
        .m3_axi_arqos(m3_axi_arqos),
        .m0_axi_rdata(m_rdata[0 +: 128]),
        .m1_axi_rdata(m_rdata[128 +: 128]),
        .m2_axi_rdata(m_rdata[256 +: 128]),
        .m3_axi_rdata(m_rdata[384 +: 128]),
        .m0_axi_rvalid(m_rvalid[0 +: 1]),
        .m1_axi_rvalid(m_rvalid[1 +: 1]),
        .m2_axi_rvalid(m_rvalid[2 +: 1]),
        .m3_axi_rvalid(m_rvalid[3 +: 1]),
        .m0_axi_rlast(m_rlast[0 +: 1]),
        .m1_axi_rlast(m_rlast[1 +: 1]),
        .m2_axi_rlast(m_rlast[2 +: 1]),
        .m3_axi_rlast(m_rlast[3 +: 1]),
        .m0_axi_rresp(m_rresp[0 +: 2]),
        .m1_axi_rresp(m_rresp[2 +: 2]),
        .m2_axi_rresp(m_rresp[4 +: 2]),
        .m3_axi_rresp(m_rresp[6 +: 2]),
        .m0_axi_rid(m_rid[0 +: 1]),
        .m1_axi_rid(m_rid[1 +: 1]),
        .m2_axi_rid(m_rid[2 +: 1]),
        .m3_axi_rid(m_rid[3 +: 1]),
        .m0_axi_rready(m_rready[0 +: 1]),
        .m1_axi_rready(m_rready[1 +: 1]),
        .m2_axi_rready(m_rready[2 +: 1]),
        .m3_axi_rready(m_rready[3 +: 1]), .*);
endmodule
