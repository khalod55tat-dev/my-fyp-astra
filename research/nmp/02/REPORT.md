# 02 · Does the placement gain survive four ordered streams?

15 December 2026 · BitSieve pre-RTL research · software design study

**Decision.** Keep the capable host accelerator. Test at least 4 and 8 burst credits per slice on both placements and report absolute times. Eight credits erased the apparent win on ChRaBaRoCo at 9.6 GB/s. With fewer credits the host could be starved, inflating a placement ratio. Increasing credits also made some memory-side calls slower. No universal speedup or preferred physical mapping follows.

## What changed

Run 01 pooled 64 B arrivals into one ordered stream. This model replays the same QKV lines through four independent slice queues, locks DDR admission to four accepts per 256 B burst, accounts for two group banks per slice, and models contention. It adds saved Qwen3-0.6B L13 O and L27 down activations. These are three snapshots, not independent prompts. Frozen A3.1 chooses tiers and assigns whole groups by the golden dispatch estimate before timing begins. No zero elision or gap promotion. The simulator is a proposed timing model, not a timing reproduction of the existing hardware source.

**Controlled comparison.** Host sends a plan once, then the memory endpoint gathers selected columns and group scales. Host consumes tagged lines. NMP sends INT8 x once, determines the same plan at memory and performs local compute, group scaling and reduction, returning packed signed 36-bit y. Each design uses the same four slices, buffers, selector, reduction throughput and DDR request multiset. Only one compute cluster is active. The host has preposted gathers, full transfer/compute overlap, and no per-line outbound request overhead. There is no additional external memory channel. Physical implementation would require a memory endpoint with an actual intervening link. On KV260 this is an emulated placement boundary in PL. [AMD UG1085](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics) documents HP1 and HP2 sharing XPI 4. The model uses four logical streams into one controller and does not reproduce the PS crossbar or provide in-DRAM compute.

## Placement results

9.6 GB/s effective host payload, 4 credits/slice. Times in µs without interference. Loaded ratios are medians of three paired speedups with the same background trace on both sides. All ratios divide host by NMP at unchanged precision.

| Matrix | Mapping | Host | NMP | Quiet | Loaded |
|---|---|---:|---:|---:|---:|
| L0 QKV N3.0 | RoBaRaCoCh | 89.95 | 62.47 | 1.440× | 1.325× |
| L0 QKV N3.0 | ChRaBaRoCo | 96.04 | 94.92 | 1.012× | 1.010× |
| L0 QKV N3.0 | MOP4CLXOR | 90.00 | 60.91 | 1.478× | 1.338× |
| L13 O N3.5 | RoBaRaCoCh | 110.57 | 77.10 | 1.434× | 1.364× |
| L13 O N3.5 | ChRaBaRoCo | 118.42 | 114.98 | 1.030× | 1.012× |
| L13 O N3.5 | MOP4CLXOR | 110.51 | 77.09 | 1.434× | 1.335× |
| L27 down S2.5 | RoBaRaCoCh | 115.69 | 88.22 | 1.311× | 1.209× |
| L27 down S2.5 | ChRaBaRoCo | 122.88 | 120.46 | 1.020× | 1.013× |
| L27 down S2.5 | MOP4CLXOR | 116.09 | 80.72 | 1.438× | 1.313× |

For these activation-steered cases, median paired gain was 1.434× quiet (9 cells), 1.313× loaded (27). D4 alone on MOP4CLXOR achieved 1.528×, 1.536× and 1.545× quiet, respectively. Sparsity is not required for placement to help. Within NMP on that mapping, changing D4 to N3.5 on L13 **slowed** the call from 74.07 to 77.09 µs despite 12.31% fewer DDR bytes. The longest slice had 1,004 of 3,648 bursts versus 912 at perfect balance. It finished 11,494 ticks later than the earliest slice. The estimated N3.5 setup alone is 6.17 µs. Group balance and setup deserve separate tests.

| Effective link | Quiet median, wins / 18 | Loaded median, wins / 54 |
|---|---:|---:|
| 4.8 GB/s | 2.657×, 18 | 2.443×, 54 |
| 9.6 GB/s | 1.404×, 18 | 1.282×, 54 |
| 12.8 GB/s | 1.087×, 18 | 1.039×, 53 |
| 19.2 GB/s | 0.997×, 1 | 0.996×, 8 |

