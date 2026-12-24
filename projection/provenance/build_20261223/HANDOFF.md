# BitSieve A3.1 • 23 December 2026 • KV260 build candidate

**For independent verification.** Keep S05 as the accepted rollback until this candidate is verified. The single synthesizable change is a shared 24-bit lane adder in core/rtl/bs_lanes.sv. The candidate passed matched RTL, arithmetic and recovery tests. No measured cycle gain. Route both versions before making any physical resource or timing claim.

## Provenance and scope

The latest available numbered checkpoint was S05 ([archived input]). Its Dec 22 handoff, profile, restore and comparison scripts and file manifest are preserved in provenance/s05. S04 ([archived input]) was restored separately. Both restores used S01 ([archived input]). S04, S05 and Dec 23 research manifests passed for 159, 257 and 92 files. See provenance/inputs_20261223.sha256. S05 was left intact.

The immutable source is khalod55tat-dev/my-fyp Run 31 f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56. The Final(1) contract ([archived input]) matches IMPLEMENTATION.md, provenance/upstream.sha256, sim/cases.py and sim/bs_profile.py byte for byte. The reconstructible source set includes the real Run 8 vectors and Python golden model. No Astra substitution or upstream push. No platform-specific arithmetic. bs_core keeps S=4, AW=40, OUT=16, ORD=1, PF=0, TOPK=0 and disabled faults. The shell keeps a 32-byte descriptor, 64 KiB scratch, four ordered 128-bit read interfaces, 36-bit signed output and S05 tag RAM. No changes to planner, address checks, accumulation precision, reduction sequencing, fault handling or scratch collision semantics.

## What changed

S05 selects between completed P and R sums. The candidate selects the shifted operand first and uses one addition path. On R the complement correction remains at bit zero. For P, repeating neg across the low four operand bits and adding neg gives 15 × neg + neg = 16 × neg. This applies the correction at bit four while keeping the old low nibble intact, even following a residual. Equality holds modulo 2²⁴. The wider signed mathematical reference and low-nibble assertions are enabled only by BS_ASSERT. See provenance/lanes_20261223.patch, rooted at core. The actual synthesis expression matches the research share.patch. A separate integration_20261223.patch is rooted at the package and covers script, test, driver, Tcl and documentation changes outside the core. New files are also included directly.

Do not stack the research alternatives. experiments/lanes contains their separate diffs and prior evidence. The isolated memory enables increased direct sum transitions 10.01%. Adding invalid-data masking reduced the aggregate but raised activity in seven stalled direct cases. Leave these outside the candidate pending routed power and workload evidence. There is no energy result for the shared adder.

## Matched results

All new evidence is under logs/build_20261223. Older logs are historical. Direct results use random store readiness. Pins results use the always-ready KV260 adapter. Each comparison uses identical compiled harness settings, regenerated Qwen3 inputs, synthetic stress vectors, seed order, memory behavior and exact per-policy golden expectations. Seeds 1, 2, 3 and 7 over 19 independent cases cover D4, N3.0, N4.0, S2.5, sparse, capped, zero, six-tile and 4,128-entry workloads. AR readiness is 78% (38% on seed 7). Eligible R offers use 85% (48%) with 20–149 cycle due delay, ordered held returns and randomized direct store readiness 85% (35%). Each CSV matched its paired run and the archived S05 table byte for byte, including every hardware counter.

|Per arm|Direct S05 → candidate|KV260 pins S05 → candidate|
|---|---:|---:|
|Passed jobs|76 → 76|76 → 76|
|Signed rows|184,320 → 184,320|184,320 → 184,320|
|EXEC cycles|2,226,581 → 2,226,581|2,213,700 → 2,213,700|
|Core busy|2,226,505 → 2,226,505|2,213,624 → 2,213,624|
|AR / R stalled port-cycles|230,923 / 3,846 unchanged|230,923 / 3,846 unchanged|
|Lane blocked port-cycles|6,353 unchanged|6,353 unchanged|
|Bursts / R beats|371,040 / 5,936,640 unchanged|371,040 / 5,936,640 unchanged|
|Accepted payload bytes|94,986,240 unchanged|94,986,240 unchanged|
|Requested bytes per EXEC cycle|42.6601 unchanged|42.9084 unchanged|
|Rows per 1,000 EXEC cycles|82.782 unchanged|83.263 unchanged|

The interfaces repeat the same jobs. EXEC includes a quiet observation per job. Stalls overlap. The payload includes scales and mandatory zeros. In the direct suite few_cap seed 2 stayed at 2,024 EXEC with 866 R stalls and 1,289 blocked lane port-cycles. gu_syn_D4 seed 7 stayed at 105,783 EXEC with zero R stalls. Host transfer time, memory contention and actual board clocks are outside these numbers.

