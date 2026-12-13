# What BitSieve can claim

## Physical boundary

The KV260 implementation targets FPGA programmable logic (PL). The processing system (PS) owns the DDR controller. The PL issues selected reads via HP0–3. All accepted weight and scale bytes still cross the external DDR channel. AMD documents shared access by HP1 and HP2 to XPI 4. Independent simulated ports cannot establish delivered board bandwidth.

The PL makes fetch decisions before issuing AXI addresses. It stores plans, activation words and partial sums next to the arithmetic. That is a defensible memory-centric design and a prototype for studying near-memory scheduling. No arithmetic is placed inside a DDR chip, DIMM or PS memory controller. For a strict near-memory experiment, put an explicit bandwidth-limited host link in front of the engine and measure traffic on both sides. Compare host-fetched weights with memory-side execution returning results. An emulated boundary must be labeled as such. A physical near-DRAM claim requires a different placement.

The recommended thesis title is **BitSieve — An Activation-Steered FPGA Accelerator for Reducing DDR Traffic in LLM Decoding**. If retaining NMP terminology, use **An FPGA Study of Activation-Steered Weight Fetching for Near-Memory LLM Decoding** and define the boundary on the first slide.

## Closest work and the experiment it motivates

This is a targeted literature review using the linked papers, abstracts and AMD documentation. It establishes overlap and experimental controls. It cannot establish worldwide priority. Check publication status before submitting the thesis.

