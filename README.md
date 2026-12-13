# BitSieve · Astra

**An activation-steered FPGA accelerator for reducing DDR traffic in LLM decoding**

Khalid Ahmed Elzubair Ahmed • UTM Faculty of Electrical Engineering • FYP2 • 14 December 2026

This independent development line starts at `98eb840`. It preserves the A3.1 architecture and targets a measured Qwen3-0.6B matrix operation on Kria KV260. The implemented entry point is [bs_matrix](rtl/bs_matrix.sv). The reference decoder, separate STREAM path and proposed SoC are at different stages of completion.

![Connected matrix datapath](diagrams/astra/S3_Engine.png)

## What works today

The RTL accepts a descriptor and an activation scratchpad, selects columns, builds a plan, requests weight planes and scales through four read ports, and produces four signed 36-bit results per accepted beat. A consumer may stall. The simulation provides the memory and consumer. A separate address generator handles winning vocabulary row IDs.

| Layer 0 QKV, 2,048 × 1,024, seed 1 | Dense INT4 | Nested N3.0 |
|---|---:|---:|
| AXI bytes including scales | 1,064,960 | 802,816 |
| Accepted read requests | 4,160 | 3,136 |
| Cycles, 16 outstanding per port | 18,644 | 14,458 |
| Simulated activation RAM reads with reuse | 512 | 568 |

**Optional experiment.** Skipping selected exact-zero activations reduced bytes by 72.56% on one zero-heavy down projection and by 0% on the other two RTL snapshots. [Evidence and limits](docs/astra/EVIDENCE.md#exact-zeros-after-quantization).

Both configurations use the same saved activation vector, base weights and scales. Each matches its own numerical reference. **24.62% fewer bytes and 22.45% fewer cycles** apply to this test only. The memory model omits shared-controller contention. No timing closure, power measurement, board throughput or complete hardware decoder is claimed.

## Reproduce

Run from this directory with Bash, Python 3, NumPy and Icarus Verilog 12. The tests use committed vectors. Full model weights are unnecessary.

```bash
bash scripts/ci_sv.sh
bash sim/astra/test.sh
python3 sim/astra/vectors.py
bash sim/astra/matrix.sh real_L0_qkv_N30 generated/D4
python3 sim/astra/compare.py
```

[Engineering brief](reports/BitSieve_Astra_Brief.pdf) · [Design and test guide](docs/astra/ENGINE.md) · [Research and benchmarks](docs/astra/EVIDENCE.md) · [FPGA and next sessions](docs/astra/HANDOFF.md) · [Raw results](sim/astra/results) · [Editable figures](diagrams/astra)

## Historical material

[Original project overview](README_Run21.md) and [A3.1 specification](docs/A3_BitSieve_Architecture_Spec.md) preserve earlier experiments and objectives. The Astra notes supersede their Plan RAM depth, completion protocol, availability claims and measurement scope. Existing release assets and older reports belong to the baseline.
