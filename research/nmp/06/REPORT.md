# 06 · Can a memory-side arbiter turn row locality into a placement gain?

17 December 2026 AM · Candidate 3 · Batch-one Qwen3-0.6B · Software design review in progress

**Decision. Retain round robin at burst boundaries.** A bank-aware arbiter cut aggregate conflict share on N3.0 but increased foreground latency. The same scheduler was available to the host gather endpoint. Both slowed down. Keep dense D4 as a positive control. Next change address placement before adding issue logic. This session supersedes no arithmetic, does no hardware work and leaves A3.1 frozen.

## What was tested

Run 05 found too little single-stream reuse for persistent plane caching. Its loaded RoBaRaCoCh and ChRaBaRoCo cases had comparable hit rates and very different completion latency. Can local knowledge of the next four activation-selected stream heads protect a starved slice while avoiding destructive row switches? A saving matters for NMP only to the extent it survives a matched host gather implementation. Both can see addresses before data cross the link. The host experiences extra backpressure on credit return. The memory endpoint can feed its local compute directly.

[PAR-BS](https://www.microsoft.com/en-us/research/publication/enhancing-the-performance-and-fairness-of-shared-dram-systems-with-parallelism-aware-batch-scheduling/) already addresses shared DRAM parallelism and fairness. [DASH](https://people.inf.ethz.ch/~omutlu/pub/dash_deadline-aware-heterogeneous-memory-scheduler_taco16.pdf) prioritizes accelerator progress relative to deadlines. The experiment here combines an activation-plan frontier, ordered response credits and an inferred row tag **upstream** of an unchanged FR-FCFS controller. It has neither bank-command authority nor true deadline knowledge. The combination is an engineering hypothesis. There is no priority claim.

### Policy and cost

[policy.inc](policy.inc) supplies four-head selection to the [software frontend](streams.inc). No within-slice permutation. Decisions occur between 256 B bursts. A background burst already due has priority. The selected source holds arbitration until four 64 B requests have been accepted. A full slice cannot compete. Round robin resolves ties starting after the last winner.

| Mode | Selection among eligible heads |
|---|---|
| 0 | Round robin (RR), no age override |
| 1 | Minimum q, the count of issued bursts less fully pushed bursts. Mapping blind. |
| 2 | For q > 0 minimize q + penalty. Penalty is 0 for predicted same row, 1 if unknown and 2 for a switch. q = 0 has score zero. |
| 3 | Mode 2 with a five-controller-tick gap after foreground acceptance before the next foreground choice. Background can occupy it. |

Modes 1–3 override normal scores after seven consecutive eligible bypasses, oldest first. Reset age at service or ineligibility. Maximum observed age was eight foreground decisions. This guard cannot bound wall time under controller refusal or background saturation. q is optimistic cover. Outstanding misses can all be late. The predictor sees the most recently accepted foreground row for each bank, ignoring refresh, background and internal reordering. These are weaknesses even before modeling the cost of maintaining it.

One 15-bit row and valid bit per bank, four 4-bit ages and a 2-bit pointer require about 274 bits, excluding mapping logic, four reads, comparators and existing address/credit state. Mode 2 assumes that arbitration overlaps the current burst. Mode 3 tests one unhidden accelerator cycle. The host endpoint uses only its own transmit-side queue occupancy, with a modeled deterministic sink. There is no free remote PE telemetry.

**Mapping correction.** [Bank audit](bank.py) found one bank per burst on RoBaRaCoCh and ChRaBaRoCo, but four banks on MOP4CLXOR. The latter visits the same group of four bank IDs with a common row in different orders. The initial comparison used the first incoming line against tags updated only by last lines. The corrected implementation uses the last line for both, yielding a consistent representative for an identical aligned quartet. It can still miss overlap between different permutations. We reran every affected case. [First version](raw_first.csv) over 192 MOP4CLXOR mode-2 jobs took 1.00585 times corrected time. Kept as a diagnostic only. Every callback checks the independently computed bank and row against Ramulator's address vector, including competing traffic.

## Kernel evidence

[Generation](generate.py) crosses four matrix shapes with three N3.0 layer/position pairs (13/19 English, 21/31 Arabic, 27/43 Python) from [Run 05](../05/prompts.json). The prompts and layers are paired, so language effects cannot be inferred. D4 has four invariant geometries. Each compact image starts at zero with base then residual then scales. Each call runs on all three mappings, with quiet and two sustained streams, four and eight active credits and matched placement. Weight precision, tiers, addresses, compute and slice order stay fixed within each pair. Reported gains divide summed times. One mapping is deployed at a time. Equal weighting is sensitivity analysis.

| Loaded mean kernel µs | RR | Credit only | Bank + credit | Bank wins vs RR |
|---|---:|---:|---:|---:|
| N3.0 NMP 4 | 170.28 | 172.90 | 172.84 | 14 / 72 |
| N3.0 NMP 8 | 170.26 | 172.68 | 172.15 | 19 / 72 |
| N3.0 host 8 | 189.28 | 192.39 | 191.33 | 20 / 72 |
| D4 NMP 4 | 215.63 | 210.79 | 209.34 | 16 / 24 |
| D4 NMP 8 | 223.47 | 211.93 | 211.08 | 16 / 24 |

For N3.0 NMP 4, all-client conflict fraction fell from 29.20% to 28.88% and mean queue occupancy from 28.36 to 28.27. Foreground accept-to-return latency rose from 211.58 to 215.65 controller ticks. Background release-to-return latency improved from 150.74 to 148.75. The paired p95 call-time ratio was 1.0351 and worst 1.0392, both regressions. Quiet NMP 4 also slowed, 142.98 to 145.01 µs. At eight credits with a five-tick decision gap, RR / bank was 0.9885 on NMP and 0.9893 on host (N3.0 seed 31). Treat small differences near unity as fragile.

On RoBaRaCoCh N3.0 NMP 4, conflicts fell from 10.42% to 9.75% with effectively unchanged time (138.84 vs 138.86 µs). On ChRaBaRoCo the policy lost all 24 comparisons, 221.02 to 227.32 µs. It forced 22.3% of grants via the age guard. The compact foreground image reaches only one bank. Under MOP4CLXOR, 150.97 became 152.34 µs. A lower conflict fraction alone is a poor optimization target.

D4 NMP 4 gained 1.030× overall, but only 1.007× versus credit-only. Its RoBaRaCoCh gain was 1.156× and ChRaBaRoCo regressed to 0.962×. Do not import dense behavior into the activation-steered claim. With RR, equal-eight loaded N3.0 host/NMP was **1.112×** at 9.6 GB/s. Doubling link rate for seed 31 gives **0.9955×** with RR and 0.9957× with the new arbiter. No universal placement advantage.

## From one real sequence to a token scenario

[Full trace](full.py) uses captured position 31 (Arabic, zero-based prompt position 55) across all 28 layers, including distinct tier plans and absolute addresses. Reserve [0,157763584) for the padded INT8 head from Run 04, followed by 112 projection allocations ending at 601,606,144 B exclusive. Each matrix reserves both planes even when sparse. Scale blocks follow the planes. All layouts are 256 B aligned. [Address audit](footprint.txt) shows that ChRaBaRoCo uses a single foreground bank for 110 matrices. Only two down projections cross 256 MiB boundaries. No four-head policy can create missing bank parallelism.

The modeled scenario serializes independent cold calls in decode order, combines their times with the [Run 04](../04/pairs.csv) full INT8 greedy head (seed 31, RR) and the historical 1.8 ms common allowance. This replaces the repeated-layer proxy from Run 03. It does not preserve controller state across calls. There is no new head simulation, dynamic KV or vector traffic model, software launch measurement or full-model quality evaluation here. Each projection is conditioned on a saved floating-point forward pass. Quantization error does not propagate. All savings refer to this specified service boundary.

| Loaded RR scenario, 9.6 GB/s | Host projections ms | NMP projections ms | Host token ms | NMP token ms | Token ratio |
|---|---:|---:|---:|---:|---:|
| Same 4 active | 20.375 | 18.062 | 39.675 | 34.702 | 1.143× |
| Same 8 active | 20.189 | 18.059 | 39.314 | 36.535 | 1.076× |
| Host 8, NMP 4 | 20.189 | 18.062 | 39.314 | 34.702 | 1.133× |
| Same limits as preceding row, bank policy on projections | 20.358 | 18.288 | 39.482 | 34.928 | 1.130× |

The 8/4 policy was chosen in session 03, with identical provisioned storage. At 8/4, moving layers alone gives 1.057× and moving the head alone gives 1.067×. Moving both gives **1.295× on RoBaRaCoCh, 0.992× on ChRaBaRoCo and 1.178× on MOP4CLXOR**. The first value is coincidentally near the historical single-matrix 1.29×. Their denominators differ. That older comparison changed precision. Here precision is held constant. The spread between matched-credit scenarios primarily reflects head behavior.

| Payload per position | Host compute | NMP compute |
|---|---:|---:|
| Projection link B | 168,782,336 | 1,763,328 |
| Greedy INT8 head link B | 157,763,712 | 1,216 |
| Total link B | 326,546,048 | 1,764,544 |
| Foreground DDR/AXI B | 326,354,944 | 326,354,944 |
| Mean background DDR B, 8/4 | 176,974,165 | 154,055,509 |

Projection DDR alone is 168,591,360 B, matching [Run 05's ledger](../05/tokens.csv). Effective projection throughput at 8/4 is 8.35 vs 9.33 GB/s. The **185.06×** link reduction does not change foreground DDR payload. Equal-rate background pressure lasts longer on slower executions. At an assumed 10 pJ per framed link bit, the saved link energy is 26.79 mJ (2.68–53.59 mJ at 1–20 pJ/bit). At 34.70 ms this permits about 0.77 W extra endpoint power before the link saving is spent, holding all other energy fixed. DDR row changes, compute and leakage are uncalibrated. KV260 PL access to PS DDR can emulate the boundary. The PL cannot assume control of internal FR-FCFS decisions or the modeled address maps. No board measurement or in-DRAM arithmetic is claimed.

## Reproduction and checks

* [Pinned Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da), original read drain patch, one DDR4-2400R x64 rank of 4 Gb x8 devices, open rows, FR-FCFS, all-bank refresh. [Replay](replay.txt) matched the one-read and six D4/N3.0 checks. The 1,728 main jobs, 192 stress jobs, 192 first-line diagnostics and 2,016 full-sequence calls total **4,128 jobs, 146,537,892 completed reads**. All checked 64 B transactions, groups, credits, callback addresses, full drain and zero writes. Sample jobs and rechecks excluded. [Verification](verification.txt) repeated 187 jobs including samples. The 78 intersecting Run 05 bypass jobs matched all shared timing and row counters except link_wait, deliberately excluded because session 05 counted multiple stalled slices per tick.
* [Model](streams.inc) uses a 1.2 GHz controller and a nominal 240 MHz accelerator. Each of four slices has eight physical 256 B response slots plus a four-line FIFO, 9 KiB total. Consume 16 B per accelerator cycle, group drain 259 cycles, double banks with tile parity protection, ordered reduction 260 cycles. Foreground finish uses reduction completion. All outstanding background reads drain separately. One random 256 B burst offered every 64 ticks to that point, 4.8 GB/s. Main seeds 31 and 97 reuse disjoint [03 streams](../03/traces). Full calls use seeds 31000–31111, one random burst per sampled page in [1,4) GiB. Same addresses and rate within a pair.
* [Accounting](analyze.py) adds 240 controller ticks startup, five ticks per setup cycle (zero D4, otherwise input/2 + 8 + plan entries), two 64 B control frames and serial payloads. Host sends 32-bit entries padded to frames, implicit for dense. Host weight responses overlap compute at 8 ticks per 64 B, or 4 in fast sensitivity. NMP receives INT8 x and returns signed packed 36-bit outputs for host row scaling. Two routing bytes per frame are charged to energy, absorbed in the effective rate. DDR/AXI count data bytes, with admission and backpressure modeled separately. Full scenario details are in [scenario.csv](scenario.csv), kernel summaries in [summary.csv](summary.csv). L=0 denotes endpoint bypass of the weight link. Timing includes command and result exchange.
* [Functional check](functional.py) compared each slice with the frozen A3.1 beat generator, reconstructed the archived layer-13 output image in reverse slice order with unrequested bytes poisoned, and matched 3,072 integer results across three streams. Callbacks retire in order within each slice. No change to tiers or arithmetic. The full trace is address-only.
* In a disposable restored tree, from research/nmp/06 run **python -B analyze.py** for saved results or **bash reproduce.sh /tmp/bs06** with a new simulator destination and network for dependencies. Python 3.12.16, NumPy 2.3.5, PyYAML, GCC 14, CMake 3.31.10, Python headers. The pinned simulator was built afresh and relinked after the correction. The combined clean-build script was syntax checked. Compact traces are included. Full bursts and interference files regenerate from **python -B full.py** with SHA-256 recorded in full_cases.json. Run it before verify.py. A complete rerun also regenerates the first-line ablation. Keep Run 05 NPZ files and Run 04 service tables.

## Run 07 decision

Challenge the allocation itself. Prototype a reversible page permutation that distributes the simultaneously selected groups across physical banks where the map is known. Preserve packed bursts, total storage, selection and host gather capability. Compare against contiguous and blind layouts at several base offsets, include the full INT8 head and charge translation state. If the same layout fixes both sides, measure the remaining placement gain separately. Do not depend on controlling a physical KV260 bank map.
