#!/usr/bin/env python3
"""Generate offline trace HTML from a workspace's specification and test PDFs."""

import argparse
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    parser.add_argument("--brand", help="Tên dự án hiển thị trong HTML")
    parser.add_argument("--output", type=Path, help="Đường dẫn file HTML đầu ra")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    brand = args.brand or ("U-BOOT" if workspace == ROOT else workspace.name)
    output = args.output or (workspace / "output/html" /
                             ("SOVRA_UBOOT_Library_V0.1.html" if workspace == ROOT else
                              f"{workspace.name}_VModel_Library_V0.1.html"))
    subprocess.run([
        sys.executable, str(ROOT / "html_generator/generate.py"),
        str(workspace / "output/spec"), str(workspace / "output/test"),
        "-o", str(output), "--brand", brand,
        "--title", f"{brand} | Thư viện Test & Spec",
    ], cwd=workspace, check=True)
