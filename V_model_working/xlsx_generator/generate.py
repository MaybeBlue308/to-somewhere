#!/usr/bin/env python3
"""Backward-compatible entrypoint for the Excel traceability generator."""

from traceability_excel.cli import main


if __name__ == "__main__":
    raise SystemExit(main())
