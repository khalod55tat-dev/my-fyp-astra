# 04 · Move the output projection or just reduce the result?

16 December 2026 · BitSieve pre-RTL study · Candidate 1, memory-side scoring and exact result reduction

**Recommendation.** Retain the option to execute the full projection at the memory endpoint. Use final-scale greedy selection when only one token is requested. Keep a streaming full-output mode for consumers needing all scores. For the activation-steered screening stage, keep exact local top-128 as the control. Do not promote the new partial filter to the default. It preserved the answers but did not improve latency over a local heap on the saved screen. All decisions are provisional.

## Why placement matters

A host gather accelerator receives the same selected weights and group scales the NMP engine would use, with full link/compute overlap. Both have four 16 B slices at an assumed 240 MHz, an eight-slot physical response window per slice, four 64 B FIFO entries per slice, double-buffered group and tile state, the same arithmetic and one ranking engine. Session 03 selected eight active slots at the host and four at NMP. Equal limits are tested separately. Only placement changes in the matched comparison.

The [Qwen3-0.6B vocabulary](https://huggingface.co/Qwen/Qwen3-0.6B/raw/main/config.json) has 151,936 valid rows. Full INT8 uses 149 tiles of 1,024 rows. Each row has 1,024 weight bytes in the A3.1 nested planes, eight unsigned scale bytes and a two-byte FP16 row scale. The last tile carries 384 valid and 640 padded rows. Mask before ranking. Row scales add 305,152 bytes to the preceding session's head floor. Both placements read them. The full projection's foreground DDR and AXI payload is **157,763,584 B**, of which 157,101,824 B belongs to valid rows. The 9.6 GB/s host call must spend at least 16.434 ms on the link. The NMP compute service floor at 15.36 GB/s is 10.27 ms. Either path can be DDR bound.

In the separate N3.0 screen, the saved activation selects 731 base and 37 refinement columns. The matrix uses one uniform super-scale. Each placement fetches 59,809,792 B. This experiment ends at the ordered 128 candidates. It omits the second pass. A comparison with the full INT8 head changes precision and task semantics, so no speedup from that difference is credited to placement.

## Results at 9.6 GB/s

Ratio of summed host and NMP times across the three address mappings, with seeds 31 and 97 for sustained traffic. The first two NMP lines isolate execution from returning fewer scores. The NMP result modes have equal foreground DDR traffic within each policy.

| Policy and execution | Link payload B | Quiet ms | Loaded ms | Loaded host / path |
|---|---:|---:|---:|---:|
| INT8 host, greedy | 157,763,712 | 16.5661 | 17.3240 | 1 |
| INT8 NMP, send all FP32 scores, host greedy | 608,896 | 12.6248 | 14.8060 | 1.1701 |
| INT8 NMP, local greedy | 1,216 | 12.6230 | 14.8042 | 1.1702 |
| N3.0 host screen | 59,810,880 | 6.6379 | 6.9084 | 1 |
| N3.0 NMP, send every signed 36-bit score | 684,864 | 5.2550 | 6.1142 | 1.1299 |
| N3.0 NMP, local top-128 | 2,176 | 5.2534 | 6.1126 | 1.1302 |
| N3.0 NMP, stripe filter then host top-128 | 28,416 | 5.2538 | 6.1130 | 1.1301 |

At these settings moving the INT8 projection saves 2.518 ms under load even when returning every score. Local greedy saves only another **1.75 µs** because 148 earlier tile transfers overlap subsequent computation. The last tile uses conservative store-and-forward before host selection. An online host comparator could reduce that final difference further. Serializing the entire output after the matrix would overstate the value of a local comparator. The same pattern holds for N3.0.

| INT8 local greedy, tuned limits | Quiet | Loaded |
|---|---:|---:|
| RoBaRaCoCh | 1.572× | 1.391× |
| ChRaBaRoCo | 0.989× | 0.994× |
| MOP4CLXOR | 1.581× | 1.228× |

ChRaBaRoCo loses despite a nearly eliminated host transfer. With eight slots active on both sides, quiet INT8 is 1.259× and seed 31 loaded is only 1.039×. At 19.2 GB/s with equal eight-slot limits the quiet ratio is 1.000002×. A large part of the tuned result therefore depends on admission policy. On RoBaRaCoCh seed 31, increasing NMP credits from four to eight changes reduction completion from 14,306,706 to 19,231,687 controller ticks. Foreground accept-to-completion latency rises from 165.4 to 235.3 ticks per line. Aggregate row conflicts rise from 309,432 to 711,536. These include a larger number of background arrivals on the slower run. Use [raw.csv](raw.csv) for the counters and [pairs.csv](pairs.csv) for times, useful bandwidth and both byte ledgers.

The [additional equal-four control](equal.csv) reports 1.331× quiet and 1.182× loaded over both seeds. Quiet at 19.2 GB/s is 1.005×. Thus the 9.6 GB/s advantage survives a matched four-slot test. At high link bandwidth, avoid attributing differences in credit limits to placement.

## A partial reduction that can be falsified

**Question.** Can memory-side logic cut link bytes exactly while leaving the top-K heap at the host? [Dr. Top-k, §4.2](https://anil-gaihre.github.io/files/DrTopk.pdf) uses maxima from subranges to derive a safe lower bound on the kth score. [Fused vocabulary top-K](https://huggingface.co/kernels/phanerozoic/lm-head-topk) also exists. Neither generic top-K nor the lower-bound theorem supports a novelty claim. Our test applies a causal bound to ordered tiles at the memory endpoint, with bounded records and a dense fallback. Priority is unestablished.

**Mechanism.** [filter.py](filter.py) assigns row i to stripe i modulo K. Store the best (ordered score, complemented 18-bit ID) per stripe. At a tile boundary take the minimum across the K maxima. For the next tile, transmit only pairs above that frozen bound. A row rejected by the filter is worse than K distinct earlier rows. The bound never decreases. The lower ID wins a numerical tie. The host merges survivors exactly. Empty tiles send no data. For a nonempty tile choose the smaller of 8 B records or row-ordered packed keys and include one 64 B header. The software tracks headers and padding in the byte count and round-trips the payload. Header parsing and error recovery remain open.

**Cost.** K=128 needs 128 × 54 bits (864 B before memory rounding), one running maximum update per score and 128 cycles to scan minima per tile. A dense tile staging buffer needs 4,608 B for 36-bit keys, plus 128 B for a pass bitmap. A two-pass scan of these keys or simultaneous packing is needed if the sparse format is selected only after counting survivors. The timing envelope optimistically assumes parallel packing during the scan. The host still needs a heap. The local alternative uses one 128-entry heap of the same key width, without the extra endpoint filter. Output comparisons do not imply equal implementation area.

**Falsifier and result.** The filter must keep exact order, avoid unbounded spill, improve transfer relative to full output and justify itself against an exact local heap. For Run 16 it passed 2,687 scores and needed 27,264 B of tile traffic versus 683,712 B unfiltered and 1,024 B with local top-128. The extra 1,152 B for command, activation and completion is common. The filter was 0.43 µs slower than the local heap even under optimistic packing. Ascending scores and a deliberately weak stripe each forced dense output on all 149 tiles, including headers 617,280 B versus 607,744 B for bare 32-bit scores. Retain as a fallback study only.

The separate [functional.py](functional.py) benchmark with a full heap at the endpoint and a threshold frozen once per tile sent 9,856 B on Run 16. It is a diagnostic. Once this heap exists, sending the final K records is cheaper. The [risk envelope](risk.csv) also challenges the local heap. At one cycle per row plus eight extra per update, an adversarial every-row update would exceed 1,790 of 3,996 N3.0 inter-tile windows. These count repeated intervals across configurations. A future schedule must stall, queue or accelerate updates in this case. No performance estimate is reported for an overflowing trace.

## Functional findings

* [Run 16 saved inputs](../../../sim/2026-12-10_run16_whole_token/FORMAT_RUN16.md) provide 151,936 integer screen values but only the 128 refined rows. We rebuilt the activation plan, matched every stored tier and recovered every ordered screen winner and key. The 128 INT8 rows were repacked into equivalent base and residual planes and padded to one tile. Four-slice frozen A3.1 replay and a direct int64 dot both matched all 128 saved sums. All FP32 logit bits matched after [final_scale](../../../model/golden/vu_a3.py). Greedy among those rows chose the stored token **7407**. Ranking unscaled integers instead chose **279**. The full INT8 projection was timed by address, without claiming its vocabulary-wide winning token.
* A positive common factor preserves order over real arithmetic. FP32 rounding may collapse a difference into a tie. With stored sx=0.3266301751 and S=0.00005304813385, adjacent y values 64,407,682 and 64,407,683 give proxy scores 3416.707275 and 3416.707520. The specified order of operations gives 69.74998474 for both. If the lower ID holds the smaller y, the proxy chooses the wrong ID. Keep the uniform-S screen's specified integer order. Use full final-scale FP32 and the lower-ID rule for refined greedy. This is a constructed edge case.
* Both selectors agreed with complete ordering on five archived cases (Run 16 and four Run 12 real/tie variants), ascending, descending, constant, randomized and weak-stripe cases. Invalid padded rows were excluded. [functional.log](functional.log) and [filters.csv](filters.csv) retain the results. Only ranking and the available rows were verified. Sampling requiring arbitrary scores, full-vocabulary KL and held-out quality are unresolved. The test does not show the screen preserves the full INT8 winner.

## Per-token implication and energy

[scenario.csv](scenario.csv) reuses Run 03 layer 13 or 27 repeated 28 times with the same mapping and seed and an unchanged 1.8 ms attention allowance. It replaces the common optimistic head floor with this run's timed INT8 head. The other vector stages, model loading and persistent DDR state are absent. The screen is not substituted into this projection.

| Scenario mean, ms | Host | Layers at memory | Head at memory | Both at memory |
|---|---:|---:|---:|---:|
| Quiet | 37.522 | 33.760 | 33.579 | 29.817 |
| Sustained interferer | 39.795 | 37.673 | 37.275 | 35.154 |

The ratio of means is 1.258× quiet and 1.132× loaded for moving both. The loaded scenario range is 0.991–1.309×. This is a sensitivity calculation, not a replay of complete tokens. Sharing one matrix cluster for sequential layers and head is assumed. Moving just the head or just layers may require a second cluster or a different partition in a physical system. Do not infer a hardware cost advantage from those two intermediate columns.

At assumed 1/10/20 pJ per framed link bit, moving INT8 and returning a greedy ID avoids 1.30/13.02/26.03 mJ per head. At 10 pJ/bit an extra 0.88 W during its loaded mean 14.804 ms would consume that saving. Greedy alone versus returning all scores saves about 0.050 mJ at that rate. No total-system energy estimate follows. Command mix, power of endpoint arithmetic, memory refresh and background service remain unpriced.

## Timing and provenance

* [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da) with original read callback drain and [extended software frontend](streams.inc). The six archived baseline counters plus one-read control matched exactly. One cold DDR4-2400R x64 channel, one rank of 4 Gb x8 devices, open rows, FR-FCFS and all-bank refresh. The host link is an emulation boundary. [AMD UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics) documents shared XPI 4. PL access to PS DDR is outside the DRAM chip and cannot demonstrate physical near-DRAM placement.
* [generate.py](generate.py) uses the saved Run 16 x and golden plan, dispatcher and burst generator. N0 starts at byte zero, N1 at 78,118,912, group scales at 156,237,824, FP16 scales at 157,458,432. For INT8 each tile starts with eight extra scale bursts striped across four streams, charged at the same service rate as weight lines. N3.0 omits these, its uniform scale is implicit. Unique aligned 256 B bursts contain four 64 B requests each. I8 has 616,264 bursts, N3.0 has 233,632. Trace columns are tile, slice, group end and byte address. Traces are regenerated deterministically and identified by SHA-256 in cases.json.
* Four ordered streams, one burst per arbitration turn. Each slice consumes one line per 20 controller ticks. Group drain takes 259 accelerator cycles. Tile end uses 260 cycles of ordered reduction, with parity reuse blocked through tile t−2. Five controller ticks per accelerator cycle at 1,200 MHz vs 240 MHz. Seed 0 is quiet. Seeds 31 and 97 release 256 B every 64 ticks on distinct random pages in [1,4) GiB, disjoint from foreground. Background has priority at burst boundaries. Stop releases at final reduction and drain outstanding work. No writes. Interferers see equal rate and prefix, not equal duration. Total payloads, row counts and timing appear in [raw.csv](raw.csv) and [host4.csv](host4.csv). All 66 jobs finished with 154,663,632 completed reads including background. Two full replays reproduced counters and 149 tile timestamps each.
* [analyze.py](analyze.py) uses measured tile completion timestamps within the simulator. The result stage begins after each reduction. Charge one cycle per valid score, eight for pipeline fill and eight extra per heap replacement, plus 1,024 cycles to emit sorted top-128. Each non-final tile must finish local processing, transfer and any host scan before the next reduction begins. Assertions check this for the evaluated saved stream. The 128-entry heap cost is an assumption. No host stalls beyond these costs were injected. Host weight traffic is already timed with per-line backpressure. Effective rates correspond to 8 or 4 ticks per 64 B payload with 2 B framing. Every call pays 240 ticks startup plus 64 B command and completion, NMP sends 1,024 B x, host screen sends 960 B plan, screen setup costs 760 accelerator cycles. Local greedy uses one extra 64 B result frame. All-output I8 returns 607,744 B of FP32 scores. The link budget assumes the score consumer requests greedy or ordered K only.
* Reproduce from a disposable restored tree inside research/nmp/04. Use **python -B checks.py** for saved timing analysis, **python -B functional.py** for correctness, or **bash reproduce.sh /tmp/bs04** for all experiments. Python 3.12, NumPy, PyYAML, Python headers, GCC 14 and CMake 3.31 with network for upstream dependencies. Here the existing pinned simulator was copied, frontend rebuilt and relinked. The clean-build script was syntax checked. The package omits generated large trace files, retaining their generator and hashes. Run generate.py before running the simulator directly.

## Next decision

Candidate 2 should exploit repeated activation-selected columns at the memory endpoint. Test a bounded plane cache and compare to a host cache of identical capacity under the same chronological layer order. Include reuse distance over an entire decode pass and charge warm-up, tags and invalidation. A host hit can remove both DDR and link bytes, whereas an NMP hit primarily removes DDR bytes. Reject if the measured capacity curve or host comparison leaves no defensible benefit. Keep any additional precision change separate.
