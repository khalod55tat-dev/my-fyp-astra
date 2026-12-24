# 07 · When bank placement makes near-memory compute useful

17 December 2026 PM · Qwen3-0.6B · Software-only design study

**Decision.** Keep the reversible XOR layout as a conditional option for a known ChRaBaRoCo endpoint. Use ordinary contiguous storage as the fallback. Retain round robin. With eight response slots on both sides, a modeled token goes from 37.42 ms at the host to 28.45 ms near memory **on the same XOR layout**. At the faster tested link the kernel advantage disappears. The competing client's service deteriorates under NMP. Investigate that cost before selecting the architecture.

## What changed

[Session 06](../06/REPORT.md) found that 110 of 112 foreground projections each reached one bank on ChRaBaRoCo. The arbiter could only choose among the available addresses. This time the loader and gather address generator change the physical locations of the same selected bytes. Both the host gather engine and the NMP engine get identical placement, queue capacity and arithmetic. Each logical matrix has base planes, residual planes and scale blocks in the original order. Every request keeps its slice, tile, logical address, precision, group boundary and burst length. No additional compression or change in activation selection.

The question is whether parallel banks can supply a local consumer faster than the same weight stream could cross the host link. Without a supply advantage, moving the engine still saves link traffic but can cost time for input and result transfer. [UMDAM](https://arxiv.org/abs/2511.03293) already studies joint layout and DRAM mapping for NPU-PIM co-execution. [Adaptive Linear Address Map](https://epub.vgu.edu.vn/bitstream/dlibvgu/90/1/Adaptive%20linear%20address%20map%20for%20bank%20interleaving%20in%20DRAMs.pdf) uses configurable bank flipping. Neither interleaving nor XOR is a priority claim. The research contribution under test is the interaction between **activation-selected plane bursts, response credits and placement across a limited link**, with a host accelerator that can exploit the same memory organization.

### Address contract

Let z be an unsigned byte offset in a 1 GiB logical arena, including the matrix base. Let c = z[12:0], b = z[16:13], r = z[31:17]. This DRAM organization has an 8 KiB row per bank and 16 banks. Page here means a pair of adjacent 4 KiB pages. Layout IDs in the logs are as follows.

| ID | Transform | Purpose |
|---|---|---|
| 0 | Physical address equals z | Contiguous reference |
| 1 | Set k = b | Ordinary row striping |
| 2 | Set k = b XOR r[3:0] | Rotate bank assignments across 128 KiB regions |
| 4 | Replace page p by (40503p + 37) modulo 131072 | Mapping-blind permutation in 1 GiB |

For 1 and 2 concatenate k[1:0], k[3:2], r[14:0], c[12:0] from most to least significant. On ChRaBaRoCo these fields select bank group, bank, row and byte in row. To invert, recover k and r, then undo XOR if enabled. The blind control is invertible because its multiplier is odd. No mode splits a 256 B burst. The offset is applied before page permutation. With no competing client, layout 1 on ChRaBaRoCo should decode exactly like contiguous RoBaRaCoCh. **All 32 quiet pairs** matched every saved timing, row and occupancy field. This control also shows why a simple permutation alone is weak evidence for novelty.

Proposed interface extension is a three-bit format field in the existing command and matching image manifest. Latch it with base and bound. Reject unsupported formats, offsets beyond the arena and a mismatch with the installed image. Apply the transform after logical bounds checks, before physical access checks, and invert it for loader readback. Never change the format while requests are in flight. Mode 2 needs four bitwise XOR functions and wiring per translated address plus the mode selector. The timing model assumes overlap after one extra setup cycle for nonzero layouts. The blind multiply is only an optimistic control. The [ledger](metrics.csv) also charges one additional serialized cycle at every slice-local 8 KiB page transition as a sensitivity, without resimulating arbitration.

**Feasibility constraint.** The data occupy 601,606,144 B in every full case. Layouts 1 and 2 scatter that image across a 4 GiB physical aperture. They need control over physical page allocation, address mapping and cache coherency. A dedicated memory controller or controlled page allocator could provide this. An arbitrary virtual buffer cannot. An explicit 32-bit page table for the full logical arena would occupy 512 KiB before tags, while the formula assumes direct address generation. No page walks, migration or offline image conversion costs are included. KV260 PL accessing PS DDR is a possible emulation boundary. No control over its actual mapper, usable address aperture or page ownership has been established. This is not in-DRAM arithmetic.

## Controlled placement results

All times below are software estimates. Ratios use sums of times. The full scenario uses the actual 112 plans at [captured index 31](../05/prompts.json), the final position in the Arabic prompt. It reads all 28 layers in separate cold calls with non-overlapping images following the 157,763,584 B padded head. Each layer call uses its own fixed random stream. The 149-tile full INT8 head is resimulated with local greedy on the compute side, averaging two interference seeds. It uses the previously verified Run 16 head geometry with data-independent dense timing. Add the same historical 1.8 ms allowance to both totals. No repetition of one representative layer. No persistent DDR state between calls, propagation of quantization errors, explicit KV-cache replay or system software timing. This is a scenario for one captured position, not measured end-to-end decoding.

| ChRaBaRoCo under load | Active slots per side | Host layers ms | NMP layers ms | Host token ms | NMP token ms | Placement |
|---|---:|---:|---:|---:|---:|---:|
| Contiguous | 4 | 22.340 | 22.428 | 43.429 | 43.440 | 1.000× |
| Stripe | 4 | 19.236 | 15.193 | 37.505 | 28.696 | 1.307× |
| XOR | 4 | 19.222 | 14.966 | 37.473 | 28.711 | 1.305× |
| Contiguous | 8 | 22.203 | 22.364 | 43.094 | 43.255 | 0.996× |
| Stripe | 8 | 19.191 | 15.261 | 37.430 | 33.144 | 1.129× |
| XOR | 8 | 19.186 | 14.972 | 37.423 | 28.452 | **1.315×** |

At eight slots the **host alone** gains 1.152× by changing layout. The NMP engine alone gains 1.520×. Neither is the placement speedup. Every projection now touches all 16 banks on both striped layouts. The extra serialized page cost across 61,539 page runs would raise the XOR estimates to 37.680 and 28.709 ms. [All slot combinations](token.csv) include the earlier host-eight and NMP-four setting, which yields 1.303× with XOR. A simpler stripe with four slots is competitive. Avoid choosing the widest window on every workload.

| Modeled bytes, eight slots and XOR | Host compute | NMP compute |
|---|---:|---:|
| Host link payload | 326,546,048 | 1,764,544 |
| Foreground DDR/AXI data | 326,354,944 | 326,354,944 |
| Background DDR data | 167,900,160 | 124,053,248 |

Layout has no effect on the 185.06× payload reduction. Placement does. The foreground includes 168,591,360 B of projections and the full head. The stream stops releasing background traffic at final reduction and drains all prior arrivals. Faster jobs see fewer arrivals at the same offered rate. At 10 pJ per framed bit, avoided link energy is 26.79 mJ (2.68–53.59 mJ at 1–20 pJ/bit). This covers about 0.94 W extra endpoint power over 28.45 ms if every other energy cost is held fixed. Different row activity, competing traffic and physical interconnect costs preclude a total energy claim.

### Why the head result changes

Both stripe and XOR use all banks, yet eight-slot NMP head service changes from 16.083 to 11.680 ms. The all-client row-conflict fraction drops from 19.61% to 8.21% and foreground accept-to-completion latency from 235.18 to 160.06 controller ticks. Host service stays at about 16.438 ms, near its payload floor. The share of row conflicts includes different counts of background reads. One immediate negative control is the four-slot case, where stripe beats XOR by 0.241 ms on the NMP head.

[Window audit](pressure.csv) splits each tile into lockstep groups of eight bursts per slice, covering 99.81% of head bursts. Mean distinct banks in that 32-burst window rise from 2.49 with stripe to 4.46 with XOR. Mean distinct bank-row pairs beyond the first per active bank fall from 2.47 to 0.50. This explains a plausible source of conflict pressure in aligned dense planes. These windows approximate concurrency and are independent of actual issue times. They are not open-row measurements. The XOR head placement ratio stayed between 1.407 and 1.409 at the two additional base offsets, while the mapping-blind control achieved 1.098× at zero.

### Tests that limit the recommendation

The compact kernel sample uses 12 N3.0 plans across English, Arabic and Python positions, plus four dense geometries from [06](../06/cases.json). Each N3.0 pair uses the same x, tiers and addresses at both placements. Prompts and layers are paired, so no language comparison follows. With four slots, two random interference seeds and 9.6 GB/s host payload bandwidth:

| ChRaBaRoCo | Host µs | NMP µs | Placement |
|---|---:|---:|---:|
| N3.0 contiguous | 201.61 | 202.46 | 0.996× |
| N3.0 blind | 175.28 | 163.38 | 1.073× |
| N3.0 stripe | 174.99 | 139.59 | 1.254× |
| N3.0 XOR | 174.76 | 137.59 | 1.270× |
| D4 contiguous | 246.17 | 246.62 | 0.998× |
| D4 XOR | 210.60 | 152.45 | 1.381× |

N3.0 XOR useful foreground bandwidth rises from 8.61 GB/s at host to 10.94 GB/s near memory. The average call uses 1,505,280 B of DDR payload at both placements. The link carries 1,506,875 B (rounded) versus 15,744 B. Under the three extra start offsets at four or eight credits, mean N3.0 placement ratios per setting range from 1.269 to 1.279. On RoBaRaCoCh the XOR option instead increases NMP time from 139.60 to 141.85 µs, and on MOP4CLXOR from 150.96 to 152.45 µs. Keep the mapper-specific enable.

[Link sweep](crossover.csv) over both seeds shows N3.0 XOR placement ratios of 1.270× at 9.6, 1.146× at 10.97, 1.029× at 12.8, 0.994× at 15.36 and 0.994× at 19.2 GB/s. Thus break-even lies between sampled points 12.8 and 15.36 for this kernel mix. The INT8 head at 19.2 GB/s and eight credits also ties within 0.001% on seed 131. Do not infer a token crossover from these subsets.

**Shared-client regression.** Under random interference, average background release-to-return latency is 91.1 ticks with host XOR and 148.0 with NMP XOR. With sixteen successive bursts per page, foreground N3.0 placement still wins 1.257×, but the NMP-side background latency rises from 72.4 ticks contiguous to 172.5 ticks with XOR. Reserving disjoint addresses makes contiguous foreground traffic on ChRaBaRoCo largely bank-isolated from the interferer. Consequently the layout comparison changes bank sharing too. The matched placement comparison holds it fixed. The current evidence does not establish fair coexistence.

## Audit trail

* [Ramulator 2.1](https://github.com/CMU-SAFARI/ramulator2/tree/7bead6cb7c4b03e095c6d4769ae3181a8e0bf6da), original drain patch and [probe](probe.py). One x64 DDR4-2400R channel, one rank, 4 Gb x8 devices, FR-FCFS, open rows, all-bank refresh. [Baseline](replay.txt) matched the single-read test and all six D4/N3.0 checks. The historical cross-precision ratios are excluded from placement evidence.
* [Foreground source](../06/full.py) and [head source](../04/generate.py) provide logical tile, slice, group end and byte address. SHA-256 checks precede replay. [Frontend](streams.inc) transforms addresses before injection. Aligned 256 B AXI bursts divide into four 64 B DRAM reads. The callback reconstructs each physical byte address from Ramulator's decoded tuple and verifies identity. Per-slice order and credits, four-line FIFOs, four 16 B/cycle slices, double-buffering, 259-cycle group drain and 260-cycle ordered reduction retain prior settings. One 240 MHz accelerator cycle equals five 1.2 GHz controller ticks. Foreground time excludes background drain.
* [Accounting](analyze.py) adds 240 ticks startup and two control frames. N3.0 setup cycles equal half the input length plus eight plus the plan count. Host issues 32-bit plan entries padded to 64 B, with weights streamed under backpressure. NMP receives INT8 x and returns packed 36-bit results. Row super-scales for layer calls remain host-side. The full head includes per-row scales. Greedy checks one valid score per cycle with eight fill cycles per tile. All earlier tiles complete before their buffers are needed, checked against reduction timestamps. The last tile has 384 valid rows. NMP returns one frame. Two routing bytes per 64 B payload are included in energy and reflected in effective rates. AXI figures count data and model burst admission, without control-bit energy.
* [Background](bg.py) issues one priority burst per 64 ticks (4.8 GB/s offered) until reduction. Physical bits 31:30 and 27:26 must each be nonzero, excluding both the direct 1 GiB arena and the permuted arena. The same interference prefix is used within each comparison. Seeds 31/97 for compact kernels, 131/197 for heads and 31000–31111 for layers. [Read trains](stream.py) use the first 1,024 random pages in order. No DDR writes.
* [Raw series counts](summary.txt) cover 3,437 jobs with 272,206,276 verified completions. No outstanding reads at stop. Excludes the 12-job smoke sample and [152 repeated cases](verification.txt). [Functional checks](functional.py) independently compare the C++ translation and Python inverse over every 8 KiB page in 1 GiB per layout. Packed Run 8 L13.o images at three offsets give 9,216 bit-exact integer results across three test inputs/policies. Quality is unchanged by construction for identical reads. No new language-quality metric or full quantized forward pass.
* For saved analysis use **python -B analyze.py** from research/nmp/07. For a full rerun use **bash reproduce.sh /tmp/bs07** from a disposable restore with network and a new build destination. GCC 14, CMake 3.31, Python 3.12 headers, NumPy 2.3.5 and PyYAML. The pinned simulator was freshly built, its software frontend relinked, and the combined script syntax checked. The generated input directory and large logical traces are omitted. Their generators, seeds, hashes, configurations and raw results are preserved.

## Next decision

Run 08 should test whether a bounded NMP admission policy can protect a competing reader without giving away the placement benefit. Use a fixed amount of competing work as well as equal-rate pressure, measure tail latency from scheduled release, include bursts targeting overlapping banks, and compare against an equally capable host. Charge all buffering and switching. Keep the simple fixed cap unless a dynamic rule improves the latency tradeoff.
