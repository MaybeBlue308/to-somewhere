foreach name {PSU_INIT_TCL CABLE_TARGETS_TCL} {
  if {![info exists ::env($name)] || $::env($name) eq ""} {
    error "set $name to the matching Tcl file"
  }
}
set server_url tcp:localhost:3121
if {[info exists ::env(HW_SERVER_URL)] && $::env(HW_SERVER_URL) ne ""} {
  set server_url $::env(HW_SERVER_URL)
}
source $::env(PSU_INIT_TCL)
connect -url $server_url
source $::env(CABLE_TARGETS_TCL)
select_target $cable_ctx "PSU*"
puts "Applying PS AFI bridge configuration"
init_ps [subst {$psu_afi_config}]
psu_ps_pl_isolation_removal
psu_ps_pl_reset_config
puts "SOFTWARE_PS_PL_FABRIC_RELEASE_PULSE_DONE"
flush stdout
catch {jtag targets -verbose -close $cable_node}
disconnect
exit 0
