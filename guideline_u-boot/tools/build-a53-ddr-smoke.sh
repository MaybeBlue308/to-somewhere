#!/usr/bin/env bash
set -Eeuo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root_dir=$(cd -- "$script_dir/.." && pwd)
out=${1:-"$root_dir/artifact/a53-ddr-smoke.elf"}
# HPCHCM installation; override VITIS_SETTINGS on another host.
vitis_settings=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
die() { echo "[build-a53-ddr-smoke] ERROR: $*" >&2; exit 1; }

bsp_root=${QSPIPSU_BSP_ROOT:-}
[[ -n "$bsp_root" ]] || die "set QSPIPSU_BSP_ROOT to the matching zynqmp_fsbl_qspi BSP root"
inc="$bsp_root/zynqmp_fsbl_bsp/psu_cortexa53_0/include"
lib="$bsp_root/zynqmp_fsbl_bsp/psu_cortexa53_0/lib"
lds="$bsp_root/lscript.ld"
[[ -d "$inc" && -f "$lib/libxil.a" && -f "$lds" ]] ||
	die "Vitis/BSP input missing"

if [[ -n "$vitis_settings" ]]; then
  [[ -f "$vitis_settings" ]] || die "Vitis settings not found: $vitis_settings"
  set +u
  # shellcheck disable=SC1090
  source "$vitis_settings"
  set -u
fi
command -v aarch64-none-elf-gcc >/dev/null || die "aarch64-none-elf-gcc missing"
mkdir -p "$(dirname -- "$out")"
tmp=$(mktemp "${out}.tmp.XXXXXX")
trap 'rm -f "$tmp"' EXIT
aarch64-none-elf-gcc -DARMA53_64 -Os -g -Wall -Wextra \
	-ffunction-sections -fdata-sections -fno-lto -fno-use-linker-plugin \
	-I"$inc" "$script_dir/a53-ddr-smoke.c" -L"$lib" \
	-Wl,--gc-sections -Wl,--start-group -lxil -lgcc -lc -Wl,--end-group \
	-n -T"$lds" -o "$tmp"
mv -f "$tmp" "$out"
trap - EXIT
echo "[build-a53-ddr-smoke] built: $out"
