#!/usr/bin/env python3
"""Check all V-model outputs and record their hashes in output/manifest.json."""
from __future__ import annotations

import base64
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from openpyxl import load_workbook
import yaml

from script.gen_yaml import ID_LINE
from script.audit_trace import inspect as inspect_trace
from html_generator import generate
from xlsx_generator.traceability_excel.vmodel_schema import SOURCES, PARENT


DOCS = ROOT / "yaml"
OUTPUT = ROOT / "output"
HTML = OUTPUT / "html/SOVRA_UBOOT_Library_V0.1.html"
EXCEL = OUTPUT / "xlsx/SOVRA_EVT_UBOOT_Traceability_Matrix_V0.1.xlsx"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def compact(value: str) -> str:
    """Ignore PDF line wrapping while keeping all printable characters."""
    plain = value.replace("`", "").replace("**", "")
    return re.sub(r"\s+", "", plain).replace("\u00ad", "").replace("\u2011", "-")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def script_json(markup: str, element_id: str):
    match = re.search(r'<script type="application/json" id="' + element_id + r'">(.*?)</script>', markup, re.S)
    require(bool(match), f"HTML lacks {element_id}")
    return json.loads(match.group(1))


def audit_sovra() -> None:
    from input.sovra_legacy import EXPECTED_COUNTS, public_id
    trace_report = inspect_trace(DOCS)
    (OUTPUT / "trace_gaps.json").write_text(
        json.dumps(trace_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    require(trace_report["status"] == "PASS",
            f"Structural trace gaps found: {trace_report['gap_count']}; see output/trace_gaps.json")
    inventory = {}
    for line in (ROOT / "input/README.md").read_text(encoding="utf-8").splitlines():
        match = ID_LINE.match(line)
        if match:
            item_id = public_id(match.group(1))
            require(item_id not in inventory, f"Duplicate README ID: {item_id}")
            inventory[item_id] = public_id(match.group(2))  # README wording uses internal IDs, YAML is publicized
    require(len(inventory) == sum(EXPECTED_COUNTS.values()),
            f"README has {len(inventory)} items, expected {sum(EXPECTED_COUNTS.values())}")

    items, kinds, item_field_sets = {}, {}, {}
    # Specification layers define their own ID-detail fields.  Test documents
    # retain the engine's established content fields because no per-layer
    # schema was requested for AT/ST/IT/UT.
    legacy_content_fields = (
        "description", "input", "output", "text", "objective", "env", "precond",
        "expected", "evidence_required", "acceptance",
    )
    for kind, filename in SOURCES.items():
        document = yaml.safe_load((DOCS / filename).read_text(encoding="utf-8"))
        require(document["version"] == "V0.1" and document["status"] == "Draft", f"Wrong revision: {filename}")
        configured_fields = document.get("item_fields")
        field_names = [str(field[0]) for field in configured_fields or []
                       if isinstance(field, list) and field and field[0] not in
                       {"derives", "satisfies", "refines", "implements", "verifies"}]
        if not field_names:
            field_names = list(legacy_content_fields)
        for section in document["sections"]:
            for item in section.get("items", []) or []:
                item_id = item["id"]
                require(item_id not in items, f"Duplicate YAML ID: {item_id}")
                items[item_id], kinds[item_id] = item, kind
                item_field_sets[item_id] = field_names
                expected_description = inventory.get(item_id, "")
                actual_description = item.get("objective", item.get("description", item.get("text")))
                require(isinstance(actual_description, str) and actual_description.startswith(expected_description),
                        f"YAML description differs from README: {item_id}")
    require(set(items) == set(inventory), "YAML IDs differ from README")
    expected_links = {(item_id, parent, relation)
                      for item_id, item in items.items()
                      for relation in ("derives", "satisfies", "refines", "verifies")
                      for parent in item.get(relation, []) or []}

    pdf_codes, pdf_links, page_count = {}, set(), 0
    for group in ("spec", "test"):
        for path in sorted((OUTPUT / group).glob("*.pdf")):
            pages, _ = generate.pdf_info(path)
            page_count += pages
            texts = generate.page_texts(path, pages)
            symbol, _ = generate.title_for(path)
            codes, relations = generate.extract_codes(texts, symbol)
            contents = compact(" ".join(texts))
            for code in codes:
                item_id = code["id"]
                require(item_id in items and item_id not in pdf_codes, f"Unknown or duplicate PDF ID: {item_id}")
                require(compact(code["title"]) == compact(items[item_id]["title"]), f"PDF title truncated: {item_id}")
                pdf_codes[item_id] = code
                item = items[item_id]
                for field in item_field_sets[item_id]:
                    if item.get(field) and not isinstance(item[field], list):  # lists (steps) are checked per element below
                        require(compact(str(item[field])) in contents, f"PDF omits {field}: {item_id}")
                for step in item.get("steps", []) or []:
                    require(compact(step) in contents, f"PDF omits a step: {item_id}")
            pdf_links.update((relation["source"], relation["target"], relation["kind"]) for relation in relations)
    require(set(pdf_codes) == set(items), "PDF IDs differ from YAML")
    require(pdf_links == expected_links,
            f"PDF trace differs from YAML: missing={sorted(expected_links - pdf_links)}, extra={sorted(pdf_links - expected_links)}")

    markup = HTML.read_text(encoding="utf-8")
    metadata = script_json(markup, "source-meta")
    html_links = {(link["source"], link["target"], link["kind"])
                  for link in script_json(markup, "source-relations")}
    payload = script_json(markup, "source-payload")
    html_codes = {code["id"]: code for document in metadata for code in document["codes"]}
    require(len(metadata) == 8 and len(html_codes) == len(items), "HTML document or ID count differs")
    for item_id, code in pdf_codes.items():
        require(html_codes.get(item_id) == code, f"HTML ID/title/page differs from PDF: {item_id}")
    require(html_links == expected_links, "HTML trace differs from YAML")
    require(len(script_json(markup, "source-relations")) == len(expected_links), "HTML contains duplicate relations")
    for document in metadata:
        path = OUTPUT / document["source"]
        embedded = base64.b64decode(payload[document["id"]]["pdf"])
        require(hashlib.sha256(embedded).hexdigest() == sha256(path), f"Embedded PDF differs: {path.name}")

    workbook = load_workbook(EXCEL, read_only=True, data_only=True)
    require(workbook.sheetnames == list(SOURCES), "Excel sheet list differs from YAML")
    excel_count = 0
    for kind in SOURCES:
        rows = list(workbook[kind].values)[1:]
        expected = {item_id: item for item_id, item in items.items() if kinds[item_id] == kind}
        require(len(rows) == len(expected), f"Excel row count differs: {kind}")
        for row in rows:
            item_id = row[0]
            require(item_id in expected, f"Unknown Excel ID: {item_id}")
            item = expected[item_id]
            require(row[2] == item["title"], f"Excel title differs: {item_id}")
            description = item.get("objective", item.get("description", item.get("text")))
            require(row[3] == description, f"Excel description differs: {item_id}")
            parents = set((row[1] or "").splitlines())
            relation = PARENT.get(kind)
            require(parents == (set(item.get(relation[1], [])) if relation else set()),
                    f"Excel parent IDs differ: {item_id}")
            excel_count += 1

    built = json.loads((OUTPUT / ".techdocs/manifest.json").read_text(encoding="utf-8"))
    require(len(built) == 8, "Document build manifest must contain eight records")
    files = []
    for record in built.values():
        require(record["version"] == "V0.1" and record["status"] == "Draft", "Document revision differs")
        docx = OUTPUT / record["output"]
        pdf = docx.with_suffix(".pdf")
        require(docx.is_file() and pdf.is_file(), f"Missing DOCX or PDF: {docx.name}")
        require(sha256(docx) == record["docx_sha256"] and sha256(pdf) == record["pdf_sha256"],
                f"Document differs from checked build: {docx.name}")
        files.extend((docx, pdf))
    files.extend((EXCEL, HTML))
    require(len(files) == 18 and len(set(files)) == 18, "Expected 16 document files, one XLSX and one HTML")
    records = [{"path": str(path.relative_to(OUTPUT)), "sha256": sha256(path), "bytes": path.stat().st_size}
               for path in sorted(files)]
    manifest = {"version": "V0.1", "status": "Draft", "released": False, "files": records}
    temporary = OUTPUT / ".manifest.tmp"
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, OUTPUT / "manifest.json")

    print(f"PASS: 8 PDF, {page_count} pages, {len(items)} IDs, {len(expected_links)} exact trace links")
    print(f"PASS: README/YAML/PDF/HTML/Excel titles and fields, {excel_count} Excel rows, 18 outputs")


def audit_generic(workspace: Path) -> None:
    workspace = workspace.resolve()
    source = workspace / "input/README.md"
    docs = workspace / "yaml"
    output = workspace / "output"
    require(source.is_file(), f"Missing input README: {source}")
    import_review = json.loads((output / "import_review.json").read_text(encoding="utf-8"))
    require(import_review.get("readme_sha256") == sha256(source),
            "README changed since gen_yaml; regenerate YAML first")
    for document in import_review.get("supplemental_documents", []):
        original = workspace / document["source"]
        extracted = workspace / document["extracted_text"]
        require(original.is_file() and extracted.is_file() and
                sha256(original) == document["sha256"],
                f"Supplemental input changed since gen_yaml: {original}")
    trace_report = inspect_trace(docs)
    (output / "trace_gaps.json").write_text(
        json.dumps(trace_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    items = {}
    for stage, filename in SOURCES.items():
        document = yaml.safe_load((docs / filename).read_text(encoding="utf-8"))
        require(document["version"] == "V0.1" and document["status"] == "Draft",
                f"Wrong revision in {filename}")
        for section in document["sections"]:
            for item in section.get("items", []) or []:
                item_id = item["id"]
                require(item_id.startswith(stage + "-") and item_id not in items,
                        f"Duplicate or wrong stage ID: {item_id}")
                items[item_id] = item
    expected_links = {(item_id, parent, relation)
                      for item_id, item in items.items()
                      for relation in ("derives", "satisfies", "refines", "verifies")
                      for parent in item.get(relation, []) or []}

    pdf_codes, pdf_links, pages = {}, set(), 0
    pdfs = sorted((output / "spec").glob("*.pdf")) + sorted((output / "test").glob("*.pdf"))
    require(len(pdfs) == 8, f"Expected eight PDF documents, found {len(pdfs)}")
    for path in pdfs:
        count, _ = generate.pdf_info(path)
        pages += count
        symbol, _ = generate.title_for(path)
        texts = generate.page_texts(path, count)
        codes, relations = generate.extract_codes(texts, symbol)
        contents = compact(" ".join(texts))
        for code in codes:
            require(code["id"] in items and code["id"] not in pdf_codes,
                    f"Unknown or duplicate PDF ID: {code['id']}")
            require(code["title"] == items[code["id"]]["title"], f"PDF title differs: {code['id']}")
            item = items[code["id"]]
            for field in ("text", "objective", "env", "precond", "expected", "evidence_required", "acceptance"):
                if item.get(field):
                    require(compact(str(item[field])) in contents, f"PDF omits {field}: {code['id']}")
            for step in item.get("steps", []) or []:
                require(compact(step) in contents, f"PDF omits a step: {code['id']}")
            pdf_codes[code["id"]] = code
        pdf_links.update((r["source"], r["target"], r["kind"]) for r in relations)
    require(set(pdf_codes) == set(items), "PDF IDs differ from YAML")
    require(pdf_links == expected_links, "PDF trace differs from YAML")

    html_files = list((output / "html").glob("*.html"))
    excel_files = list((output / "xlsx").glob("*.xlsx"))
    require(len(html_files) == len(excel_files) == 1, "Expected one HTML and one XLSX")
    markup = html_files[0].read_text(encoding="utf-8")
    metadata = script_json(markup, "source-meta")
    payload = script_json(markup, "source-payload")
    html_codes = {code["id"]: code for doc in metadata for code in doc["codes"]}
    html_links = {(r["source"], r["target"], r["kind"])
                  for r in script_json(markup, "source-relations")}
    require(len(metadata) == 8 and html_codes == pdf_codes and html_links == expected_links,
            "HTML documents, IDs or links differ from YAML/PDF")
    require(len(script_json(markup, "source-relations")) == len(expected_links),
            "HTML has duplicate trace links")
    for doc in metadata:
        embedded = base64.b64decode(payload[doc["id"]]["pdf"])
        require(hashlib.sha256(embedded).hexdigest() == sha256(output / doc["source"]),
                f"Embedded PDF differs: {doc['filename']}")

    workbook = load_workbook(excel_files[0], read_only=True, data_only=True)
    require(workbook.sheetnames == list(SOURCES), "XLSX sheets differ")
    for stage in SOURCES:
        actual = list(workbook[stage].values)[1:]
        expected = {item_id: item for item_id, item in items.items() if item_id.startswith(stage + "-")}
        require(len(actual) == len(expected), f"XLSX row count differs: {stage}")
        for row in actual:
            require(row[0] in expected and row[2] == expected[row[0]]["title"],
                    f"XLSX ID/title differs: {row[0]}")
            item = expected[row[0]]
            require(row[3] == item.get("objective", item.get("description", item.get("text"))),
                    f"XLSX description differs: {row[0]}")
            relation = PARENT.get(stage)
            parents = set((row[1] or "").splitlines())
            require(parents == (set(item.get(relation[1], [])) if relation else set()),
                    f"XLSX parent IDs differ: {row[0]}")

    built = json.loads((output / ".techdocs/manifest.json").read_text(encoding="utf-8"))
    require(len(built) == 8, "Document build manifest must contain eight records")
    files = []
    for record in built.values():
        docx = output / record["output"]
        pdf = docx.with_suffix(".pdf")
        require(docx.is_file() and pdf.is_file() and record["version"] == "V0.1",
                f"Missing or wrong document: {docx.name}")
        require(sha256(docx) == record["docx_sha256"] and sha256(pdf) == record["pdf_sha256"],
                f"Document differs from checked build: {docx.name}")
        files.extend((docx, pdf))
    files.extend((excel_files[0], html_files[0]))
    require(len(files) == len(set(files)) == 18, "Expected 18 output files")
    manifest = {"version": "V0.1", "status": "Draft", "released": False,
                "trace_status": trace_report["status"],
                "files": [{"path": str(path.relative_to(output)), "sha256": sha256(path),
                           "bytes": path.stat().st_size} for path in sorted(files)]}
    temporary = output / ".manifest.tmp"
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, output / "manifest.json")
    print(f"PASS artifacts: 8 PDF, {pages} pages, {len(items)} IDs, 18 files")
    print(f"{trace_report['status']} trace: {trace_report['gap_count']} gaps; see {output / 'trace_gaps.json'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=ROOT)
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    if workspace == ROOT and any(ID_LINE.match(line) for line in
                                 (ROOT / "input/README.md").read_text(encoding="utf-8").splitlines()):
        audit_sovra()
    else:
        audit_generic(workspace)


if __name__ == "__main__":
    main()
