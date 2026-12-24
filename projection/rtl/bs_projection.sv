`timescale 1ns/1ps
// One clock, one command. A fatal fault requires external fabric isolation and
// coordinated reset. No software clear can recycle outstanding transactions.
module bs_projection(
    input wire clk, rst_n, output wire irq, isolate,
    input wire [16:0] s_awaddr, input wire s_awvalid, output wire s_awready,
    input wire [31:0] s_wdata, input wire [3:0] s_wstrb, input wire s_wvalid, output wire s_wready,
    output logic [1:0] s_bresp, output logic s_bvalid, input wire s_bready,
    input wire [16:0] s_araddr, input wire s_arvalid, output wire s_arready,
    output logic [31:0] s_rdata, output logic [1:0] s_rresp, output logic s_rvalid, input wire s_rready,
    output wire [3:0] m_arvalid, input wire [3:0] m_arready,
    output wire [159:0] m_araddr, output wire [31:0] m_arlen,
    input wire [3:0] m_rvalid, output wire [3:0] m_rready, input wire [511:0] m_rdata,
    input wire [3:0] m_rlast, input wire [7:0] m_rresp, input wire [3:0] m_rid,
    input wire store_ready
);
    typedef enum logic [3:0] {IDLE,CHECK,CFG,LAUNCH,EXEC,SNAP,VERIFY,HELD,QUARANTINE} phase_t;
    phase_t phase;
    wire active=phase!=IDLE && phase!=HELD && phase!=QUARANTINE;
    assign isolate=phase==QUARANTINE;
    assign irq=phase==HELD || isolate;
    logic [2:0] fault;
    // No HP response is legal while the host owns the scratchpad. Prevent
    // success on the fault edge, including the RAM response pipeline stage.
    // Once AXI-Lite RVALID/BVALID is visible its payload remains irrevocable.
    wire stray_r=phase!=EXEC && (|m_rvalid);
    wire good=phase==HELD && fault==0 && !stray_r;
    logic [31:0] seq, completed, base, span, timeout_cycles, ticks;
    logic [255:0] descriptor;
    wire [2:0] validation;
    bs_validate validate(.desc(descriptor),.window_base(base),.window_bytes(span),.timeout_cycles,.failure(validation));
    wire [2:0] tiles=descriptor[50:48];
    logic [63:0] counters[0:11];
    logic [3:0] selector;
    logic [31:0] peaks, stores, ars, beats;
    logic [1:0] jobs;
    logic seen_busy, seen_irq;

    // Capture AW and W independently. Commit once, and serialize the synchronous
    // RAM read with that commit. A pending read cannot be overtaken by START.
    logic have_aw,have_w,read_ram;
    // No queued acknowledgements. Each half of an ACK must transfer
    // while this completion is already visible. Commit can lag either
    // acceptance by many cycles. Check the live phase for quarantine too.
    logic aw_saw_done,w_saw_done;
    logic [16:0] aw;
    logic [31:0] wd;
    logic [3:0] strb;
    assign s_awready=rst_n && !have_aw && !s_bvalid;
    assign s_wready=rst_n && !have_w && !s_bvalid;
    wire commit=have_aw && have_w && !read_ram;
    assign s_arready=rst_n && !s_rvalid && !read_ram && !commit;
    wire read=s_arvalid && s_arready;
    wire [31:0] mask={{8{strb[3]}},{8{strb[2]}},{8{strb[1]}},{8{strb[0]}}};
    wire [31:0] payload=wd & mask;
    wire start=commit && !stray_r && aw==0 && payload==1 && phase==IDLE;
    wire ack=commit && !stray_r && aw==0 && payload==2 && phase==HELD &&
             aw_saw_done && w_saw_done;
    wire wr_desc=aw>=17'h10000 && aw<17'h10020;
    wire wr_x=aw>=17'h11000 && aw<17'h12000;
    wire wr_cfg=aw==8 || aw==16 || aw==20 || aw==24;
    wire editable=!stray_r && phase==IDLE && aw[1:0]==0 && (wr_cfg || wr_desc || wr_x);
    wire write_ok=editable || start || ack;
    wire [7:0] offset=s_araddr[7:0];
    wire [31:0] y_limit=32'h14000+{16'd0,tiles,13'd0};
    wire rd_x=s_araddr>=17'h11000 && s_araddr<17'h12000 && phase==IDLE;
    wire rd_y=s_araddr>=17'h14000 && {15'd0,s_araddr}<y_limit && good;
    wire rd_mem=read && (rd_x || rd_y) && s_araddr[1:0]==0;
    wire [31:0] ram_data;
    wire [3:0] ci=(offset[6:3]-4'd4);
    always_ff @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin
            aw_saw_done<=0; w_saw_done<=0;
            have_aw<=0; have_w<=0; read_ram<=0; s_bvalid<=0; s_rvalid<=0;
            s_bresp<=0; s_rresp<=0; s_rdata<=0; aw<=0; wd<=0; strb<=0;
            seq<=0; base<=0; span<=0; timeout_cycles<=0; descriptor<=0;
        end else begin
            if(s_awready && s_awvalid) begin
                have_aw<=1; aw<=s_awaddr; aw_saw_done<=phase==HELD;
            end
            if(s_wready && s_wvalid) begin
                have_w<=1; wd<=s_wdata; strb<=s_wstrb; w_saw_done<=phase==HELD;
            end
            if(s_bready && s_bvalid) s_bvalid<=0;
            if(commit) begin
                have_aw<=0; have_w<=0; s_bvalid<=1; s_bresp<=write_ok ? 0 : 2;
                if(editable) begin
                    if(wr_desc) descriptor[32*aw[4:2]+:32]<=(descriptor[32*aw[4:2]+:32]&~mask)|payload;
                    case(aw)
                        8: seq<=(seq&~mask)|payload;
                        16: base<=(base&~mask)|payload;
                        20: span<=(span&~mask)|payload;
                        24: timeout_cycles<=(timeout_cycles&~mask)|payload;
                        default: ;
                    endcase
                end
            end
            if(s_rvalid && s_rready) s_rvalid<=0;
            read_ram<=rd_mem;
            if(read_ram) begin
                s_rdata<=(stray_r || isolate) ? 32'd0 : ram_data;
                s_rresp<=(stray_r || isolate) ? 2'd2 : 2'd0;
                s_rvalid<=1;
            end
            if(read) begin
                s_rvalid<=!rd_mem; s_rresp<=0; s_rdata<=0;
                if(s_araddr[1:0]!=0) s_rresp<=2;
                else if(s_araddr>=17'h10000 && s_araddr<17'h10020 && phase==IDLE)
                    s_rdata<=descriptor[32*s_araddr[4:2]+:32];
                else if(!rd_mem) begin
                    if(s_araddr>=17'h88) s_rresp<=2;
                    else case(offset)
                        4: s_rdata<=stray_r ? 32'd22 : {27'd0,isolate,good,(fault!=0),irq,active};
                        8: s_rdata<=seq;
                        12: s_rdata<=completed;
                        16: s_rdata<=base;
                        20: s_rdata<=span;
                        24: s_rdata<=timeout_cycles;
                        28: s_rdata<=(stray_r && fault==0) ? 32'd4 : {29'd0,fault};
                        128: s_rdata<=irq ? peaks : 0;
                        132: s_rdata<=irq ? stores : 0;
                        default: if(offset>=32 && offset<128)
                            s_rdata<=irq ? (offset[2] ? counters[ci][63:32] : counters[ci][31:0]) : 0;
                            else s_rresp<=2;
                    endcase
                end
            end
        end
    end
    wire executing=phase==EXEC;
    wire core_busy, core_done, core_irq, core_err, sk_we, v_valid;
    wire [63:0] stat;
    wire sa_re, sb_we;
    wire [15:0] sa_addr, sb_addr;
    wire [143:0] sb_wdata;
    logic desc_q;
    logic [31:0] desc_data;
    always_ff @(posedge clk) begin
        desc_q<=sa_re && sa_addr<8;
        if(sa_re) desc_data<=descriptor[32*sa_addr[2:0]+:32];
    end
    wire [31:0] sa_rdata=desc_q ? desc_data : ram_data;
    wire sb_ready=executing && store_ready;
    wire sb_fire=sb_we && sb_ready;
    // The reducer emits 256 ordered beats per tile. This check also forbids
    // aliases, duplicate rows, bank collisions and writes past the active tile.
    wire [15:0] expected=16'd2048+{3'd0,stores[10:4],2'd0,stores[3:0]};
    wire [31:0] target={21'd0,tiles,8'd0};
    wire bad_store=sb_we && (sb_addr!=expected || stores>=target);
    wire bad_load=sa_re && !(sa_addr<8 ||
        (sa_addr>=1024 && sa_addr<16'd1024+{2'b0,descriptor[47:34]}));
    wire publish_store=sb_fire && !bad_store && fault==0;
    bs_scratch scratch(.clk,.re(rd_mem || (executing && sa_re && sa_addr>=1024 && !bad_load)),
        .ra(executing ? sa_addr[13:0] : s_araddr[15:2]),.rd(ram_data),
        .wa(aw[15:2]),.strobes((commit && editable && wr_x) ? strb : 4'd0),.wd,
        .y_fire(publish_store),.ya(sb_addr),.yd(sb_wdata));

    wire [3:0] ar_v, r_r;
    logic [3:0] ar_held;
    // Freeze new issue on quarantine. Preserve any address already offered
    // through its handshake. The external isolator owns read recovery.
    // Reject a malformed internal offer BEFORE it can handshake at HP.
    // The immutable window and a stable AR payload keep this qualification
    // invariant across stalls. A previously offered transfer must finish.
    wire [3:0] illegal_ar;
    wire [3:0] permit=({4{executing}} & ~illegal_ar) | ar_held;
    assign m_arvalid=ar_v & permit;
    assign m_rready=r_r & {4{executing}};
    wire [3:0] af=m_arvalid & m_arready, rf=m_rvalid & m_rready;
    bs_core #(.S(4),.OUT(16),.AW(40),.ORD(1),.PF(0),.TOPK(0),.FAULT(0),.FAULT_CTL(0)) core(
        .clk,.rst_n,.cmd_cfg(phase==CFG),.cmd_addr(16'd0),.cmd_run(phase==LAUNCH),
        .busy(core_busy),.job_done(core_done),.irq(core_irq),.err(core_err),
        .stat_sel(selector),.stat_data(stat),.sa_re,.sa_addr,.sa_rdata,
        .sb_we,.sb_addr,.sb_wdata,.sb_ready,.sk_we,.sk_addr(),.sk_wdata(),
        .g_seed('0),.g_seed_load(1'b0),.g_tok('0),.g_scale('0),.g_sh('0),.g_rk_ok(),
        .arvalid(ar_v),.arready(m_arready & permit),.araddr(m_araddr),.arlen(m_arlen),
        .rvalid(m_rvalid & {4{executing}}),.rready(r_r),.rdata(m_rdata),.rlast(m_rlast),.rresp(m_rresp),
        .v_valid,.v_ready(1'b0),.v_data());

    logic [4:0] pending[0:3];
    logic [3:0] index_r[0:3];
    wire [3:0] protocol, response, outstanding;
    for(genvar p=0;p<4;p++) begin: monitor
        wire retire=rf[p] && m_rlast[p];
        wire [4:0] next_count=pending[p]+{4'b0,af[p]}-{4'b0,retire};
        wire [39:0] addr=m_araddr[40*p+:40];
        assign outstanding[p]=pending[p]!=0;
        wire [40:0] burst_end={1'b0,addr}+41'd256;
        wire [40:0] window_end={9'd0,base}+{9'd0,span};
        assign illegal_ar[p]=addr[7:0]!=0 || m_arlen[8*p+:8]!=15 ||
                             addr<{8'd0,base} || burst_end>window_end;
        assign protocol[p]=(m_rvalid[p] && (!executing || !outstanding[p] || m_rid[p] ||
                              (m_rlast[p]!=(index_r[p]==15)))) ||
                           (executing && ar_v[p] && illegal_ar[p]) ||
                           (af[p] && pending[p]==16 && !retire);
        assign response[p]=rf[p] && m_rresp[2*p+:2]!=0;
        always_ff @(posedge clk or negedge rst_n) begin
            if(!rst_n) begin
                pending[p]<=0; index_r[p]<=0; peaks[8*p+:8]<=0;
            end else if(start) begin
                pending[p]<=0; index_r[p]<=0; peaks[8*p+:8]<=0;
            end else if(executing) begin
                pending[p]<=next_count;
                if(rf[p]) index_r[p]<=index_r[p]+1'b1;
                if({3'b0,next_count}>peaks[8*p+:8]) peaks[8*p+:8]<={3'b0,next_count};
            end
        end
    end
    function automatic [31:0] count4(input [3:0] v);
        count4={31'd0,v[0]}+{31'd0,v[1]}+{31'd0,v[2]}+{31'd0,v[3]};
    endfunction
    wire quiet=!(|outstanding) && !(|m_arvalid) && !sb_we && !core_busy;
    wire expired=executing && ticks==timeout_cycles-32'd1 && !(seen_busy && quiet);
    wire broken=(|protocol) || (executing && (sk_we || v_valid || bad_load));
    wire mismatch=jobs!=1 || !seen_irq || stores!=target || core_err ||
        counters[2]!={32'd0,beats} || counters[3]!={32'd0,beats} ||
        counters[5]!={32'd0,ars} || counters[11]!=1 || beats!=(ars<<4);
    always_ff @(posedge clk or negedge rst_n) begin
        if(!rst_n) begin
            phase<=IDLE; fault<=0; completed<=0; selector<=0; ticks<=0; jobs<=0;
            seen_busy<=0; seen_irq<=0; ars<=0; beats<=0; stores<=0; ar_held<=0;
            for(int i=0;i<12;i++) counters[i]<=0;
        end else begin
            ar_held<=m_arvalid & ~m_arready;
            if(broken && !isolate) begin
                phase<=QUARANTINE;
                if(fault==0) fault<=4;
            end else case(phase)
                IDLE: if(start) begin
                    completed<=seq; phase<=CHECK; fault<=0; ticks<=0; selector<=0;
                    seen_busy<=0; seen_irq<=0; jobs<=0; stores<=0; ars<=0; beats<=0;
                    for(int i=0;i<12;i++) counters[i]<=0;
                end
                CHECK: if(validation!=0) begin fault<=validation; phase<=HELD; end
                       else phase<=CFG;
                CFG: phase<=LAUNCH;
                LAUNCH: phase<=EXEC;
                EXEC: begin
                    ticks<=ticks+1;
                    if(core_busy) seen_busy<=1;
                    if(core_done && jobs!=3) jobs<=jobs+1'b1;
                    if(core_irq) seen_irq<=1;
                    ars<=ars+count4(af); beats<=beats+count4(rf);
                    if(publish_store) stores<=stores+1;
                    if(fault==0) begin
                        if(|response) fault<=3;
                        else if(expired) fault<=5;
                        else if(bad_store || core_err) fault<=6;
                    end
                    if(expired) phase<=QUARANTINE;
                    else if(seen_busy && quiet) phase<=SNAP;
                end
                SNAP: begin
                    counters[selector]<=stat;
                    if(selector==11) phase<=VERIFY;
                    else selector<=selector+1'b1;
                end
                VERIFY: begin
                    if(fault==0 && mismatch) fault<=6;
                    phase<=HELD;
                end
                HELD: if(ack) begin phase<=IDLE; fault<=0; end
                QUARANTINE: phase<=QUARANTINE;
                default: begin phase<=QUARANTINE; fault<=4; end
            endcase
        end
    end
`ifdef BS_ASSERT
    default clocking cb @(posedge clk); endclocking
    default disable iff (!rst_n);
    assert property (s_awready && s_awvalid |=> have_aw &&
                     aw==$past(s_awaddr) && aw_saw_done==$past(phase==HELD));
    assert property (s_wready && s_wvalid |=> have_w &&
                     {strb,wd}==$past({s_wstrb,s_wdata}) && w_saw_done==$past(phase==HELD));
    assert property (have_aw && !commit |=> have_aw && $stable({aw,aw_saw_done}));
    assert property (have_w && !commit |=> have_w && $stable({wd,strb,w_saw_done}));
    assert property (commit |=> s_bvalid && !have_aw && !have_w);
    assert property (commit && aw==0 && payload==2 && !(aw_saw_done && w_saw_done)
                     |=> s_bvalid && s_bresp==2);
    assert property (read_ram |-> !commit && !executing);
    assert property (rd_mem |-> !executing && !publish_store);
    assert property (commit && editable && wr_x |-> !publish_store && !rd_mem && phase==IDLE);
    assert property (s_bvalid && !s_bready |=> s_bvalid && $stable(s_bresp));
    assert property (s_rvalid && !s_rready |=> s_rvalid && $stable({s_rdata,s_rresp}));
    assert property (sb_we && !sb_ready && executing |=> !executing || core_err ||
                    (sb_we && $stable({sb_addr,sb_wdata})));
    assert property (publish_store |-> sb_addr[5:4]==0 && sb_addr>=2048 &&
                    {1'b0,sb_addr}+17'd48<17'd2048+{4'd0,tiles,10'd0});
    assert property (executing |-> !sk_we && !v_valid);
    assert property (good |-> quiet && !mismatch);
    assert property (isolate |=> isolate);
    assert property (stray_r |=> isolate);
    assert property (stray_r && commit |=> s_bvalid && s_bresp==2);
    assert property (stray_r && read_ram |=> s_rvalid && s_rresp==2 && s_rdata==0);
    assert property (stray_r && read && s_araddr>=17'h14000 |=>
                     s_rvalid && s_rresp==2 && s_rdata==0);
    assert property (phase==CFG |=> phase==LAUNCH || isolate);
    assert property (phase==LAUNCH |=> executing || isolate);
    assert property (phase==CHECK && validation!=0 |=> phase==HELD || isolate);
    assert property (active || irq |=> $stable({descriptor,base,span,seq,timeout_cycles}));
    assert property (fault!=0 && !ack |=> $stable(fault));
    assert property (phase==HELD && !ack |=> irq && $stable({stores,peaks,completed}));
    assert property (!executing && !isolate |-> !(|m_arvalid) && !publish_store);
    assert property (executing |-> ticks<timeout_cycles);
    for(genvar j=0;j<4;j++) begin: checks
        assert property (m_arvalid[j] |-> !illegal_ar[j]);
        assert property (m_arvalid[j] && !m_arready[j] |=> m_arvalid[j] &&
                        $stable({m_araddr[j*40+:40],m_arlen[j*8+:8]}));
    end
`endif
endmodule
