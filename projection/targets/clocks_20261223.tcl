# Offline negative checks and a mock OOC run. No vendor tool invocation.
# Run at package root with a fresh temporary directory.
if {[llength $argv]!=1 || [file exists [lindex $argv 0]]} {error "pass new test directory"}
set tmp [file normalize [lindex $argv 0]]
file mkdir $tmp
set edits 0
proc get_parts args {return {testpart}}
proc create_project args {incr ::edits}
foreach cmd {read_verilog read_xdc synth_design report_utilization opt_design place_design phys_opt_design route_design write_checkpoint report_control_sets report_timing report_route_status report_drc check_timing report_timing_summary} {
    proc $cmd args {}
}
proc get_timing_paths args {return path}
proc get_property args {return 0.2}
proc ooc {t name} {
    set argv [list testpart $t [file join $::tmp $name]]
    source fpga/ooc.tcl
}
set errors 0
set i 0
foreach t {0 -0.2 bogus Inf NaN 1e999 0.00001} {
    incr i
    if {![catch {ooc $t reject$i}] || [file exists $tmp/reject$i]} {
        puts "FAIL OOC accepted or mutated output for $t";incr errors
    }
}
ooc 4.0 valid
set f [open $tmp/valid/clock.xdc r]
set clock [string trim [read $f]]
close $f
if {$clock ne {create_clock -name pl_clk -period 4.0000 [get_ports clk]} || ![catch {ooc 4 valid}]} {error "OOC clock/output guard"}
set env(BS_LIBS) [list [file normalize targets/projection.f]]
set env(BS_TOP) bs_lanes
set env(BS_SDC) [file normalize targets/kv260.f]
foreach t {0 -1 invalid Inf NaN 1e999} {
    incr i
    set env(BS_PERIOD) $t
    set env(BS_OUT) $tmp/dc$i
    if {![catch {source asic/dc.tcl} msg] || $msg ne "Bad period" || [file exists $tmp/dc$i]} {
        puts "FAIL DC period guard $t ($msg)";incr errors
    }
}
if {$errors || $edits!=1} {error "clock guard failures $errors"}
puts "PASS 7 invalid OOC periods, 6 invalid DC periods, 4 ns XDC and reused directory rejection (Tcl mock)"
