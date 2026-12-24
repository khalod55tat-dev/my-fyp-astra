# 13 · When does near-memory placement still win?

20 December 2026 PM · BitSieve · Pre-RTL software study

**Decision.** Keep the two-slot plane decoder and local greedy reduction. Use a three-burst global limit (B3) as the conservative shared-memory reference for the design review. At 6.4 GB/s this configuration gives a **1.141× modeled placement speedup**. At 9.6 GB/s the same endpoint is **0.43% slower** than the host. Do not claim an unconditional speedup or readiness for hardware. A3.1 is unchanged.

[Design amendment and future verification](REVIEW.md) · [Prior-art challenge](NOVELTY.md) · [Replication and definitions](REPLAY.md) · [Updated B3 diagrams](BitSieve_B3.drawio)

## The event that frees a credit matters

The Run 12 C12 policy counts 64 B reads waiting for a DRAM callback. An endpoint can instead reserve one credit on admission of a 256 B burst and release it only after receiving the last ordered beat. Four modeled 128-bit return ports feed the endpoint at 240 MHz, with separate downstream FIFO and host-link stalls. B3 and C12 can each admit up to 768 B of outstanding data, but they refill the window at different times. Holding one credit for four complete lines suppresses concurrency. [Bridge model](bridge.py).

For evaluation, a competing client's per-command p99 must be at most 512 controller ticks (426.7 ns) and no more than 4% of its bursts may take over 256 ticks (213.3 ns). This is an engineering sensitivity test selected for this study. No client supplied an SLA. A row passes only when every read job meets both targets. There are 112 projections, 28 attention reads and two alternative head seeds. Only one head runs per token, averaged across the two seeds. Write and idle phases are outside this test.

| At 9.6 GB/s, 4,096 positions, N4.0 | Host ms | Near ms | Host / near | Host pass | Near pass |
|---|---:|---:|---:|---:|---:|
| C12, original path | 66.994 | 60.388 | 1.109× | 136/142 | 106/142 |
| C12, add ordered ports only | 67.002 | 60.392 | 1.109× | 135/142 | 107/142 |
| B3, release at final beat | 86.186 | 86.560 | 0.996× | 142/142 | 142/142 |
| B4 | 68.027 | 68.080 | 0.999× | 132/142 | 136/142 |
| B5 | 66.999 | 62.904 | 1.065× | 31/142 | 33/142 |
| B6 | 66.983 | 60.009 | 1.116× | 4/142 | 1/142 |

[Full ledger](tokens.csv) and [individual commands](commands.csv). Adding only the serialized return path costs 0.004 ms locally. The credit rule explains most of the change. Do not use the fastest B6 figure as a service-compliant result. At B4 the aggregate local late share is 3.846%, yet six jobs fail. If the 4% ceiling becomes 5%, B5 is the fastest passing tested burst cap at both sites. At 3.75% none of B3–B6 qualifies. The [threshold sweep](frontier.csv) changes the test, not the architecture.

## Where the link is actually limiting

| B3, 4,096 positions | Payload GB/s | Host ms | Near ms | Ratio | Foreground DDR/AXI B |
|---|---:|---:|---:|---:|---:|
| D4 | 6.4 | 97.834 | 84.084 | 1.164× | 620,020,736 |
| N4.0 | 6.4 | 98.807 | 86.581 | **1.141×** | 620,020,736 |
| N3.0 | 6.4 | 90.227 | 78.998 | 1.142× | 564,970,496 |
| D4 | 9.6 | 83.671 | 84.062 | 0.995× | 620,020,736 |
| N4.0 | 9.6 | 86.186 | 86.560 | 0.996× | 620,020,736 |
| N3.0 | 9.6 | 78.605 | 78.977 | 0.995× | 564,970,496 |

All six B3 pairs pass all 142 ordinary read jobs on both sides. The new 6.4 GB/s point tests a constrained link after seeing the 9.6 GB/s results. It is not a board specification. C12's placement crossover is bracketed between 10.97 and 12.8 GB/s. B5 loses narrowly at 10.97 GB/s and by about 0.6% at 19.2 GB/s. B3's measured-in-model bracket is 6.4–9.6 GB/s. No continuous interpolation is assumed.

