if {![info exists ::env(CABLE_SERIAL)] || $::env(CABLE_SERIAL) eq ""} {
  error "set CABLE_SERIAL to the ZCU102 cable serial"
}
set server_url tcp:localhost:3121
if {[info exists ::env(HW_SERVER_URL)] && $::env(HW_SERVER_URL) ne ""} {
  set server_url $::env(HW_SERVER_URL)
}
connect -url $server_url
set matches {}
foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[dict exists $cable jtag_cable_serial] && [dict get $cable jtag_cable_serial] eq $::env(CABLE_SERIAL)} { lappend matches $cable }
}
if {[llength $matches] != 1} { error "expected one ZCU102 cable" }
set cable [lindex $matches 0]
jtag targets -verbose -open [dict get $cable node_id]
after 500
set ctx [dict get [lindex $matches 0] target_ctx]
set psu {}
foreach target [targets -target-properties] {
  if {[dict exists $target jtag_cable_ctx] && [dict get $target jtag_cable_ctx] eq $ctx && [string match "PSU*" [dict get $target name]]} { lappend psu $target }
}
if {[llength $psu] != 1} { error "PSU target missing" }
targets [dict get [lindex $psu 0] target_id]
puts [format "PSU_DDR_READ_0x0=0x%08x" [lindex [mrd -force -value 0x00000000] 0]]
puts [format "PSU_DDR_READ_0x80000000=0x%08x" [lindex [mrd -force -value 0x80000000] 0]]
catch {jtag targets -verbose -close [dict get $cable node_id]}
disconnect
exit 0
