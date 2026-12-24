# Usage from a my-fyp checkout: vivado -mode batch -source /path/to/core_ooc.tcl -tclargs <installed-part> 4.000
if {[llength $argv]!=2} {error "Supply an exact installed part and clock period in ns"}
lassign $argv part period
if {![string is double -strict $period] || $period<=0} {error "Invalid period"}
if {[llength [get_parts -quiet $part]]!=1} {error "Confirm the K26 part in the installed device catalogue"}
set dir [file normalize [file join work projection_ooc $period]]
file mkdir $dir
create_project -in_memory -part $part
foreach m {ctrl frontend planner dispatch agu router stream_merge replay lanes reduce engine core} {
    read_verilog -sv rtl/bs_${m}.sv
}
set f [open [file join $dir clock.xdc] w]
puts $f [format {create_clock -period %.4f -name core_clk [get_ports clk]} $period]
close $f
read_xdc [file join $dir clock.xdc]
synth_design -mode out_of_context -top bs_core -part $part -generic {S=4 AW=40 OUT=16 PF=0 ORD=1 TOPK=0}
report_utilization -hierarchical -file $dir/synth_util.rpt
opt_design
place_design
phys_opt_design
route_design
write_checkpoint -force $dir/route.dcp
report_route_status -file $dir/status.rpt
report_utilization -hierarchical -file $dir/route_util.rpt
report_timing_summary -delay_type min_max -report_unconstrained -file $dir/timing.rpt
check_timing -verbose -file $dir/coverage.rpt
report_drc -file $dir/drc.rpt
foreach d {max min} {
    set p [get_timing_paths -delay_type $d -max_paths 1]
    if {![llength $p]} {error "Missing timed paths"}
    puts "OOC $d path slack in ns [get_property SLACK $p]"
}
