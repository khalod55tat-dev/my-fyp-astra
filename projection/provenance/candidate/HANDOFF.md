# BitSieve projection candidate | 22 December 2026 | Malaysia

**For independent S05 verification.** Candidate is based on verified S04. The only changed compute-tree file is core/rtl/bs_router.sv. The tag FIFO now uses a separate clocked RAM write. Registered pointers, counts and output hold logic retain their reset. Use this as the next verification input. Keep S04 as the rollback until accepted. No upstream push or change to prior archives.

## Restore and run

Extract in a new directory. Linux x86-64 with Python 3.12, NumPy 2.3.5, pip verilator==5.54.0, C/C++, make, GNU patch, coreutils and Tcl. For structural experiments install yowasp-yosys==0.72.0.0.post1310. Run at the extracted root. Output directories for experiments must be new.

```bash
sha256sum -c SHA256SUMS
python3 restore.py ../BitSieve_RTL_S01.zip
(cd core && sha256sum -c ../provenance/profile.sha256)
bash run.sh
bash sim/candidate.sh
tclsh targets/mock_bd.tcl
bash experiments/router/profile.sh work_profile
bash experiments/router/structural.sh work_structure
yowasp-yosys -s fpga/check.ys
```

S01 is [archived input]. Alternative input is the pristine khalod55tat-dev/my-fyp tree f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56. The source and contract manifests matched BitSieve_Final(1).zip. S04 is [archived input], SHA-256 81fcb8fd3fdb356bec9b6f4a8d869b007d00d6c64c0e9bd42c7ca1a5234d93ef. Checked the complete S04 and research manifests. S01 supplies the original Run 8 inputs. No synthetic substitution for those vectors. See provenance/archives.sha256 for archive digests.

Restore checks 25 Run 31 hashes, applies widths.patch, verifies 25 S04 hashes, applies router.patch, then checks 25 candidate hashes. Only the 17 unchanged inputs are omitted. To reconstruct the S04 core separately, copy the restored core to a fresh folder and reverse provenance/router.patch using patch -R -p1 there. Verify with provenance/s04/profile.sha256. Do not reverse patches in the active tree. The separate S04 archive is needed only to reproduce the entire prior package.

## Implementation and decision

S=4, AW=40, OUT=16 per port, ORD=1, PF=0, TOPK=0. One ordered ID per 128-bit port, 64 KiB scratch, 32-byte descriptor. All 38 tag bits stay intact. No changes to 24-bit group accumulators, signed 36-bit outputs, address guards, dispatch, drain, 4 KiB splitting or quarantine.

The prior asynchronous reset process included a RAM write and expanded q into registers in this flow. The candidate writes one tag on a rising edge with rst_n and tq_push. The read remains combinational at rp. A push into empty cannot be consumed until after the edge. Each accepted RLAST advances rp, including during simultaneous push and pop. No push at full, even with retirement. Simultaneous legal push and return use different addresses. Stale array contents after reset are inaccessible at count zero. This is portable RTL with no vendor primitive or technology branch. Keep equivalent latency if mapping memories in another technology.

BS_ASSERT checks pointer distance, bounded shadow occupancy, full-blocked issue, nonempty consumption, no accepted collision and stable complete output payload under backpressure. Malformed RLAST remains a fault input, not an assumption. The core uses pre-existing all-issued and drained conditions. No early credit bypass.

|Matched evidence|S04|Candidate|
|---|---:|---:|
|Core cycles, 76 runs|2,273,687|2,273,687|
|Accepted bursts / bytes|371,040 / 94,986,240|371,040 / 94,986,240|
|AR wait / R wait, port-cycles|259,364 / 3,402|259,364 / 3,402|
|Pending without RVALID|2,634,371|2,634,371|
|Lane / output stalls|5,669 / 16,626|5,669 / 16,626|
|Golden-requested B/cycle|41.7763|41.7763|
|Isolated router FDRE / FDCE|608 / 182|0 / 182|
|Generic muxes / RAM32M16|590 / 0|20 / 3|

