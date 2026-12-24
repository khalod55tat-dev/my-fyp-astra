source fpga/sources.tcl
set p [bitsieve_sources projection]
set k [bitsieve_sources kv260]
if {[llength $p] != 15 || [lrange $k 0 end-1] ne $p ||
    [file tail [lindex $k end]] ne "bs_kv260.sv"} {error "Source set divergence"}
set f [open fpga/ooc.tcl r]
if {![info complete [read $f]]} {error "Incomplete Tcl input"}
close $f
puts "PASS 15 shared files, 1 KV260 wrapper, complete OOC Tcl syntax structure"
source fpga/attach.tcl
source fpga/example.tcl
bs_check_config $bs_cfg
foreach {k v} {offset 0x11000 offset 0x100000000 hp {a a b c} hp {a b c} ddr_segments {a b c} cell {x/y} isolate {}} {
    if {![catch {bs_check_config [dict replace $bs_cfg $k $v]}]} {error "Invalid $k accepted"}
}
puts "PASS BD configuration and 7 invalid configurations (offline only)"
