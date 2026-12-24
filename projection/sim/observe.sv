`timescale 1ns/1ps
// Test-only. Tap the RAM write interface and the core selector bus in both tops.
module bs_observe(input wire clk, rst_n, fire, sampling, executing,
    input wire [15:0] addr, input wire [143:0] data,
    input wire [3:0] selector, input wire [63:0] stat);
    import "DPI-C" function void observe_store(input int address, input longint value);
    import "DPI-C" function void observe_stat(input int index, input longint value);
    import "DPI-C" function void observe_exec();
    always @(posedge clk) if(rst_n) begin
        if(executing) observe_exec();
        if(sampling) observe_stat(int'(selector),longint'(stat));
        if(fire) for(int k=0;k<4;k++)
            observe_store(int'(addr)+16*k,longint'($signed(data[36*k+:36])));
    end
endmodule
bind bs_projection bs_observe tap(.clk,.rst_n,.fire(scratch.y_fire),
    .addr(scratch.ya),.data(scratch.yd),.sampling(phase==SNAP),.selector,.stat,.executing);

// Independent event scoreboard. Observe module boundaries rather than
// controller state encodings, internal count registers or delayed popcounts.
module bs_events(
    input wire clk,rst_n,cfg,busy,launch,plan_write,finished,done,sample,
    input wire [3:0] idle,rv,rf,af,blocked,sel,
    input wire [63:0] value
);
    logic running,front;
    longint unsigned cycles,front_cycles,beats,bursts,dram,scale,idles,jobs;
    always @(posedge clk) begin
        if(!rst_n || cfg) begin
            running<=0; front<=0;
            cycles<=0; front_cycles<=0; beats<=0; bursts<=0;
            dram<=0; scale<=0; idles<=0; jobs<=0;
        end else begin
            if(busy) cycles<=cycles+1;
            if(done) jobs<=jobs+1;
            if(launch) begin running<=1; front<=1; end
            if(plan_write || done) front<=0;
            if(running && finished) running<=0;
            if(launch || (front && !done)) front_cycles<=front_cycles+1;
            if(launch || running) begin
                dram<=dram+64'($countones(~idle & ~rv));
                idles<=idles+64'($countones(idle));
            end
            if(!launch) scale<=scale+64'($countones(blocked));
            beats<=beats+64'($countones(rf));
            bursts<=bursts+64'($countones(af));
            if(sample) begin
                case(sel)
                    0: assert(value==cycles);
                    1: assert(value==front_cycles) else $fatal(1,"front %d vs %d",value,front_cycles);
                    2,3: assert(value==beats);
                    4,9,10: assert(value==0);
                    5: assert(value==bursts);
                    6: assert(value==dram) else $fatal(1,"dram %d vs %d",value,dram);
                    7: assert(value==scale) else $fatal(1,"scale %d vs %d",value,scale);
                    8: assert(value==idles);
                    11: assert(value==jobs && jobs==1);
                    default: $fatal(1,"unexpected selector");
                endcase
            end
        end
    end
endmodule
bind bs_projection bs_events events(.clk,.rst_n,.cfg(phase==CFG),.busy(core_busy),
    .launch(core.start),.plan_write(core.p_valid && core.p_ready),
    .finished(core.eng_done && !core.fe_busy && !core.pl_busy),
    .done(core_done),.sample(phase==SNAP),.idle(core.s_idle),
    .rv(m_rvalid),.rf,.af,.blocked(core.u_eng.o_valid & ~core.u_eng.o_ready),
    .sel(selector),.value(core.stat_data));
