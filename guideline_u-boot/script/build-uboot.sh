#!/usr/bin/env bash
# Build the U-Boot profile for rocket_externel_flash.bit into this bundle.
set -Eeuo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source_dir=${UBOOT_SOURCE_DIR:-"$here/u-boot"}
artifact_dir=${ARTIFACT_DIR:-"$here/artifact"}
build_dir=$(realpath -m -- "${1:-"$here/build-uboot-external-flash"}")
: "${CROSS_COMPILE:=riscv64-linux-gnu-}"
: "${JOBS:=$(nproc)}"
: "${ROCKET_UART_CLOCK_HZ:=50000000}"

[[ -d "$source_dir" ]] || { echo "error: U-Boot source missing: $source_dir" >&2; exit 1; }
source_dir=$(cd -- "$source_dir" && pwd)
[[ ! "$source_dir" =~ [[:space:]] && ! "$build_dir" =~ [[:space:]] ]] || {
  echo "error: U-Boot source and build paths must not contain whitespace" >&2; exit 1;
}
[[ -f "$source_dir/configs/sovra_rocket_external_flash_defconfig" ]] || { echo "error: apply source-port patch to $source_dir first" >&2; exit 1; }
[[ -s "$artifact_dir/qspi-layout.json" ]] || { echo "error: artifact layout missing: $artifact_dir/qspi-layout.json" >&2; exit 1; }
command -v "${CROSS_COMPILE}gcc" >/dev/null || {
  echo "error: compiler not found: ${CROSS_COMPILE}gcc" >&2; exit 1;
}
command -v fdtput >/dev/null || {
  echo "error: fdtput is required to fix the generated Rocket control DTB" >&2
  exit 1
}
[[ "$ROCKET_UART_CLOCK_HZ" =~ ^[0-9]+$ ]] || {
  echo "error: invalid ROCKET_UART_CLOCK_HZ: $ROCKET_UART_CLOCK_HZ" >&2
  exit 1
}
ROCKET_UART_CLOCK_HZ=$((10#$ROCKET_UART_CLOCK_HZ))
(( ROCKET_UART_CLOCK_HZ > 0 && ROCKET_UART_CLOCK_HZ <= 4294967295 )) || {
  echo "error: ROCKET_UART_CLOCK_HZ must fit a nonzero 32-bit DT cell" >&2; exit 1;
}
printf -v expected_clock_hex '%x' "$ROCKET_UART_CLOCK_HZ"
if [[ -e "$build_dir" && ! -f "$build_dir/.config" ]]; then
  echo "error: refusing to reuse non-U-Boot build directory: $build_dir" >&2
  exit 1
fi

make -C "$source_dir" O="$build_dir" ARCH=riscv CROSS_COMPILE="$CROSS_COMPILE" \
  sovra_rocket_external_flash_defconfig
make -C "$source_dir" O="$build_dir" ARCH=riscv CROSS_COMPILE="$CROSS_COMPILE" olddefconfig
make -C "$source_dir" O="$build_dir" ARCH=riscv CROSS_COMPILE="$CROSS_COMPILE" -j"$JOBS"
if [[ -f "$source_dir/tools/check-sovra-control-dtb.py" ]]; then
  python3 "$source_dir/tools/check-sovra-control-dtb.py" "$build_dir"
fi

# The external-flash DTS inherited a 500 MHz generated pbus value although
# this bitstream drives the SiFive peripheral/UART bus at 50 MHz (the other
# ZCU102 Rocket DTBs in this build use the same 50 MHz value).  Leaving the
# generated value unchanged makes U-Boot program DIV=4340 and moves its UART
# away from 115200 immediately after OpenSBI.  Patch the separate control DTB
# before composing the raw image.  The clock remains overrideable for another
# bitstream instead of baking a path- or board-specific edit into the source.
control_dtb="$build_dir/u-boot.dtb"
nodtb_bin="$build_dir/u-boot-nodtb.bin"
[[ -s "$control_dtb" && -s "$nodtb_bin" ]] || {
  echo "error: U-Boot control DTB or nodtb binary is missing" >&2
  exit 1
}
fdtput -t i "$control_dtb" /soc/pbus-clock clock-frequency "$ROCKET_UART_CLOCK_HZ"
fdtput -t i "$control_dtb" /soc/serial@10020000 clock-frequency "$ROCKET_UART_CLOCK_HZ"
[[ "$(fdtget -t x "$control_dtb" /soc/pbus-clock clock-frequency)" == "$expected_clock_hex" ]] || {
  echo "error: control DTB does not describe the requested peripheral clock" >&2
  exit 1
}
tmp_bin=$(mktemp "$build_dir/.u-boot.bin.XXXXXX")
trap 'rm -f "$tmp_bin"' EXIT
cat "$nodtb_bin" "$control_dtb" >"$tmp_bin"
mv -f "$tmp_bin" "$build_dir/u-boot.bin"
trap - EXIT

# Build the Linux runtime DTB from the matching 2 GiB/50 MHz board description.
# U-Boot needs linux,initrd-{start,end} before it copies the raw QSPI rootfs,
# so derive both values from the current layout and rootfs artifact.  This also
# prevents an old 500 MHz DTB from silencing the Linux SiFive UART after booti.
runtime_dtb_src="$build_dir/arch/riscv/dts/rocket-zcu102-2g-linux-50mhz.dtb"
layout="$artifact_dir/qspi-layout.json"
if [[ ! -s "$runtime_dtb_src" ]]; then
  runtime_dtb_src="$artifact_dir/dtb.dtb"
  echo "Using packaged Linux runtime DTB: $runtime_dtb_src"
fi
[[ -s "$runtime_dtb_src" && -s "$layout" ]] || {
  echo "error: Linux runtime DTB and/or QSPI layout is missing" >&2
  exit 1
}
mapfile -t initrd_info < <(python3 - "$layout" "$artifact_dir" <<'PY'
import json
import pathlib
import sys

layout_path = pathlib.Path(sys.argv[1])
artifact_dir = pathlib.Path(sys.argv[2])
rows = {
    row['artifact_key']: row
    for row in json.loads(layout_path.read_text())['payloads']
}
row = rows.get('rootfs')
if row is None:
    raise SystemExit('rootfs row is missing from qspi-layout.json')
image = next(
    (artifact_dir / name for name in
     (row.get('program_filename'), row.get('filename'))
     if name and (artifact_dir / name).is_file()),
    None,
)
if image is None:
    raise SystemExit('rootfs artifact is missing')
start = int(row['ram_address'])
size = image.stat().st_size
end = start + size
if not 0 < size <= int(row['max_size']):
    raise SystemExit(f'rootfs size {size} exceeds slot {row["max_size"]}')
if end > 0xffffffff:
    raise SystemExit('initramfs end does not fit the current 32-bit DT property')
print(f'{start:#x}\t{end:#x}\t{size:#x}\t{image}')
PY
) || exit 1
(( ${#initrd_info[@]} == 1 )) || {
  echo "error: cannot derive initramfs range" >&2
  exit 1
}
IFS=$'\t' read -r initrd_start initrd_end initrd_size initrd_image \
  <<<"${initrd_info[0]}"
tmp_dtb=$(mktemp "$artifact_dir/.dtb.dtb.XXXXXX")
trap 'rm -f "$tmp_dtb"' EXIT
cp -f "$runtime_dtb_src" "$tmp_dtb"
fdtput -t x "$tmp_dtb" /chosen linux,initrd-start "$initrd_start"
fdtput -t x "$tmp_dtb" /chosen linux,initrd-end "$initrd_end"
[[ "$(fdtget -t x "$tmp_dtb" /soc/pbus-clock clock-frequency)" == "$expected_clock_hex" ]] || {
  echo "error: Linux runtime DTB does not describe the requested peripheral clock" >&2
  exit 1
}
mv -f "$tmp_dtb" "$artifact_dir/dtb.dtb"
trap - EXIT

cp -f "$build_dir/u-boot.bin" "$artifact_dir/u-boot.bin"
"$here/script/build_fsbl.sh" --artifact-dir "$artifact_dir"

printf 'U-Boot build PASS: %s\n' "$build_dir"
printf 'Boot pair synchronized: %s and %s\n' \
  "$artifact_dir/u-boot.bin" "$artifact_dir/riscv-fsbl.bin"
printf 'Linux runtime DTB synchronized: %s initrd=%s:%s (%s)\n' \
  "$artifact_dir/dtb.dtb" "$initrd_start" "$initrd_size" "$initrd_image"
