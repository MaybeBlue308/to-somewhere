#!/usr/bin/env python3
"""Freeze only 8 DOCX/PDF pairs, one trace XLSX and one HTML."""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import uuid
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
DESTINATION = OUTPUT / "release_doc"
HISTORY_CHANGE = "Tạo mới tài liệu thiết kế U-boot theo chuẩn V-model"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def checked_sources() -> list[tuple[Path, str, str]]:
    manifest = json.loads((OUTPUT / "manifest.json").read_text(encoding="utf-8"))
    trace = json.loads((OUTPUT / "trace_gaps.json").read_text(encoding="utf-8"))
    if (manifest.get("version"), manifest.get("status"), manifest.get("released")) != ("V0.1", "Draft", False):
        raise ValueError("Working document set must be audited Draft V0.1")
    if trace.get("status") != "PASS" or trace.get("gap_count") != 0:
        raise ValueError("Structural trace audit is not PASS")
    records = manifest.get("files", [])
    if len(records) != 18:
        raise ValueError(f"Expected 18 audited output files, found {len(records)}")
    paths = [Path(record["path"]) for record in records]
    suffixes = tuple(sum(path.suffix == suffix for path in paths)
                     for suffix in (".docx", ".pdf", ".xlsx", ".html"))
    if suffixes != (8, 8, 1, 1):
        raise ValueError("Release must contain 8 DOCX, 8 PDF, one XLSX and one HTML")
    if len({path.name for path in paths}) != 18:
        raise ValueError("Document filenames are not unique in release_doc")
    copies = []
    for record in records:
        relative = Path(record["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe manifest path: {relative}")
        source = OUTPUT / relative
        if not source.is_file() or sha256(source) != record["sha256"] or source.stat().st_size != record["bytes"]:
            raise ValueError(f"Output differs from audited manifest: {relative}")
        copies.append((source, relative.name, record["sha256"]))

    for source in sorted((ROOT / "yaml").glob("*.yaml")):
        document = yaml.safe_load(source.read_text(encoding="utf-8"))
        history = document.get("history", [])
        if document.get("version") != "V0.1" or document.get("status") != "Draft":
            raise ValueError(f"Unexpected document revision: {source.name}")
        if len(history) != 1 or history[0].get("change") != HISTORY_CHANGE:
            raise ValueError(f"Unexpected revision history: {source.name}")
    return copies


def main() -> int:
    if DESTINATION.exists() and any(DESTINATION.iterdir()):
        raise FileExistsError(f"Release already exists; refusing to overwrite: {DESTINATION}")
    copies = checked_sources()
    staging = OUTPUT / f".release_doc-staging-{uuid.uuid4().hex}"
    try:
        staging.mkdir()
        for source, name, expected_hash in copies:
            destination = staging / name
            shutil.copy2(source, destination)
            if sha256(destination) != expected_hash:
                raise ValueError(f"Release copy differs from audited source: {name}")
        if DESTINATION.exists():
            DESTINATION.rmdir()
        staging.rename(DESTINATION)
        print(f"Frozen {len(copies)} synchronized documents in {DESTINATION}")
        return 0
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, FileExistsError, ValueError) as error:
        print(f"Release failed: {error}", file=sys.stderr)
        sys.exit(1)
