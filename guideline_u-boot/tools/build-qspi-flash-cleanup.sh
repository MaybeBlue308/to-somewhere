#!/usr/bin/env bash
# Build the A53 one-shot helper used by run_rocket.sh after program_flash.
set -Eeuo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
root_dir=$(cd -- "$script_dir/.." && pwd)
artifact_dir=${ARTIFACT_DIR:-"$root_dir/artifact"}
out=${1:-"$artifact_dir/qspi-flash-cleanup.elf"}
# HPCHCM installation; override VITIS_SETTINGS on another host.
vitis_settings=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
die() { echo "[build-qspi-cleanup] ERROR: $*" >&2; exit 1; }
mkdir -p "$(dirname -- "$out")"
bsp_root=${QSPIPSU_BSP_ROOT:-}
[[ -n "$bsp_root" ]] || die "set QSPIPSU_BSP_ROOT to the matching zynqmp_fsbl_qspi BSP root"
inc="$bsp_root/zynqmp_fsbl_bsp/psu_cortexa53_0/include"
lib="$bsp_root/zynqmp_fsbl_bsp/psu_cortexa53_0/lib"
lds="$bsp_root/lscript.ld"
[[ -d "$inc" && -f "$lib/libxil.a" && -f "$lds" ]] || die "invalid BSP root: $bsp_root"
if [[ -n "$vitis_settings" ]]; then
  [[ -f "$vitis_settings" ]] || die "Vitis settings not found: $vitis_settings"
  set +u
  # shellcheck disable=SC1090
  source "$vitis_settings"
  set -u
fi
command -v aarch64-none-elf-gcc >/dev/null || die "aarch64-none-elf-gcc missing"
tmp=$(mktemp "${out}.tmp.XXXXXX")
trap 'rm -f "$tmp"' EXIT
aarch64-none-elf-gcc -DARMA53_64 -Os -g -Wall -Wextra -ffunction-sections -fdata-sections -fno-lto -fno-use-linker-plugin -I"$inc" "$script_dir/qspi-flash-cleanup.c" -L"$lib" -Wl,--gc-sections -Wl,--start-group -lxil -lgcc -lc -Wl,--end-group -n -T"$lds" -o "$tmp"
mv -f "$tmp" "$out"
trap - EXIT
echo "[build-qspi-cleanup] built: $out"
