#!/usr/bin/env bash
set -Eeuo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
out=${1:-"$here/../artifacts"}
# BootROM v2 reserves its 64-byte manifest at 0x08002000 and loads the
# payload/entry immediately after it.  Keep this aligned with the verified
# PS-QSPI programmer contract.
load=${FSBL_LOAD_ADDRESS:-0x08002040}
slot=${FSBL_SLOT_SIZE:-0x00100000}
platform=${FSBL_PLATFORM_ID:-0x52544c46}
# The Rocket RTL exposes execution SRAM at 0x08000000..0x0807ffff.  The
# BootROM v2 manifest consumes the first 0x40 bytes at 0x08002000, so the
# FSBL payload starts at 0x08002040.  Derive the linker length from the fixed
# end of the SRAM rather than retaining the old 0x08002000-relative length:
# otherwise __fsbl_stack_top becomes 0x08080040 and the first C function call
# faults on its stack store at 0x08080038.
exec_ram_start=${FSBL_EXEC_RAM_START:-0x08000000}
exec_ram_end=${FSBL_EXEC_RAM_END:-0x08080000}
direct_jtag=${FSBL_DIRECT_JTAG:-0}
opensbi_offset=${FSBL_OPENSBI_FLASH_OFFSET:-0x00100000}
opensbi_load=${FSBL_OPENSBI_LOAD_ADDRESS:-0x80000000}
opensbi_size=${FSBL_OPENSBI_SIZE:-0x00050000}
opensbi_crc=${FSBL_OPENSBI_CRC32:-0}
uboot_offset=${FSBL_UBOOT_FLASH_OFFSET:-0x00300000}
uboot_load=${FSBL_UBOOT_LOAD_ADDRESS:-0x80200000}
uboot_size=${FSBL_UBOOT_SIZE:-0x00100000}
uboot_crc=${FSBL_UBOOT_CRC32:-0}
mkdir -p "$out"

load_value=$((load))
exec_ram_start_value=$((exec_ram_start))
exec_ram_end_value=$((exec_ram_end))
(( load_value >= exec_ram_start_value && load_value < exec_ram_end_value )) || {
  echo "error: FSBL load address $load is outside execution SRAM" >&2
  exit 1
}
exec_ram_size=$(printf '0x%x' "$((exec_ram_end_value - load_value))")

if command -v clang >/dev/null && command -v ld.lld >/dev/null && command -v llvm-objcopy >/dev/null; then
  cc=${CC:-clang}; objcopy=${OBJCOPY:-llvm-objcopy}; nm=${NM:-llvm-nm}
  target=(--target=riscv64-unknown-elf); link=(-fuse-ld=lld)
elif command -v riscv64-unknown-elf-gcc >/dev/null; then
  cc=${CC:-riscv64-unknown-elf-gcc}; objcopy=${OBJCOPY:-riscv64-unknown-elf-objcopy}; nm=${NM:-riscv64-unknown-elf-nm}
  target=(); link=()
else
  echo 'error: need clang+lld+llvm-objcopy or riscv64-unknown-elf-gcc' >&2; exit 1
fi

common=("${target[@]}" -march=rv64imac_zicsr_zifencei -mabi=lp64 -mcmodel=medany
  -ffreestanding -fno-builtin -fno-common -fno-pic -fdata-sections -ffunction-sections
  -Os -g0 -I"$here" -DSOC_EXEC_RAM_BASE="$load" -DSOC_EXEC_RAM_SIZE="$exec_ram_size"
  -DFSBL_OPENSBI_FLASH_OFFSET="$opensbi_offset"
  -DSOC_DRAM_BASE="$opensbi_load" -DFSBL_OPENSBI_SIZE="$opensbi_size" -DFSBL_OPENSBI_CRC32="$opensbi_crc"
  -DFSBL_UBOOT_FLASH_OFFSET="$uboot_offset"
  -DFSBL_UBOOT_LOAD_ADDRESS="$uboot_load" -DFSBL_UBOOT_SIZE="$uboot_size" -DFSBL_UBOOT_CRC32="$uboot_crc")
if [[ "$direct_jtag" == 1 ]]; then common+=(-DFSBL_DIRECT_JTAG=1); fi
"$cc" "${target[@]}" -E -P -x c -I"$here" -DSOC_EXEC_RAM_BASE="$load" \
  -DSOC_EXEC_RAM_SIZE="$exec_ram_size" "$here/linker.ld.S" -o "$out/fsbl.ld"
"$cc" "${common[@]}" -c "$here/start.S" -o "$out/start.o"
"$cc" "${common[@]}" -Wall -Wextra -Werror -Wpedantic -Wconversion -Wshadow -Wundef -c "$here/main.c" -o "$out/main.o"
"$cc" "${target[@]}" -march=rv64imac_zicsr_zifencei -mabi=lp64 -mcmodel=medany -nostdlib \
  "$out/start.o" "$out/main.o" -Wl,-T,"$out/fsbl.ld" -Wl,-Map,"$out/fsbl.map" \
  -Wl,--gc-sections -Wl,--build-id=none "${link[@]}" -o "$out/riscv-fsbl.elf"
"$objcopy" -O binary "$out/riscv-fsbl.elf" "$out/riscv-fsbl-payload.bin"
entry=$("$nm" -n "$out/riscv-fsbl.elf" | awk '$3 == "_fsbl_start" {print "0x" $1; exit}')
[[ -n "$entry" ]] || { echo 'error: _fsbl_start missing from FSBL ELF' >&2; exit 1; }
python3 - "$out/riscv-fsbl-payload.bin" "$out/riscv-fsbl.bin" "$load" "$entry" "$platform" "$slot" <<'PY'
import binascii
import pathlib
import struct
import sys

payload_path, out_path = map(pathlib.Path, sys.argv[1:3])
load, entry, platform, slot = (int(value, 0) for value in sys.argv[3:])
payload = payload_path.read_bytes()
if not payload or len(payload) + 64 > slot or load % 8 or not load <= entry < load + len(payload):
    raise SystemExit('invalid FSBL payload/load/entry')
fields = (0x42524f4d, 2, 64, len(payload), binascii.crc32(payload) & 0xffffffff,
          load, entry, 1, 1, platform, 1, 0, 0, bytes(12))
fmt = '<IHHIIQQIIIHHI12s'
raw = struct.pack(fmt, *fields)
crc = binascii.crc32(raw) & 0xffffffff
out_path.write_bytes(struct.pack(fmt, *(fields[:12] + (crc, fields[13]))) + payload)
print(f'wrote {out_path}: payload={len(payload)} load={load:#x} entry={entry:#x}')
PY