| Source | Overlap and consequence |
|---|---|
| [Mutlu et al., A Modern Primer on Processing in Memory](https://arxiv.org/abs/2012.03112) | Physical proximity and avoided movement define the boundary. Name each bus carrying the data. |
| [FPGA near-memory computing survey](https://www.ccrc.wustl.edu/~roger/565M.s23/3547658.pdf) | Stacked-memory and DIMM-side FPGA designs illustrate materially different memory paths. A conventional DDR-attached FPGA needs an explicit qualification. |
| [AMD UG1085, PL–PS interfaces](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PL-PS-Interface-Specifics) and [PS mapping](https://docs.amd.com/r/en-US/ug1085-zynq-ultrascale-trm/PS-System-Registers) | Verify contention on HP1 + HP2 and compare HP0 + HP3. Four AXI interfaces do not give four independent DRAM channels. |
| [Li et al., embedded FPGA decoding](https://arxiv.org/abs/2502.10659) | Same KV260 platform. Compare bandwidth utilization, clocks, precision and model geometry before comparing throughput. |
| [GRINQH](https://arxiv.org/abs/2606.23419) | Direct overlap in activation-guided channel precision and nested representation. Compare selection at equal bytes. Its reported GPU kernels are a different execution target. |
| [SpAx](https://arxiv.org/abs/2610.02598) | Retain, approximate and skip already appear in offloaded inference. The three actions cannot carry the novelty claim. |
| [TEAL](https://arxiv.org/abs/2408.14690) | Magnitude sparsity supplies a skip-only control. Match total bytes and recalibrate thresholds independently. |
| [Any-Precision LLM](https://arxiv.org/abs/2402.10517) and [MatQuant](https://arxiv.org/abs/2502.06786) | Reusable precisions and nested quantization have prior art. Distinguish stored precision from bits fetched. |
| [BitNest](https://arxiv.org/abs/2610.02800) | Base-plus-residual representations also support speculative verification. BitSieve spends bytes per column inside one GEMV. |
| [StrataFlux](https://arxiv.org/abs/2611.08363) | Refinement delivery and reuse span memory tiers. Compare traffic, delivery stalls and reuse at a specified boundary. |
| [FlightLLM](https://arxiv.org/abs/2401.03868) | A useful reference for sparse mixed-precision FPGA mapping. Separate matrix-level evidence from an integrated decoding pipeline. |
| [PowerInfer](https://arxiv.org/abs/2312.12456) | Hot-neuron placement is an alternative use of activation information. Benchmark dynamic selection against a fixed hot-column mask. |

**Candidate contribution.** Quantify the joint effect of exact per-vector tier counts, one plan replayed across tiles, a memory layout that never requests unselected residuals, and local activation reuse under real backpressure. Treat each part as an ablation. A fair baseline retains the same head, context, weights, clock, number of ports and prompts. The independent magnitude test below is a control, not a reimplementation of another paper.

## What the experiments say

The host supplied the same saved layer-0 QKV weights, activation and scales to both configurations. D4 uses only the base nibble for every column. N3.0 reads 731 base and 37 residual columns. Per tile at zero gap, selected bytes are 512 × (731 + 37) = 393,216. Eight scale blocks add 8,192. Two tiles yield 802,816. D4 yields 1,064,960. The same packed image holds residuals in both tests. The dense test leaves them unread.

![Physical layout and address calculation](../../diagrams/astra/S5_Layout.png)

| In-flight limit per port | Seed | D4 cycles | N3.0 cycles | Ratio D4 / N3.0 |
|---:|---:|---:|---:|---:|
| 4 | 7 | 37,344 | 28,744 | 1.299 |
| 8 | 7 | 21,714 | 16,682 | 1.302 |
| 16 | 7 | 18,584 | 14,501 | 1.282 |
| 16 | 1 | 18,644 | 14,458 | 1.290 |

With a hypothetical 250 MHz clock, seed 1 gives 14.06 GB/s of selected payload for D4 and 13.60 GB/s for N3.0. The sparse engine finishes sooner because it needs fewer bytes. **Selected payload per second fell slightly.** Dense-equivalent work per second rose 1.29×. No physical bandwidth increase is implied. In the promotion case 472,064 bytes include 327,680 selected, 8,192 scales and 136,192 bridging gaps. Even at zero gap, the number of active scale groups varies.

### Equal-byte numerical control

Run [compare.py](../../sim/astra/compare.py) to unpack the committed DDR images and independently reconstruct the integer reference. Exact magnitude selection uses the kth absolute value with column order for ties. Both policies have identical tier counts and total bytes in each pair. Relative error is the Euclidean norm of the y_int difference divided by the norm of the all-refined output. For M0 only the all-base target is available.

| Snapshot | Bytes each | Changed columns | Histogram / exact entries | Histogram / exact error |
|---|---:|---:|---:|---:|
| L0 QKV N3.0 | 802,816 | 52 | 240 / 246 | 0.11424 / 0.10911 |
| L13 O N3.5 | 933,888 | 62 | 449 / 455 | 0.11847 / 0.11505 |
| L27 down S2.5 | 1,007,616 | 0 | 98 / 98 | 0.00000 / 0.00000 |

Exact selection wins two numerical comparisons. The histogram saves six plan entries in each. The third vector has enough zeros that skipping changes no result. These are three local examples with integer targets, insufficient to estimate language quality. Next, test a finer comparison only within boundary bins, then measure the timing and quality cost across unseen prompts. Preserve the original policy as the control.

### Earlier quality and head results

[Run 7](../../research/reports/2026-12-06_Run7_AM_report.md) reported held-out Wiki KL of 0.255 nested, 0.469 dense RTN and 0.291 dense GPTQ. Relative reductions are about 46% and 12%. These are historical software results. [Run 17](../../sim/2026-12-11_run17_head_screen/) evaluated the two-pass head separately. A modelled full-token speedup that changes both the matrices and the LM head cannot be attributed to matrix selection alone.

### Energy and area evidence

With REUSE_X off, the layer-0 case enabled 49,152 operand reads. With it on, it enabled 568, saving 98.84% of those local reads at identical cycles and outputs. Comparators, fanout and BRAM width cost energy. Measure matched energy per matrix on the same rail. The saved enables cannot be converted into watts directly.

The standalone 1,040-byte winner layout needs 133,120 bytes and 640 reads on 128 stored Run-16 IDs. A padded 1,280-byte layout needs 163,840 and 640. A tightly packed 1,034-byte layout needs 134,208 and 643 under separate 16-byte-aligned row fetches. Sharing adjacent reads could change that comparison. Relative to 1,280, the 1,040 stride saves 18.75% transfer and 36,464,640 storage bytes across the vocabulary. The proposed variable-length response path remains unintegrated.

Yosys 0.52 with synth_xilinx xcup, no pads or clock buffers, maps the matrix top to 65,731 LUT1–6 primitives, 10,501 flip-flops, 1,117 RAM32M16, 53 RAMB18E2 and 18 DSP48E2. [Before](../../sim/astra/results/xcup_before.txt) and [after](../../sim/astra/results/xcup_bram.txt) the single-read-port change, the mapped RAM64M8 count fell from 325 to zero at the cost of nine extra RAMB18E2. The [final default build](../../sim/astra/results/xcup.txt) reports 52,638 estimated logic cells. The [optional build](../../sim/astra/results/xcup_zero.txt) uses 64,435 LUT1–6 and the same DSP and BRAM counts. Mapping changes with elaboration, so this comparison does not isolate the added gate cost. LUT primitives, distributed memories and estimated logic cells are different units. Resource packing, timing and power require Vivado and hardware. Logs include memory inference and cell port width warnings. The structural check passed.

## Exact zeros after quantization

The optional [zero-elision experiment](../../sim/astra/results/zero_rtl.txt) uses only exact zeros. In the layer-27 down projection 2,580 of 3,072 saved x values are zero. The baseline selected 1,920, including 1,428 zeros. Removing those requests leaves 492 columns. Scale bytes stay at 24,576. Traffic is 276,480 versus 1,007,616 bytes (−72.56%). The RTL took 6,204 versus 19,044 cycles. Each of the 1,024 results matched the original integer reference. Plan length increased from 98 to 384 entries. The two other RTL snapshots had no savings.

In a separate [one-tile sensitivity study](../../sim/astra/results/zero_by_vector.csv) on the single Run-19 prompt, only two of twelve N3.0 snapshots improved. Those two down projections drove a 12.06% aggregate reduction, with 4,682 versus 4,281 plan entries. N3.5 improved three of twelve and S2.5 improved one. Check prompt and layer distributions, BRAM traffic and full command time before enabling the feature globally. Generic zero skipping is established prior art.
