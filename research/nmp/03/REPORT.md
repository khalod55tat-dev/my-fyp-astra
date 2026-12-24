# 03 · Where the placement gain disappears

15 December 2026, evening · Qwen3-0.6B batch-one decode · pre-RTL software study

**Decision.** Keep a strong host gather engine with eight burst credits per slice. Give both placements eight physical slots and let NMP throttle to four. Preserve equal-limit controls. Four consecutive bursts per slice reduced conflict counts in several cases but increased aggregate setup-inclusive time. Defer a more elaborate scheduler until it beats these static policies. Prioritize the memory-side output projection in Run 04 because a host-resident compute stage reading its weights across the link can consume nearly as much link bandwidth as all 112 layer calls combined.

## Matched results

Each row reports the sum of host times divided by the sum of NMP times. Mappings are alternatives, weighted equally here for sensitivity. Each N3.0 loaded row covers eight held-out layer/projection combinations × three mappings × two new interferers. Repeated D4 geometry across layers is a control, not independent data. Effective link 9.6 GB/s. Timings are from software, never a KV260 measurement.

| Control | Quiet | Sustained | RoBaRaCoCh loaded | ChRaBaRoCo loaded | MOP4CLXOR loaded |
|---|---:|---:|---:|---:|---:|
| N3.0 both limited to 4 | 1.260× | 1.123× | 1.261× | 0.995× | 1.186× |
| N3.0 both limited to 8 | 1.253× | 1.117× | 1.266× | 0.993× | 1.164× |
| N3.0 tuned host 8 / NMP 4 | 1.244× | 1.114× | 1.258× | 0.992× | 1.163× |
| D4 tuned host 8 / NMP 4 | 1.269× | 1.068× | 1.079× | 0.991× | 1.174× |

NMP won 33 of 48 loaded N3.0 trials under separately tuned admission. Mean call time fell from 184.56 to 165.62 µs. Selected payload throughput rose from 8.16 to 9.09 GB/s with the same foreground DDR/AXI data. Worst ratio 0.987× on L27 gate/up, ChRaBaRoCo seed 31 (334.52 vs 338.88 µs). The foreground payload remained 2,408,448 B. Reducing host transfers from 2,409,472 to 28,800 B did not cure a DDR bottleneck.

| N3.0 loaded, means across layers, mappings and seeds | Host µs | NMP µs | Ratio |
|---|---:|---:|---:|
| Fused QKV | 196.01 | 176.16 | 1.113× |
| Attention output | 103.83 | 93.80 | 1.107× |
| Gate/up | 285.71 | 255.48 | 1.118× |
| Down | 152.70 | 137.05 | 1.114× |

### Selection, scheduling and contention