These medians include all six policies/workloads and three mappings at four credits. Counts are design points, not probabilities. L0 N3.0 MOP4CLXOR at 9.6 GB/s achieved useful selected bytes/time of 8.92 GB/s host and 13.18 GB/s NMP. The previous single-stream prediction was 1.503× versus 1.478× here. ChRaBaRoCo changed more, 1.154× to 1.012×. Several model changes were introduced together, so this cross-run delta cannot isolate one cause.

### Counterexamples to a fixed credit policy

* At 9.6 GB/s with quiet or seed 7 and 4 credits, all 36 paired calls favored NMP. At 8 or 16 credits it lost 12 of 36, all ChRaBaRoCo. Quiet L0 N3.0 host improved 96.038 → 93.171 µs, NMP 94.915 → 94.127 µs. Both improved, but the winner flipped. The smallest 4-credit loaded advantage, 0.518 µs at seed 97, could disappear with minor unmodeled overhead.
* Quiet L27 D4 NMP on RoBaRaCoCh went from 140,642 to 153,823 controller ticks with 4 → 8 credits. Mean read queue rose 25.75 → 31.42, conflicts 2,268 → 3,924, and mean controller read latency 167.1 → 216.7 ticks. Refused issue ticks rose from 64,701 to 125,976. Increasing to 16 gave the same time. The extra storage and queueing bought no throughput.
* Quiet L0 N3.0 NMP at four credits saw 6,474 conflicts on MOP4CLXOR and only 745 on ChRaBaRoCo. Even so, MOP4CLXOR took 67,754 versus 108,562 ticks to reduction. Queue means were 10.84 and 30.71. Counter values are Ramulator request classifications, not direct measurements of physical PRE commands. Do not optimize hit rate in isolation.

## Data movement, energy and quality

Payload bytes. DDR and AXI data bytes are identical for the two placements in each row. No padding in selected 256 B bursts. Host payload includes a 64 B descriptor frame, a 64 B completion and a 64 B-rounded 32-bit-per-entry plan for non-dense cases. NMP payload includes both control frames, x and packed y. The plan is computed locally in NMP. Group scales are included in DDR. Final FP row scales are assumed host resident. AXI signaling and physical coding are excluded.

| Case | DDR/AXI | Host link | NMP link | Relative L2 |
|---|---:|---:|---:|---:|
| QKV D4 | 1,064,960 | 1,065,088 | 10,368 | .09194 |
| QKV N3.0 | 802,816 | 803,904 | 10,368 | .11424 |
| O D4 | 1,064,960 | 1,065,088 | 6,784 | .17008 |
| O N3.5 | 933,888 | 935,872 | 6,784 | .11847 |
| Down D4 | 1,597,440 | 1,597,568 | 7,808 | 0 |
| Down S2.5 | 1,007,616 | 1,008,192 | 7,808 | 0 |

A 2-byte routing/framing allowance on every 64-byte transfer raises QKV N3.0 link traffic to 829,026 vs 10,692 bytes. At assumed 1/10/20 pJ per framed bit this avoids 6.55/65.47/130.93 µJ of link energy, respectively. At the middle assumption, 1.075 W of additional endpoint power over 60.91 µs would cancel the saving if all else were equal. DDR behavior changes, so a total energy claim needs command and background costs. No board energy measurements.

[generate.py](generate.py) rebuilds tiers from x, checks 4 KiB boundaries and aligned 256 B requests, poisons unfetched bytes, unpacks weights and verifies int64 GEMV against the four-slice software model. Steered results also match all stored golden rows. Across policies this checks 8,192 row results. The timing simulator transports tags and addresses, not numerical data. The local norm reference is all-refined on QKV and O, base-only on down where no residual image exists. S2.5 skips only zero contributions in this case. No language quality, tokens/s or held-out generalization claim.

## Simulator contract and reproduction

