# 10 · When is KV placement worth the hardware budget?

19 December 2026 AM · BitSieve · Research and software only

**Decision.** Preserve the option for local attention, conditional on available memory parallelism, compute and shared service. At 4,096 positions, moving attention alone saves more time than moving either the N4.0 projections or the full INT8 head alone. At 128 positions it saves only 0.138 ms. Do not commit to a separate attention engine or change frozen A3.1. The 64-position block is the leading smaller-buffer experiment. Its numerical differences and the competing client's delays remain unresolved.

## Replace the common time allowance

[Run 09](../09/REPORT.md) used 1.8 ms beyond projection and head timing. Replacing that term with the repository vector model, actual KV read traces, separately drained writes and control costs gives **1.402 ms** for host attention at 128 positions and **25.475 ms** at 4,096. All results here are software predictions. [Methods and reproduction](METHODS.md) detail the limits. These are fixed-plan scenarios, using Run 09's N4.0 projection traces across contexts to avoid conflating a change of attention placement with new sparsity. No long-context quality claim follows.

| Context | All host ms | Local projections + head ms | Also local attention ms | Host / all local | Attention alone saves ms |
|---:|---:|---:|---:|---:|---:|
| 128 | 42.683 | 35.907 | 35.769 | 1.193× | 0.138 |
| 512 | 45.012 | 38.236 | 37.706 | 1.194× | 0.530 |
| 2,048 | 54.330 | 47.554 | 45.456 | 1.195× | 2.098 |
| 4,096 | 66.755 | 59.979 | 55.791 | 1.197× | 4.189 |

[Factorial ledger](tokens.csv). Both sides have the same 32-position experimental attention blocks, two buffers, 128 MACs/cycle, eight response slots per slice and a 12-line read cap (C12). Assumed 240 MHz accelerator, DDR4-2400R, ChRaBaRoCo plus XOR, 9.6 GB/s payload link, 4.8 GB/s competing reads. Cold commands with reset between stages. The local projection planner uses quantized activation bins to select base and residual reads. Attention consumes all cached positions. No attention pruning.

**Placement crossover.** The head saves 3.440 ms and projections 3.336 ms. Additional simulations [bracket](cross.csv) both crossovers between 3,072 and 3,584 positions. Linear interpolation suggests about 3,260 positions for projections and 3,360 for the head. These are conditional rankings, not a universal context threshold. Chaining the local attention result directly to the O planner saves only another 116,480 link bytes and 12.13 µs. Defer the extra control coupling.

**Data movement at 4,096.** Both paths transfer 620,020,736 foreground DDR/AXI data bytes including 238,551,040 KV read bytes and 64,512 append bytes. All-host link payload is 620,206,528 B. Local projections and head still leave 240,381,888 B on the link. Moving attention too leaves 1,949,120 B. At 10 pJ/framed bit the combined saving is 51.01 mJ, or 5.10–102.01 mJ across 1–20 pJ/bit. Another 0.91 W over 55.791 ms would erase the central estimate. The extra attention placement alone accounts for 19.67 mJ. Shared traffic, local SRAM and compute energy are unmeasured. A KV260 rate-limited emulation cannot establish physical near-DRAM energy or in-DRAM operation.

**Precision control.** D4 and N4.0 read identical foreground DDR bytes here. D4 achieves 1.237× placement at 4,096 with 52.953 ms local time. N3.0 reaches 1.198× at 50.946 ms, using 55,050,240 fewer bytes through selection. Activation steering does not explain the matched placement gain. D4's quality cost remains substantial.

## Try to break the result

