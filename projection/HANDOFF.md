# BitSieve S06 • 23 December 2026 • Malaysia

**Accepted for the next KV260 implementation pass.** Independent matched simulation and arithmetic proofs support promoting the shared-adder RTL from today's build. The only synthesizable change from S05 is in core/rtl/bs_lanes.sv. S05 remains the rollback. No RTL mismatch required a repair. Two script guards did require repair. No clock, board performance, ASIC area or energy result is claimed.

Start with [reproduction](REPLAY_20261223.md), [the projection contract](IMPLEMENTATION.md), [interface integration](INTEGRATION.md) and [the KV260 checklist](KV260_20261223.md). The README describes memory timing and collision behavior. Logs in logs/s06 are from this verification. In these filenames new means the accepted candidate RTL and pins means the integrated bs_kv260 simulated through bs_pins. Earlier logs and experiments remain historical.

## Identity and decision

- Run 31, khalod55tat-dev/my-fyp at f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56. The verified saved sources supplied all 25 original files including the real Run 8 inputs. The Final(1) source manifest, IMPLEMENTATION.md, cases.py and bs_profile.py matched the sprint copies exactly. No alternative model or RTL was substituted.
- The original S01, S04, S05, candidate and optimization inputs were independently verified. The candidate’s archived S05 profile matched the separately restored S05. Applying the candidate lane and integration patches to a disposable S05 tree reproduced the RTL, tests, host and target directories. The synthesis expression also matched the research share.patch after excluding verification assertions.
- S04 to S05 separated the synchronous 38-bit bs_router tag write from resettable ownership logic. S05 to S06 moved the P/R operand selection before a common 24-bit addition. Negative P uses four copies of the correction bit in the low nibble plus carry at bit zero, yielding 16 times that bit and preserving the old low nibble. All 64 lanes keep the same widths, timing and tier policy. No changes to reduction, head, attention or decoder. The read-enable and invalid-data masking experiments remain isolated in experiments/lanes. The masking trial previously increased switching in seven stalled cases. It has no routed energy evidence.
- The shared SV core uses S=4, AW=40, OUT=16, ORD=1, PF=0, TOPK=0, both fault parameters off, 24-bit sums and signed 36-bit outputs. A 32-byte descriptor, four ordered 128-bit read channels and 64 KiB scratch remain unchanged. No forked ASIC datapath. Restore verifies the width, router and lane patches successively. provenance/profile.sha256 is the accepted S06 core profile. The build handoff and manifest are under provenance/build_20261223. The release carries the final scripts and tests directly.

## Matched before and after

All three independently rebuilt core versions used the same shell RTL, Verilator 5.054, assertions, C++ harness, Python 3.12, NumPy 2.3.5 and freshly generated golden vectors. Standard cases include real Qwen3 projection inputs, synthetic six-tile cases, 4,128 entries, D4, N3.0, N4.0, S2.5, clipped budgets, sparse and zero vectors. Seeds 1, 2, 3 and 7. Four ordered independent ports, 20–149 cycle due delay, 78% AR readiness and 85% eligible R offer probability (38% and 48% on seed 7). Direct store readiness 85% or 35%, hardwired ready on pins. Random draws and holds are identical within each comparison. Each per-case CSV including all 12 counters matched byte for byte.

|Standard suite per revision|S04|S05|S06|
|---|---:|---:|---:|
|Direct EXEC cycles|2,226,581|2,226,581|2,226,581|
|Pins EXEC cycles|2,213,700|2,213,700|2,213,700|
|AR stalled port-cycles, each interface|230,923|230,923|230,923|
|R stalled port-cycles, each interface|3,846|3,846|3,846|
|Lane blocked port-cycles, each interface|6,353|6,353|6,353|
|Bursts, each interface|371,040|371,040|371,040|
|Accepted bytes, each interface|94,986,240|94,986,240|94,986,240|
|Signed rows, each interface|184,320|184,320|184,320|
|Passed jobs, each interface|76/76|76/76|76/76|

Requested payload per EXEC cycle remained 42.6601 direct and 42.9084 pins. EXEC includes one quiet observation per job. Stalls overlap, and payload includes scales and mandatory zeros. There is no cycle or traffic reduction. These interfaces repeat the same jobs. Do not sum them as distinct workloads.

**New arithmetic and parity cases.** Five additional matrices at seeds 7, 23 and 20261223 passed 15/15 per revision and interface, another 76,800 rows. Direct used 461,021 EXEC cycles and pins 449,897. Each received 17,031,168 bytes, with zero R stalls. The verification-only all-high M1 case drove x=−128, alternating extreme weights and scale 255 through all 32 groups at D=4096. The analytic extrema −15,909,519,360 and +16,043,212,800 matched the independent int64 formula, packed model and RTL. Six tiles exercised parity reuse, all residual nibbles, repeated zeros and mixed scales. Sparse and clipped N3.0 produced identical outputs at 2,352 and 192 bursts. The empty capped case wrote 6,144 zeros with no AXI reads. The policy change is not credited to the adder. A separate six-job chain switches between these shapes without reset.

