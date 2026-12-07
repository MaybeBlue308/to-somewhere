#!/usr/bin/env python3
"""Run V-model U-Boot host contracts and write JUnit/JSON evidence."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
UNIT_DIR = Path(__file__).resolve().parent / "unit"


def git_metadata(source: Path) -> dict[str, object]:
    def run(*args: str) -> str:
        result = subprocess.run(["git", "-C", str(source), *args], text=True, capture_output=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else "UNKNOWN"

    status = run("status", "--porcelain")
    return {
        "commit": run("rev-parse", "HEAD"),
        "branch": run("branch", "--show-current"),
        "dirty": bool(status and status != "UNKNOWN"),
    }


def public_id(test: unittest.TestCase) -> str:
    method = test.id().rsplit(".", 1)[-1]
    return method.removeprefix("test_").replace("_", "-")


def write_junit(path: Path, result: unittest.TestResult, elapsed: float) -> None:
    failures = {test.id(): detail for test, detail in result.failures}
    errors = {test.id(): detail for test, detail in result.errors}
    skipped = {test.id(): detail for test, detail in result.skipped}
    suite = ET.Element("testsuite", {
        "name": "sovra-u-boot-host-contracts",
        "tests": str(result.testsRun),
        "failures": str(len(result.failures)),
        "errors": str(len(result.errors)),
        "skipped": str(len(result.skipped)),
        "time": f"{elapsed:.6f}",
    })
    for test in ALL_TESTS:
        case = ET.SubElement(suite, "testcase", {"name": public_id(test), "classname": test.__class__.__name__})
        if test.id() in failures:
            ET.SubElement(case, "failure", {"message": "assertion failed"}).text = failures[test.id()]
        elif test.id() in errors:
            ET.SubElement(case, "error", {"message": "test error"}).text = errors[test.id()]
        elif test.id() in skipped:
            ET.SubElement(case, "skipped", {"message": skipped[test.id()]})
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


ALL_TESTS: list[unittest.TestCase] = []


def flatten(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    result: list[unittest.TestCase] = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, default=None)
    parser.add_argument("--junit", type=Path, default=ROOT / "output/test-results/uboot-unit-contracts.xml")
    parser.add_argument("--summary", type=Path, default=ROOT / "output/test-results/uboot-unit-contracts.json")
    args = parser.parse_args()
    if args.source_root:
        os.environ["UBOOT_SOURCE_ROOT"] = str(args.source_root.resolve())
    source = Path(os.environ.get("UBOOT_SOURCE_ROOT", ROOT.parent / "u-boot_working")).resolve()

    suite = unittest.defaultTestLoader.discover(str(UNIT_DIR), pattern="test_*.py")
    global ALL_TESTS
    ALL_TESTS = flatten(suite)
    started = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    elapsed = time.monotonic() - started
    write_junit(args.junit, result, elapsed)
    summary = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "host source-contract only; no board programming/runtime verdict",
        "source_root": str(source),
        "source_git": git_metadata(source),
        "tests": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "junit": str(args.junit.resolve()),
    }
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
