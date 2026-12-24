# 09 · Does the placement result survive propagated quantization?

18 December 2026 PM · BitSieve · Software research only

**Result.** N4.0 reduces mean loss versus D4 at equal DDR traffic. With the 12-read limit, moving N4.0 projections and the INT8 head saves 6.78 ms per modeled token (1.187×). Only 23 of 112 projections meet the competing-client test against the equally capped host. Keep studying shared service.

## Quality changes which placement comparison matters

The [previous study](../08/REPORT.md) timed a quantized fetch policy on floating-point activations. Here each projection's output feeds the next operation. Compare placement **within a policy**, then use the quality results to judge whether that policy is worth accelerating. The six [new passages](texts.json) cover English, Arabic, Malay, Python, mathematics and technical prose. None was used in Run 05. All results below use 288 teacher-forced next-token labels at three bands of prefix lengths, up to 128 tokens. See [methods, sources and reproduction](METHODS.md).

| Model path | NLL in nats ↓ | Sample perplexity ↓ | KL from FP ↓ | Same top ID as FP | Correct next ID |
|---|---:|---:|---:|---:|---:|
| Floating reference | 2.4864 | 12.018 | 0 | 288 | 143 |
| Floating body, INT8 head | 2.4990 | 12.170 | 0.0032 | 277 | 144 |
| D4 | 2.9261 | 18.655 | 0.4964 | 204 | 128 |
| N3.0 | 2.7315 | 15.357 | 0.2800 | 213 | 129 |
| N4.0 | 2.5606 | 12.944 | 0.1152 | 232 | 136 |
| R4.25 | 2.6283 | 13.850 | 0.1597 | 224 | 139 |

**N4.0 wins on mean log loss among the four quantized bodies.** At fixed nibble count it swaps some base columns for residuals. The improvement over D4 ranges from 0.279 to 0.410 nats when any one passage is removed. N3.0 also beats D4 on every passage while requesting fewer nibbles. The head-only comparison suggests that projection quality is the greater issue. The errors can interact, so avoid adding the two errors.

**Counterexample to always fetching every base.** R4.25 keeps all base columns and refines the top sixteenth. It gets three more actual labels right than N4.0 and has lower loss in the latest prefix band (2.622 versus 2.641), English and maths. But it spends extra reads and loses 0.068 nats on average. N4.0 retains its mean-loss advantage when any single passage is omitted. Do not infer a reliable ranking on other datasets or generated text. The three bands contain different targets, so their differences cannot be assigned solely to context length. [All scores and omissions](quality.csv).

**Selection feedback is material.** Across the six final positions and all 112 matrices, the fraction of columns switching tiers relative to the same policy on FP inputs is 21.86% for N3.0, 16.48% for N4.0 and 2.52% for R4.25. Of originally refined columns, 25.85%, 18.45% and 20.19% respectively lose that status. Total budget is fixed. The highest observed plan counts are 775, 750 and 230 compared with the [4,128-entry bound](../../../docs/astra/ENGINE.md). Small plan counts alone say little about log loss. [Activation comparison](churn.csv).

The frozen NumPy SwiGLU expression issued an overflow warning in exp at layer 26. For large negative gates, a positive infinite denominator yields zero. In FP32 the magnitude of the exact gate before multiplying by the up branch is below 3 × 10⁻³⁷ in that regime. All checked block outputs and log probabilities were finite. No bound on the full downstream effect is claimed. [Execution log](quality.log). This run does not test position zero, a [known sensitivity](../../../docs/A3_BitSieve_Architecture_Spec.md).

## Placement on the resulting plans

[Token ledger](token.csv) · one new Arabic position at prefix length 128 · all 112 projections · same full INT8 greedy head on both sides · effective 9.6 GB/s link · ChRaBaRoCo plus XOR · continuous 4.8 GB/s competing reads · eight slots per slice. The head uses prior verified timing because its read pattern is fixed. A common 1.8 ms allowance covers other work. Values are modeled milliseconds. Open and C12 apply the indicated admission policy to **both** sides.

| Policy | Open host / NMP | C12 host / NMP | C12 placement | Foreground DDR/AXI B each | Host link B at host |
|---|---:|---:|---:|---:|---:|
| D4 | 41.811 / 30.449 | 41.811 / 33.468 | 1.249× | 381,405,184 | 381,419,648 |
| N3.0 | 37.327 / 28.309 | 37.341 / 31.460 | 1.187× | 326,354,944 | 326,549,696 |
| N4.0 | 43.061 / 32.554 | 43.081 / 36.305 | 1.187× | 381,405,184 | 381,589,184 |
| R4.25 | 44.343 / 33.535 | 44.377 / 37.390 | 1.187× | 395,167,744 | 395,238,144 |

