#!/usr/bin/env bash
# Verify one payload in bounded chunks without erasing or programming flash.
set -Eeuo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ ${script_dir##*/} == script ]]; then root_dir=$(cd -- "$script_dir/.." && pwd); else root_dir=$script_dir; fi
artifact_dir=${ARTIFACT_DIR:-"$root_dir/artifact"}
target_name=${ROCKET_QSPI_TARGET_NAME:-}
cable_serial=${CABLE_SERIAL:-}
server_url=${HW_SERVER_URL:-tcp:localhost:3121}
vitis_settings=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
program_flash_bin=${PROGRAM_FLASH:-program_flash}
frequency=${ROCKET_QSPI_FREQUENCY_HZ:-30000000}
chunk_size=2097152
attempts=3
dry_run=0
key=
usage() {
  cat <<'EOF'
Usage: verify_qspi_readonly.sh --binary NAME [--dry-run] [options]

NAME: fsbl, fw_jump, uboot, dtb, kernel or rootfs.
Verifies flash in chunks using program_flash -no_erase -no_program -verify.
Real verification requires CABLE_SERIAL and ROCKET_QSPI_TARGET_NAME or the
equivalent options. It initializes PS via programmer FSBL; it does not erase
or program flash. Reinitialize with ./script/run_rocket.sh --cable-serial SERIAL
from the bundle root afterwards.

  --artifact-dir DIR     artifact directory (default: bundle/artifact)
  --target-name NAME     program_flash target name
  --cable-serial SERIAL  JTAG cable serial
  --hw-server-url URL    default: tcp:localhost:3121
  --frequency HZ         default: 30000000
  --chunk-size BYTES     decimal, default: 2097152
  --attempts N           attempts per chunk, default: 3
  --dry-run              print chunks without accessing the board
  -h, --help             show help
EOF
}
die() { echo "[verify-qspi] ERROR: $*" >&2; exit 1; }
while (($#)); do
  case "$1" in
    --binary) (($# >= 2)) || die "--binary requires NAME"; key=$2; shift 2 ;;
    --artifact-dir) (($# >= 2)) || die "--artifact-dir requires DIR"; artifact_dir=$2; shift 2 ;;
    --target-name) (($# >= 2)) || die "--target-name requires NAME"; target_name=$2; shift 2 ;;
    --cable-serial) (($# >= 2)) || die "--cable-serial requires SERIAL"; cable_serial=$2; shift 2 ;;
    --hw-server-url) (($# >= 2)) || die "--hw-server-url requires URL"; server_url=$2; shift 2 ;;
    --frequency) (($# >= 2)) || die "--frequency requires HZ"; frequency=$2; shift 2 ;;
    --chunk-size) (($# >= 2)) || die "--chunk-size requires BYTES"; chunk_size=$2; shift 2 ;;
    --attempts) (($# >= 2)) || die "--attempts requires N"; attempts=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
[[ -n "$key" ]] || die "provide --binary"
[[ "$chunk_size" =~ ^[1-9][0-9]*$ && "$attempts" =~ ^[1-9][0-9]*$ && "$frequency" =~ ^[1-9][0-9]*$ ]] || die "invalid numeric option"
[[ "$server_url" =~ ^tcp:[[:alnum:]._-]+:[0-9]+$ ]] || die "invalid HW_SERVER_URL"
if [[ -z "$cable_serial" && "$target_name" =~ JTAG-SMT2NC-([[:alnum:]]+)- ]]; then cable_serial=${BASH_REMATCH[1]}; fi
[[ -z "$cable_serial" || "$cable_serial" =~ ^[[:alnum:]_-]+$ ]] || die "invalid cable serial"
if [[ -n "$cable_serial" && "$target_name" =~ JTAG-SMT2NC-([[:alnum:]]+)- && "$cable_serial" != "${BASH_REMATCH[1]}" ]]; then die "target and cable serial differ"; fi
artifact_dir=$(cd -- "$artifact_dir" && pwd) || die "artifact directory not found"
[[ -s "$artifact_dir/qspi-layout.json" && -s "$artifact_dir/qspi-programmer-fsbl.elf" ]] || die "layout/programmer FSBL missing"
info=$(python3 - "$artifact_dir" "$key" <<'PY'
import hashlib,json,pathlib,sys
directory=pathlib.Path(sys.argv[1]); key=sys.argv[2]
layout=json.loads((directory/'qspi-layout.json').read_text())
rows=[row for row in layout['payloads'] if row['artifact_key']==key]
if len(rows)!=1: raise SystemExit('unknown or duplicate payload: '+key)
row=rows[0]
path=next((directory/n for n in (row.get('program_filename'),row.get('filename')) if n and (directory/n).is_file()),None)
if path is None: raise SystemExit('payload missing: '+key)
data=path.read_bytes()
if not 0 < len(data) <= int(row['max_size']): raise SystemExit('invalid payload size')
if hashlib.sha256(data).hexdigest()!=row['sha256']: raise SystemExit('payload SHA-256 does not match layout')
print(str(path)); print(int(row['flash_offset'])); print(len(data)); print(layout['flash_type'])
PY
) || die "invalid artifact/layout"
mapfile -t item <<<"$info"
[[ ${#item[@]} == 4 ]] || die "invalid payload metadata"
image=${item[0]}; base=${item[1]}; size=${item[2]}; flash_type=${item[3]}
printf '[verify-qspi] %s size=%s offset=0x%x chunk=%s server=%s\n' "$key" "$size" "$base" "$chunk_size" "$server_url"
for ((pos=0; pos<size; pos+=chunk_size)); do
  n=$chunk_size; ((n > size-pos)) && n=$((size-pos))
  printf '[verify-qspi] file offset=0x%x flash offset=0x%x size=%s\n' "$pos" "$((base+pos))" "$n"
done
((dry_run)) && exit 0
[[ -n "$target_name" && -n "$cable_serial" ]] || die "provide target name and cable serial"
[[ -f "$vitis_settings" ]] || die "Vitis settings missing: $vitis_settings"
command -v flock >/dev/null || die "flock missing"
lock_root=${ROCKET_QSPI_CABLE_LOCK_ROOT:-/tmp/rocket-qspi-cable-locks}
mkdir -p "$lock_root/$cable_serial"
exec {lock_fd}<"$lock_root/$cable_serial"
flock -n "$lock_fd" || die "JTAG cable is already locked: $cable_serial"
set +u
# shellcheck disable=SC1090
source "$vitis_settings"
set -u
command -v "$program_flash_bin" >/dev/null || die "program_flash not found: $program_flash_bin"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/qspi-verify.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
log_dir=${QSPI_VERIFY_LOG_DIR:-"$root_dir/log/qspi-readonly-$(date +%Y%m%d-%H%M%S)-$$"}
mkdir -p "$log_dir"
for ((pos=0, index=0; pos<size; pos+=chunk_size, index++)); do
  n=$chunk_size; ((n > size-pos)) && n=$((size-pos))
  chunk="$tmp/chunk.bin"
  python3 - "$image" "$chunk" "$pos" "$n" <<'PY'
import pathlib,sys
source,dest=map(pathlib.Path,sys.argv[1:3]); pos,size=map(int,sys.argv[3:])
with source.open('rb') as f: f.seek(pos); data=f.read(size)
if len(data)!=size: raise SystemExit('short payload read')
dest.write_bytes(data)
PY
  ok=0
  for ((attempt=1; attempt<=attempts; attempt++)); do
    log="$log_dir/${key}-chunk-${index}-attempt-${attempt}.log"
    printf '[verify-qspi] chunk=%s attempt=%s offset=0x%x size=%s\n' "$index" "$attempt" "$((base+pos))" "$n"
    if timeout 180 "$program_flash_bin" -f "$chunk" -offset "$(printf '0x%x' "$((base+pos))")" \
      -flash_type "$flash_type" -fsbl "$artifact_dir/qspi-programmer-fsbl.elf" \
      -target_name "$target_name" -frequency "$frequency" -url "$server_url" \
      -no_erase -no_program -verify {lock_fd}<&- >"$log" 2>&1 &&
      rg -q 'Verify Operation successful\.' "$log"; then
      ok=1; break
    fi
    echo "[verify-qspi] attempt failed; see $log" >&2
  done
  ((ok)) || die "chunk $index failed after $attempts attempts; see $log_dir"
done
echo "[verify-qspi] PASS: $key readback matched; logs: $log_dir"
