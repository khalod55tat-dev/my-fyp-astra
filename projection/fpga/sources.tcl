# Explicit source set. Works in Tcl without an open project.
proc bitsieve_sources {target} {
    if {$target ni {projection kv260}} {error "Expected projection or kv260"}
    set f [open [file join targets ${target}.f] r]
    set contents [read $f]
    close $f
    set result {}
    foreach rel [split [string trim $contents] "\n"] {
        if {![regexp {^(core/)?rtl/bs_[a-z0-9_]+\.sv$} $rel] || ![file isfile $rel]} {
            error "Missing or unexpected synthesis source $rel"
        }
        lappend result [file normalize $rel]
    }
    if {[llength $result] != [llength [lsort -unique $result]]} {error "Duplicate source"}
    return $result
}
