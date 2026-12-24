# BitSieve A3.1 projection • 23 December 2026

**Route the shared adder first.** One exact expression replaces two plane-dependent additions in bs_lanes. The isolated slice used 44.3% fewer intermediate CARRY4 cells. A second candidate adds bank read enables and masks invalid reduction inputs. In the always-ready KV260 wrapper simulation, sampled transitions at the 144-bit sum fell **59.7%**. Both outcomes are pre-implementation evidence. No measured latency or AXI bandwidth improvement. No board, routed timing, power or Synopsys results.

## Decisions for the two sessions

|Rank|Verdict|Action|
|---|---|---|
|1|Adopt for a controlled build|share.patch alone. Proved exact for every input to the changed arithmetic expression. Compare its new pre-adder mux against S05 after placement.|
|2|Test later on routed hardware|mask.patch includes sharing, read enables and delayed-valid isolation. Best observed switching result. Require matched energy and throughput, including stall-heavy work.|
|3|Test later as controls|ce.patch and both.patch reduce RAM activity but increase direct sum transitions by 10.01%. Use them to separate memory savings from clamp costs.|
|4|Reject|The zero-filled carry mutation fails SAT. Reject new reduce stages or a wider drain for this pass. The current evidence does not justify changing reservation timing or increasing multiplier count.|

See BUILD.md for route and measurement priorities and VERIFY.md for acceptance checks. REPLAY.md gives commands and counter definitions. SOURCES.md links the papers, guidance and checkpoints.

## Identity and comparison

Latest saved cumulative checkpoint found was S05, the accepted Dec 22 verification base. S04 and S05 were restored separately from S01. Both manifests and reconstructed profiles passed. See archives.sha256, restore.log and reference/. Run 31 f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56 plus S04 widths and S05 router split. S=4, AW=40, OUT=16, ORD=1, PF=0, TOPK=0, both faults disabled. All candidates change only core/rtl/bs_lanes.sv in research copies. No upstream, production or schedule changes.

Identical S05 Python golden vectors for each policy, 19 cases × seeds 1, 2, 3, 7. Includes real Run 8 inputs, synthetic six-tile and maximum-plan stress, D4, N3.0, N4.0, S2.5, clipped and strict budgets, zeros and sparse inputs. Each arm passed all 76 jobs and 184,320 signed row checks per tested interface. Every per-job metric including all twelve snapshots matched S05. Rows and traffic are repeated across interfaces and arms. Do not sum them.

|Aggregate per arm|Direct, base / share / ce / both / mask|KV260 pins simulation, base / both / mask|
|---|---:|---:|
|EXEC cycles|2,226,581|2,213,700|
|Core busy cycles|2,226,505|2,213,624|
|AR / R stalled port-cycles|230,923 / 3,846|230,923 / 3,846|
|Blocked lane input port-cycles|6,353|6,353|
|Non-idle without RVALID|2,424,812|2,424,812|
|Bursts / R beats|371,040 / 5,936,640|371,040 / 5,936,640|
|Golden-requested bytes|94,986,240|94,986,240|
|Payload bytes per EXEC cycle|42.6601|42.9084|
|Rows per 1,000 EXEC cycles|82.782|83.263|
|Reduction output stalled cycles observed|27,974|0 (base and mask probes)|

