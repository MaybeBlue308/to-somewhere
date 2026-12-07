#!/usr/bin/env python3
"""Generate the traceability workbook from yaml/."""

import argparse
from pathlib import Path
import subprocess
import sys
import venv


ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "xlsx_generator"
PYTHON = TOOL / ".venv/bin/python"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    args, other = parser.parse_known_args()
    workspace = args.workspace.resolve()
    if workspace != ROOT:
        defaults = ["--docs-dir", str(workspace / "yaml"),
                    "--output", str(workspace / "output/xlsx" /
                                    f"{workspace.name}_Trace_V0.1.xlsx"),
                    "--project-name", workspace.name, "--allow-gaps"]
    else:
        defaults = ["--output", str(ROOT / "output/xlsx/SOVRA_EVT_UBOOT_Traceability_Matrix_V0.1.xlsx")]
    if not PYTHON.is_file():
        venv.EnvBuilder(with_pip=True).create(TOOL / ".venv")
    dependencies = subprocess.run([str(PYTHON), "-c", "import yaml, openpyxl"],
                                  cwd=ROOT, capture_output=True)
    if dependencies.returncode:
        subprocess.run([str(TOOL / ".venv/bin/pip"), "install", "-r", str(TOOL / "requirements.txt")],
                       cwd=ROOT, check=True)
    subprocess.run([str(PYTHON), str(TOOL / "generate.py"), *defaults, *other], cwd=ROOT, check=True)