* [Ramulator 2.1 pinned source](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da), original drain patch plus this session's [optional frontend](streams.inc). [probe.py](probe.py) defines one cold DDR4-2400R channel, 64-bit bus, one 4 Gb x8 device organization per chip, one rank, FR-FCFS, open rows, all-bank refresh. All six baseline counters and the one-read check reproduced exactly. The original L0 addresses match the supplied traces byte-for-byte before dispatch.
* Trace fields are tile, slice, group-end flag, byte address. Each burst reserves a slot until its last line enters the return path. Round robin across eligible slices, one attempt per controller tick, retries hold source through four accepted 64 B reads. Callbacks may reorder. Per-slice consumption remains ordered. Each slice has D × 256 B plus a 4 × 64 B FIFO, 5 KiB total at D=4 across all four slices. Two banks per slice hold group state (including 1 KiB scale each), with two tile partial vectors per slice and one shared reducer. Two tiles maximum here. This model preplans all work and reserves enough plan space for 449 entries, 3 KiB x and 9 KiB result storage in these cases.
* Host round-robins ready lines over one link, each occupying L ticks including framing at stated effective payload rates. NMP bypasses the link into the same FIFOs. Both reserve FIFO space on launch. Each slice consumes a line in 20 controller ticks (4 × 16 B beats at assumed 240 MHz relative to 1,200 MHz controller). A group drain takes 259 accelerator cycles and overlaps the next group until the bank swap would collide. Ordered tile reductions take 260 cycles each after all its drains. No barrier to prefetching tile 2. In [raw.csv](raw.csv), steps = controller cycles + 1 because the final frontend inspection precedes the next memory tick. The programmed end includes drain and reduction. Timing omits clock phase quantization and detailed PS arbitration.
* Fixed interference starts at the first DDR opportunity, 512 × 256 B random bursts in disjoint pages above 256 MiB, one released every 64 ticks (4.8 GB/s offered during the first ~27.3 µs). Priority at burst boundaries. Seeds 7, 31, 97, or 0 for quiet. Exactly 131,072 extra DDR bytes per loaded job, no host-link traffic. This equal-work pulse is synthetic and is not continuous interference. Queue and row statistics include both clients. No writes. Across 504 simulations, 9,194,496 reads were accepted and returned, zero pending. Every foreground line reached its PE. The last background callback was no later than tick 33,103.
* Call ticks = reduction completion + 240 ticks round-trip startup + 5 × setup cycles + L × nonstreamed frames. Setup = d_in/2 + 8 + entries for steered, zero dense. Host adds two control frames and plan, NMP two control frames plus x and y. Host weight stream time is already simulated. The entire y return is serialized after reduction. [placement.csv](placement.csv) contains 360 matched calls, reusing memory-side core timing over host link rates. There are 360 core simulations at D=4 and 144 at D=8/16 (quiet and seed 7, L=0 bypass and 8 host).
* From research/nmp/02 in a disposable restored tree, use **bash reproduce.sh /tmp/new-ramsim** with network access, GCC 14, CMake 3.31, Python 3.12 with headers, NumPy and PyYAML. The build here was staged, first with drain only and then with the optional frontend. The combined script was syntax checked. **python -B analyze.py** needs only saved CSV/JSON and Python. **python -B verify.py /path/to/built/simulator** repeated 48 jobs and reproduced every counter. Inputs and results have SHA-256 checksums. Use a fresh checkout for this extension, independent of the session 01 flow patch.

## Prior art and next decision

[SLIM](https://arxiv.org/html/2507.09201v1) §III and Fig. 7 describe a low-rank predictor and configurable sparsity for FFN fetches, with near-storage FFN and PIM attention. [Activation Sparsity with Weight Approximation](https://arxiv.org/abs/2610.02598) addresses reduced movement of offloaded weights. This reinforces the need for a host that can gather selected weights. Our experiment isolates a different question: when does executing the **same** selected gather and reduction at a memory endpoint beat letting a capable host consume the stream? No priority claim.

**03 recommendation.** Separate admission ordering from placement using fixed per-slice assignments, controller occupancy limits and burst quanta. Add a sustained background source and compare best static host against best static NMP on held-out traces, without choosing parameters on the test set. Audit available Run 9 token plans and layer-specific moments before projecting speedup. An adaptive scheduler must beat the stronger static policy in absolute time while keeping the same selected bytes and arithmetic.