Resource rows are YoWASP Yosys 0.72 xcup estimates before LUT mapping for one router. They cannot predict full-chip LUT count, clock or energy. No measured speedup. Synchronous two-state equivalence after memory lowering and async2sync passed 898/898 points with matched state. No proof of asynchronous reset timing. Full KV260 top passed Yosys structural checks before and after memory processing with 26 distinct warnings. Review logs/candidate/check.log. No Vivado, physical DDR, power, VCS or DC results.

## Evidence actually run

- Baseline and candidate used the same 19 cases × seeds 1, 2, 3, 7. The standalone profile uses deterministic per-port opportunities indexed by cycle and latency by accepted burst ordinal. Both CSV files match byte for byte including all counters and stall probes. The research baseline matches too. See logs/candidate/stats.txt and experiments/router/bench.cpp. Pinned Verilator names are used by the passive probes.
- Ran bash run.sh on restored S04 and on a separately stripped and restored candidate. Direct bs_projection and flattened bs_pins each passed 76/76 independent jobs with 184,320 signed rows per interface, 19 sequential jobs, nine smoke runs, ownership, stalled channels, early ACK, fault/recovery, six late races and driver scenarios. Same vectors repeat across interfaces. Five direct internal mutations passed. C API, 103,680 descriptor checks and 82,768 scratch cycles passed. The PASS and transaction lines of base.log and after.log are identical. All logs in logs/candidate are fresh except the copied manifest-check results from this run's input validation. Older logs outside this folder are historical.
- Focused FIFO C++ tests passed on both routers. 272 legal bursts in the main sequence, 256 simultaneous pushes and retirements, 1,774 stalled RLAST cycles, full reset, early and absent RLAST and unsolicited R. Separate portable SV smoke passed on the candidate in Verilator, 16 tags, 256 beats, 48 blocked cycles. New host relocation, wrapper regeneration, lint, seven bad configurations and offline Tcl endpoint order checks passed. See all-extra.log and mock.txt. The main suite and supplemental checks run separately.
- Reviewed BitSieve_Opt_20261222.zip, [archived input]. Its isolated alternatives, reports and source notes are in experiments/router. Their compact and both diffs target S04 only. Their mapping and sweep evidence is imported, not rerun as candidate tests. OUT8 lengthened aggregate time 18.56%, OUT32 saved 224 cycles but exceeds shell accounting, PF1/PF2 saved only 16 cycles each. Keep all disabled. The conditional 20-bit tag saves one additional isolated RAM primitive over split but imposes a new contract. No specialization. Only 1,517 plan-port conflict cycles and 1,083 picker waits were observed. A single port remains adequate here. Occupancy and stall counts overlap. No mixed-load DDR guarantee.

## Next verification and physical gates

1. Independently replay both commands above and stress a final accepted read coincident with timeout, delayed invalid sidebands, reset after isolation and first post-reset traffic. Repeat in four-state simulation when available. Confirm the RAM write never sees stale credit after reset. Keep the early-ACK negative control and the 4 GiB boundary tests. If accepted, preserve the new restore chain in S05 and add verification evidence.
2. Follow INTEGRATION.md. Compare isolated and full Vivado builds at matched seeds, part and clock. Inspect inferred q, LUTRAM/SLICEM pressure, FF, routing congestion, rp-to-label and reset-to-write-enable paths, setup/hold and unconstrained paths. If Vivado already maps S04 equally, claim no physical gain. The flattened test covers bs_kv260. The added module-reference wrapper was generated and linted only.
3. For 23 December use the accepted S05 core. First test prior idx24 separately. Compare gated lane/drain registers on few_cap seed 2 (1,175 lane stalls) and dense six-tile controls. Preserve bank lifetimes and provisional ownership. Use actual toggles, routed timing and board energy before claiming savings.
