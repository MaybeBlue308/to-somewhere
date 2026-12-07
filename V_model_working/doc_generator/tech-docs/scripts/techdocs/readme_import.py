"""Read a document inventory from a project README.

The README selects documents. Engineering content remains in per-document YAML;
an inventory alone cannot supply requirements, designs or test results.
"""
from __future__ import annotations

import re
from pathlib import Path

from .config import ConfigError

ENTRY = re.compile(r"^\s*(?:[-*]\s*)?(SW_[A-Za-z_]+)\s*(?::\s*(.*))?$", re.I)
SKIP = re.compile(r"\bskip\b|tạm\s+thời\s+bỏ\s+qua", re.I)


def inventory(path: Path) -> list[tuple[str, bool]]:
    if not path.is_file():
        raise ConfigError(f"README not found: {path}")
    entries: list[tuple[str, bool]] = []
    seen: set[str] = set()
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = ENTRY.match(line)
        if not match:
            continue
        key, note = match.group(1), match.group(2) or ""
        if key in seen:
            raise ConfigError(f"{path}:{line_no}: duplicate document {key}")
        seen.add(key)
        entries.append((key, bool(SKIP.search(note))))
    if not entries:
        raise ConfigError(f"{path}: no SW_* document entries found")
    return entries
