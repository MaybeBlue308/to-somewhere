#!/usr/bin/env python3
"""Lint, build and check the eight DOCX/PDF documents from yaml/."""

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent


if __name__ == "__main__":
    subprocess.run([sys.executable, str(ROOT / "doc_generator/run.py"), "all", *sys.argv[1:]],
                   cwd=ROOT, check=True)
