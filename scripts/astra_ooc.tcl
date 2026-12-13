# Run from repository root. The installed Vivado device catalogue determines the exact part spelling.
# vivado -mode batch -source scripts/astra_ooc.tcl -tclargs bs_matrix xck26-sfvc784-2LV-c
set top [lindex $argv 0]
if {$top ni {bs_matrix bs_lanes bs_refine_agu}} {error "Choose bs_matrix, bs_lanes or bs_refine_agu"}
set part [lindex $argv 1]
if {$part eq ""} {set part xck26-sfvc784-2LV-c}
if {[llength [get_parts -quiet $part]] != 1} {error "Check K26 board files and get_parts *k26* before continuing"}
set out work/astra/ooc/$top
file mkdir $out
create_project -in_memory -part $part
read_verilog -sv [glob rtl/*.sv]
set fh [open $out/clock.xdc w]
puts $fh {create_clock -name pl_clk -period 4.000 [get_ports clk]}
close $fh
read_xdc $out/clock.xdc
if {$top eq "bs_lanes"} {
  synth_design -top $top -mode out_of_context -part $part -generic X4=1
} else {
  synth_design -top $top -mode out_of_context -part $part
}
report_utilization -hierarchical -file $out/synth_util.rpt
report_timing_summary -report_unconstrained -file $out/synth_timing.rpt
opt_design
place_design
phys_opt_design
route_design
write_checkpoint -force $out/routed.dcp
report_route_status -file $out/route_status.rpt
report_utilization -hierarchical -file $out/route_util.rpt
report_timing_summary -report_unconstrained -file $out/route_timing.rpt
report_drc -file $out/drc.rpt
check_timing -verbose -file $out/check_timing.rpt
set path [get_timing_paths -delay_type max -max_paths 1]
if {[llength $path]==0} {error "No timed path"}
puts "Worst OOC setup slack in ns [get_property SLACK $path]"