* At 512 positions with fixed competing work, the layer-13 attention kernel takes 116.99 µs host versus 97.99 µs local. A 19.2 GB/s host wins narrowly, 97.54 versus 97.76 µs. Contiguous ChRaBaRoCo loses locally even at 9.6 GB/s (223.13 versus 223.56 µs). RoBaRaCoCh contiguous gives 1.193× and MOP4CLXOR contiguous 0.998×. For bank-concentrated competing traffic with XOR, mean competing p99 reaches 948 controller ticks at NMP. [Sweep](sweep.csv).
* At 2,048 positions with 32-position blocks, two buffers and fixed competing work, moving from 128 to 64 MACs/cycle on both sides collapses the ratio from 1.200× to 1.002×. A single buffer at 128 MACs/cycle gives a seemingly better 1.232× but worsens absolute NMP time from 374.79 to 655.52 µs. Compare absolute latency and service alongside the ratio.
* At 4,096, the primary 32-position stream sustains 9.53 GB/s host versus 11.45 GB/s local. Mean read queue rises from 7.78 to 10.24. Hits rise from 88.30% to 89.26%, conflicts fall from 10.27% to 9.14%. Competing arrivals differ by duration (120.06 versus 99.90 MB). [Counters](attention.csv). All 28 addresses map to just two timing patterns under the repeated seeds. Treat these as two interference samples. The [independent stream retest](distinct.csv) assigns 28 different seeds.
* At 4,096, C12 and 64-position blocks, 28 distinct streams give 25.160 versus 19.729 ms for attention. Only **1/28** passes the Run 08 competing-burst test against C12 host (p99 within +5%, no increase in share over 256 ticks). The late fraction rises from 3.690% to 3.863%. C8 NMP passes 28/28 against the C12 host, but only 4/28 against C8 host. Equal C8 cuts placement to 1.066×. No latency-isolation guarantee.

## Buffer size changes the numerical contract

| Positions per block | Double buffer | Host attention ms | Local attention ms | N4.0 all-host / all-local ms |
|---:|---:|---:|---:|---:|
| 32 | 130 KiB | 25.019 | 20.830 | 66.755 / 55.791 |
| 64 | 260 KiB | 25.161 | **19.729** | 66.897 / **54.690** |
| 256 frozen block size | 1,040 KiB | 26.012 | 20.171 | 67.748 / 55.132 |

Primary seeds at 4,096. Replace only the attention term in the first table using [cross.csv](cross.csv). Larger blocks amortize running-state updates but delay first compute. The 256-position ratio looks better partly because the host is slower. At a strict 256 KiB allocation, even two 64-position buffers alone do not fit.

**Correctness.** The three archived 300-position KV images reproduce all 6,144 reference FP32 output words at block size 256. The masked physical cache reconstruction and host give identical outputs at each tested size. Smaller blocks alter the U8 probability scale and rounding schedule. At size 32 relative L2 error versus 256 ranges from 0.281% to 0.901%, with 80 to 200 of 2,048 next-projection INT8 entries changed per image. [Byte replay](packed.txt).

**Language test.** Six Run 09 passages, 384 next-token targets per band, no generation. At lengths 1–64, average negative log likelihood in nats is 2.583 FP, 3.088 D4, 2.940 N3.0, 2.781 N4.0 (32), 2.773 N4.0 (256) and 2.735 N4.0 with floating attention. For the six length-one cases N4.0 KL from FP is 0.834 versus 0.137 at lengths 2–4. Floating attention still gives 0.831 at length one. Investigate projection and activation error before blaming KV. [First band](language.csv).

At lengths 65–128, switching N4.0 from 256 to 64 changes **60/384** winners and worsens mean loss from 2.587 to 2.630, although correct labels rise from 180 to 189. Malay loss increases 0.137 while Python improves 0.057. [Second band](extended.csv). Different metrics disagree. No quality-equivalence inference. The floating SwiGLU exponential overflowed for large negative gates in layer 26. All checked block outputs and log probabilities stayed finite. Scores reflect propagated quantization plus floating residual operations, not a fully bit-exact decoder.

## Evidence and next decision

[FlashAttention](https://arxiv.org/abs/2205.14135) establishes blocked attention with IO-aware tiling. [NeuPIMs](https://arxiv.org/abs/2403.00579) already partitions attention and dense computation between processors. The contribution under test is a controlled comparison of where to spend endpoint resources when activation-steered gathers and attention compete for the same finite interface. Neither tiling nor moving attention alone establishes novelty.

[Audit](verification.txt) covers 1,152 new jobs, 111,234,968 completed reads and 8,064 verified writes, all 64 B. 78 sampled jobs matched all fields. Baseline checks and discarded partial runs excluded. The earlier hardware plan remains superseded.

**Run 11** should test a common resource envelope for the local projection, head and attention paths. Compare the 32-position two-buffer option with a schedule preserving 256-position probability grouping under a tight SRAM budget. Include a well-provisioned host, distinct seeds and a strict shared-client test. Keep host attention as fallback if resource or quality costs dominate. No hardware work.
