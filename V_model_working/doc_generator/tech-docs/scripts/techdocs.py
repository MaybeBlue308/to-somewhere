#!/usr/bin/env python3
"""Entry point: python3 <skill>/scripts/techdocs.py <command>  (see SKILL.md)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from techdocs.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
