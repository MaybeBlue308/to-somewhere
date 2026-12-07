#!/usr/bin/env bash
# Rebuild RISC-V FSBL with CRC32 and size values from current QSPI artifacts.
set -Eeuo pipefail

root_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
artifact_dir=${ARTIFACT_DIR:-"$root_dir/artifact"}
source_dir="$root_dir/fsbl_rocket_externel_flash"
dry_run=0

usage() {
  cat <<'EOF'
Usage: ./build_fsbl.sh [--artifact-dir DIR] [--dry-run]

Derives OpenSBI/U-Boot offsets, addresses, byte sizes and CRC32 values from
qspi-layout.json, then atomically replaces riscv-fsbl.bin and riscv-fsbl.elf.
EOF
}
die() { echo "[build-fsbl] ERROR: $*" >&2; exit 1; }
while (($#)); do
  case "$1" in
    --artifact-dir) (($# >= 2)) || die "--artifact-dir requires DIR"; artifact_dir=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1" ;;
  esac
done
artifact_dir=$(cd -- "$artifact_dir" 2>/dev/null && pwd) || die "artifact directory not found"
layout="$artifact_dir/qspi-layout.json"
[[ -x "$source_dir/build_fsbl.sh" ]] || die "missing builder: $source_dir/build_fsbl.sh"
[[ -f "$layout" ]] || die "missing layout: $layout"

mapfile -t rows < <(python3 - "$layout" "$artifact_dir" <<'PY'
import json, pathlib, sys, zlib
layout, directory = map(pathlib.Path, sys.argv[1:])
by_key = {row['artifact_key']: row for row in json.loads(layout.read_text())['payloads']}
for key in ('fw_jump', 'uboot'):
    row = by_key.get(key)
    if row is None: raise SystemExit(f'missing {key} row')
    names = (row.get('program_filename'), row.get('filename'))
    image = next((directory / n for n in names if n and (directory / n).is_file()), None)
    if image is None: raise SystemExit(f'missing {key} artifact')
    size = image.stat().st_size
    if not 0 < size <= int(row['max_size']): raise SystemExit(f'{key} exceeds slot')
    crc = 0
    with image.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''): crc = zlib.crc32(block, crc)
    print('\t'.join((key, str(image), hex(int(row['flash_offset'])), hex(int(row['ram_address'])), hex(size), hex(crc & 0xffffffff))))
PY
) || die "cannot derive FSBL inputs"
(( ${#rows[@]} == 2 )) || die "expected fw_jump and uboot rows"
declare -A item
for row in "${rows[@]}"; do
  IFS=$'\t' read -r key path offset load size crc <<<"$row"
  item["$key,path"]=$path; item["$key,offset"]=$offset; item["$key,load"]=$load
  item["$key,size"]=$size; item["$key,crc"]=$crc
  printf '[build-fsbl] %s: %s size=%s crc32=%s\n' "$key" "$path" "$size" "$crc"
done
((dry_run)) && exit 0

tmp=$(mktemp -d "$artifact_dir/.fsbl-build.XXXXXX")
trap 'rm -rf "$tmp"' EXIT
FSBL_OPENSBI_FLASH_OFFSET="${item[fw_jump,offset]}" \
FSBL_OPENSBI_LOAD_ADDRESS="${item[fw_jump,load]}" \
FSBL_OPENSBI_SIZE="${item[fw_jump,size]}" \
FSBL_OPENSBI_CRC32="${item[fw_jump,crc]}" \
FSBL_UBOOT_FLASH_OFFSET="${item[uboot,offset]}" \
FSBL_UBOOT_LOAD_ADDRESS="${item[uboot,load]}" \
FSBL_UBOOT_SIZE="${item[uboot,size]}" \
FSBL_UBOOT_CRC32="${item[uboot,crc]}" \
  "$source_dir/build_fsbl.sh" "$tmp"
for file in riscv-fsbl.bin riscv-fsbl.elf; do
  [[ -s "$tmp/$file" ]] || die "builder did not create $file"
  mv -f "$tmp/$file" "$artifact_dir/$file"
done
python3 - "$artifact_dir/fsbl-build.json" "${rows[@]}" <<'PY'
import json, pathlib, sys
inputs = {}
for line in sys.argv[2:]:
    key, path, offset, load, size, crc = line.split('\t')
    inputs[key] = {'path': path, 'flash_offset': offset, 'load_address': load, 'size': size, 'crc32': crc}
pathlib.Path(sys.argv[1]).write_text(json.dumps({'schema': 1, 'inputs': inputs}, indent=2) + '\n')
PY
python3 - "$layout" "$artifact_dir/artifact_manifest.json" "$artifact_dir" <<'PY'
import datetime as dt
import hashlib
import json
import pathlib
import zlib
import sys

layout_path, manifest_path, artifact_dir = map(pathlib.Path, sys.argv[1:])

def describe(path):
    sha256 = hashlib.sha256()
    crc32 = 0
    size = 0
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            size += len(block)
            sha256.update(block)
            crc32 = zlib.crc32(block, crc32)
    return {
        'resolved_path': str(path.resolve()),
        'sha256': sha256.hexdigest(),
        'size': size,
        'crc32': f'0x{crc32 & 0xffffffff:08x}',
        'mtime': dt.datetime.fromtimestamp(
            path.stat().st_mtime, tz=dt.timezone.utc
        ).isoformat(),
    }

layout = json.loads(layout_path.read_text())
for row in layout['payloads']:
    candidates = (row.get('program_filename'), row.get('filename'))
    image = next(
        (artifact_dir / name for name in candidates
         if name and (artifact_dir / name).is_file()),
        None,
    )
    if image is None:
        raise SystemExit(
            f"{row.get('artifact_key')}: artifact missing; tried {candidates}"
        )
    info = describe(image)
    if not 0 < info['size'] <= int(row['max_size']):
        raise SystemExit(
            f"{row.get('artifact_key')}: size {info['size']} exceeds "
            f"slot {row['max_size']}"
        )
    row['size'] = info['size']
    row['sha256'] = info['sha256']
layout_path.write_text(json.dumps(layout, indent=2) + '\n')

if manifest_path.is_file():
    manifest = json.loads(manifest_path.read_text())
    records = manifest.setdefault('artifacts', {})
    names = {'riscv-fsbl.elf', 'fsbl-build.json', layout_path.name}
    for row in layout['payloads']:
        names.update(
            name for name in (row.get('program_filename'), row.get('filename'))
            if name
        )
    for name in sorted(names):
        path = artifact_dir / name
        if not path.is_file():
            continue
        record = records.setdefault(name, {})
        if not isinstance(record, dict):
            raise SystemExit(f'invalid manifest record for {name}')
        record.update(describe(path))
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')

fsbl_info = describe(artifact_dir / 'riscv-fsbl.bin')
print(
    f"[build-fsbl] synchronized {layout_path.name}: "
    f"sha256={fsbl_info['sha256']} crc32={fsbl_info['crc32']}"
)
PY
echo "[build-fsbl] updated $artifact_dir/riscv-fsbl.bin and riscv-fsbl.elf"
