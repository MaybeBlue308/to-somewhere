#!/usr/bin/env bash
# Bring up Rocket from the already-programmed PS-QSPI image on a ZCU102.
set -Eeuo pipefail

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
artifact_dir=${ARTIFACT_DIR:-"$root_dir/artifact"}
log_dir=${ROCKET_LOG_DIR:-"$root_dir/log"}
# HPCHCM installation; override these variables on another host.
vitis_settings=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
xsct_bin=${XSCT:-/ssd3/tools/Vitis/2024.2/bin/xsct}
hw_server_bin=${HW_SERVER:-/ssd3/tools/Vivado/2024.2/bin/hw_server}
hw_server_url=${HW_SERVER_URL:-tcp:localhost:3121}
cable_serial=${CABLE_SERIAL:-}
uart_device=${UART_DEVICE:-}
uart_baud=${UART_BAUD:-216400}
timeout=${ROCKET_BOOT_TIMEOUT:-180}
psu_init=
xsa=
uart_capture=1
stop_at_fsbl=0
dry_run=0

usage() {
  cat <<'EOF'
Usage: ./run_rocket.sh [options]

Initialises ZCU102 PS/DDR, loads the volatile Rocket bitstream, resets the NOR
protocol and PS-QSPI into linear-read mode, then releases Rocket,
and records log/uart.log, log/xsct.log and generated Tcl files.
It never writes QSPI.

Options:
  --artifact-dir DIR       directory containing artifacts and qspi-layout.json
  --log-dir DIR            log directory (default: ./log)
  --cable-serial SERIAL    required for a real run (or CABLE_SERIAL)
  --hw-server-url URL      TCF server (default: tcp:localhost:3121)
  --uart-device DEVICE     required for capture (or UART_DEVICE)
  --uart-baud BAUD         default: 216400
  --timeout SEC            wait for Linux login (default: 180)
  --stop-at-fsbl           succeed once UART proves RISC-V FSBL entry
  --no-uart-capture        leave UART for manual picocom
  --psu-init FILE          complete PS/DDR/clock/AFI/reset psu_init.tcl
  --xsa FILE               extract psu_init.tcl from this XSA
  --dry-run                validate inputs only
  -h, --help               show help

Example (replace SERIAL with the cable for this board):
  ./script/run_rocket.sh --no-uart-capture --cable-serial SERIAL
The HPCHCM board was tested with JTAG cable serial 210308ABA281; use the
serial of the cable connected to your board on another setup.
Environment variables are local to the shell where they are exported.
EOF
}
die() { echo "[run-rocket] ERROR: $*" >&2; exit 1; }
while (($#)); do
  case "$1" in
    --artifact-dir) (($# >= 2)) || die "--artifact-dir requires DIR"; artifact_dir=$2; shift 2 ;;
    --log-dir) (($# >= 2)) || die "--log-dir requires DIR"; log_dir=$2; shift 2 ;;
    --cable-serial) (($# >= 2)) || die "--cable-serial requires SERIAL"; cable_serial=$2; shift 2 ;;
    --hw-server-url) (($# >= 2)) || die "--hw-server-url requires URL"; hw_server_url=$2; shift 2 ;;
    --uart-device) (($# >= 2)) || die "--uart-device requires DEVICE"; uart_device=$2; shift 2 ;;
    --uart-baud) (($# >= 2)) || die "--uart-baud requires BAUD"; uart_baud=$2; shift 2 ;;
    --timeout) (($# >= 2)) || die "--timeout requires SEC"; timeout=$2; shift 2 ;;
    --stop-at-fsbl) stop_at_fsbl=1; shift ;;
    --no-uart-capture) uart_capture=0; shift ;;
    --psu-init) (($# >= 2)) || die "--psu-init requires FILE"; psu_init=$2; shift 2 ;;
    --xsa) (($# >= 2)) || die "--xsa requires FILE"; xsa=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
[[ -z "$cable_serial" || "$cable_serial" =~ ^[[:alnum:]_-]+$ ]] || die "invalid cable serial"
[[ "$hw_server_url" =~ ^tcp:[[:alnum:]._-]+:[0-9]+$ ]] || die "invalid HW_SERVER_URL"
[[ "$uart_baud" =~ ^[0-9]+$ && "$timeout" =~ ^[0-9]+$ ]] || die "invalid UART baud/timeout"
artifact_dir=$(cd -- "$artifact_dir" 2>/dev/null && pwd) || die "artifact directory not found"
mkdir -p "$log_dir"
log_dir=$(cd -- "$log_dir" && pwd)
for file in qspi-layout.json bitstream.bit zynqmp_fsbl.elf riscv-fsbl.bin fw_jump.bin u-boot.bin dtb.dtb kernel.bin rootfs.bin; do
  [[ -s "$artifact_dir/$file" ]] || die "required artifact missing/empty: $artifact_dir/$file"
done
helper="$artifact_dir/qspi-flash-cleanup.elf"
if [[ ! -s "$helper" ]]; then
  "$root_dir/tools/build-qspi-flash-cleanup.sh" "$helper"
fi
ddr_helper="$artifact_dir/a53-ddr-smoke.elf"
if [[ ! -s "$ddr_helper" ]]; then
  "$root_dir/tools/build-a53-ddr-smoke.sh" "$ddr_helper"
fi
if [[ -n "$xsa" ]]; then
  [[ -f "$xsa" ]] || die "XSA not found: $xsa"
  unzip -p "$xsa" psu_init.tcl >"$log_dir/psu_init.tcl"
  psu_init="$log_dir/psu_init.tcl"
elif [[ -z "$psu_init" ]]; then
  psu_init="$artifact_dir/psu_init.tcl"
fi
[[ -s "$psu_init" ]] || die "psu_init.tcl unavailable; provide --xsa or --psu-init"
rg -q '^proc psu_ps_pl_reset_config' "$psu_init" || die "invalid psu_init.tcl: reset procedure missing"
rg -q '^proc psu_ddr_phybringup_data' "$psu_init" || die "invalid psu_init.tcl: DDR procedure missing"
if [[ "$psu_init" != "$log_dir/psu_init.tcl" ]]; then cp "$psu_init" "$log_dir/psu_init.tcl"; fi
psu_init="$log_dir/psu_init.tcl"

if ((dry_run)); then
  printf '[run-rocket] dry-run: artifact=%s log=%s cable=%s uart=%s helper=%s\n' "$artifact_dir" "$log_dir" "${cable_serial:-<not set>}" "${uart_device:-<not set>}" "$helper"
  exit 0
fi
[[ -n "$cable_serial" ]] || die "JTAG serial missing: use --cable-serial SERIAL or export CABLE_SERIAL=SERIAL in this terminal"
if ((uart_capture)); then [[ -n "$uart_device" ]] || die "provide --uart-device or UART_DEVICE"; fi
if [[ -n "$vitis_settings" ]]; then
  [[ -f "$vitis_settings" ]] || die "Vitis settings missing: $vitis_settings"
  set +u
  # shellcheck disable=SC1090
  source "$vitis_settings"
  set -u
fi
command -v "$xsct_bin" >/dev/null || die "xsct unavailable: $xsct_bin"
[[ -e "$uart_device" || "$uart_capture" == 0 ]] || die "UART device not found: $uart_device"
if ((uart_capture)) && fuser "$uart_device" >/dev/null 2>&1; then die "UART already in use: $uart_device"; fi
command -v flock >/dev/null || die "flock missing"
lock_root=${ROCKET_QSPI_CABLE_LOCK_ROOT:-/tmp/rocket-qspi-cable-locks}
mkdir -p "$lock_root/$cable_serial"
exec {lock_fd}<"$lock_root/$cable_serial"
flock -n "$lock_fd" || die "JTAG cable $cable_serial is already locked"

run_vitis() { "$@"; }
hw_server_pid=
uart_pid=
uart_fd=
stop_uart() {
  if [[ -n "$uart_pid" ]] && kill -0 "$uart_pid" 2>/dev/null; then kill "$uart_pid" 2>/dev/null || true; wait "$uart_pid" 2>/dev/null || true; fi
  [[ -z "$uart_fd" ]] || { exec {uart_fd}>&- 2>/dev/null || true; uart_fd=; }
}
cleanup() {
  stop_uart
  if [[ -n "$hw_server_pid" ]] && kill -0 "$hw_server_pid" 2>/dev/null; then kill "$hw_server_pid" 2>/dev/null || true; fi
}
trap cleanup EXIT

if [[ "$hw_server_url" == tcp:localhost:3121 ]] && ! pgrep -x hw_server >/dev/null 2>&1; then
  command -v "$hw_server_bin" >/dev/null || die "hw_server unavailable: $hw_server_bin"
  "$hw_server_bin" -s tcp::3121 {lock_fd}<&- >"$log_dir/hw_server.log" 2>&1 & hw_server_pid=$!
  sleep 2; kill -0 "$hw_server_pid" 2>/dev/null || die "hw_server failed"
fi

cat >"$log_dir/cable-targets.tcl" <<EOF
proc find_cable {serial} {
  set found {}
  foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
    if {[string first \$serial \$cable] >= 0} { lappend found \$cable }
  }
  if {[llength \$found] != 1} { error "expected exactly one cable containing \$serial" }
  return [lindex \$found 0]
}
proc select_target {ctx pattern} {
  set found {}
  foreach target [targets -target-properties] {
    if {![dict exists \$target jtag_cable_ctx] || [dict get \$target jtag_cable_ctx] ne \$ctx} { continue }
    if {[string match \$pattern [dict get \$target name]]} { lappend found \$target }
  }
  if {[llength \$found] != 1} { error "expected one target \$pattern" }
  targets [dict get [lindex \$found 0] target_id]
}
set selected_cable [find_cable "$cable_serial"]
set cable_node [dict get \$selected_cable node_id]
jtag targets -verbose -open \$cable_node
after 1000
set cable_ctx [dict get [find_cable "$cable_serial"] target_ctx]
select_target \$cable_ctx "Cortex-A53 #0*"
EOF

cat >"$log_dir/reset-debug-path.tcl" <<EOF
connect -url $hw_server_url
set serial "$cable_serial"
set cables {}
foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[string first \$serial \$cable] >= 0} { lappend cables \$cable }
}
if {[llength \$cables] != 1} {
  error "expected exactly one cable containing \$serial"
}
set cable_node [dict get [lindex \$cables 0] node_id]
jtag targets -verbose -open \$cable_node
after 1000
set cables {}
foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[string first \$serial \$cable] >= 0} { lappend cables \$cable }
}
if {[llength \$cables] != 1} {
  error "selected cable \$serial disappeared after open"
}
set cable_ctx [dict get [lindex \$cables 0] target_ctx]
set ps_taps {}
set daps {}
foreach target [targets -target-properties] {
  if {![dict exists \$target jtag_cable_ctx]} { continue }
  if {[dict get \$target jtag_cable_ctx] ne \$cable_ctx} { continue }
  if {[dict exists \$target jtag_device_name] &&
      [dict get \$target jtag_device_name] eq "xczu9" &&
      [dict get \$target level] == 0} {
    lappend ps_taps \$target
  }
  # XSCT calls a healthy ZynqMP debug root "PSU" and may rename the same
  # target "DAP (...)" after an AP transaction error.  Match its underlying
  # JTAG device instead of depending on the state-dependent display name.
  if {[dict exists \$target jtag_device_name] &&
      [dict get \$target jtag_device_name] eq "arm_dap" &&
      [dict get \$target level] == 0} {
    lappend daps \$target
  }
}
if {[llength \$ps_taps] != 1} {
  error "expected exactly one xczu9 PS TAP on cable \$serial"
}
if {[llength \$daps] != 1} {
  error "expected exactly one arm_dap root on cable \$serial"
}
targets [dict get [lindex \$daps 0] target_id]
puts "DEBUG_RESET_TARGET=[dict get [lindex \$daps 0] name]"
# This Digilent cable does not expose POR to XSCT.  SRST clears the PS-side
# transaction state, DAP reset clears sticky AP errors, and a matching psu_init
# in the next stage reconditions PLL/DDR state left by program_flash.
rst -srst
after 3000
rst -dap
after 2000
catch {jtag targets -verbose -close \$cable_node}
disconnect
EOF

cat >"$log_dir/fsbl.tcl" <<EOF
connect -url $hw_server_url
source {$log_dir/cable-targets.tcl}
source {$psu_init}
# Generated PS init files may otherwise poll forever.  Bound each hardware
# poll and report the failing register when clocks or DDR training do not lock.
proc poll {addr mask data} {
  set deadline [expr {[clock milliseconds] + 20000}]
  while {1} {
    set curval "0x[string range [mrd -force \$addr] end-8 end]"
    set maskedval [expr {\$curval & \$mask}]
    if {\$maskedval == \$data} { return }
    if {[clock milliseconds] >= \$deadline} {
      error [format "PS init poll timeout: addr=0x%08x mask=0x%08x expected=0x%08x got=0x%08x" \$addr \$mask \$data \$maskedval]
    }
  }
}
proc assert_rocket_reset {cable_ctx marker} {
  select_target \$cable_ctx "PSU*"
  set gpio_dir [lindex [mrd -force -value 0xFF0A0344] 0]
  set gpio_oen [lindex [mrd -force -value 0xFF0A0348] 0]
  set gpio_data [lindex [mrd -force -value 0xFF0A0054] 0]
  mwr -force 0xFF0A0344 [expr {\$gpio_dir | 0x80000000}]
  mwr -force 0xFF0A0348 [expr {\$gpio_oen | 0x80000000}]
  mwr -force 0xFF0A0054 [expr {\$gpio_data & 0x7fffffff}]
  after 100
  set reset_state [lindex [mrd -force -value 0xFF0A0054] 0]
  if {(\$reset_state & 0x80000000) != 0} {
    error [format "failed to assert Rocket reset: GPIO_DATA_5=0x%08x" \$reset_state]
  }
  puts [format "%s GPIO_DATA_5=0x%08x" \$marker \$reset_state]
}
puts "STEP 0: system reset"
select_target \$cable_ctx "Cortex-A53 #0*"
rst -system
after 3000
puts "STEP 1: load bitstream while PS-PL isolation/reset is active"
select_target \$cable_ctx "PS TAP*"
fpga {$artifact_dir/bitstream.bit}
after 3000
assert_rocket_reset \$cable_ctx "ROCKET_RESET_PRE_INIT_ASSERTED"
puts "STEP 2: matching ZCU102 PS/DDR/clock initialization"
select_target \$cable_ctx "PSU*"
psu_init
assert_rocket_reset \$cable_ctx "ROCKET_RESET_POST_INIT_ASSERTED"
set ddrc_stat [lindex [mrd -force -value 0xFD070004] 0]
if {(\$ddrc_stat & 0x7) != 0x1} {
  error [format "DDR controller is not in normal mode: DDRC_STAT=0x%08x" \$ddrc_stat]
}
# Let A53 execute the DDR transaction itself.  Direct mrd/mwr through the PSU
# DAP can time out or return an AP status word even when DDR is healthy.  The
# helper restores the original 64-bit value and publishes its result in OCM.
select_target \$cable_ctx "Cortex-A53 #0*"
rst -processor -clear-registers
dow {$ddr_helper}
select_target \$cable_ctx "PSU*"
mwr -force 0xFFFE9FE0 0
mwr -force 0xFFFE9FE4 0
mwr -force 0xFFFE9FE8 0
select_target \$cable_ctx "Cortex-A53 #0*"
con
# The AP may return a stale OCM cache line while A53 is running.  Give this
# tiny helper a bounded execution window, stop it, then read its committed
# result words after the dsb in finish().
after 1000
select_target \$cable_ctx "Cortex-A53 #0*"
stop
select_target \$cable_ctx "PSU*"
set ddr_status [lindex [mrd -force -value 0xFFFE9FE0] 0]
set ddr_lo [lindex [mrd -force -value 0xFFFE9FE4] 0]
set ddr_hi [lindex [mrd -force -value 0xFFFE9FE8] 0]
if {\$ddr_status != 0x50415353 || \$ddr_lo != 0x41535331 || \$ddr_hi != 0x44524450} {
  error [format "A53 PS DDR smoke test failed: status=0x%08x value=0x%08x%08x" \$ddr_status \$ddr_hi \$ddr_lo]
}
puts [format "PS_DDR_CONTROLLER_READY DDRC_STAT=0x%08x A53_TEST=0x%08x%08x" \$ddrc_stat \$ddr_hi \$ddr_lo]
puts "STEP 3: keep Rocket reset asserted before QSPI cleanup"
assert_rocket_reset \$cable_ctx "ROCKET_RESET_ASSERTED"
puts "STEP 4: restore NOR + PS-QSPI linear mode $helper"
select_target \$cable_ctx "Cortex-A53 #0*"
rst -processor -clear-registers
dow {$helper}
mwr 0xFFFE9FF0 0
mwr 0xFFFE9FF4 0
con
after 2000
stop
select_target \$cable_ctx "PSU*"
set status [lindex [mrd -force -value 0xFFFE9FF0] 0]
set linear [lindex [mrd -force -value 0xFFFE9FF4] 0]
if {\$status != 0x50415353} { error [format "QSPI cleanup failed: 0x%08x" \$status] }
if {(\$linear & 0x80000000) == 0} { error [format "LQSPI linear mode absent: 0x%08x" \$linear] }
puts [format "PS_QSPI_LINEAR_MODE_READY status=0x%08x lqspi_cr=0x%08x" \$status \$linear]
catch {jtag targets -verbose -close \$cable_node}
disconnect
EOF

cat >"$log_dir/release-fabric-pulse.tcl" <<EOF
source {$psu_init}
connect -url $hw_server_url
source {$log_dir/cable-targets.tcl}
select_target \$cable_ctx "PSU*"
puts "Applying PS AFI bridge configuration"
set rpll_ctrl [lindex [mrd -force -value 0xFF5E0030] 0]
set pll_status [lindex [mrd -force -value 0xFF5E0040] 0]
set pl0_ref [lindex [mrd -force -value 0xFF5E00C0] 0]
if {(\$rpll_ctrl & 0x9) != 0 || (\$pll_status & 0x2) == 0} {
  error [format "Rocket RPLL is not running/locked: ctrl=0x%08x status=0x%08x" \$rpll_ctrl \$pll_status]
}
if {(\$pl0_ref & 0x01000000) == 0} {
  error [format "PL0 clock is disabled: 0x%08x" \$pl0_ref]
}
puts [format "ROCKET_PL0_CLOCK_READY RPLL_CTRL=0x%08x PLL_STATUS=0x%08x PL0_REF_CTRL=0x%08x" \$rpll_ctrl \$pll_status \$pl0_ref]
init_ps [subst {\$psu_afi_config}]
# Match the actual XFsbl_ProtectionConfig() build in artifact/zynqmp_fsbl.elf.
# Its xfsbl_hw.h defines XFSBL_PROT_BYPASS, so it applies only master trust-zone
# attributes and OCM protection.  Programming/locking the full DDR XMPU here
# blocks the Rocket PL AXI master on its second DDR transaction.
init_ps [subst {\$psu_apply_master_tz}]
psu_ocm_protection
puts "PS_PROTECTION_BYPASS_CONFIGURATION_APPLIED"
psu_ps_pl_isolation_removal
psu_ps_pl_reset_config
puts "SOFTWARE_PS_PL_FABRIC_RELEASE_PULSE_DONE"
flush stdout
catch {jtag targets -verbose -close \$cable_node}
disconnect
exit 0
EOF

cat >"$log_dir/a53-fsbl-boot.tcl" <<EOF
connect -url $hw_server_url
source {$log_dir/cable-targets.tcl}
source {$psu_init}
puts "STEP 0: system reset"
select_target \$cable_ctx "Cortex-A53 #0*"
rst -system
after 3000
puts "STEP 1: load bitstream while PS-PL isolation/reset is active"
select_target \$cable_ctx "PS TAP*"
fpga {$artifact_dir/bitstream.bit}
after 3000
puts "STEP 2: recondition ZCU102 PS/DDR state left by program_flash"
select_target \$cable_ctx "PSU*"
psu_init
set ddrc_stat [lindex [mrd -force -value 0xFD070004] 0]
if {(\$ddrc_stat & 0x7) != 0x1} {
  error [format "DDR controller is not in normal mode: DDRC_STAT=0x%08x" \$ddrc_stat]
}
puts [format "PS_DDR_RECONDITIONED DDRC_STAT=0x%08x" \$ddrc_stat]
puts "STEP 3: reset from the reconditioned PS state and reload the volatile bitstream"
select_target \$cable_ctx "Cortex-A53 #0*"
rst -system
after 3000
select_target \$cable_ctx "PS TAP*"
fpga {$artifact_dir/bitstream.bit}
after 3000
puts "STEP 4: run the matching A53 FSBL; it initializes QSPI and releases Rocket last"
select_target \$cable_ctx "Cortex-A53 #0*"
rst -processor -clear-registers
dow {$artifact_dir/zynqmp_fsbl.elf}
con
# The FSBL normally exits in a few seconds.  Keep the JTAG session alive long
# enough for its PS/QSPI setup and final PS-PL release to complete, then detach.
after 20000
puts "A53_FSBL_WINDOW_COMPLETE"
if {[catch {
  select_target \$cable_ctx "PSU*"
  set ddrc_stat [lindex [mrd -force -value 0xFD070004] 0]
  set gpio_data [lindex [mrd -force -value 0xFF0A0054] 0]
  set gpio_dir [lindex [mrd -force -value 0xFF0A0344] 0]
  set gpio_oen [lindex [mrd -force -value 0xFF0A0348] 0]
} err]} {
  puts stderr "A53_FSBL_CHECK_FAILED: unable to read DDR/GPIO state: \$err"
  catch {disconnect}
  exit 1
}
puts [format "A53_FSBL_CHECK DDRC_STAT=0x%08x GPIO_DATA_5=0x%08x GPIO_DIRM_5=0x%08x GPIO_OEN_5=0x%08x" \$ddrc_stat \$gpio_data \$gpio_dir \$gpio_oen]
if {(\$ddrc_stat & 0x7) != 0x1 || (\$gpio_data & 0x80000000) == 0 ||
    (\$gpio_dir & 0x80000000) == 0 || (\$gpio_oen & 0x80000000) == 0} {
  puts stderr "A53_FSBL_CHECK_FAILED: DDR not normal or Rocket reset not released"
  catch {disconnect}
  exit 1
}
catch {jtag targets -verbose -close \$cable_node}
disconnect
EOF

uart_log="$log_dir/uart.log"
: >"$uart_log"
if ((uart_capture)); then
  fifo="$log_dir/picocom.stdin"; rm -f "$fifo"; mkfifo "$fifo"; exec {uart_fd}<>"$fifo"
  picocom --baud "$uart_baud" --flow n --noreset --no-escape --logfile "$uart_log" "$uart_device" <&"$uart_fd" {lock_fd}<&- >"$log_dir/picocom.stdout" 2>"$log_dir/picocom.stderr" & uart_pid=$!
  sleep .2; kill -0 "$uart_pid" 2>/dev/null || die "picocom failed to start"
fi
echo "[run-rocket] initializing PS/DDR, loading bitstream and restoring QSPI linear mode"
echo "[run-rocket] clearing the selected ZCU102 debug path"
run_vitis "$xsct_bin" -nodisp "$log_dir/reset-debug-path.tcl" {lock_fd}<&- 2>&1 | tee "$log_dir/reset-debug-path.log"
run_vitis "$xsct_bin" -nodisp "$log_dir/a53-fsbl-boot.tcl" {lock_fd}<&- 2>&1 | tee "$log_dir/xsct.log"
echo "[run-rocket] DDR and Rocket reset GPIO checks passed after A53 FSBL window"
if ((!uart_capture)); then echo "[run-rocket] released; UART capture disabled"; exit 0; fi

state=timeout
for ((sec=0; sec<timeout; sec++)); do
  if grep -aq 'BOOTERR:FATAL:' "$uart_log"; then state=bootrom_fatal; break; fi
  if grep -aqE 'FSBL (boot stages|copy OpenSBI|verify OpenSBI)' "$uart_log"; then
    state=fsbl; ((stop_at_fsbl)) && break
  fi
  if grep -aqE 'login:[[:space:]]*$' "$uart_log"; then state=linux; break; fi
  kill -0 "$uart_pid" 2>/dev/null || die "picocom stopped; see $log_dir/picocom.stderr"
  sleep 1
done
stop_uart
case "$state" in
  linux) echo "[run-rocket] PASS: Linux login detected" ;;
  fsbl)
    if ((stop_at_fsbl)); then
      echo "[run-rocket] PASS: RISC-V FSBL reached"
    else
      die "RISC-V FSBL reached but Linux login was not detected; see $uart_log"
    fi
    ;;
  bootrom_fatal) die "BootROM fatal before FSBL; see $uart_log" ;;
  *) die "timeout waiting for boot evidence; see $uart_log" ;;
esac
