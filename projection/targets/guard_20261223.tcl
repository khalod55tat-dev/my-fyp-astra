source targets/mock_bd.tcl
# Verify rejection before the first BD mutation. The normal call is tested above.
set events {}
rename get_bd_addr_segs original_seg
proc get_bd_addr_segs args {
    switch -- [lindex $args end] {
        missing {return {}}
        ambiguous {return {seg1 seg2}}
        default {return [original_seg {*}$args]}
    }
}
rename get_bd_intf_pins original_bus
proc get_bd_intf_pins args {
    if {[lindex $args end] eq "alias"} {return hp0_bridge/S00_AXI}
    return [original_bus {*}$args]
}
foreach {field value match} {
    hp {hp0_bridge/S00_AXI alias c d} {Aliased control*}
    resetn ps/pl_clk0 {Clock*}
    isolate intr/In0 {Clock*}
    ddr_segments {a b missing d} {Expected exactly*}
    ddr_segments {a b c ambiguous} {Expected exactly*}
    ddr_segments {a {} c d} {Blank*}
} {
    if {![catch {bs_attach [dict replace $bs_cfg $field $value]} msg] ||
        ![string match $match $msg] || [llength $events]} {error "Unexpected mutation or check for $field ($msg)"}
}
puts "PASS six additional bad mappings rejected before BD mutation"
