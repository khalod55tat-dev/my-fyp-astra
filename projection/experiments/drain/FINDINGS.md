# BitSieve A3.1 | 21 December 2026 | Projection RTL

**Keep 24-bit arithmetic in the sprint. First build experiment: change only the drain selector in bs_lanes.** Explicitly select one of 16 constant slices instead of calculating a variable bit offset. In one isolated slice this cut pre-LUT muxes from 12,119 to 8,831 (27.1%). All 60 paired simulations matched, including stalls. No cycle gain or measured clock improvement. A second, independent opportunity is fixed bank steering in the projection shell.

## Ranked decisions

|Rank|Decision|Target and evidence|Gate|
|---|---|---|---|
|1|Test later, first A/B|idx24.patch at bs_lanes.sv:197. Same widths, ports, group order and registers. Eliminates a variable stride from the drain read.|Prefer only if routed utilization or slack improves without a timing, throughput or energy regression.|
|2|Adopt as a verification property. Test RTL later|test/banks.sv with DIRECT=1, FAST=1. Fixed projection layout permits one index and lane k to bank k. SAT proved equivalence of guarded writes.|Recheck actual shell, including tile bounds and host arbitration. Do not specialize the general SoC.|
|3|Test later if distributed RAM is limiting|indexed.patch combines explicit selection with local 22-bit storage. Saves 16 RAM32M16 per isolated slice in this flow. Requires review of the specified 24-bit internal width.|Keep 24 as the contract baseline. Require legal-stream proof, full regression and post-route benefit.|
|4|Reject as standalone edits|lanes.patch narrows alone but increases muxes by 2,540. A 21-bit negative control corrupts row 0.|Retain both as controls. Reject a transparent swap of accm for synchronous SRAM.|

See BUILD.md and VERIFY.md for separate session handoffs. No upstream or sprint files changed. All diffs apply independently to the same original. No alternate ASIC datapath.

## Evidence and scope

No S01–S06 ZIP, HANDOFF.md or earlier BitSieve optimization archive surfaced in saved files. Used the final kit contract, bench, synthetic tests and OOC script. Fetched Run 31 read-only through GitHub. All 12 core sources and the Python golden model matched the kit SHA-256 values in pinned.sha256. Reviewed the run log and rtl/README.md. Run 31's separate head refinement numbers do not describe this projection build.

bs_core S=4, AW=40, OUT=16 per port, ORD=1, PF=0, TOPK=0, FAULT=FAULT_CTL=0. Only the local accumulator AW changes in the two 22-bit arms. One command per process. M0 S2.5, M1 N3.0/N4.0, M3 D4 stay separate. Synthetic 15 cases × seeds 1,2,3,7 × 4 designs = 240 passing RTL runs. Each design checked 131,072 rows. Twenty baseline rows of the CSV match all shared fields of the kit's synthetic OUT=16 results. No new real-weight or board replay. The optional cap is a separate established workload, never credited to these patches.

|Per design, all 60 runs|Baseline|idx24|narrow|indexed|
|---|---:|---:|---:|---:|
|Core cycles|2,773,482|2,773,482|2,773,482|2,773,482|
|256-byte bursts|459,968|459,968|459,968|459,968|
|R payload bytes|117,751,808|117,751,808|117,751,808|117,751,808|
|AR valid without ready, port-cycles|319,154|319,154|319,154|319,154|
|R valid without ready, port-cycles|9,209|9,209|9,209|9,209|
|Pending without R valid, port-cycles|3,254,568|3,254,568|3,254,568|3,254,568|
|Stalled output cycles|12,327|12,327|12,327|12,327|
|Lane stalls, stat7|11,101|11,101|11,101|11,101|

All four CSV files match byte for byte. Aggregate 42.456 golden-requested bytes/cycle including scales and 47.259 outputs/1,000 cycles. This test mixture includes stress and zero work. It is neither a model average nor a count of nonzero products. Port-cycles overlap. Do not add these counters to reconstruct latency.

|Case / seed|Cycles in every arm|Bytes|B/cycle|AR wait|R wait|Sink wait|
|---|---:|---:|---:|---:|---:|---:|
|Six-tile N3.0 / 2|48,704|2,408,448|49.45|3,907|0|0|
|Six-tile N3.0 / 7|77,558|2,408,448|31.05|14,090|0|2,320|
|few_cap / 2|3,851|65,536|17.02|95|2,338|0|
|zero_cap / 2|2,382|0|0|0|0|0|

The six-tile case spends 38,219 port-cycles pending without data at seed 2. In few_cap, stat7 reaches 2,734 with just 256 bursts. Preserve both for issue/return analysis. A deeper queue cannot by itself remove the group-end drain interlock.

## Structural experiment

