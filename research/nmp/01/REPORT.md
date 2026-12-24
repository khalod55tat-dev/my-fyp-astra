# 01 · When does moving the same GEMV help?

14 December 2026 · Qwen3-0.6B · one saved layer-0 QKV, 1,024 inputs, 2,048 integer outputs, two tiles. Software only.

**Decision.** Keep a capable host accelerator with a memory-side gather engine as the decisive control. With one 4 KiB line window and a 9.6 GB/s emulated link, moving identical N3.0 selection, compute and reduction to the memory endpoint cut modeled call time by 13.0–33.5% across mappings. At 19.2 GB/s it lost 0.48 µs on every mapping. A smaller message is valuable only when transfer time is exposed or energy saved justifies its cost. No candidate has been chosen.

## Where the bytes travel

The physical concept is an accelerator at a memory endpoint behind a distinct host link, with local access to one DDR channel. Weights and group scales stay resident in endpoint DDR. The host starts with x and consumes y. Row super-scales for eventual FP conversion are assumed resident on the host. The counted call ends at signed y_int. No FP conversion or model loading. Both sides have an address generator at memory and the same total number of arithmetic engines, selectors and reducers. Only one set executes per call.

* Host selects columns, sends a gather plan once, and consumes selected weights and scales streamed in plan order. Dense uses an implicit loop. This gives host the same DDR selectivity, full streaming overlap, and no per-line requests across the link.
* NMP sends x once, selects and expands the plan locally, consumes the same data, accumulates group-scaled partial sums and returns packed signed 36-bit outputs. There is no weight cache. Sizing allowances per active engine are 1 KiB x, 256 B tiers, up to 1 KiB plan for this case, four 1 KiB scale banks, four 1,024-row partial arrays at 36 bits each (18 KiB before double buffering), and 9 KiB result staging. These are logical sizes, excluding extra copies, intermediate accumulators, tags and packing. Host gathering also needs a plan copy at memory, reserved on both sides.
* A KV260 emulation could place the rate limiter between two logical domains in PL. PL traffic to PS DDR still consumes real DDR bandwidth. HP1 and HP2 share XPI 4 according to [AMD UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics). No such separate physical host link or in-DRAM compute is implied. Do not count a saved virtual transfer as a saved physical DDR transfer.

| Policy | Base / refinement bytes | Group scales | AXI payload = DDR payload | Host link, host compute | Host link, NMP |
|---|---:|---:|---:|---:|---:|
| D4 | 1,048,576 / 0 | 16,384 | 1,064,960 | 1,065,088 | 10,368 |
| N3.0 | 748,544 / 37,888 | 16,384 | 802,816 | 803,904 | 10,368 |

Every call pays one 64 B command including the 32 B descriptor and one 64 B completion. Host N3.0 adds 240 × 4 B plan. NMP adds 1,024 B x and 2,048 × 36/8 B y. Packed pairs take nine bytes, aligned in aggregate. Payload counts exclude PHY encoding and AXI address wires. Link rates are effective payload rates. There are 4,160 / 3,136 aligned 256 B AXI reads, four DDR lines per burst. No writes to DDR. At fixed N3.0, 793,536 link bytes disappear (98.71%), zero DDR bytes disappear. Switching D4 to N3.0 saves 262,144 DDR bytes in either placement. No compression gain is credited to placement.

## Verification and replay

[functional.py](functional.py) reads the Run 8 snapshot through the existing software loader, repeats A3.1 histogram selection, and checks reconstructed bursts and exact addresses against both supplied traces. Independent host unpacking from only the gathered bytes (poison elsewhere) plus the int64 reference matches the four-slice beat model in all 2,048 rows for each policy. N3.0 also matches the stored golden vector. Packing and signed unpacking round-trip. N3.0 has 293 skips, 694 base-only and 37 refined. Relative L2 versus all-refined integer y is **0.11424 N3.0 vs 0.09194 D4**. This local regression cannot establish language quality. See [hashes](functional.json).

Pinned [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da) with the supplied read drain. Cold single DDR4-2400R 64-bit channel, 4 Gb x8, one rank, FR-FCFS, open rows, all-bank refresh. One issue attempt per tick. Deterministic, no random seed. The 37-tick one-read control and all [baseline counters](replay.txt) matched exactly, including with the new window disabled.