## Verification and resource evidence

- Verilator 5.054, assertions enabled. The new SV sweep checked 256 INT8 values × 16 signed-magnitude P encodings × 16 residual encodings × four scales (0, 1, 127, 255), 262,144 rows each on S05 and candidate. The final negative base column tests residual nibble preservation. A dropped-carry mutation failed the new lane assertion as required. Yosys SAT proved the extracted assignment equal for arbitrary 24-bit old value, 12-bit complemented input and both control bits. The deliberate mutant produced a counterexample. These expected failures are logged. No full sequential or four-state proof is implied.
- A stripped, restored staging copy passed run.sh. Both tops passed independent and 19-job chained runs, 20 boundary injections with recovery each, 35 rejection patterns, seven driver cases, six quarantine races, mid-command reset, ownership, smoke and error checks. Five internal faults were detected. The range and scratch tests matched the saved oracles for 103,680 descriptors and 82,768 cycles including 8,197 collisions. The generated bs_bd wrapper independently matched the pins regression, boundaries, ownership and nine smoke jobs. The router regression checked 272 legal bursts and the common SV smoke checked 256 beats.
- The new bs_submit_image helper validates relocation before issuing MMIO. The wrapper test rejected misaligned and undersized apertures without bus access and passed nine watchdog, quarantine, blocked retry, coordinated reset and full-row recovery sequences for D4/N30/N40 with seeds 1, 3 and 7. A simulation-only monitor checked synchronous release and inactive reset outputs. External outstanding responses were disposed of before reset. Actual bridge isolation remains unverified.
- The offline Tcl tests passed the normal endpoint sequence, seven configuration failures and six additional invalid mappings before BD mutation. The OOC script accepts a fresh report directory and records control sets and setup/hold details. The shared source lists passed lint. VCS and DC entries now accept a lane target. Only shell syntax and Tcl completeness were checked for the optional licensed flows.
- Yosys 0.72, identical xcup pre-LUT stage for isolated bs_lanes. CARRY4 867 → 483 (−44.3%), generic mux 12,119 → 11,543, generic XOR 4,586 → 2,602. Both retain 337 FDCE, 262 FDRE, 236 RAM32M16, 12 RAMB18E2 and four DSP48E2. Both full bs_kv260 hierarchy checks passed before and after memory processing. Generic add cells 1,381 → 869, memory cells 100 → 100. Each arm produced 26 distinct expansion warnings. See struct/*.pre and the two hierarchy logs. Cell counts are intermediate representations, with no placed LUT, CARRY8, frequency, area or power conclusion.

## Clean replay

Use a fresh directory with this archive extracted at its root and S01 in the parent. GNU patch, coreutils, Make, C/C++20, Tcl, Bash and Python 3.12 were used. Install the pinned tools in an isolated environment and make verilator-cli and yowasp-yosys available on PATH. Source hashes are checked before missing inputs are installed. A pristine Run 31 tree may replace S01. Only S01 was used in this run.

```bash
set -euo pipefail
python3 -m pip install numpy==2.3.5 verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
sha256sum --quiet -c SHA256SUMS
python3 restore.py ../BitSieve_RTL_S01.zip
python3 sim/audit_20261223.py
bash run.sh
bash sim/candidate.sh
tclsh targets/guard_20261223.tcl
bash sim/matched.sh pairs
bash sim/lane_20261223.sh lane
bash sim/board_20261222.sh board pairs/vectors
bash sim/image_20261223.sh image
bash experiments/lanes/compare_20261223.sh comparison
yowasp-yosys -s fpga/check.ys
```

The audit compares archived evidence and reverse-patches the candidate in a temporary directory. The matched script rebuilds both versions from a single package by undoing only the lane patch in a copy. The actual run used the separately restored S05 tree and identical build, metrics, boundary and smoke commands. For an independent full-hierarchy S05 comparison run fpga/check.ys in the separately restored S05 root. No generated tool binaries are required in the package.

## Next verification decision

Replay independently before promoting to S06. Route S05 and this candidate with the same installed K26 part, Vivado release and 4 ns target. Examine selector fanout and x3/neg to accm setup as well as hold, unconstrained endpoints, RAM modes and congestion. If Vivado already merges the baseline or timing worsens, keep S05 unless a measured benefit justifies the change. Use INTEGRATION.md for PS/HP mapping. Verify four-port isolation and stale-response exclusion on actual fabric. Collect matched activity and paired rail energy measurements before crediting a power change. Vivado, VCS/DC and hardware were unavailable.
