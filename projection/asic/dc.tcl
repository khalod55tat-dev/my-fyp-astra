# Exploratory only. Provide library time units and a real IO/reset constraint file.
foreach var {BS_LIBS BS_PERIOD BS_SDC BS_OUT} {
    if {![info exists env($var)] || $env($var) eq ""} {error "Set $var"}
}
set top bs_projection
if {[info exists env(BS_TOP)]} {set top $env(BS_TOP)}
if {$top ni {bs_projection bs_router bs_lanes}} {error "Unsupported top"}
if {![string is double -strict $env(BS_PERIOD)] || !($env(BS_PERIOD)>0 && $env(BS_PERIOD)<Inf)} {error "Bad period"}
foreach lib $env(BS_LIBS) {if {![file isfile $lib]} {error "Missing $lib"}}
if {![file isfile $env(BS_SDC)]} {error "Missing constraints"}
set out $env(BS_OUT)
if {[file exists $out]} {error "Choose a new BS_OUT"}
file mkdir $out
source fpga/sources.tcl
define_design_lib WORK -path $out
set_app_var target_library $env(BS_LIBS)
set_app_var link_library [concat "*" $env(BS_LIBS)]
if {![analyze -format sverilog [bitsieve_sources projection]]} {error "Analysis failed"}
elaborate $top
current_design $top
if {![link]} {error "Link failed"}
create_clock -name bs_clk -period $env(BS_PERIOD) [get_ports clk]
source $env(BS_SDC)
redirect $out/design.rpt {check_design}
redirect $out/coverage.rpt {check_timing}
compile_ultra
redirect $out/area.rpt {report_area -hierarchy}
redirect $out/setup.rpt {report_timing -delay_type max -max_paths 20}
redirect $out/hold.rpt {report_timing -delay_type min -max_paths 20}
redirect $out/constraints.rpt {report_constraint -all_violators}
write -format ddc -hierarchy -output $out/design.ddc
exit
