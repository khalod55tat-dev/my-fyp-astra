# S04 • AXI-Lite ownership and early ACK • 21 December 2026

**Continue from this checkpoint.** S03 was already present, so this is the next cumulative revision for the 21 December verification milestone. The number is a saved revision. Further integration and physical bring-up remain open. No repository changes or external pushes.

## Start here

Use a new directory. On Linux with Python 3.12, numpy 2.3.5, Verilator 5.054 (pip verilator 5.54.0), GNU patch, coreutils, make and C/C++ compilers, run the following from the extracted root.

```bash
sha256sum -c SHA256SUMS
python3 restore.py ../BitSieve_RTL_S01.zip
bash run.sh
```

S01 is [archived input]. Alternatively pass the root of the pristine khalod55tat-dev/my-fyp Run 31 checkout at f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56 to restore.py. S02 and S03 are unnecessary for replay. The eight modified core files, patches, all wrapper sources, synthetic smoke files and tests are in the overlay. The 17 unchanged core/model/vector inputs are restored from the verified base. No tools, unchanged upstream tree or private model weights are distributed.

The starting S03 archive was [archived input], SHA256 5e04b82914f11e3bf04e1412cce0c1a00cc29abb05cafef94e8f1b399269bd87. The full archive manifest passed before changes. IMPLEMENTATION.md and provenance/upstream.sha256 matched the contract and sources.sha256 from BitSieve_Final(1).zip ([archived input]). Both Run 31 and profile hashes passed for all 25 inputs. The original Run 8 vectors were available. No Astra substitution. Older notes are under provenance. Use logs/s04 for this revision.

## Lost completion fixed

S03 interpreted a write using the phase at commit alone. An ACK sent on the edge entering HELD could remove the result on the next edge. A single half accepted while busy followed by the other half after completion had the same effect. Three failures were reproduced on the actual previous controller, including simultaneous AW/W, AW first and W first. See before.txt and early-repro.txt. The failures are intentional negative controls.

rtl/bs_projection.sv now records one eligibility bit per accepted write half and requires both bits, a live held completion and no stray response for ACK. The slave consumes an early pair with SLVERR, retains sequence, counters and data, and permits a fresh legal ACK. No additional outstanding slots, RAM ports or arithmetic changes. New assertions check capture, stability, response generation and scratch ownership. The host must wait for completion and matching sequence before issuing either half. Previously presented R/B responses remain stable through stalls.

## Fresh integrated results

The direct shell and flattened KV260 top use actual bs_core with S=4, AW=40, OUT=16, ORD=1, PF=0, TOPK=0. The same cases repeat on each interface. Do not sum them as independent workloads. All final positive suites passed.

| Test per interface | Evidence and limits |
|---|---|
| Early ACK | Three rejected attempts, all 2,048 rows retained per case, then a legal ACK. The simultaneous case uses the passive snapshot tap to target the last busy edge. |
| Boundary arbitration | Two partial-write resets and two stalled-response resets. START accepted alongside x read with R/B stalled for 211 cycles. ACK accepted alongside the high half at 0x1fffc with a six-tile job. Busy and held writes rejected. |
| Decode | 32,768 aligned addresses each read and written in IDLE. 1,036 storage words, 29 read-only registers and 51 additional misaligned address pairs. Zero-strobe writes to writable storage preserve bytes. |
| Byte enables | All 16 masks at all writable words. 16,576 checks with 5,524 simultaneous, 5,525 AW-first and 5,525 W-first. |
| Independent channels | 4,096 writes and 4,096 reads. Flat byte mirror, fixed seed, random valid gaps and independent response stalls. 15,182 simultaneous B/R valid cycles, 16,716 B stall cycles and 20,778 R stall cycles. Final readback of every x word. |
| Projection | 76 policy/seed runs, 184,320 signed comparisons, zero mismatches. Qwen3 D4/N3.0/N4.0 and S25, clipping, zeros, 4,128-entry plan and six tiles. 19 further sequential jobs without reset. |
| Other checks | 35 command rejection patterns repeated twice, seven fault scenarios, one coordinated mid-job reset, six late-response races and seven driver scenarios. Nine compact smoke cases per interface. Five separate internal mutations in the direct test build. |

See sim/ownership.hpp, sim/ownership.sh and direct-host.txt / pins-host.txt. The independent stream uses first visible BVALID as its write visibility point and accepted AR as its read sampling point. The mirror compares results without using internal RAM bank equations. Coverage counts are directed and observed test events, not RTL line, toggle or exhaustive protocol coverage.

## Formal and structural evidence

Run bash formal/check.sh work/formal with yowasp-yosys. formal/ack.py extracts the write-control RTL from the source at runtime. The independent shadow tracks accepted address and masked data until B consumption. The phase, RAM read demand and incoming response flags are unconstrained. Reset is sampled low initially then high. The original 12-step check finds a counterexample. The repaired 12-step check passes, and temporal induction closes the strengthened queue and ACK safety invariants. A legal split ACK witness exists. The proof is limited to this two-state abstraction. It excludes core progress, full read arbitration, CDC and physical isolation. See formal/*.log.

Verilator board assertion lint passed. YoWASP Yosys 0.72 reported zero structural problems before and after memory processing with 27 distinct register-expansion warnings. The isolated scratch xcup mapping before LUT mapping reports 16 RAMB36E2 with a register warning for q. No whole-device utilization, Vivado timing, board measurement, VCS run or ASIC sign-off.

## Optimization review

Reviewed BitSieve_Opt_20261221.zip ([archived input]). Current 24-bit RTL, unmodified Run 31 inside the repaired wrapper and idx24.patch on the shared width-clean core each ran the integrated suite, ownership tests and smoke cases. Their respective direct, raw and selector logs agree byte-for-byte in all three groups. Each build checked its own golden rows. Use bash experiments/compare.sh NEW_DIRECTORY. The indexed selector again reduced isolated pre-LUT generic muxes from 12,119 to 8,831. Keep it first for routed A/B evaluation, deferred pending timing and fit. Preserve 24-bit arithmetic. Do not adopt the narrower candidates or replace the command-specific address guard.

Retained existing fixed scratch steering. The standalone SAT miter passed again, with 905, 94 and 11 generic cells for dynamic, direct and simplified-guard variants. These are steering-only estimates. No shortened guard was applied. The actual integrated memory was checked separately with command-specific limits. No new optimization was merged.

## Next actions

1. Resolve the actual PS/HP interconnect, outstanding transaction isolation, address assignment, interrupt routing and reset sequencing. Fatal tests discard external queues before coordinated reset. The top requests isolation and cannot perform external recovery by itself.
2. Add multi-seed overlap and fault injection around the final accepted read, idle-to-active transition and completion, including stalled sidebands. Use four-state verification when available. Preserve all replay checks and the early ACK negative control.
3. Complete board integration Tcl, verify inference on the installed part and time the full design. Keep the portable single core and add optional configurable VCS/DC scripts. The decoder, attention and LM head remain outside this sprint.

## Clean restore

The S01-based clean extraction passed bash run.sh including C11 driver, 103,680 descriptor checks, 82,768 scratch cycles, lint, both integrated builds, compact cases and five internal fault injections. The range and memory commands compare silently against logs/s03 reference summaries and fail on any difference. See logs/s04/replay.txt. The final ZIP carries the identical replay RTL, bench and driver plus updated documentation, formal checks and additional evidence. The extracted write-control induction check runs separately from run.sh.
