# Source at restored package root in a disposable Vivado project.
# Endpoints must be on already configured clocked bridges in the current BD.
source fpga/sources.tcl
proc bs_check_config {cfg} {
    foreach k {cell control hp clk resetn irq isolate offset host_space ddr_segments} {
        if {![dict exists $cfg $k] || ![string length [dict get $cfg $k]]} {error "Missing $k"}
    }
    if {![regexp {^[a-zA-Z][a-zA-Z0-9_]*$} [dict get $cfg cell]]} {error "Invalid cell"}
    set hp [dict get $cfg hp]
    set all [linsert $hp 0 [dict get $cfg control]]
    if {[llength $hp]!=4 || [llength [lsort -unique $all]]!=5} {error "Need control and four distinct HP bridges"}
    set base [dict get $cfg offset]
    if {![string is wideinteger -strict $base] || $base<0 || ($base & 0x1ffff)!=0 || $base>0xfffe0000} {
        error "Specify a 128 KiB aligned control window below 4 GiB"
    }
    if {[llength [dict get $cfg ddr_segments]]!=4} {error "Provide a DDR segment for each master"}
    foreach item [concat $all [dict get $cfg ddr_segments]] {
        if {[string trim $item] eq ""} {error "Blank bridge or segment"}
    }
    set signals [list]
    foreach k {clk resetn irq isolate} {lappend signals [dict get $cfg $k]}
    if {[llength [lsort -unique $signals]]!=4} {error "Clock, reset, IRQ and isolation must be distinct"}
    return $all
}
proc bs_add_sources {} {
    foreach f [concat [bitsieve_sources kv260] [file normalize fpga/bs_bd.v]] {
        if {![llength [get_files -quiet $f]]} {add_files -norecurse $f}
    }
    update_compile_order -fileset sources_1
}
proc bs_one {list label} {
    if {[llength $list]!=1} {error "Expected exactly one $label"}
    return [lindex $list 0]
}
proc bs_attach {cfg} {
    set buses [bs_check_config $cfg]
    set cell [dict get $cfg cell]
    if {[llength [get_bd_cells -quiet $cell]]} {error "Cell already exists"}
    # Resolve external addresses and endpoints before editing the block design.
    set space [bs_one [get_bd_addr_spaces -quiet [dict get $cfg host_space]] host_space]
    set segments {}
    foreach seg [dict get $cfg ddr_segments] {
        lappend segments [bs_one [get_bd_addr_segs -quiet $seg] ddr_segment]
    }
    set resolved {}
    foreach path $buses mode {Master Slave Slave Slave Slave} {
        set obj [bs_one [get_bd_intf_pins -quiet $path] $path]
        if {$obj in $resolved} {error "Aliased control/HP interface $path"}
        lappend resolved $obj
        if {[get_property MODE $obj] ne $mode || [llength [get_bd_intf_nets -quiet -of_objects $obj]]} {
            error "Need free $mode interface at $path"
        }
    }
    set signals {}
    foreach k {clk resetn irq isolate} dir {O O I I} {
        set pin [bs_one [get_bd_pins -quiet [dict get $cfg $k]] $k]
        if {$pin in $signals} {error "Aliased pin $k"}
        lappend signals $pin
        if {[get_property DIR $pin] ne $dir} {error "Wrong direction for $k"}
        if {$dir eq "I" && [llength [get_bd_nets -quiet -of_objects $pin]]} {error "Occupied $k"}
    }
    create_bd_cell -type module -reference bs_bd $cell
    foreach path $buses name {S_CTRL M0_AXI M1_AXI M2_AXI M3_AXI} {
        set port [bs_one [get_bd_intf_pins -quiet $cell/$name] $name]
        connect_bd_intf_net [get_bd_intf_pins $path] $port
    }
    foreach k {clk resetn irq isolate} {
        connect_bd_net [get_bd_pins [dict get $cfg $k]] [get_bd_pins $cell/$k]
    }
    set reg [bs_one [get_bd_addr_segs -of_objects [get_bd_intf_pins $cell/S_CTRL]] control_segment]
    assign_bd_address -offset [dict get $cfg offset] -range 0x20000 -target_address_space $space $reg
    foreach i {0 1 2 3} ddr $segments {
        set ps [bs_one [get_bd_addr_spaces -of_objects [get_bd_intf_pins $cell/M${i}_AXI]] "HP$i address space"]
        assign_bd_address -target_address_space $ps $ddr
    }
    validate_bd_design
    puts "Inspect all five address maps, IRQ, clock and recovery before saving manually."
}