YoWASP Yosys 0.72, synth_xilinx xcup, isolated bs_lanes with the test write port present. Stopped before LUT mapping, then opt_clean, stat and check. ABC exited without final statistics in the full-flow attempt, so all arms use the same explicit stage cutoff. These are intermediate cells, not placed resources. CARRY4 is a mapper representation, not a KV260 physical carry count. Logs in evidence/*.pre.

|Arm|Local bits|Generic 2:1 mux|RAM32M16|RAMB18E2|DSP48E2|FDCE + FDRE|CARRY4|
|---|---:|---:|---:|---:|---:|---:|---:|
|base|24|12,119|236|12|4|599|867|
|idx24|24|8,831|236|12|4|599|863|
|narrow|22|14,659|220|12|4|583|869|
|indexed|22|8,455|220|12|4|583|863|

The variable part-select AW*(16*gk)+AW*m produces shift logic sensitive to the stride. The explicit array makes the 16 choices visible. Changing the selector alone explains most of the combined mux reduction. A downstream optimizer may erase the difference. The 22-bit storage delta is exactly 32×64×2 = 4,096 logical bits/slice, 16,384 across four. Mapping and packing can change after flattening.

**Arithmetic.** For a valid 128-column group, each partial base magnitude is at most 7 and any residual prefix has magnitude at most 8 (R0 contributes 0, 4, −8 or −4 and R1 adds 0…3). Thus every prefix is bounded by 128×128×(16×7+8) = 1,966,080 < 2²¹. Signed 22 bits suffice under the no-duplicate plane contract. The unsigned scale is zero-extended before signed multiplication. The product bound is 501,350,400, stored in 31 bits in the experimental arm, sign-extended to 36. The final bound is 16,043,212,800. No changes to rounding, tiers, order, quantization or row representation. The all-high stress descriptor is a verification-only M1 budget. Its alternating rows use x=−128, (t,r)=(−7,−8) or (7,7), s=255. It exposes the 21-bit overflow.

**Activity proxy.** Across 7,227,648 repeated physical accm word writes, the baseline monitor counted 1,154,760,302 changed data bits. Removing the two redundant high bits would remove 10,393,220 transitions (0.90%). First writes to each slot were excluded. The 8.33% storage reduction does not imply a similar energy gain. No address, clock, routing, glitch, DSP or DDR energy is included. See activity.csv and test/activity.py.

## Scratchpad proof

bs_reduce forms {block,00,m}, bs_core adds 1024×tile and y_dst=2048. For valid starts a[5:4]=0. Adding 16k sets only these two bits, so q[5:4]=k and all four indices equal {a[12:6],a[3:0]}. The maximum start is 8143, last row 8191. The equivalent window guard checks high bits zero, at least one of bits 12:11 set and bits 5:4 clear. The reference uses a 17-bit a+48. The SAT miter covers every 16-bit input address, data, valid and ready combination in two-state logic. It compares bad and we unconditionally and indices and signed 64-bit data on writes. It proves the fixed window only. It cannot catch a wrapped upstream sum or enforce a shorter descriptor.

|Standalone steering, generic synth -noabc|Cells|Longest topological path|
|---|---:|---:|
|Dynamic bank selection adapted from bs_soc plus wide guard|905|22|
|Fixed banks, same guard|94|22|
|Fixed banks, equivalent bit guard|11|7|

The long path in the first two ends at write enable. No memory, host mux, physical delays or shell controller included. These are not whole-shell savings. The original bs_soc has broader duties and lacks this added guard. Keep full-width validation before slicing and assert the wide reference in verification.

## Prior evidence and external sources

Run 14, research/nmp/14/REPORT.md, placed the modeled N4.0 crossover between 6.982 and 7.680 GB/s. Foreground DDR traffic remained 620,020,736 B despite lower host-link traffic. Early packing saved 0.358 ms but could overflow under a 40-tick block. Preserve whole-output staging and distinguish useful AXI payload from host movement. These B3 token results include other kernels and cannot predict A3.1 projection speedup.

- [Hummingbird, ICCAD 2025, IEEE Xplore abstract](https://ieeexplore.ieee.org/document/11241002/) reports embedded KV260 and ZCU104 inference with offloading. Its LLaMA3-8B model bandwidth metric motivates accounting across boundaries. Do not compare it to the four-port synthetic B/cycle here.
- [XtraMAC, 7 May 2026](https://arxiv.org/abs/2605.06052) shares mixed-format arithmetic through integer mantissa products and DSP packing on U55c. Our fixed integer drain retained four DSPs per slice in all arms. No format switch or vendor primitive is justified.
- [A2Q, 2023](https://arxiv.org/abs/2308.13504) constrains weights during training for overflow avoidance. Here the existing code ranges provide the bound without retraining or changing weights.
- [AMD UG901 RAM coding table](https://docs.amd.com/api/khub/documents/bL2Ru8vOVyVmhcvVCB6G5g/content#page=103) distinguishes asynchronous distributed reads from synchronous block RAM reads. [UG901 2026.2 inference capabilities](https://docs.amd.com/r/en-US/ug901-vivado-synthesis/Inference-Capabilities) discusses UltraRAM clock and collision restrictions. Do not assume the same read-during-write behavior across memory types.
- [ORRAM, 14 July 2026](https://arxiv.org/abs/2607.12244) describes the physical cost of inferred register arrays and a standard-cell alternative with configurable ports. Its OpenROAD experiments do not establish Synopsys area or timing. Require real macro views and a port audit first.
