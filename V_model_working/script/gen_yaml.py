#!/usr/bin/env python3
"""Generate eight draft V-model YAML files from a workspace's input/README.md."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from script.generic_yaml import generate as generate_generic

ID_LINE = re.compile(r"^((?:UR|AD|AT|IT)-\d{3}|(?:SR|DD|ST|UT)-(?:BOOT|ENV|HW|SEC|ERR|DRV|MEM|IMG)-\d{3}): (.+)$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT,
                        help="Workspace containing input/README.md, yaml/ and output/")
    parser.add_argument("--mode", choices=("auto", "generic", "sovra"), default="auto")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    readme = workspace / "input/README.md"
    if not readme.is_file():
        parser.error(f"Missing README: {readme}")
    mode = args.mode
    if mode == "auto":
        count = sum(bool(ID_LINE.match(line)) for line in readme.read_text(encoding="utf-8").splitlines())
        mode = "sovra" if workspace == ROOT and count > 0 else "generic"
    if mode == "sovra":
        if workspace != ROOT:
            parser.error("SOVRA compatibility mode only applies to this example workspace")
        from input.sovra_legacy import main as generate_sovra
        generate_sovra()
    else:
        report = generate_generic(workspace)
        print(f"Generated eight draft YAML files in {workspace / 'yaml'}: {report['counts']}")
        print(f"Import review: {workspace / 'output/import_review.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
