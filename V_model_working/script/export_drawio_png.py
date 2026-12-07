#!/usr/bin/env python3
"""Xuất PNG cho tài liệu từ file draw.io (nguồn của hình), trang đầu, nền trắng.

diagram/drawio/sX_Y_<caption>.drawio -> diagram/sX_Y.png. Render bằng draw.io viewer (viewer-static.min.js, lưu
cache ở ~/.cache/vmodel) trong Chrome headless, phóng 2,5 lần rồi cắt sát nội dung, chừa lề.
Dùng: python3 script/export_drawio_png.py [--out DIR] [file.drawio ...]   (mặc định: mọi sX_Y_*.drawio)
"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageChops

VM = Path(__file__).resolve().parent.parent
DDIR = VM / "diagram"
CACHE = Path.home() / ".cache" / "vmodel" / "drawio-viewer-static.min.js"
VIEWER_URL = "https://viewer.diagrams.net/js/viewer-static.min.js"
SCALE = 2.5
PAD = 24


def viewer():
    if not CACHE.exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(VIEWER_URL, timeout=60) as r:
            CACHE.write_bytes(r.read())
    return CACHE


def export(src: Path, dst: Path, chrome: str):
    xml = src.read_text(encoding="utf-8")
    pw = int(re.search(r'pageWidth="(\d+)', xml).group(1)) + 60
    ph = int(re.search(r'pageHeight="(\d+)', xml).group(1)) + 60
    cfg = json.dumps({"xml": xml, "highlight": "none", "nav": False, "toolbar": "", "lightbox": False,
                      "resize": True, "page": 0})
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        shutil.copy(viewer(), tdp / "viewer.js")
        page = tdp / "fig.html"
        page.write_text('<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;background:#fff}'
                        '</style></head><body><div class="mxgraph" style="max-width:none" data-mxgraph="'
                        + html.escape(cfg) + '"></div><script src="viewer.js"></script></body></html>', encoding="utf-8")
        shot = tdp / "shot.png"
        subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        "--allow-file-access-from-files", "--virtual-time-budget=15000", f"--window-size={pw},{ph}",
                        f"--force-device-scale-factor={SCALE}", f"--screenshot={shot}", page.as_uri()],
                       capture_output=True, timeout=120)
        im = Image.open(shot).convert("RGB")
    bbox = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if not bbox:
        raise RuntimeError(f"{src.name}: ảnh trống")
    pad = int(PAD * SCALE / 2)
    x0, y0, x1, y1 = bbox
    im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
    im.save(dst, dpi=(int(96 * SCALE), int(96 * SCALE)))
    return im.size


def main():
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        print("Thiếu Chrome/Chromium để render draw.io"); return 2
    args = sys.argv[1:]
    out = DDIR
    if "--out" in args:
        i = args.index("--out"); out = Path(args[i + 1]); del args[i:i + 2]
        out.mkdir(parents=True, exist_ok=True)
    files = [Path(f) for f in args] or sorted((DDIR / "drawio").glob("s[0-9]_[0-9]*_*.drawio"))
    rc = 0
    for f in files:
        m = re.match(r"(s\d+_\d+)_", f.name)
        if not m:
            print(f"SKIP {f.name}: không có mã hình sX_Y"); continue
        dst = out / f"{m.group(1)}.png"
        try:
            size = export(f, dst, chrome)
            print(f"OK   {f.name} -> {dst.name} {size[0]}x{size[1]}")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {f.name}: {exc}"); rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
