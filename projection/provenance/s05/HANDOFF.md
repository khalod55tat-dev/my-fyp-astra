# BitSieve S05 | 22 December 2026 | Malaysia

**Accepted base for 23 December — S05.** The only synthesizable core change from S04 is the split tag FIFO write in core/rtl/bs_router.sv. Retain all 38 tag bits, 16 credits and the existing credit timing. No performance or power gain is claimed. No production RTL repair was required during independent replay. S04 stays separate for rollback. No repository or previous archive was modified.

## Identity and clean restore

The immutable base is khalod55tat-dev/my-fyp Run 31 at f8e2b3ee7b729640a7d38743afc34b8cb8ae2d56. The supplied S01 reconstruction verified all 25 original hashes. IMPLEMENTATION.md, sources.sha256, cases.py and bs_profile.py match the supplied Final(1) contract. The original Run 8 layer vectors were available. Synthetic six-tile and maximum-plan cases supplement them. No Astra substitution. See provenance/inputs_20261222.sha256 for all five archive hashes.

| Saved input | Library identifier |
|---|---|
| S01 restore source | [archived input] |
| S04 rollback | [archived input] |
| 22 December candidate | [archived input] |
| 22 December research | [archived input] |
| Final(1) contract | [archived input] |

The source manifests verified 159 S04, 212 candidate and 56 research files. The research split.patch is an exact prefix of provenance/router.patch. The extra hunk adds simulation assertions. provenance/widths.patch reconstructs S04 from upstream. The S05 core profile matches the candidate byte for byte. Compare against provenance/s04/profile.sha256 for S04. The integration patch, verification patch and full added sources accompany the core patch. Archived reports under logs/candidate and earlier directories are historical. Use logs/s05 for the independent results.

In an empty directory extract S05, with S01 in the parent directory. Use Linux, GNU patch, coreutils, Make, C/C++, Tcl, Python 3.12 and the packages below. Scripts use Bash. Use a fresh destination per comparison. Never unpack over an earlier checkpoint.

```bash
python3 -m pip install numpy==2.3.5 verilator==5.54.0 yowasp-yosys==0.72.0.0.post1310
sha256sum --quiet -c SHA256SUMS
python3 restore.py ../BitSieve_RTL_S01.zip
(cd core && sha256sum --quiet -c ../provenance/profile.sha256)
bash run.sh
bash sim/candidate.sh
tclsh targets/mock_bd.tcl
bash sim/matched.sh matched
bash sim/board_20261222.sh board matched/vectors
bash sim/tag_mutation_20261222.sh
bash formal/check.sh proof
bash experiments/router/structural.sh structure
yowasp-yosys -s fpga/check.ys
```

Only the 17 unchanged upstream inputs are omitted. A pristine Run 31 checkout root can replace the S01 argument. The verified path this session used S01. restore.py checks the upstream, prior and accepted profiles before installing missing inputs. Its printed “candidate hashes” are the accepted S05 hashes. For rollback, restore S04 directly in a separate directory. sim/matched.sh reconstructs the S04 core by reversing the router patch in a copy and checking all hashes. The shell and KV260 RTL are identical between these versions. Untracked outputs in the comparison directories include restored inputs and should stay local.

## Matched integrated simulation

Identical before and after on every row of each CSV, including the twelve hardware counter values. Each row is one independent command with its own golden comparison. The two interfaces repeat the same workloads. Do not sum their row counts. The direct test drives randomized store readiness. The board connects store_ready high. Compare within an interface.

| 19 cases × seeds 1, 2, 3, 7 | S04 direct | S05 direct | S04 KV260 | S05 KV260 |
|---|---:|---:|---:|---:|
| Passing jobs | 76 | 76 | 76 | 76 |
| EXEC cycles | 2,226,581 | 2,226,581 | 2,213,700 | 2,213,700 |
| Core busy cycles | 2,226,505 | 2,226,505 | 2,213,624 | 2,213,624 |
| AR stalled port-cycles | 230,923 | 230,923 | 230,923 | 230,923 |
| R stalled port-cycles | 3,846 | 3,846 | 3,846 | 3,846 |
| Counter 7 blocked port-cycles | 6,353 | 6,353 | 6,353 | 6,353 |
| Bursts | 371,040 | 371,040 | 371,040 | 371,040 |
| Accepted bytes | 94,986,240 | 94,986,240 | 94,986,240 | 94,986,240 |
| Signed rows checked | 184,320 | 184,320 | 184,320 | 184,320 |

EXEC includes one quiet observation per job. A stalled port has VALID high and READY low. Accepted bytes equal 16 times accepted beats. Latency excludes PS setup, host readback and clock conversion. The earlier isolated core profile uses a different stimulus schedule. No real DDR contention or bandwidth measurement is implied.

## Coverage and decision

