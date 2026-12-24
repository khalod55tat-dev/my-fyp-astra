# KV260 integration and optional ASIC checks

Use a separate Vivado project with the installed board part and an open disposable block design. The portable projection sources remain in targets/projection.f. targets/kv260.f adds only the board adapter. The Verilog module-reference wrapper fpga/bs_bd.v adds AXI metadata and named pass-through connections for 91 pins. Regenerate with python3 fpga/bd_wrapper.py fpga/bs_bd.v after changing the flat top. Do not use the simulation adapter in synthesis.

1. Configure the PS, clock, reset controller, control bridge, four separate HP-facing bridge paths, interrupt input and external recovery controller. The bridge ports facing this design must match AXI4-Lite 32-bit data and 17 address bits, and four read-only AXI4 ports with 40-bit address, 128-bit data, ID zero, 16-beat bursts and depth 16. Use adapters for other widths or clocks. Keep the five accelerator-facing interfaces synchronous. Ensure each HP path preserves order and reaches the same reserved physical DDR bytes.
2. At the project package root in Vivado Tcl use the following after replacing the example object names and address in a local configuration. The script expects enabled, free bridge endpoints and an open block design. It adds no PS preset. It does not save the project. Inspect any failed partial attachment in a disposable copy.

```tcl
source fpga/attach.tcl
bs_add_sources
source fpga/example.tcl
# Configure bs_cfg for the actual project before proceeding.
bs_attach $bs_cfg
```

3. Review interface inference, segment visibility, ranges and clocks in Vivado. Check identity mapping for the common reserved window below 4 GiB and absence of overlap for the 128 KiB control window. Verify IRQ polarity and external isolation independent of software. The example names and address are placeholders. Offline tests verify Tcl structure and call order only. Neither module inference nor platform wiring has been verified in Vivado.
4. The active-low board reset asserts asynchronously and releases through two clocked stages. Keep the host stopped until reset and all interfaces are ready. During a fatal fault block new work, preserve the quarantine status and stop using partial data. The isolate output is a request. An external controller must isolate and drain or cancel all four paths, prevent old responses after reset, and coordinate reset with bridges before restarting. Never use ACK or reset the master alone to recover. Reinitialize descriptor and x. Reload weights if memory retention is uncertain.
5. Use the three smoke images as described in README.md. host/relocate.h takes eight relative descriptor words and a checked physical base and size. bs_relocate(dst,src,base,bytes) relocates only active regions and leaves dst unchanged on error. Then use bs_submit and bs_collect with cache synchronization and ordered callbacks. Never use a simulated address as a physical assignment. Compare every output, accepted burst and counter before measuring throughput.
6. Run fpga/ooc.tcl in separate restored A/B directories with the exact device and same constraints. Validate in-context routing separately. Collect per-port first/last return latency and accepted bytes, 30+ paired windows per policy, idle and loaded rail sampling and gross mJ per successful matrix. Report host-inclusive timings separately.

## Optional tool entry points

Use bash asic/vcs.sh NEW_DIRECTORY for the common router SV smoke with the projection file list. VCS defaults to vcs and may be set to its absolute path. For the lane sweep use bash asic/vcs.sh NEW_DIRECTORY lane_20261223. Each invocation selects one test. The integrated C++ suite remains Verilator-based.

For Design Compiler run dc_shell -f asic/dc.tcl at the restored root. Supply BS_LIBS as a Tcl list of absolute target .db paths, BS_PERIOD in library time units, BS_SDC as an additional constraint script for IO, loads, uncertainty and reset, and BS_OUT as a fresh directory. The entry script creates bs_clk. BS_TOP defaults to bs_projection or may be bs_router or bs_lanes. DC must map the portable memories or an approved technology adapter with identical timing and collision semantics. No custom SRAM model, floorplan, power or ASIC sign-off is included. The shell script and Tcl syntax were checked offline. Licensed tool execution is pending.

## 23 December build additions

- Before creating the module cell, fpga/attach.tcl resolves the host space and DDR targets and rejects aliased bus or signal pins. A failure during subsequent connection or validation can still leave a disposable design partly edited. Run tclsh targets/guard_20261223.tcl offline. This mock checks call order and six failure paths. It cannot establish physical connectivity.
- For separate reports use vivado -mode batch -source fpga/ooc.tcl -tclargs "$K26_PART" 4.000 work/route_20261223. The output directory must be new. Additional reports cover control sets and 30 setup and hold paths. Use identical settings for S05 and the candidate including tool version and implementation strategy. The portable memories and master protocols are unchanged.
- Include host/image_20261223.h in the PS program. After synchronization call bs_submit_image(&io, relative_words, x, D, seq, physical_base, image_bytes, watchdog_cycles). The helper wraps bs_relocate and bs_submit. Supply the eight original relative words only once and keep the owner locked. The helper checks geometry and 32-bit aperture arithmetic. The shell validates flags and budgets. Never relocate an already absolute descriptor. Poll bs_collect with the matching sequence. Treat BS_WAIT as a pending command, BS_FATAL as a request for external recovery and positive codes as failed jobs. Keep results private unless the final status is BS_OK. Cache maintenance, ordered MMIO callbacks that trap on bus errors, allocation and isolation remain platform responsibilities.
- sim/image_20261223.sh runs the helper against a generated bs_bd wrapper. It adds a test-only reset-release monitor, forces a watchdog, attempts a blocked retry, discards outstanding queues, resets, then reloads descriptor and x and checks every row. This is an idealized recovery sequence. Verify on hardware that no stale R beat can ever reach the reset master before attempting reuse.

## S06 clock checks

The OOC generator rejects a period that is nonpositive, nonfinite or would round to zero in its four-decimal-nanosecond clock constraint. The optional DC entry rejects nonfinite and nonpositive values in library units. Run tclsh targets/clocks_20261223.tcl NEW_DIRECTORY for mock tests. This test deliberately passes dummy file names for the rejection checks and never invokes a synthesis tool. Only use real libraries and SDC for DC. See KV260_20261223.md for the hardware gates.