| Mapping | D4 ticks | N3.0 ticks | D4 / N3.0 | N3.0 hits / misses / conflicts |
|---|---:|---:|---:|---:|
| RoBaRaCoCh | 88,354 | 62,193 | 1.421 | 12,348 / 115 / 81 |
| ChRaBaRoCo | 108,704 | 84,937 | 1.280 | 12,348 / 9 / 187 |
| MOP4CLXOR | 70,040 | 52,481 | 1.335 | 10,272 / 988 / 1,284 |

The fastest mapping has the most conflicts. Even identical hit counts leave a 36.6% timing difference between the first two N3.0 cases. Row hits alone are a poor scheduling objective. These replays change precision and omit compute.

## New test · bounded in-order consumption

[flow.patch](flow.patch) layers on top of drain.patch. Reserve a slot on acceptance, tag callbacks by sequence, release in order at sink launch. One callback can arrive before an earlier line. Only a ready head can advance. A full window blocks new admission. Simulator bookkeeping uses a vector sized to the trace, but outstanding slots are bounded. The final frontend visit issues the last ready line to the sink before another controller tick, hence FLOW step = cycles + 1. Count the last service separately. No writes supported. [raw.csv](raw.csv) includes row counters, mean read queue, latency, credits, rejection ticks, last callback, completion counts and trace hashes. Every job checks 64 B requests, alignment, read count, row totals, zero pending and full retirement. Two sweeps produced identical CSVs.

324 simulations = two policies × three mappings × six depths (8–256 lines) × nine stream intervals (5,6,7,8,10,12,16,20,32 controller ticks). [model.py](model.py) reuses equal sink rates for 396 matched comparisons in [placement.csv](placement.csv). Nominal time base 1,200 controller ticks/µs and hypothetical 240 accelerator cycles/µs. No clock is measured. Four 16 B lanes consume one 64 B line every five controller ticks, an optimistic pooled rate of 15.36 GB/s. No lane imbalance or individual group blocking yet.

For link service L ticks per line, effective GB/s = 76.8/L. Host spacing is max(L,5) with a pipelined link and compute stage. NMP spacing is 5. One line can leave the window at pipeline entry. Link control, setup and final result transfer are serial. Fixed startup allowance is 100 ns in each direction. Assume 4 activations/cycle for histogram and assignment, 8 scan cycles and 1 cycle per plan entry, hence 760 cycles for N3.0 and zero for implicit dense. Both use a 519-cycle tail from the historical [Run 21 report](../../reports/2026-12-13_Run21_AM_report.md). This is a cost proxy, with all earlier drains hidden.

    Call ticks = 240 + control_lines × L + 5 × (setup + 519)
               + last_sink_launch + (host ? L : 0) + 5

Control lines include non-streamed x and y on NMP (162 total) or command, completion and plan on host (2 or 17). Useful GB/s divides required selected weight plus scale bytes by modeled total call time. The lower bound on the streaming portion is the larger of required compute and link service for host, and compute service alone for NMP, before accounting for memory stalls. For N3.0 those service floors are 83.63 and 52.27 µs at 9.6 GB/s.

| 64 credits, 9.6 GB/s | Host µs | NMP µs | Host / NMP | Useful GB/s host → NMP |
|---|---:|---:|---:|---:|
| D4 RoBaRaCoCh | 113.35 | 77.12 | 1.470 | 9.40 → 13.81 |
| D4 ChRaBaRoCo | 113.35 | 94.03 | 1.205 | 9.40 → 11.33 |
| D4 MOP4CLXOR | 113.35 | 73.41 | 1.544 | 9.40 → 14.51 |
| N3.0 RoBaRaCoCh | 89.31 | 60.55 | 1.475 | 8.99 → 13.26 |
| N3.0 ChRaBaRoCo | 89.31 | 77.39 | 1.154 | 8.99 → 10.37 |
| N3.0 MOP4CLXOR | 89.31 | 59.40 | 1.503 | 8.99 → 13.51 |

**Counterexamples and sensitivity.** Dense also benefits. With MOP4CLXOR, N3.0 alone accelerates the host by 1.269× and the NMP side by 1.236×. The combined 113.35/59.40 is not a placement result. At 12.8 GB/s N3.0 placement ratios are 1.142, 0.991 and 1.159 in table order. The crossover lies between sampled 10.97 and 12.8 GB/s for ChRaBaRoCo and between 12.8 and 15.36 for the others, assuming local monotonicity. At L ≤ 5 the same sink timing leaves NMP with 144L extra ticks. At 9.6 GB/s MOP4CLXOR can absorb 29.91 µs of extra NMP delay before losing, ChRaBaRoCo just 11.91 µs.