- Rebuilt both original archives with assertions. Direct and flattened board suites passed. Repeated D4, N3.0, N4.0, S2.5, clipped budgets, empty and sparse activations, 4,128 plan entries and six tiles. Each interface also ran 19 chained jobs, nine smoke runs, 35 rejection patterns twice, seven bus/watchdog scenarios, a mid-command reset, six stray-response races, three early ACK orders, seven driver scenarios and independent AW/W/R/B stalls. Five internal direct mutations were caught. See S04.log and Candidate.log.
- The S05 bench measures the last accepted R beat of few_cap, then programs the watchdog to that exact EXEC cycle. Seeds 7, 13, 43 and 101 reached it on cycles 1640, 1375, 1405 and 1371. On the deadline, a legal final beat gave code 5, SLVERR gave 3, and bad ID plus SLVERR gave 4. Unsolicited returns on LAUNCH and VERIFY each gave 4. The bench drives invalid sidebands during gaps, checks held quarantine and denied reads, discards external queues, resets and checks every row of the next job. All 20 injections and 20 recovery jobs passed per version and interface. See *.edge and sim/edges.hpp.
- The generated fpga/bs_bd.v was also simulated around bs_kv260 with the same pins harness. Its regress, ownership, smoke and edge logs matched the corresponding pins results. The C relocation helper, configuration rejection, Tcl endpoint order and wrapper regeneration passed. The simulation does not test Vivado interface inference.
- Both isolated routers passed 272 bursts, 256 simultaneous push/retire events, 1,774 stalled final-beat cycles, full reset and three malformed cases. The new negative control deliberately drops a simultaneous write. The label scoreboard detected the corrupted metadata. Its failure is expected. The common SV smoke passed 256 beats. Range and scratch tests checked 103,680 descriptors and 82,768 cycles including 8,197 same-word collisions. run.sh compares these outputs silently with logs/s03. README.md defines memory timing and collision behavior.
- The RAM writes at a rising edge only on rst_n and tq_push. The head is read combinationally. Reset clears ownership and invalidates stale tags through count zero. Full blocks pushes even during retirement. Legal simultaneous accepted reads and writes use different addresses. No data path has been duplicated. bs_core remains S=4, AW=40, OUT=16, ORD=1, PF=0, TOPK=0 with 24-bit group sums and signed 36-bit results, four ordered 128-bit read ports, 64 KiB scratch and 32-byte command.

## Structural evidence and limits

YoWASP Yosys 0.72 proved 898/898 router equivalence points after memory lowering and async2sync with matched state. The ACK abstraction reproduced the earlier broken controller counterexample, passed 12 steps on the repair, closed induction and found a legal split ACK witness. This is two-state evidence. It excludes asynchronous recovery timing, arbitrary fabric progress, four-state X behavior and full-top equivalence.

In the isolated xcup pre-LUT flow FDRE fell from 608 to zero, FDCE stayed at 182, generic muxes fell from 590 to 20 and RAM32M16 rose from zero to three. The full KV260 hierarchy passed both structural checks per arm. Generic memory cells rose from 96 to 100, consistent with one tag array per slice. There were 27 distinct expansion warnings in S04 and 26 in S05. The removed warning was for the router queue. These counts do not establish routed area, clock or energy.

Full isolated mapping attempts with YoWASP 0.72 and 0.59 ended at the ABC stage without final statistics despite the command returning success. Their end fragments are saved in struct/incomplete_20261222.txt. The optional map_20261222.sh now requires a Yosys end marker. Use the completed structural.sh results only. Vivado, four-state Icarus, licensed VCS/DC and a physical KV260 were unavailable. No clock closure, area sign-off, power, bandwidth or energy measurement.

## Next checkpoint

1. Restore this overlay with S01, verify the profile and compare any 23 December candidate to this accepted base. Keep the S04 rollback separate. Evaluate idx24 only as an isolated alternative with matched command streams. Leave compact tags, OUT changes and PF variants disabled. Re-check the high-stall few_cap seed 2 and dense six-tile controls before adopting any drain changes.
2. Follow INTEGRATION.md for PS control and four HP paths, address translation, reserved DDR window, cache handling, IRQ and external isolation. Confirm the generated AXI interfaces in Vivado, map and route both versions on the same installed part with matched constraints. Inspect the reset-to-write enable and head-to-label paths, SLICEM pressure, hold and unconstrained paths. Physical recovery must prevent all old traffic before reset. Simulation explicitly discards external queues.
3. Preserve the single portable core and common tests. The optional VCS entry runs the SV router smoke only. The configurable DC flow needs real libraries and constraints. Attention, decoder and LM head remain out of scope.

## Clean replay

The stripped staging archive was extracted separately, verified, restored from S01 and passed bash run.sh through both tops and all five internal fault cases. See replay_20261222.log. The final package adds evidence, notes and separate wrapper, mutation and mapping utilities. The replayed RTL, host code, model, input generator, main tests and restore path are identical. The wrapper and mutation were run separately. sim/matched.sh is a convenience sequence for the individual build, boundary and metrics commands run here. Its output labels bs_projection and bs_pins correspond to direct and pins in logs/s05.