At B3, N4.0, 6.4 GB/s, projections take 36.211 vs 32.647 ms, the full head 24.655 vs 20.841 and attention 37.477 vs 32.630. Projection bandwidth is 6.18 vs 6.85 GB/s. Mixed row hits are 84.08% vs 84.76%, conflicts 14.52% vs 13.86% and mean queue occupancy 5.88 vs 6.36. At the same competing arrival rate, total background reads fall from 468.94 to 408.42 MB as execution shortens. This is a rate-controlled comparison. The head and attention are deliberately dense. The projection-only gain of about 3.56 ms is the relevant margin for the activation-steered core.

**Check against a stronger host.** N4.0 reduces host-link payload from 620,206,528 to 1,949,120 B at identical foreground DDR bytes. Even perfect overlap needs 96.907 ms to carry those host bytes over the assumed shared serialized 6.4 GB/s link. That gives a 1.119× floor versus this modeled near time, conditional on the host traffic contract. A host that could eliminate about 66.09 MB per token, or sustain 7.16 GB/s with ideal overlap, escapes that particular bound. Neither condition by itself establishes a win. A different cache budget, direct attached memory or separate full-duplex traffic needs a new comparison.

**Energy and quality.** At 10 pJ per framed link bit the N4.0 estimate is 51.01 mJ avoided per token. Across 1–20 pJ/bit it is 5.10–102.01 mJ. Just 0.589 W of additional average power during the 86.581 ms near case erases the central saving. This excludes local SRAM, compute, DDR and leakage. D4 has equal projection bytes to N4.0 and is faster here. N3.0 removes 55,050,240 foreground DDR bytes through selection. [Run 09](../09/quality.csv) reported 2.926, 2.561 and 2.732 nats for D4, N4.0 and N3.0 respectively on 288 labels. [Run 12](../12/checks.txt) checked the paired arithmetic. This run changed admission and timing only. No new language score or long-context quality claim.

## Fixed work and failure cases

[Follow-up layer 13 O](held_summary.csv), six existing activation inputs × five traffic seeds distinct from the pilot, matched competing burst counts. At B3 the host and endpoint take 176.49 vs 152.92 µs at 6.4 GB/s (1.154×) and 151.71 vs 152.81 µs at 9.6 GB/s (0.993×). All 30 ordinary pairs at each rate pass. For a separate one-bank stream (797), **zero of six** pass on either side at either rate. At 6.4 GB/s both show 98.79% late and p99 up to 942 ticks. [Pilot and additional stress](fixed.csv) retain the earlier seed 731 failure. Passing an equal-host comparison cannot justify an isolation guarantee.

## Accounting audit and next decision

[Independent ledger](ledger.py) reconstructed all 12 matched Run 12 totals and bytes before applying corrections. Run 10's vector allowance included one 168-cycle final attention normalization already. Run 12 added it again. Remove 4,704 cycles, allow 15 instead of eight cycles for the parallel budget scan on each steered projection, and include one extra head-to-projection transition for steady-state tokens. Net change is −16.267 µs for N4.0 and N3.0 or −19.533 µs for D4 at each site. [Reconciliation](reconstruction.csv). These small corrections do not explain the larger service result.

The [audit](counts.csv) covers 4,971 new Ramulator jobs, 446,767,080 completed 64 B reads and 64,231,008 foreground bursts through the ordered ports. New traces are read-only. Reuse the previously verified appends. The experiment is a cold-command model with fixed activation plans. No KV260 timing, guaranteed bank allocation or in-DRAM execution is implied.

**Run 14.** Deliver the final PDF review and cumulative package. Include both B3 outcomes, the isolated C12 control, the failed bank-concentrated service case and the [prior-art limits](NOVELTY.md). Use the updated B3 diagrams in this directory. The earlier Run 12 labels are historical. Preserve the 1.29× single-matrix provenance and separate precision from placement. End at design review. No hardware work.
