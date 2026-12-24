# Run from project root with the exact installed part and clock period in ns.
if {[llength $argv] ni {2 3}} {error "Pass PART PERIOD_NS and optionally NEW_DIRECTORY"}
lassign $argv part period
if {![string is double -strict $period] || !($period>0 && $period<Inf) ||
    [format %.4f $period] eq "0.0000" || [llength [get_parts -quiet $part]]!=1} {error "Check part and period"}
set dir [file normalize work/ooc]
if {[llength $argv]==3} {set dir [file normalize [lindex $argv 2]]}
if {[file exists $dir]} {error "Choose a new OOC output directory"}
file mkdir $dir
create_project -in_memory -part $part
source fpga/sources.tcl
read_verilog -sv [bitsieve_sources kv260]
set f [open $dir/clock.xdc w]
puts $f [format {create_clock -name pl_clk -period %.4f [get_ports clk]} $period]
close $f
read_xdc $dir/clock.xdc
synth_design -mode out_of_context -top bs_kv260 -part $part
report_utilization -hierarchical -file $dir/synth.rpt
opt_design
place_design
phys_opt_design
route_design
write_checkpoint -force $dir/routed.dcp
report_utilization -hierarchical -file $dir/route_util.rpt
report_control_sets -verbose -file $dir/control_sets.rpt
report_timing -delay_type max -max_paths 30 -file $dir/setup.rpt
report_timing -delay_type min -max_paths 30 -file $dir/hold.rpt
report_route_status -file $dir/route_status.rpt
report_drc -file $dir/drc.rpt
check_timing -verbose -file $dir/coverage.rpt
report_timing_summary -delay_type min_max -report_unconstrained -file $dir/timing.rpt
foreach d {min max} {
    set p [get_timing_paths -delay_type $d -max_paths 1]
    if {![llength $p] || [get_property SLACK $p]<0} {error "Check $d timing"}
}
