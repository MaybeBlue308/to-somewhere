"""Bring a repository's test specifications from Module-CI-Standard V1.0 to V1.1 in place.

    python3 tools/migrate_v11.py <repo> [--dry-run]

V1.1 renamed the environments of a test: `sim` -> `gsim`, `board` -> `fpga` (ITS: host, gsim, fpga; STS: gsim, fpga).
For each docs/*_<Integration|System>-Test-Specification_Vx.y.xlsx this rewrites the Môi trường cells of the Test case
sheet and the drop-down list of that column. Nothing else in the workbook changes. The platform's bot runs it on a
branch and opens a pull request; the owner merges it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the kit's tools import each other
from gen_excel import LEVELS, S_TESTS
from xlsx_to_testspec import LEGACY_ENV

DOCS = {"IT": "Integration-Test-Specification", "ST": "System-Test-Specification"}


def _env_column(ws) -> tuple[int, int] | None:
    """(column, header row) of Môi trường in the Test case sheet, or None."""
    for r in range(1, 13):
        for c in range(1, ws.max_column + 1):
            if str(ws.cell(row=r, column=c).value or "").rstrip(" *") == "Môi trường":
                return c, r
    return None


def migrate_file(path: Path, level: str, write: bool = True) -> int:
    """Rename the legacy environments of one specification; returns how many cells (and lists) changed."""
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter
    wb = load_workbook(path)
    if S_TESTS not in wb.sheetnames:
        return 0
    ws = wb[S_TESTS]
    found = _env_column(ws)
    if not found:
        return 0
    col, head = found
    allowed = LEVELS[level][3]
    changed = 0
    for r in range(head + 1, ws.max_row + 1):
        cell = ws.cell(row=r, column=col)
        v = str(cell.value or "").strip()
        if v in LEGACY_ENV and LEGACY_ENV[v] in allowed:
            cell.value = LEGACY_ENV[v]
            changed += 1
    letter = get_column_letter(col)
    for dv in ws.data_validations.dataValidation:
        if dv.type == "list" and str(dv.sqref).startswith(f"{letter}{head + 1}"):
            new = '"' + ",".join(allowed) + '"'
            if dv.formula1 != new:
                dv.formula1 = new
                dv.error = "Chỉ nhận: " + ", ".join(allowed)
                changed += 1
    if changed and write:
        wb.save(path)
    return changed


def migrate(repo: Path, write: bool = True) -> list[tuple[str, int]]:
    """[(file, changes)] for every specification of the repository that needed a change."""
    from layout import rel, spec_files
    out = []
    for level, doc in DOCS.items():
        for f in spec_files(repo, f"*_{doc}_V*.xlsx"):     # docs/testspecs/ (D-43) or still directly in docs/
            n = migrate_file(f, level, write)
            if n:
                out.append((rel(repo, f), n))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    got = migrate(Path(a.repo), write=not a.dry_run)
    for f, n in got:
        print(f"{f}: {n} thay đổi")
    print("không có gì cần đổi" if not got else f"{len(got)} file " + ("cần đổi" if a.dry_run else "đã đổi"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
