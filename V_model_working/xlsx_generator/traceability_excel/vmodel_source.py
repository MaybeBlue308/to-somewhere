"""Read the same YAML sources used for DOCX/PDF and validate V-model links."""

from pathlib import Path
from typing import Any

import yaml

from .vmodel_schema import HEADERS, PARENT, SOURCES

Matrix = dict[str, list[list[str]]]


def string_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(string_value(x) for x in value)
    return str(value).strip()


def load_document(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ValueError(f"Cannot read {path}: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("sections"), list):
        raise ValueError(f"Invalid document: {path}")
    return data


def build_matrix(docs_dir: Path, allow_gaps: bool = False) -> Matrix:
    matrix: Matrix = {}
    for kind, filename in SOURCES.items():
        document = load_document(docs_dir / filename)
        rows = []
        for section in document["sections"]:
            for item in section.get("items", []) or []:
                if not isinstance(item, dict):
                    continue
                parents = item.get(PARENT[kind][1], []) if kind in PARENT else []
                rows.append([
                    string_value(item.get("id")), string_value(parents),
                    string_value(item.get("title")),
                    string_value(item.get("objective", item.get("description", item.get("text")))),
                    string_value(item.get("precond")),
                    "\n".join(f"{n}. {step}" for n, step in enumerate(item.get("steps", []) or [], 1)),
                    string_value(item.get("expected", item.get("acceptance"))),
                    string_value(item.get("evidence_required")),
                ])
        matrix[kind] = rows
    validate_matrix(matrix, allow_gaps=allow_gaps)
    return matrix


def validate_matrix(matrix: Matrix, allow_gaps: bool = False) -> None:
    ids = set()
    for kind, rows in matrix.items():
        if not rows and not allow_gaps:
            raise ValueError(f"No {kind} items")
        for row in rows:
            if len(row) != len(HEADERS[kind]) or not row[0]:
                raise ValueError(f"Invalid {kind} row: {row}")
            if row[0] in ids:
                raise ValueError(f"Duplicate ID: {row[0]}")
            ids.add(row[0])
    if allow_gaps:
        return
    for kind, (parent, _field) in PARENT.items():
        parent_ids = {row[0] for row in matrix[parent]}
        linked = set()
        for row in matrix[kind]:
            refs = {x.strip() for x in row[1].splitlines() if x.strip()}
            if not refs or refs - parent_ids:
                raise ValueError(f"{row[0]} has missing or invalid {parent} parent: {sorted(refs - parent_ids)}")
            linked |= refs
        if parent_ids - linked:
            raise ValueError(f"Uncovered {parent} parents in {kind}: {sorted(parent_ids - linked)}")
