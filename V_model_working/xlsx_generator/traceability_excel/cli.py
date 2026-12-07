"""Command-line interface for the Excel traceability generator."""

import argparse
from pathlib import Path

from .vmodel_schema import DEFAULT_DOCS, DEFAULT_OUTPUT
from .vmodel_source import build_matrix
from .workbook import write_workbook


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docs-dir", type=Path, default=DEFAULT_DOCS, help="Directory containing V-model YAML files")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output .xlsx path")
    parser.add_argument("--allow-gaps", action="store_true",
                        help="Export incomplete trace for review; run audit_trace.py to list missing links")
    parser.add_argument("--project-name", default="V-model", help="Workbook metadata title and creator")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    matrix = build_matrix(args.docs_dir.resolve(), allow_gaps=args.allow_gaps)
    output = args.output.resolve()
    write_workbook(matrix, output, project_name=args.project_name)
    counts = ", ".join(f"{sheet}={len(rows)}" for sheet, rows in matrix.items())
    print(f"Generated: {output}")
    print(f"Rows: {counts}")
    return 0
