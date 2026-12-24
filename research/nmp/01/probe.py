from pathlib import Path
import sys,os
import ramulator
trace=Path(sys.argv[1])
frontend=ramulator.frontend.LoadStoreTrace(clock_ratio=1,path=str(trace))
ddr4=ramulator.dram.DDR4(org_preset='DDR4_4Gb_x8',timing_preset='DDR4_2400R',rank=1)
ctrl=ramulator.controller.GenericDDR(dram=ddr4,scheduler=ramulator.scheduler.FRFCFS(),refresh_manager=ramulator.refresh_manager.AllBank(),row_policy=ramulator.row_policy.Open(),addr_mapper=getattr(ramulator.addr_mapper,sys.argv[2])())
mem=ramulator.memory_system.GenericDRAM(clock_ratio=1,controllers=[ctrl],channel_mapper=ramulator.channel_mapper.CacheLineInterleave())
sim=ramulator.Simulation(frontend,mem)
sim.run()
stats=sim.stats['memory_system']['controller']
print(trace,sys.argv[2],{k:stats[k] for k in ['cycles','num_read_reqs','row_hits','row_misses','row_conflicts','avg_read_latency','read_queue_len_avg','num_write_reqs']})
assert stats['num_read_reqs']==len(trace.read_text().splitlines())
