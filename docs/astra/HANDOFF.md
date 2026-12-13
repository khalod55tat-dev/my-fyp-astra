# KV260 implementation handoff

**14 December 2026 • Initial checkpoint**
Main development line is my-fyp-astra. Baseline branch baseline-98eb840 preserves the original commit. Continue with the newest independent checkpoint. Review changes before integrating them. Keep the original project untouched.

## Ready for an experiment

Start with four slices, OUT=16, one ordered ID per port, zero gap merging and the layer-0 QKV pair. Keep the optional ZERO_ELIDE experiment separate. The current matrix path ends at integer results. An independent row address source exists. The VU, head tracker, PCPI, physical memory integration, full software driver and board measurements are open.

1. Run the [regressions](ENGINE.md) and retain both numerical references. The synthetic positive and negative extremes use a known constant coefficient. The maximum plan spans 4,128 words, two tiles, 16,640 read requests and 4,259,840 accepted bytes. Failed or incomplete jobs are excluded and reported separately.
2. Install KV260 board files in Vivado and resolve the exact part with get_parts. From the root run the following commands, substituting the installed part name if needed.

```bash
vivado -mode batch -source scripts/astra_ooc.tcl -tclargs bs_lanes xck26-sfvc784-2LV-c
vivado -mode batch -source scripts/astra_ooc.tcl -tclargs bs_matrix xck26-sfvc784-2LV-c
```

The script requests a 4 ns out-of-context clock, writes utilization and timing reports and a routed checkpoint. It was syntax-checked only. Treat unclocked paths, negative setup or hold slack, unconstrained interfaces and route failures as open issues. Add system timing constraints and verify the PS clock, reset synchronization and any CDC paths in the actual block design.

3. Build a minimal shell with a descriptor register bank, the activation BRAM, an output buffer, interrupt or completion polling, a timeout and an AXI protocol checker. Reserve valid PS DDR ranges. Write the exact little-endian image and maintain CPU cache coherency. Use device addresses from the runtime. Never program the synthetic testbench relocation as a board address.
4. Bring up a single port using a traffic generator. Compare HP0 alone, HP0+HP3, HP1+HP2 and all four. Hold frequency and burst distribution fixed. Check outstanding depth 4, 8 and 16. The current reducer is four-way. For fewer physical ports use an explicit interconnect and keep four logical slices. HP1 and HP2 share a PS path.
5. Capture accepted AR transactions, R beats, RRESP, last, command boundaries and y handshakes. Compare every result against its golden matrix. Record mapped clock and post-route WNS/TNS, logic LUTs, distributed RAM, FF, BRAM, URAM and DSP. Check that the Plan RAM maps to block memory.
6. Run at least 30 repeated windows per configuration, alternating their order after warmup. Match inputs, rail, fan, clock and idle method. Use the same time boundaries for energy and completed calls. Capture one run per CSV row. Record instrument, rail and sampling rate alongside the CSV.

```text
cycles,clock_hz,bytes,useful_bytes,matrices,seconds,joules,idle_w
```

Use `python3 scripts/astra_measure.py observations.csv`. Counts are totals per window. It computes the median and nearest-rank p95 of window means, plus AXI and useful GB/s over elapsed wall time. To estimate per-matrix p95 use one row per matrix or individual latency samples. Compute gross mJ/matrix as 1,000 × total J / completed matrices and incremental mJ/matrix after subtracting idle W × elapsed s. Negative values flag measurement noise or inconsistency. Do not label a single rail as whole-board power. Report mJ/token only for a complete measured token path.

## Priorities for the 14 follow-up sessions

| Date in Malaysia | 08:00 | 20:00 |
|---|---|---|
| 15 Dec | Reproduce the new checkpoint and inspect regressions | Stress back-to-back commands, invalid budgets and reset recovery |
| 16 Dec | Expand zero-activation measurements on unseen prompts | Study plan fragmentation and exact-boundary selection |
| 17 Dec | Test more seeds and shared DDR contention | Compare prefetch and outstanding-depth changes with equal inputs |
| 18 Dec | Complete winner response handling and unpacking | Verify top-K stalls and row order with a consumer |
| 19 Dec | Implement register snapshots and shell control | Verify AXI errors, watchdog behavior and descriptor mapping |
| 20 Dec | Review synthesis, critical paths and capacity | Prepare paired board vectors and energy capture checks |
| 21 Dec | Freeze the reproducible release candidate | Consolidate evidence, open risks and hardware instructions |

Use this order as a guide. Prioritize correctness hazards discovered during testing. Keep measured results, simulation, estimates and proposed changes separate.