N3.0 MOP4CLXOR at 64 slots and five-tick service has 63,348 launch ticks, 46,945 blocked and 3,540 rejected attempts, mean read queue 5.28 and 1,276 conflicts. ChRaBaRoCo takes 84,937 ticks with queue 31.94 and only 187 conflicts. Increasing MOP4CLXOR from 64 to 128 slots saves 544 ticks and doubling again saves zero. RoBaRaCoCh still saves 1,524 ticks on the first doubling. Keep both 64 and 128 until contention is tested.

**Energy bound.** At assumed symmetric 1, 10 or 20 pJ per transferred bit the N3.0 link alone saves 6.35, 63.48 or 126.97 µJ. At 10 pJ/bit an extra 1.07 W over the 59.40 µs NMP call would erase that saving if all other energy terms were equal. DDR commands, background, compute and endpoint buffering may differ. No whole-system energy or rail measurement follows.

## Reconciling the existing evidence

[Archived evidence](../../../docs/astra/EVIDENCE.md) gives 18,644 / 14,458 = 1.290 accelerator cycles ratio on one four-port seed-1 case. The byte ratio is 1.327, with selected throughput falling from 14.06 to 13.60 GB/s at assumed 250 MHz. [Run 9](../../reports/2026-12-07_Run9_AM_report.md) instead models 112 layer matrices across eight tokens, 223.6 vs 168.6 MB, 14.59 / 11.59 ms = 1.259. Adding an unchanged 9.85 ms INT8 head gives 24.44 / 21.44 = 1.140, or 40.9 vs 46.6 engine tokens/s. Attention and other vector work are incomplete. None of these figures tests NMP placement. Do not extrapolate the present QKV ratios to tokens.

## Prior work and falsification

Primary abstracts and documentation reviewed 14 December 2026. These delimit a hypothesis, without establishing priority.

* [GRINQH](https://arxiv.org/abs/2606.23419) already uses activation-dependent channel precision and nested GPU storage. [TEAL](https://arxiv.org/abs/2408.14690) motivates a magnitude skip-only control. The selection rule alone is insufficient for novelty.
* [CENT](https://arxiv.org/abs/2502.07578) combines CXL expansion and near-bank compute. [Sangam](https://arxiv.org/abs/2511.12286) places logic and DRAM chiplets on an interposer. Those physical paths can expose bandwidth unavailable to this one-channel emulation. [NeuPIMs](https://arxiv.org/abs/2403.00579) separates batched GEMM and attention GEMV. Its partition need not hold for batch-one projections.
* [Li et al.](https://arxiv.org/abs/2502.10659) demonstrate a bandwidth-efficient embedded KV260 decoder on a different model. A weak CPU would exaggerate placement gains. Retain the streaming host control.

Candidate research question: can a memory endpoint use the activation plan and remaining return credits to choose local reduction or streamed gather per matrix more effectively than a fixed placement or a simple link-rate cutoff? A deployable adaptive version must pay for duplicated or shared compute and state. Reject it if a static matched-resource design wins after those charges. No adaptive performance claim yet.

**Next experiment.** Extend to saved L13 O and L27 down and enforce whole 256 B burst credits, four ordered slice streams, finite scale/drain buffers and competing reads. Compare pooled versus per-slice stalls using the same traces and a host with preposted gather descriptors. The first model is optimistic about overlap and assumes a globally ordered consumer. Its serial NMP y transfer is pessimistic when tile returns can overlap. Check if either bias reverses the crossover. Keep new held-out prompts, full-model quality and token-level timing open.

## Reproduction

Run from research/nmp/01 in the offline source tree. Python 3.12.16, NumPy 2.3.5, GCC 14, CMake 3.31, PyYAML and Python headers. Run `python -B functional.py` and `python -B model.py` for CPU checks from saved data. For a new simulator build use `bash reproduce.sh /tmp/new-bitsieve-sim` with a fresh path and network for upstream dependencies. Use a disposable copy because CSVs regenerate. The study reused the pinned prebuilt tree with generated DRAM sources, recompiled the changed frontend in a separate copy and relinked. Both patches were also applied to pristine frontend source and compared byte-for-byte. The clean network rebuild script was syntax checked only. The included ZIP contains original REPLAY.md, config, converter, patch, traces and reference counters.
