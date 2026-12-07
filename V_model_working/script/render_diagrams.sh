#!/bin/sh
# Render diagram/<name>.dot|.puml to diagram/<name>.png with the techdocs engine (200 DPI, same font and style).
# Usage: script/render_diagrams.sh s3_8.puml s4_7.dot ...
set -e
VM=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm --network none -u "$(id -u):$(id -g)" \
  -v "$VM/doc_generator:/workspace/tool:ro" \
  -v "$VM:/workspace/project" \
  -w /workspace/project/input techdocs-env:local \
  python3 -B /workspace/project/script/render_diagram_engine.py "$@"
for f in "$@"; do
  case "$f" in
    *.dot) dot -Tsvg -Gfontname=Arial -Nfontname=Arial -Efontname=Arial -Nfontsize=11 -Efontsize=10 \
             "$VM/diagram/$f" -o "$VM/diagram/${f%.dot}.svg" ;;
  esac
done
