# 11 · Preserve attention arithmetic under a shared SRAM limit

19 December 2026 PM · BitSieve · Software design review input

**Decision.** Keep activation-selected projections and the full INT8 greedy head as the core placement study. Retain one KV head at a time as an optional attention mode. It preserves 256-position grouping within the proposed 256 KiB scratch budget. Reject reducing the numerical block size just to save storage. Reject an unconditional shared-client speedup. A3.1 stays frozen. All earlier hardware plans remain superseded.

## The experiment

[Run 10](../10/REPORT.md) found that changing probability quantization from 256 to 64 positions changed 60/384 later winners. Instead, partition along independent KV heads. Two queries share one KV head. Fetch eight 32-position slabs for that head, compute the original 256-position update, then advance to the next head. Keep the partner's scales locally. The [schedule](METHODS.md) uses two 64 KiB data slots and 4 KiB of metadata, down from 1,040 KiB for two full-width blocks. Both placements receive the same layout, cap, storage, parallelism and operation order. No KV pruning or additional reads.

[Packed replay](functional.txt) matched all 6,144 stored FP32 words at layers 0, 13 and 27 for each order. A separate streaming calculation matched golden decode on 33 synthetic cases, including all-zero value scales, a late maximum and partial blocks. This checks the attention interface, not long-context language quality. No new model scores. No prompt fitting.

## Placement and service

[28 distinct streams per row](distinct.csv), 4,096 positions, 4.8 GB/s competing reads, 9.6 GB/s host payload. Times sum only the 28 attention read/compute commands. C denotes maximum accepted foreground lines awaiting return. Compare each layer with the same-cap host. Passing requires competing p99 no more than 5% above host and no increase in the fraction of competing bursts over 256 controller ticks.

| Assignment | Cap | Host ms | Endpoint ms | Ratio | Pass |
|---|---|---:|---:|---:|---:|
| Adjacent slab pairs | 12 | 25.005 | 20.673 | 1.210× | 1/28 |
| Stride four | 12 | 25.005 | 20.594 | 1.214× | 1/28 |
| Stride four | 11 | 25.006 | 21.501 | 1.163× | 2/28 |
| Stride four | 10 | 25.005 | 22.334 | 1.120× | 9/28 |
| Stride four | 9 | 25.006 | 23.713 | 1.055× | 8/28 |
| Stride four | 8 | 25.377 | 25.362 | 1.001× | 15/28 |
| All heads, 32 positions [Run 10](../10/distinct.csv) | 12 | 25.019 | 20.829 | 1.201× | 3/28 |

Stride four at C12 delivers 9.54 vs 11.58 GB/s useful KV data. Mixed row hits rise from 86.57% to 87.39%, conflicts fall from 11.96% to 10.90%, but mean queue depth grows from 8.33 to 11.12. Background work falls from 120.00 to 98.76 MB because the faster command ends sooner. Mean per-layer competing p99 rises from 439.54 to 451.39 ticks. The late fraction increases from 3.748% to 3.921%.

**Challenge with equal work.** [Follow-up](service.txt) holds background bursts at 10,400 per layer. At C12 the endpoint wins 25.005 to 20.261 ms but causes 11,477 late bursts against 11,005 host, failing all 28 pairs. C9 passes 28/28 against a C12 host in both traffic tests. Against a C9 host it passes only 11/28 fixed and 8/28 sustained. A stricter endpoint limit can protect a given service reference. That comparison changes two variables. Do not present it as a matched guarantee. C9 was selected after seeing C8 and C10 and reused the seeds.

**Counterexamples.** [Fixed-work layer 13](fixed.csv), seed 31, stride four. A 19.2 GB/s host beats local by 0.22 µs (722.53 vs 722.75 µs). At 9.6 GB/s, reducing both engines from 128 to 64 MACs/cycle drops 1.235× to 1.001×. One buffer at 128 costs 1,276.41 vs 722.97 µs locally. Removing XOR on ChRaBaRoCo gives 1,749.27 vs 1,749.70 µs. Contiguous RoBaRaCoCh and MOP4CLXOR give 1.010× and 1.103×. A one-bank competing stream (731, XOR) drives both p99s to 944 ticks. Passing a relative test alone cannot establish acceptable latency.

## Modeled decode scenarios

[Ledger](token.csv), C12 stride four. Keep the propagated [Run 09](../09/REPORT.md) Arabic position-128 projection plans fixed. Replace only the attention term in [Run 10](../10/tokens.csv). These are cold-command software scenarios, not observed tokens or a model of plan evolution at long contexts.

| Context and policy | All host ms | Local projections + head ms | Also local attention ms | All-host / all-local | Foreground DDR/AXI B |
|---|---:|---:|---:|---:|---:|
| 512 N4.0 | 44.999 | 38.223 | 37.725 | 1.193× | 411,288,576 |
| 4,096 D4 | 65.472 | 57.129 | 52.717 | 1.242× | 620,020,736 |
| 4,096 N4.0 | 66.742 | 59.966 | 55.554 | 1.201× | 620,020,736 |
| 4,096 N3.0 | 61.002 | 55.121 | 50.710 | 1.203× | 564,970,496 |

N4.0 at 4,096 reduces host payload from 620,206,528 B to 240,381,888 B after placing projections and head locally, then to 1,949,120 B after moving attention. DDR stays fixed. D4 uses equal bytes and is faster, with worse [previous loss](../10/language.csv). N3.0 saves 55,050,240 DDR bytes by selection independently of placement. At 10 pJ per framed link bit, moving everything saves an estimated 51.01 mJ for N4.0 (5.10–102.01 mJ at 1–20 pJ). Added power of 0.918 W for 55.554 ms erases the central estimate. Moving attention alone after the other two saves 19.67 mJ, tolerating another 0.354 W averaged over the complete local scenario. No total energy or physical link measurement. If overlay transitions alone cost an extra 4.412 ms across 56 entries/exits, about 78.8 µs each, the marginal attention win vanishes. At 512 positions that allowance is only 8.89 µs.

## What survives design review

[FlashAttention-2](https://arxiv.org/abs/2307.08691) already studies attention work partitioning. [NeuPIMs](https://arxiv.org/abs/2403.00579) already assigns bandwidth-heavy attention to PIM. The defensible question is how much traffic and latency a finite memory-side engine removes when activation-steered projections, greedy projection and numerically fixed attention share its resources. The contribution under test is the controlled placement and service tradeoff. No priority claim for head partitioning or PIM attention.

[Audit](verification.txt) covers 1,172 new Ramulator jobs with 149,141,708 completed 64 B reads, zero new writes and 36 exact reruns. [Methods](METHODS.md) detail shared capacity and replication. An emulated KV260 endpoint would still use PS DDR from PL. Neither the host link nor physical bank control is established there. No in-DRAM arithmetic.

**Run 12.** Draft editable system and block diagrams for the core with optional attention, specify command ownership, scratch banking, handshakes, error drain and precision. Model whether the proposed physical ports, final reduction, normalization and mode switches sustain the assumed rates under stalls. Preserve host attention as a design alternative. Do not assume duplicate arrays for free. No hardware work.