## Structural and formal evidence

|YoWASP Yosys 0.72, matched stages|S04|S05|S06|
|---|---:|---:|---:|
|Isolated router FDRE / RAM32M16|608 / 0|0 / 3|0 / 3|
|Isolated router generic mux|590|20|20|
|Isolated lane slice CARRY4|867|867|483|
|Slice generic XOR / mux|4,586 / 12,119|4,586 / 12,119|2,602 / 11,543|
|Slice RAM32M16 / RAMB18E2 / DSP48E2|236 / 12 / 4|236 / 12 / 4|236 / 12 / 4|
|Full KV260 hierarchy generic add cells|1,381|1,381|869|
|Hierarchy generic memory cells|96|100|100|

Isolated xcup runs stop before LUT mapping. Identical modules reuse the same measurement across adjacent revisions. The full hierarchy was checked separately for all three revisions, before and after generic memory processing. No structural errors. Distinct memory expansion warnings were 27, 26 and 26. The 44.3% reduction is in intermediate CARRY4 cells per slice, not a placed area percentage. Vivado may choose a different sharing and carry implementation.

The extracted arithmetic assignment passed SAT equivalence to S05. A new independent proof extracted the actual decoder, fresh-word selection and adder and checked P0, P1, R0 and R1 against signed integer products for every activation, tier, plane code, saved sign, promotion, freshness and old 24-bit value. The proof checks the generated lane body at index zero, modulo 2²⁴. Ignoring the saved sign failed only P1 as expected. Both versions passed 262,144 directed SV rows each and the injected missing carry tripped the lane assertion. Router equivalence closed 898/898 points after memory lowering and async2sync. The abstract ACK check caught the former bug, passed 12 steps and induction, and found the split ACK witness. These two-state checks do not establish full sequential equivalence, analog reset safety, unknown propagation or liveness.

## Interface tests and fixes

- Direct and pins matched fault, ownership, smoke and boundary logs for all three revisions. Tests included split AW/W and simultaneous transfers, stalled R/B, three early ACK orders, 35 rejection patterns, partial resets, missing data, early and missing RLAST, bad RID, late RRESP, no AR progress, first-error retention, mid-job reset and six quarantine races. Twenty injections per interface placed the final beat on the watchdog deadline, tested error priority or injected unsolicited data at launch and verification. Each was followed by recovery. The clean run also detected all five internal mutations. The generated bs_bd wrapper passed the pins regression, ownership, boundary and nine smoke jobs.
- The strengthened public host test ran nine sequences through bs_bd. Each blocked invalid geometry, alias, wrap, length and watchdog errors before MMIO, exercised timeout and bad RID quarantine, rejected retry, then checked a drained late SLVERR and a clean resubmission. All returned 1,024 correct final rows. The monitor checked two-cycle reset release. The testbench disposes of external responses before reset. A physical isolation controller is still required.
- The range and scratch regressions matched their oracles for 103,680 descriptors and 82,768 cycles including 8,197 coincident accesses. The router ran 272 valid bursts, 256 simultaneous push/retire events, three malformed cases and 1,774 stalled last-beat cycles. A dropped simultaneous tag write was detected. Common SV router smoke covered 256 beats.
- Offline Tcl found seven guard failures. Nonfinite clock inputs could pass both the Vivado OOC and optional DC entry checks. A tiny OOC period rounded to zero. The repaired scripts reject these before creating outputs. All seven invalid OOC and six invalid DC period tests, the 4 ns XDC check and a directory-reuse guard passed. The mock BD checked normal order and 13 invalid configurations. The VCS entry passed shell parsing and both common SV tops passed Verilator lint. No licensed tools ran.
- Logs named clock_before, original, mutant, wrong_sign, tag_mutant and the deliberately broken lane contain expected failures. clock_after and the passing negative-control checks distinguish these from unresolved failures.

## Package and next steps

Logs under logs/s06 include the standard and extra comparisons, two clean staging restores and build evidence. run.sh passed from a fresh stripped archive. A second fresh extraction rebuilt the integrated tops and reran the matched measurements including all directed cases. The distributed archive adds evidence and documentation. Its synthesized sources match the tested copies. The original archives and upstream repository were left untouched.

Use the shared adder in the next controlled implementation build. Keep the S05 rollback until routed setup, hold, utilization and board energy are reviewed. Inspect steering fanout and timing through the new operand mux. Physical PS/HP connectivity, cache behavior, quarantine recovery, DRAM contention, four-state behavior, clock closure, power and Synopsys mapping remain open. The next hardware steps are in KV260_20261223.md.