NMP link payload is **1,764,544 B for every row**. That is 200,704 projection input bytes, 1,548,288 packed output bytes, 14,336 command and completion bytes and 1,216 head bytes. DDR savings across the two sides of any row are zero. Changing D4 to N3.0 removes 55,050,240 B, all from steering. N4.0 spends the same foreground bytes as D4 yet takes 2.837 ms longer at NMP under C12. Planning accounts for 0.595 ms. The balance lies in stream service including dispatch imbalance and ordering. Host-side N4.0 also sends 169,536 B of padded plans.

**Factor the N4.0 result.** The matched host spends 24.843 ms on projections and 16.438 ms on the head. Moving only the projections gives 39.745 ms total. Moving only the head gives 39.641 ms. Moving both gives 36.305 ms, with 21.507 ms in projections and 12.998 ms in the head. The head supplies 50.8% of the savings. The steered projections alone improve 1.155×. Another 29.8 µs per projection at NMP would exhaust their advantage. An extra 31.46 ms of common token work reduces the combined ratio to 1.10×. At an assumed 10 pJ per framed link bit, avoided transfer energy is 31.34 mJ (3.13–62.67 mJ at 1–20 pJ). Extra endpoint power of about 0.86 W would consume the central estimate. Total energy is unknown.

**Stale trace control.** With identical inputs before quantization feedback, the FP-derived N3.0 plan projects 1.188× under C12. Propagated N3.0 yields 1.187×. Aggregate stability conceals an average absolute 2.28% and maximum 8.01% timing change per NMP projection. Joint quality and timing evaluation needs the actual plans.

**Interference remains unresolved.** C12 N4.0 useful projection throughput rises from 9.00 to 10.40 GB/s moving to the endpoint. Mean read queue occupancy rises from 8.64 to 10.77. Row hit share changes from 86.37% to 87.18%, conflicts from 12.11% to 11.13%. The other client transfers 195,094,016 vs 161,780,096 B due to unequal foreground durations. Capping NMP drops its competing p99 from 568.4 to 447.7 ticks and the fraction over 256 ticks from 13.97% to 3.91%. Yet only 23/112 projections satisfy both comparative targets against the capped host, versus 111/112 against the unrestricted host. [Paired observations](paired.csv). Avoid claiming isolation.

## Equal-work challenge and decision

[Fixed background work](mapping.csv) on layer 13 O, two seeds × six final positions per steered policy. C12 N4.0 means are host / NMP in µs. RoBaRaCoCh contiguous gives 127.39 / 110.30, ChRaBaRoCo XOR 122.49 / 104.13 and MOP4CLXOR contiguous 143.24 / 134.94. Individual ratios span 1.050–1.198×. The data-independent dense control actually loses on two configurations (0.998× and 0.997×). The token result should not be generalized to every kernel or physical memory topology.

[Audit](summary.txt) covers 2,540 jobs with 99,499,604 completed 64 B reads, zero writes and no pending reads. [129 reruns](verification.txt) matched every field. [Packed replay](packed.txt) matched all 24,576 layer 13 outputs on the six final positions across four policies, in addition to 21,504 sampled projection outputs and all 151,936 saved-input head results. These checks exclude repeated baseline replays from the new counts.

**Carry N4.0 as the quality-oriented control and N3.0 as the traffic-oriented control.** Keep D4 frozen. Deprioritize R4.25 given its aggregate cost. No quality target was supplied. [TEAL](https://arxiv.org/abs/2408.14690) already uses activation magnitude for sparsity and BitSieve already had N4.0. The contribution tested here is whether a local planner and reducer still avoid link traffic and save time against a matched host once selection depends on earlier quantized results. Dense placement also wins in the token scenario. There is no evidence that activation steering is necessary for NMP, or that it amplifies the token placement gain.

**Run 10.** Challenge the 1.8 ms allowance. Price the host-resident vector and KV path at multiple context lengths, with realistic shared commands and backpressure. Compare moving just the head, just the projections and both. Stress the first few positions separately before selecting a default precision. Preserve the cap bypass. Keep all work in software. KV260 can emulate the link, ordinary PL access to PS DDR does not put compute in DRAM. No hardware work or CI.
