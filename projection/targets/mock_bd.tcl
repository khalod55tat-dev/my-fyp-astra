# Offline check of endpoint order and address calls. No vendor library.
source fpga/attach.tcl
source fpga/example.tcl
foreach procname {get_bd_cells get_bd_intf_nets get_bd_nets} {proc $procname args {return {}}}
foreach procname {get_bd_intf_pins get_bd_pins get_bd_addr_spaces get_bd_addr_segs} {proc $procname args {return [lindex $args end]}}
proc get_property {key obj} {
    if {$key eq "MODE"} {return [expr {[string match "ctrl_*" $obj] ? "Master" : "Slave"}]}
    return [expr {[string match "ps/*" $obj] || [string match "reset/*" $obj] ? "O" : "I"}]
}
set events {}
foreach p {create_bd_cell connect_bd_net connect_bd_intf_net assign_bd_address validate_bd_design} {
    proc $p args "lappend ::events \[linsert \$args 0 $p\]"
}
bs_attach $bs_cfg
if {[llength $events]!=16 || [lindex $events end] ne "validate_bd_design"} {error $events}
for {set i 0} {$i<4} {incr i} {
    if {[lindex $events [expr {2+$i}]] ne "connect_bd_intf_net hp${i}_bridge/S00_AXI projection0/M${i}_AXI"} {error "HP wiring"}
    if {[lindex $events [expr {11+$i}] end] ne [lindex [dict get $bs_cfg ddr_segments] $i]} {error "HP mapping"}
}
puts "PASS offline Tcl call order, four HP endpoints and segment order"
