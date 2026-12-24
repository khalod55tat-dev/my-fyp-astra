# BitSieve — Activation-Steered Near-Memory Architecture for Bandwidth-Bound Large Language Model Decoding

Khalid Ahmed Elzubair Ahmed · UTM Faculty of Electrical Engineering · FYP2 · 24 December 2026

The [S06 projection engine](projection/HANDOFF.md) computes a single batch-one matrix projection for Qwen3-0.6B. Signed INT8 activations determine which weight planes to fetch. Four ordered read ports supply the arithmetic lanes. A four-bank scratchpad holds the signed 36-bit results until the job finishes successfully.

Start with [bs_kv260](projection/rtl/bs_kv260.sv) for the board-facing RTL or [bs_projection](projection/rtl/bs_projection.sv) for the direct interface. Use the [KV260 file list](projection/targets/kv260.f) from inside `projection/`. The root `rtl/` and `sim/astra/` retain the earlier A3.1 matrix engine. Compiling both source trees together will introduce conflicting module definitions.

## Reproduce S06

Use a clean Linux checkout with Python 3.12, Bash, Make, GNU patch and coreutils, Tcl, a C11 compiler and a C++20 compiler. Keep LF line endings. The existing Run 8 vectors provide the real test cases. No model download or second checkout is needed.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install numpy==2.3.5 verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
cd projection
sha256sum --quiet -c SHA256SUMS
python3 prepare.py
python3 sim/audit_s06_20261223.py
bash run.sh
bash sim/candidate.sh
```

The audit checks recorded evidence. The two shell scripts rebuild and simulate the hardware. For all three revisions, additional arithmetic cases, fault injection and formal checks, follow the [full replay](projection/REPLAY_20261223.md). See the [interface guide](projection/INTEGRATION.md) and [board checklist](projection/KV260_20261223.md) for integration.

## Verification and limits

| S06 simulation | Direct | KV260 through pins |
|---|---:|---:|
| Standard jobs passed | 76/76 | 76/76 |
| Standard rows checked | 184,320 | 184,320 |
| Standard EXEC cycles | 2,226,581 | 2,213,700 |
| Standard read bytes | 94,986,240 | 94,986,240 |
| Additional directed jobs passed | 15/15 | 15/15 |
| Additional rows checked | 76,800 | 76,800 |
| Boundary injections passed | 20/20 | 20/20 |

Both interfaces repeat the same workloads. The direct test includes output backpressure. S06 shares the 24-bit adder across two paths. The isolated slice used 483 intermediate CARRY4 cells versus 867 in S05, a 44.3% reduction before LUT mapping. Matched cycle counts and traffic stayed unchanged. These checks establish projection behavior in simulation. Routed timing, utilization, physical DDR contention, isolation recovery and board energy still need measurement. Attention, the vocabulary head and full token generation remain outside this RTL.

## Design and research

Model weights and six local NumPy captures are excluded. The projection tests and Run 14 offline audit run without them. For full historical trace replay, see [local input requirements](research/nmp/README.md#local-inputs).

- [Final design kit](design-kit/README.md) · [Design PDF](design-kit/BitSieve_Final_Design.pdf) · [Editable diagrams](design-kit/BitSieve_Final.drawio). This earlier kit defines the pinned core baseline and interface specification.
- [14-session NMP study](research/nmp/README.md) · [Design review](research/nmp/14/BitSieve_Design_Review.pdf) · [B3 diagrams](research/nmp/13/BitSieve_B3.drawio). The December 14–21 software study models placement. Its N4.0 example improved from 98.807 to 86.581 ms at a modeled 6.4 GB/s host link and slowed from 86.186 to 86.560 ms at 9.6 GB/s. DDR bytes remained constant. These are model results for a different system. Recheck saved results from the repository root with `(cd research/nmp/14 && bash offline.sh)`. The single Ramulator archive in session 01 supplies required replay fixtures and a patch.
- Optimization studies cover [drain selection](projection/experiments/drain/FINDINGS.md), [router storage](projection/experiments/router/FINDINGS.md) and [shared arithmetic](projection/experiments/lanes/FINDINGS.md). Historical replay scripts refer to their original checkpoints. Use the S06 replay for the accepted configuration.

## Earlier Astra matrix engine

The following preserves the December 14 baseline and its own reproduction commands. Its measurements apply to the earlier matrix interface.

This independent development line starts at `98eb840`. It preserves the A3.1 architecture and targets a measured Qwen3-0.6B matrix operation on Kria KV260. The baseline entry point is [bs_matrix](rtl/bs_matrix.sv). The reference decoder, separate STREAM path and proposed SoC are at different stages of completion.

![Connected matrix datapath](diagrams/astra/S3_Engine.png)

### December 14 scope

The RTL accepts a descriptor and an activation scratchpad, selects columns, builds a plan, requests weight planes and scales through four read ports, and produces four signed 36-bit results per accepted beat. A consumer may stall. The simulation provides the memory and consumer. A separate address generator handles winning vocabulary row IDs.

| Layer 0 QKV, 2,048 × 1,024, seed 1 | Dense INT4 | Nested N3.0 |
|---|---:|---:|
| AXI bytes including scales | 1,064,960 | 802,816 |
| Accepted read requests | 4,160 | 3,136 |
| Cycles, 16 outstanding per port | 18,644 | 14,458 |
| Simulated activation RAM reads with reuse | 512 | 568 |

**Optional experiment.** Skipping selected exact-zero activations reduced bytes by 72.56% on one zero-heavy down projection and by 0% on the other two RTL snapshots. [Evidence and limits](docs/astra/EVIDENCE.md#exact-zeros-after-quantization).

Both configurations use the same saved activation vector, base weights and scales. Each matches its own numerical reference. **24.62% fewer bytes and 22.45% fewer cycles** apply to this test only. The memory model omits shared-controller contention. No timing closure, power measurement, board throughput or complete hardware decoder is claimed.

### Reproduce

Run from this directory with Bash, Python 3, NumPy and Icarus Verilog 12. The tests use committed vectors. Full model weights are unnecessary.

```bash
bash scripts/ci_sv.sh
bash sim/astra/test.sh
python3 sim/astra/vectors.py
bash sim/astra/matrix.sh real_L0_qkv_N30 generated/D4
python3 sim/astra/compare.py
```

[Engineering brief](reports/BitSieve_Astra_Brief.pdf) · [Design and test guide](docs/astra/ENGINE.md) · [Research and benchmarks](docs/astra/EVIDENCE.md) · [FPGA and next sessions](docs/astra/HANDOFF.md) · [Raw results](sim/astra/results) · [Editable figures](diagrams/astra)

### Historical material

[Original project overview](README_Run21.md) and [A3.1 specification](docs/A3_BitSieve_Architecture_Spec.md) preserve earlier experiments and objectives. The Astra notes supersede their Plan RAM depth, completion protocol, availability claims and measurement scope. Existing release assets and older reports belong to the baseline.

