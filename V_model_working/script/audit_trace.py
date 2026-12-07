#!/usr/bin/env python3
"""Report structural V-model trace gaps from any eight-document YAML set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent.parent
TYPES = {"URS": "UR", "SRS": "SR", "SAD": "AD", "DDS": "DD",
         "ATS": "AT", "STS": "ST", "ITS": "IT", "UTS": "UT"}
PARENTS = {"SR": ("UR", "derives"), "AD": ("SR", "satisfies"),
           "DD": ("AD", "refines"), "AT": ("UR", "verifies"),
           "ST": ("SR", "verifies"), "IT": ("AD", "verifies"),
           "UT": ("DD", "verifies")}


def inspect(docs_dir: Path) -> dict:
    by_stage: dict[str, dict[str, dict]] = {stage: {} for stage in TYPES.values()}
    duplicates: list[str] = []
    seen: set[str] = set()
    for path in sorted(docs_dir.glob("*.yaml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise ValueError(f"Invalid YAML document: {path}")
        stage = TYPES.get(document.get("doc_type"))
        if stage is None:
            continue
        for section in document.get("sections", []) or []:
            for item in section.get("items", []) or []:
                item_id = str(item.get("id", "")).strip()
                if not item_id:
                    raise ValueError(f"Item without ID in {path}")
                if item_id in seen:
                    duplicates.append(item_id)
                seen.add(item_id)
                by_stage[stage][item_id] = item

    missing_documents = [stage for stage, items in by_stage.items() if not items]
    missing_parent: dict[str, list[str]] = {}
    invalid_parent: dict[str, dict[str, list[str]]] = {}
    children: dict[str, set[str]] = {stage: set() for stage in ("UR", "SR", "AD")}
    verified: dict[str, set[str]] = {stage: set() for stage in ("UR", "SR", "AD", "DD")}
    for stage, (parent_stage, field) in PARENTS.items():
        no_parent = []
        bad = {}
        for item_id, item in by_stage[stage].items():
            refs = item.get(field, []) or []
            if isinstance(refs, str):
                refs = [refs]
            if not refs:
                no_parent.append(item_id)
            invalid = sorted(set(refs) - set(by_stage[parent_stage]))
            if invalid:
                bad[item_id] = invalid
            valid = set(refs) & set(by_stage[parent_stage])
            (verified if field == "verifies" else children)[parent_stage].update(valid)
        missing_parent[stage] = sorted(no_parent)
        invalid_parent[stage] = bad

    no_decomposition = {stage: sorted(set(by_stage[stage]) - children[stage])
                        for stage in ("UR", "SR", "AD")}
    no_test = {stage: sorted(set(by_stage[stage]) - verified[stage])
               for stage in ("UR", "SR", "AD", "DD")}
    gaps = {"missing_documents": missing_documents, "duplicate_ids": sorted(set(duplicates)),
            "missing_parent": missing_parent, "invalid_parent": invalid_parent,
            "spec_without_decomposition": no_decomposition,
            "spec_without_test": no_test}
    gap_count = len(missing_documents) + len(set(duplicates))
    gap_count += sum(len(value) for value in missing_parent.values())
    gap_count += sum(len(value) for value in invalid_parent.values())
    gap_count += sum(len(value) for value in no_decomposition.values())
    gap_count += sum(len(value) for value in no_test.values())
    return {"status": "PASS" if gap_count == 0 else "REVIEW", "gap_count": gap_count,
            "counts": {stage: len(items) for stage, items in by_stage.items()}, "gaps": gaps,
            "scope": "Structural links only; content and test verdicts require review."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yaml-dir", type=Path, default=ROOT / "yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "output/trace_gaps.json")
    args = parser.parse_args()
    report = inspect(args.yaml_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{report['status']}: {report['gap_count']} structural trace gaps -> {args.output}")
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
