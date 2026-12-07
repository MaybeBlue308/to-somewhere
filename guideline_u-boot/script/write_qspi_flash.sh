#!/usr/bin/env bash
# Write selected PS-QSPI partitions according to artifact/qspi-layout.json.
set -Eeuo pipefail

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
artifact_dir=${ARTIFACT_DIR:-"$root_dir/artifact"}
# HPCHCM installation; override VITIS_SETTINGS on another host.
vitis_settings=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
program_flash_bin=${PROGRAM_FLASH:-program_flash}
xsct_bin=${XSCT:-xsct}
hw_server_url=${HW_SERVER_URL:-tcp:localhost:3121}
target_name=${ROCKET_QSPI_TARGET_NAME:-}
frequency=${ROCKET_QSPI_FREQUENCY_HZ:-30000000}
cable_serial=${CABLE_SERIAL:-}
verify=1
dry_run=0
action=

usage() {
  cat <<'EOF'
Usage: ./write_qspi_flash.sh [1-8] [options]
       ./write_qspi_flash.sh --binary NAME [options]

Actions:
  1  riscv-fsbl.bin      2  fw_jump.bin       3  u-boot.bin
  4  dtb.dtb             5  kernel.bin        6  rootfs.bin
  7  u-boot.bin + riscv-fsbl.bin              8  all six, FSBL last

Options:
  --binary NAME          fsbl, fw_jump, uboot, dtb, kernel, or rootfs
  --boot-pair            same as action 7
  --all                  same as action 8
  --artifact-dir DIR     directory containing qspi-layout.json
  --target-name NAME     required for real writes (environment: ROCKET_QSPI_TARGET_NAME)
  --cable-serial SERIAL  cable used for the cleanup/reset between partitions
  --frequency HZ         JTAG frequency (environment: ROCKET_QSPI_FREQUENCY_HZ)
  --program-flash PATH   program_flash executable/name
  --vitis-settings PATH  Vitis settings64.sh
  --hw-server-url URL    TCF server (default: tcp:localhost:3121)
  --no-verify            omit program_flash -verify
  --dry-run              validate and print actions without touching board
  -h, --help             show this help

The selected offsets and filenames are read from qspi-layout.json. After a
real write, the script issues a ZynqMP system reset. After resetting the board,
run ./script/run_rocket.sh --cable-serial SERIAL from the bundle root.
EOF
}
die() { echo "[write-qspi] ERROR: $*" >&2; exit 1; }
set_action() { [[ -z "$action" || "$action" == "$1" ]] || die "choose one action"; action=$1; }
while (($#)); do
  case "$1" in
    1) set_action fsbl; shift ;; 2) set_action fw_jump; shift ;;
    3) set_action uboot; shift ;; 4) set_action dtb; shift ;;
    5) set_action kernel; shift ;; 6) set_action rootfs; shift ;;
    7|--boot-pair) set_action boot_pair; shift ;;
    8|--all) set_action all; shift ;;
    --binary) (($# >= 2)) || die "--binary requires NAME"; set_action "$2"; shift 2 ;;
    --artifact-dir) (($# >= 2)) || die "--artifact-dir requires DIR"; artifact_dir=$2; shift 2 ;;
    --target-name) (($# >= 2)) || die "--target-name requires NAME"; target_name=$2; shift 2 ;;
    --cable-serial) (($# >= 2)) || die "--cable-serial requires SERIAL"; cable_serial=$2; shift 2 ;;
    --frequency) (($# >= 2)) || die "--frequency requires HZ"; frequency=$2; shift 2 ;;
    --program-flash) (($# >= 2)) || die "--program-flash requires PATH"; program_flash_bin=$2; shift 2 ;;
    --vitis-settings) (($# >= 2)) || die "--vitis-settings requires PATH"; vitis_settings=$2; shift 2 ;;
    --hw-server-url) (($# >= 2)) || die "--hw-server-url requires URL"; hw_server_url=$2; shift 2 ;;
    --no-verify) verify=0; shift ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
[[ -n "$action" ]] || { usage; exit 2; }
artifact_dir=$(cd -- "$artifact_dir" 2>/dev/null && pwd) || die "artifact directory not found"
layout="$artifact_dir/qspi-layout.json"
[[ -f "$layout" ]] || die "missing layout: $layout"
[[ "$frequency" =~ ^[0-9]+$ ]] || die "invalid frequency: $frequency"
[[ "$hw_server_url" =~ ^tcp:[[:alnum:]._-]+:[0-9]+$ ]] || die "invalid HW_SERVER_URL"
if [[ -z "$cable_serial" && "$target_name" =~ JTAG-SMT2NC-([[:alnum:]]+)- ]]; then
  cable_serial=${BASH_REMATCH[1]}
fi
[[ -z "$cable_serial" || "$cable_serial" =~ ^[[:alnum:]_-]+$ ]] || die "invalid cable serial"
if [[ -n "$cable_serial" && "$target_name" =~ JTAG-SMT2NC-([[:alnum:]]+)- && "$cable_serial" != "${BASH_REMATCH[1]}" ]]; then
  die "target-name and cable-serial identify different cables"
fi
records_text=$(python3 - "$layout" "$artifact_dir" "$action" <<'PY'
import hashlib, json, pathlib, sys
layout = pathlib.Path(sys.argv[1])
directory = pathlib.Path(sys.argv[2])
action = sys.argv[3]
doc = json.loads(layout.read_text())
rows = {str(row['artifact_key']): row for row in doc['payloads']}
selected = list(rows) if action == 'all' else (['uboot', 'fsbl'] if action == 'boot_pair' else [action])
for key in selected:
    if key not in rows: raise SystemExit(f'unknown artifact key: {key}')
for key in sorted(selected, key=lambda key: (key == 'fsbl', int(rows[key]['flash_offset']))):
    row = rows[key]
    names = (row.get('program_filename'), row.get('filename'))
    image = next((directory / n for n in names if n and (directory / n).is_file()), None)
    if image is None: raise SystemExit(f'{key}: artifact missing; tried {names}')
    size = image.stat().st_size
    if not 0 < size <= int(row['max_size']): raise SystemExit(f'{key}: size exceeds layout max_size')
    digest = hashlib.sha256(image.read_bytes()).hexdigest()
    if digest != row['sha256']: raise SystemExit(f'{key}: SHA-256 differs from qspi-layout.json; rebuild/synchronize artifacts before flashing')
    print('\t'.join((key, str(image), hex(int(row['flash_offset'])), str(size))))
PY
) || die "invalid selected artifact/layout"
[[ -n "$records_text" ]] || die "no selected artifacts"
mapfile -t records <<<"$records_text"
[[ -f "$artifact_dir/qspi-programmer-fsbl.elf" ]] || die "missing qspi-programmer-fsbl.elf"
cleanup_helper="$artifact_dir/qspi-flash-cleanup.elf"
[[ -s "$cleanup_helper" ]] || die "missing $cleanup_helper; run tools/build-qspi-flash-cleanup.sh first"
[[ -s "$artifact_dir/zynqmp_fsbl.elf" ]] || die "missing zynqmp_fsbl.elf"
[[ -s "$artifact_dir/bitstream.bit" ]] || die "missing bitstream.bit"
flash_type=$(python3 - "$layout" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))['flash_type'])
PY
)
echo "[write-qspi] artifact directory: $artifact_dir"
echo "[write-qspi] target: ${target_name:-<not set>}, cable: ${cable_serial:-<not set>}, frequency: $frequency Hz"
echo "[write-qspi] hw_server: $hw_server_url"
for record in "${records[@]}"; do
  IFS=$'\t' read -r key image offset size <<<"$record"
  printf '[write-qspi] %-8s offset=%-10s size=%s file=%s\n' "$key" "$offset" "$size" "$image"
done
if ((dry_run)); then echo "[write-qspi] dry-run complete; no board operation"; exit 0; fi
[[ -n "$target_name" ]] || die "provide --target-name or ROCKET_QSPI_TARGET_NAME"
[[ -n "$cable_serial" ]] || die "provide --cable-serial or CABLE_SERIAL"
command -v flock >/dev/null || die "flock missing"
lock_root=${ROCKET_QSPI_CABLE_LOCK_ROOT:-/tmp/rocket-qspi-cable-locks}
mkdir -p "$lock_root/$cable_serial"
exec {lock_fd}<"$lock_root/$cable_serial"
flock -n "$lock_fd" || die "JTAG cable $cable_serial is already locked"
if [[ -n "$vitis_settings" ]]; then
  [[ -f "$vitis_settings" ]] || die "Vitis settings missing: $vitis_settings"
  set +u
  # shellcheck disable=SC1090
  source "$vitis_settings"
  set -u
fi
command -v "$program_flash_bin" >/dev/null || die "program_flash unavailable: $program_flash_bin"
command -v "$xsct_bin" >/dev/null || die "xsct unavailable: $xsct_bin"

# program_flash's mini U-Boot can retain the MT25QU512A in four-byte generic
# command mode.  Before the next partition, make A53 restore the NOR's
# protocol state and PS-QSPI's linear mode.  This is also the state consumed
# by Rocket BootROM after the final write.
restore_qspi_state() {
  local tcl
  tcl=$(mktemp "$artifact_dir/.qspi-cleanup.XXXXXX.tcl")
  cat >"$tcl" <<EOF
connect -url $hw_server_url
set serial "$cable_serial"
set cable {}
foreach item [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[string first \$serial \$item] >= 0} { lappend cable \$item }
}
if {[llength \$cable] != 1} { error "expected one cable containing \$serial" }
set node [dict get [lindex \$cable 0] node_id]
jtag targets -verbose -open \$node
after 500
set ctx [dict get [lindex \$cable 0] target_ctx]
set a53 {}
set ps_tap {}
foreach target [targets -target-properties] {
  if {[dict exists \$target jtag_cable_ctx] && [dict get \$target jtag_cable_ctx] eq \$ctx && [string match "Cortex-A53 #0*" [dict get \$target name]]} { lappend a53 \$target }
  if {[dict exists \$target jtag_cable_ctx] && [dict get \$target jtag_cable_ctx] eq \$ctx && [string match "PS TAP*" [dict get \$target name]]} { lappend ps_tap \$target }
}
if {[llength \$a53] != 1 || [llength \$ps_tap] != 1} { error "A53/PS TAP target missing on selected cable" }
targets [dict get [lindex \$a53 0] target_id]
rst -system
after 1000
targets [dict get [lindex \$ps_tap 0] target_id]
fpga {$artifact_dir/bitstream.bit}
after 3000
targets [dict get [lindex \$a53 0] target_id]
rst -processor -clear-registers
dow {$artifact_dir/zynqmp_fsbl.elf}
con
after 15000
catch {stop}
rst -processor -clear-registers
dow {$cleanup_helper}
mwr 0xFFFE9FF0 0
mwr 0xFFFE9FF4 0
con
after 2000
stop
set status [lindex [mrd -value 0xFFFE9FF0] 0]
set linear [lindex [mrd -value 0xFFFE9FF4] 0]
if {\$status != 0x50415353} { error [format "QSPI cleanup failed: 0x%08x" \$status] }
if {(\$linear & 0x80000000) == 0} { error [format "LQSPI linear mode absent: 0x%08x" \$linear] }
puts [format "QSPI_STATE_RESTORED status=0x%08x lqspi=0x%08x" \$status \$linear]
catch {jtag targets -verbose -close \$node}
disconnect
exit 0
EOF
  "$xsct_bin" "$tcl" {lock_fd}<&-
  rm -f "$tcl"
}
for record in "${records[@]}"; do
  IFS=$'\t' read -r key image offset size <<<"$record"
  args=(-f "$image" -offset "$offset" -flash_type "$flash_type" -fsbl "$artifact_dir/qspi-programmer-fsbl.elf" -target_name "$target_name" -frequency "$frequency" -url "$hw_server_url")
  ((verify)) && args+=(-verify)
  echo "[write-qspi] programming $key"
  "$program_flash_bin" "${args[@]}" {lock_fd}<&-
  echo "[write-qspi] restoring QSPI state after $key"
  restore_qspi_state
done

# Return the PS to reset; run_rocket.sh performs the complete clean bring-up.
reset_tcl=$(mktemp "$artifact_dir/.post-program-reset.XXXXXX.tcl")
trap 'rm -f "$reset_tcl"' EXIT
cat >"$reset_tcl" <<EOF
connect -url $hw_server_url
set serial "$cable_serial"
set cables {}
foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[string first \$serial \$cable] >= 0} { lappend cables \$cable }
}
if {[llength \$cables] != 1} { error "selected JTAG cable not found" }
set node [dict get [lindex \$cables 0] node_id]
jtag targets -verbose -open \$node
after 500
set cables {}
foreach cable [jtag targets -verbose -target-properties -filter {level == 0}] {
  if {[string first \$serial \$cable] >= 0} { lappend cables \$cable }
}
set ctx [dict get [lindex \$cables 0] target_ctx]
  set ps_taps {}
  set daps {}
foreach target [targets -target-properties] {
  if {![dict exists \$target jtag_cable_ctx] || [dict get \$target jtag_cable_ctx] ne \$ctx} { continue }
  if {[dict exists \$target jtag_device_name] && [dict get \$target jtag_device_name] eq "xczu9" && [dict get \$target level] == 0} { lappend ps_taps \$target }
  if {[dict exists \$target jtag_device_name] && [dict get \$target jtag_device_name] eq "arm_dap" && [dict get \$target level] == 0} { lappend daps \$target }
}
  if {[llength \$ps_taps] != 1} { error "xczu9 PS TAP not found on selected cable" }
  if {[llength \$daps] != 1} { error "arm_dap root not found on selected cable" }
  targets [dict get [lindex \$daps 0] target_id]
  rst -srst
  after 3000
  rst -dap
  after 2000
  puts "PS_SRST_AND_DAP_RESET_DONE"
catch {jtag targets -verbose -close \$node}
exit 0
EOF
"$xsct_bin" "$reset_tcl" {lock_fd}<&-
if ((verify)); then
  echo "[write-qspi] PASS: program/verify complete; PS SRST/DAP reset for run_rocket.sh"
else
  echo "[write-qspi] program complete without verify; PS SRST/DAP reset for run_rocket.sh"
fi