The original [Qwen config](https://huggingface.co/Qwen/Qwen3-0.6B/raw/main/config.json) gives 16 query heads and 8 KV heads with dimension 128. Fused QKV therefore has 4,096 rows, twice Run 01's saved excerpt. The other groups have 1,024, 6,144 and 1,024 rows. The Run 19 real_mini archive contains saved INT8 activations for all four groups in layers 0, 13 and 27 of one English prompt. [generate.py](generate.py) recovered these and checked every tier and plan word against storage for 24 configurations. We generated full-shape address streams for the same precision budgets, independent of actual weight values. Plans do not change with scheduling. Run 02 checked arithmetic on three smaller saved weight images. No additional logits or language metrics were evaluated here. A holdout by layer and interference seed does not show prompt generalization.

* First lock the static policy on layer 0 only. [train.csv](train.csv) covers both precisions, all mappings, quiet and seed 7. Try depths 4/8 and maximum round-robin quanta 1/4 bursts. Minimize total call ticks per placement, without using test data. The winning NMP sum was 9,921,450 ticks (4,1). Holding depth at four while raising quantum to four cut conflicts 434,445 → 416,012 but raised time 2.46%. Best host sum 11,524,684 (8,1). The four-burst version cost 1.62% more despite fewer conflicts. These counters combine both clients.
* [test.csv](test.csv) uses layers 13/27, quiet or seeds 31/97, and both selected settings on each side. [pairs.csv](pairs.csv) compares identical or separately tuned credit limits using the same underlying simulations. Three pairings are not three independent repetitions. For the same tuned host, changing D4 to N3.0 reduces loaded layer scenario time from 25.80 to 20.67 ms. Only the subsequent 20.67 to 18.55 ms comparison isolates placement.
* A priority client offers one random 256 B burst every 64 controller ticks (4.8 GB/s offered), from core tick 0 until the last reduction. A release can wait on the in-progress foreground burst and controller acceptance. All released requests drain. A shorter execution sees fewer arrivals. Count the foreground and background separately, with the latter in host_bg and nmp_bg. The same address prefix and offered rate are used. Setup and serial return occur outside this window. This synthetic stationary pressure differs from Run 02's short equal-work pulse.

### A failed run exposed bank concentration

The initial background generator picked random pages from [256,384) MiB. Under [ChRaBaRoCo](https://github.com/CMU-SAFARI/ramulator2/blob/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da/src/ramulator/controller/addr_mapper/impl/ch_ra_ba_ro_co.cpp), the 4 GiB rank has 16 bank combinations and 256 MiB per bank. Every one of these background addresses maps to bank combination 1, while the foreground is in 0. The seed 7 QKV run exceeded all 16,384 available releases. We excluded incomplete trials. The replacement main sweep samples distinct pages in [64 MiB, 4 GiB), spanning all 16 combinations. The original narrow workload remains a stress test.

Two controls tested whether the change mattered.

1. [fixed.csv](fixed.csv) holds work at exactly 2,048 background bursts (524,288 B) for both address ranges. For L0 QKV N3.0, 4 credits, quantum 1, over three seeds, ChRaBaRoCo median NMP core time fell from 320,526 to 244,636 ticks. Mean release-to-return delay of a competing line, median across seeds, fell from 501 to 118 ticks. Median read queue occupancy changed little (30.53 → 30.11). RoBaRaCoCh and MOP4CLXOR core medians shifted less than 0.5%. This isolates address distribution at equal traffic. It does not prove bank spread alone explains every change.
2. [stress.csv](stress.csv) caps the original narrow seed 7 at exactly 16,384 releases, stops new arrivals and waits for full completion. All eight previously failing QKV configurations complete after the last release. For 4 credits and quantum 1, host and NMP reduction times were 1,214,001 and 1,210,477 ticks. A priority source can delay the job even if it uses a different bank. The trace exhaustion did not establish permanent starvation. Test bounded admission and fairness before adopting a priority policy.

## What can be said about a token?

The archived [Run 09](../../../sim/2026-12-07_run9_cycle_model/README.md) real eight-position capture was git-ignored. Its aggregate results and prompt metadata survive. The historical 1.29× single-matrix precision change became 14.59/11.59 = 1.26× for layer time and (14.59+9.85)/(11.59+9.85) = 1.14× with a common head. Those estimates used a different memory model and clock, without this host boundary.

[scenarios.csv](scenarios.csv) repeats one held-out layer's four simulated calls 28 times, separately for layers 13 and 27. Each starts cold, with no per-layer relocation or persistent DDR state. We add a common host-side INT8 head, assuming one shared head service in both architectures, and 1.8 ms for the historical attention allowance. Head weights are at the memory endpoint. At 149 padded tiles the head requires 157,458,432 B including group scales. Even with complete compute overlap, (157,458,432 + 128) B / 9.6 GB/s takes at least **16.402 ms**. The old 9.85 ms head is infeasible on this path. The scenario uses that optimistic link floor, no head compute penalty, and no other vector overhead. More shared work dilutes the gain.

| Mean N3.0 scenario | Host | NMP | Ratio of means |
|---|---:|---:|---:|
| 112 matrix calls, quiet | 19.156 ms | 15.394 ms | 1.244× |
| 112 matrix calls, loaded | 20.671 ms | 18.550 ms | 1.114× |
| With shared head and attention, quiet | 37.358 ms | 33.596 ms | 1.112× |
| With shared head and attention, loaded | 38.873 ms | 36.751 ms | 1.058× |

Loaded scenario ratios span 0.994–1.123×. No complete token was replayed. The 112 calls alone average 168,577,024 foreground DDR bytes in either placement, versus historical 168,591,360. Similarity is expected from the fixed budgets. The projected layer link payload drops 168,744,576 → 1,763,328 B (98.96%). Including the common head reduces that saving to 51.19%. Lower bounds from host transfer alone, or NMP compute at 15.36 GB/s plus serialized x/y, then the host head, average 33.98 and 27.56 ms before attention. Dividing lower bounds does not bound speedup.

At 10 pJ per framed bit the projected layer link saving is 13.776 mJ (1.378–27.552 mJ at 1–20 pJ/bit). This would cover about 0.74 W of extra endpoint power during the 18.55 ms loaded NMP layer time, other costs equal. Background workloads, row activity and compute costs can differ. Do not convert this into system energy or KV260 power.

**Next experiment.** Place the same full INT8 head at memory and return every valid score, then compare local top-K at equal arithmetic and identical scoring. The first move potentially removes 157.46 MB of link payload while retaining DDR access. Even 151,936 packed 36-bit outputs use only 683,712 B. Compact selection can then remove at most about 71 µs of serialization at 9.6 GB/s before overhead. This makes placement the primary opportunity. Test score scaling, padded rows, ties, selection cost and whether the host needs all logits. Do not credit two-pass screening or quantization to placement. [GRINQH](https://arxiv.org/abs/2606.23419) already establishes activation-guided precision and [Li et al.](https://arxiv.org/abs/2502.10659) demonstrate high-bandwidth embedded FPGA decoding. A novelty claim must survive comparison to strong controls.

## Reproduction and limits

Use a disposable restored tree, working in research/nmp/03. Run `python -B analyze.py` for analysis of the saved data, or `bash reproduce.sh /tmp/new-bitsieve-03` to rebuild and replay with network access, GCC 14, Python 3.12, NumPy, PyYAML, headers and CMake 3.31. Here the existing pinned build was copied, the C++ frontend recompiled and the library relinked. Clean-build script syntax checked. The sustained frontend is generated from 02 by extend.py and installed after the original read drain patch, without 01's flow extension. finite.py generates the two fixed controls. Checksums include raw tables and address traces. 384 training + 576 held-out + 36 equal-count + 8 capped jobs yielded **36,740,940 completed 64 B reads** with zero pending or writes. 48 repeat tests matched every field. Six original replays plus the one-read check matched [reference counters](replay.txt) and are excluded from these totals.

* [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da) uses one cold DDR4-2400R x64 channel, 4 Gb x8, one rank, FR-FCFS, open rows, all-bank refresh. Controller ticks are 1/1,200 µs. A modeled 240 MHz accelerator cycle is five ticks. The four logical streams share one memory controller. KV260 PL access to PS DDR emulates the endpoint and host link. It is not in-DRAM arithmetic. [AMD UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics) documents shared HP1/HP2 access. Crossbar timing and actual board mapping remain unknown.
* Files in traces contain tile, slice, group-end flag, aligned byte address. N0 starts at zero, N1 immediately after the full base allocation, then group scales. Every foreground 256 B burst decomposes to four 64 B reads. Ordered per-slice retirement, 4 × 256 B or 8 × 256 B credit limits per slice, four 64 B FIFO slots per slice. Common 9 KiB total provisioned for responses. Each slice consumes 64 B per 20 ticks. Two group banks, 259-cycle drain. Two partial tile banks per slice, parity reuse blocked through completion of tile t−2, one ordered 260-cycle reducer, up to six tiles, 27 KiB y staging, up to 3 KiB x, 717 observed 32-bit plan entries. parity_wait and drain_wait are slice-ticks, not elapsed ticks. No queueing between calls.
* L=8 means host streaming, L=0 bypasses weight transfer at the endpoint. Call time = reduced + 240 ticks startup + 5 × setup + 8 × serialized frames. Setup = 0 for dense, otherwise input length/2 + 8 + entry count. Both pay a 64 B command and completion. Host pays plan rounded up to 64 B (implicit dense) and streams weights/scales. NMP receives x and returns packed integer y, host-resident row super-scales. Every frame has 64 B payload and 2 B routing allowance already reflected in effective link rate. Only payload counts as useful bandwidth. Foreground result uses reduced, not cycles (which includes background drain) or steps (one extra frontend inspection). Read latencies in fg_latency sum accept-to-return ticks, bg_latency sums scheduled-release-to-return ticks. Address-only simulator, no hardware work.
