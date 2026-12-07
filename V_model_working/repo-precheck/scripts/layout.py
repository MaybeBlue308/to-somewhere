"""Where a repository keeps its documents (D-43, the user, 2026-11-11):

    docs/designs/     Word design: URS, SRS, SAD, DDS
    docs/testspecs/   Excel test specifications: UTS, ITS, STS

The older places are still read, with a DOC-PLACE warning, until each repository has moved its files (D-44; Claude
opens one pull request per repository that only moves them, D-45): Word in doc/ or anywhere else in docs/ (D-07),
Excel directly in docs/ (D-39). Everything that looks for, writes or names these documents goes through here.
"""
from __future__ import annotations

from pathlib import Path

DESIGNS = "docs/designs"
TESTSPECS = "docs/testspecs"
OLD_DESIGN_DIRS = ("doc", "docs")                 # D-07: Word read in either, docs/designs/ is inside docs/
OLD_TESTSPECS = "docs"                            # D-39: the workbooks directly in docs/
DESIGN_DIRS = (DESIGNS, *OLD_DESIGN_DIRS)
SPEC_DIRS = (TESTSPECS, OLD_TESTSPECS)            # the new folder first: a workbook there wins a name tie
# = the specification names of excel.DOC_NAMES / ci.DOC_NAMES: kept here so the member kit's copy of this module
# (export_kit.py, tools/layout.py) needs no other module
SPEC_NAMES = ("Unit-Test-Specification", "Integration-Test-Specification", "System-Test-Specification")


def design_docs(root: Path) -> list[Path]:
    """The repository's Word documents: docs/designs/, then the older places (doc/, the rest of docs/), each once,
    Word's own lock files (~$x.docx) left out."""
    root, seen, out = Path(root), set(), []
    for d in (DESIGNS, *OLD_DESIGN_DIRS):
        for p in sorted((root / d).rglob("*.docx")) if (root / d).is_dir() else []:
            if p.name.startswith("~$") or p in seen:
                continue
            seen.add(p)
            out.append(p)
    return out


def has_design_dir(root: Path) -> bool:
    return any((Path(root) / d).is_dir() for d in DESIGN_DIRS)


def spec_files(root: Path, pattern: str) -> list[Path]:
    """The workbooks matching pattern (e.g. *_Unit-Test-Specification_V*.xlsx) in docs/testspecs/, then directly in
    docs/: both places count, so a workbook left in the old place next to its copy in the new one is a DOC-DUP."""
    root = Path(root)
    return [p for d in SPEC_DIRS if (root / d).is_dir() for p in sorted((root / d).glob(pattern)) if p.is_file()]


def rel(root: Path, p: Path) -> str:
    return Path(p).relative_to(Path(root)).as_posix()


def misplaced(root: Path) -> list[tuple[str, str]]:
    """[(path, the folder it belongs in)] of the standard's documents still in an older place (DOC-PLACE)."""
    root, out = Path(root), []
    for p in design_docs(root):
        r = rel(root, p)
        if not r.startswith(DESIGNS + "/"):
            out.append((r, DESIGNS))
    for p in sorted((root / OLD_TESTSPECS).glob("*.xlsx")) if (root / OLD_TESTSPECS).is_dir() else []:
        if any(f"_{doc}_V" in p.name for doc in SPEC_NAMES):
            out.append((rel(root, p), TESTSPECS))
    return out


def is_spec_path(path: str) -> bool:
    """A repository path (posix) of a test specification workbook, in either place."""
    parent, _, name = path.rpartition("/")
    return any(parent == d or parent.endswith("/" + d) for d in SPEC_DIRS) and name.endswith(".xlsx") and \
        any(f"_{doc}_V" in name for doc in SPEC_NAMES)