Payload includes scales and policy-required zeros. No link or DDR rate is inferred. Direct tests also passed 19 commands without intervening reset, fault and recovery scenarios, six quarantine races and 20 boundary injections with recovery. Pins functional builds passed the boundary replay. Functional pins runs used uninstrumented lanes. See evidence/*.log, *.stats and *-board.edge. Verification is simulation plus a local combinational proof. Full sequential equivalence remains open.

## Why a single adder works

bs_lanes.g_lane already shares x, 2x and 3x. The S05 final expression selects between two sums. For residuals use the existing sign-extended cs and carry neg. For base planes shift cs by four and fill the low nibble with four copies of neg. Adding neg at bit zero then contributes 15×neg + neg = 16×neg, exactly preserving the previous low nibble of o. This holds modulo 2²⁴ for any o and cs. No new rounding, changed signs, reduced widths or reordered drains. Keep s8 unsigned and the 36-bit reduction tree unchanged.

prove.py extracts the actual expressions. Yosys SAT proved equality for arbitrary 24-bit o, 12-bit cs, aid and neg. The intentionally broken mutant failed. Generic synth -noabc for that expression alone went from 333 to 177 cells with a longest topological path of 19 steps in both. The selector moves in front of the carry path. These steps have no nanosecond interpretation.

|Isolated bs_lanes, Yosys xcup before LUT mapping|CARRY4|Generic mux|Generic XOR|FDCE / FDRE|RAM32M16 / RAMB18E2 / DSP48E2|
|---|---:|---:|---:|---:|---:|
|S05|867|12,119|4,586|337 / 262|236 / 12 / 4|
|share|483|11,543|2,602|337 / 262|236 / 12 / 4|
|ce|867|12,119|4,586|337 / 262|236 / 12 / 4|
|both|483|11,543|2,602|337 / 262|236 / 12 / 4|
|mask|483|11,543|2,602|338 / 262|236 / 12 / 4|

All five map checks found zero problems. The test write port remains present. Full ABC9 attempts ended without final statistics, so only matched pre-LUT reports are compared. CARRY4 is a mapper representation. Vivado can share differently. No physical CARRY8 count, LUT total or frequency follows. The separate base/ce primitive dumps show a dynamic enable on each of 12 RAMs instead of all enables tied high.

## When to read and when to isolate

The x table needs only the selected bank on accepted non-scale beats. A parity needs the old y only on a non-first drain or a reduction read of that parity. The first drain takes zero through e2_f. Reduce must still read address 255 before parity release. Mask adds rr_q to the existing yval predicate, so the bus is visible for exactly the cycle the bs_reduce queue samples the sum. The original issue reservation, backpressure and write enables stay intact.

|Direct EXEC activity|Base and share|ce and both|mask|
|---|---:|---:|---:|
|Logical x bank reads|35,625,296|5,822,976|5,822,976|
|Logical partial-y bank reads|71,250,592|1,851,392|1,851,392|
|x register bit transitions|712,308|545,068|545,068|
|y read register transitions|34,153,649|24,748,195|24,748,195|
|rr_data transitions|18,675,632|18,675,632|13,509,860|
|Sum transitions|6,686,532|7,355,656|3,465,644|

The direct mask reduced sum transitions 48.17% overall, with 61 lower, 8 tied and 7 higher. gu_syn_D4 seed 7 rose from 125,326 to 165,444 with 2,917 stalled output cycles. The other regressions were gu_syn_N30 and qkv_full_syn_D4 seed 7 and every max_plan seed. Clamping between repeated equal values can create extra edges. In few_cap seed 2, sum transitions fell from 46,834 to 34,290 but EXEC stayed at 2,024 with 866 R stalls and 1,289 blocked lane port-cycles.

**Always-ready pins replay.** Base to mask reduced sum transitions from 6,686,532 to 2,695,848 (68 lower, 8 tied, none higher). rr_data fell 43.53%, x register transitions 23.48% and y read register transitions 27.49%. Different output readiness changes the result. All counts are sampled RTL activity proxies. They exclude glitches, routing, clock power and internal memory activity. They cannot establish an energy saving.

**Performance interpretation.** The direct lane inputs accepted operands in 65.38% of slice-cycles. Scales, front-end work, service gaps and tails occupy other slots. Only 46,080 valid sums were needed in 2,226,581 cycles (2.07%). This motivates suppressing unused work. It does not identify the physical critical path. No change in compulsory AXI demand or useful bytes per cycle occurred. Run 14 likewise kept foreground DDR bytes fixed across placement and found a modeled N4.0 crossover between 6.982 and 7.680 GB/s. Its early packing saved 0.358 ms but still lost at 9.6 GB/s and risked buffer overflow. Keep provisional outputs and full completion checks. Those system-level software results are separate from this projection replay.
