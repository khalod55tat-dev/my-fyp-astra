# 12 · What the memory-side cluster must sustain

20 December 2026 AM · Software study · A3.1 remains frozen

**Keep two 512 B plane-pair slots per slice. Keep the projection and greedy head as the core. Treat local attention as an option for saving link traffic, with no dependable latency claim.** The projection arithmetic and packet organization now agree. The earlier attention time assumed more vector overlap than this design has demonstrated.

[Editable architecture and control diagrams](BitSieve.drawio) · [Microarchitecture, memory map and worked operation](DESIGN.md) · [Reproduction](REPLAY.md)

## Matched placement

At 4,096 positions and N4.0, the more conservative software model gives **67.011 ms host vs 60.404 ms local (1.109×)**. Both consume 620,020,736 B of foreground DDR/AXI data. Host payload falls from 620,206,528 B to 1,949,120 B. This is a controlled placement result conditional on 9.6 GB/s host payload, 4.8 GB/s competing reads, a 240 MHz accelerator, ChRaBaRoCo with XOR and the Run 09 activation plans. All figures are estimates. Ordinary KV260 PL traffic still uses the shared PS DDR controller.

| [Scenario](tokens.csv) | All host ms | Endpoint projections + head ms | All local ms | Host / all local | DDR/AXI B |
|---|---:|---:|---:|---:|---:|
| 512 positions, N4.0 | 45.111 | 38.529 | 38.504 | 1.172× | 411,288,576 |
| 4,096, D4 | 65.741 | 57.591 | 57.567 | 1.142× | 620,020,736 |
| 4,096, N3.0 | 61.271 | 55.583 | 55.558 | 1.103× | 564,970,496 |
| 4,096, N4.0 | 67.011 | 60.429 | 60.404 | 1.109× | 620,020,736 |
| 4,096, N4.0, one slot | 77.948 | 78.293 | 78.268 | 0.996× | 620,020,736 |

Only the first and last execution columns assume a single matched cluster. The middle column isolates attention placement and may require a separate host array. With host attention the N4.0 link still carries 240,381,888 B at 4,096. At 10 pJ per framed bit, avoiding all three streams saves an estimated 51.01 mJ (5.10–102.01 mJ for 1–20 pJ). Incremental power above 0.844 W over 60.404 ms erases the central estimate. Link energy excludes compute, DDR and the additional local storage. N3.0 saves 55,050,240 DDR bytes through precision independently of placement. D4 beats N4.0 on time at equal DDR bytes but had worse [Run 09 log loss](../09/quality.csv), 2.926 vs 2.561 on 288 labels. No new text quality or physical power measurement.

## Correct the rate assumption

The [frozen packer](../../../model/golden/bitsieve_a3.py) stores **64 two-bit codes per beat**. A 32-lane nibble array must bring both planes together. The proposed slots alternate 32 cycles of fill with 32 of issue. The second slot costs just 2 KiB across four slices. [Projection trials](core.csv) now include clock alignment, three-cycle accumulator tail and the output staging bottleneck.

| 112 N4.0 projections | Host ms | Local ms | Placement |
|---|---:|---:|---:|
| One pair slot per slice | 31.824 | 32.175 | 0.989× |
| Two slots per slice | 24.859 | 21.721 | 1.144× |
| Full INT8 greedy head alone, two slots | 16.438 | 12.998 | 1.265× |

For two slots the projections deliver 9.00 vs 10.30 GB/s of useful foreground bytes. Mixed hit rates rise from 86.33% to 87.14%, conflicts fall from 12.15% to 11.18%, mean queue grows from 8.64 to 10.76 and competing late share rises from 3.754% to 3.912%. Background volume changes from 116.28 to 99.48 MB because each command ends at a different time. Only 26/112 projections and neither of two head seeds pass the [Run 08](../08/REPORT.md) competing-client test. A one-slot endpoint loses 68,261,300 summed slice-ticks waiting for slot reuse. Two slots remove those waits. These counters overlap across slices.

[Fixed-work layer 13 O](stress_summary.csv), six passage inputs × two ordinary seeds. Double buffering at period 32 gives 122.63 vs 104.87 µs. Lengthening the issue interval to 40 cycles leaves 1.139×. At 64 it falls to 0.993×. Extending only the pipeline tail from 3 to 12 cycles leaves 1.169×. A 19.2 GB/s host beats the endpoint 103.69 vs 104.76 µs. Concentrated competing reads at seed 731 pass the relative test while **99.07%** miss 256 ticks on both sides. Require an absolute service objective before making a shared-deployment recommendation.

## Why the token prediction changed

[Run 11](../11/REPORT.md) used 1,272 cycles per 256-position KV head tile and predicted 1.201× overall. The new [pass schedule](kv_cycles.txt) charges separate FP conversion, scaling, maximum, exponential, ordered accumulation, value quantization and output updates. It takes 1,676 cycles at width 16. Sustaining 9.6 GB/s requires consuming the average 66,560 B tile in 1,664 cycles. A slower consumer lets the host link hide almost entirely behind compute. [New attention runs](attention.csv) give 25.234 vs 25.206 ms, down from 25.005 vs 20.594 ms in the overlap scenario. Width eight gives 29.774 vs 29.745 ms. These are alternative schedules, not evidence that fusion is impossible.

The local attention advantage is 28.34 µs before mode changes. With 56 extra switches at 16 cycles each it becomes 24.61 µs. At **122 cycles per extra switch** it disappears. The [transition sensitivity](control.txt) includes a hypothetical full scratch clear. The output link has a separate limit. A 4 × 36-bit read supplies 4.32 GB/s, well below 9.6 GB/s. Charging that read after the matrix adds 0.1975 ms to all local projections combined. Host vectors consume their locally staged results directly. Overlapping result transmission with matrix execution is left open.

## Verification and scope

* [Summary](summary.txt) covers 1,790 new Ramulator jobs, 121,074,808 completed 64 B reads, no new writes and no pending transactions. [38 reruns](verification.txt) matched every column, with 37 unique jobs. Repeated baseline checks are excluded.
* [Independent pair decoder](checks.txt) reproduced 18,432 saved reference output integers across six activation inputs and three policies. Exhaustive two-plane code and activation checks passed all 8,192 cases. The [bank and capacity model](scratch.txt) fits the core into 201,088 logical bytes. Physical banking and clock closure remain unverified.
* [Result tests](pack.csv) round-tripped 144 signed streams with random stalls and initial pauses up to 2,048 cycles. A separate abstract command model exercised 18,048 commands including 64 fault drains. It cannot establish protocol correctness for malformed bursts or missing responses.

[NeuPIMs](https://arxiv.org/abs/2403.00579) already places bandwidth-heavy LLM work in PIM, and [T-MAC](https://arxiv.org/abs/2407.00088) demonstrates low-bit execution on capable hosts. Claim neither local attention nor low-bit execution as original. The defensible experiment asks when placing activation-guided gathers, exact reductions and greedy ranking behind a constrained link helps after accounting for finite service and buffer limits.

**Run 13.** Challenge this recommendation with an independently reconstructed full command ledger and a policy for protecting the competing client. Test the best host along with the endpoint, including a faster link, an explicit absolute deadline, realistic admission and a safe fallback. Recheck layout feasibility, error cases and novelty before the Run 14 PDF design review. Software only. No hardware work or CI.
