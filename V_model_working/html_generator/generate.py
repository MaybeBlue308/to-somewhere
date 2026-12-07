#!/usr/bin/env python3
"""Build a self-contained, searchable PDF specification/test library."""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
STYLE = ROOT / "style.css"
ID_PATTERN = r"(?:UR|SR|AD|DD|AT|ST|IT|UT)-\d{3}|(?:SR|DD|UT|ST)-(?:BOOT|ENV|HW|SEC|ERR|DRV|MEM|IMG)-\d{3}|UBOOT-(?:UR|SWS|AT|IT)-\d{3}|UBOOT-(?:SR|SDD|UT|ST)-(?:BOOT|ENV|HW|SEC|ERR|DRV|MEM|IMG)-\d{3}|[A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]{2,})+_\d{3,6}"
CODE = re.compile(rf"\b(?:{ID_PATTERN})\b")
DEFINITION = re.compile(rf"^\s*({ID_PATTERN})\s{{2,}}(\S.*)$")
RELATION = re.compile(r"^\s*(Dẫn xuất từ|Đáp ứng|Chi tiết hoá|Chi tiết hóa|Kiểm chứng|Derives from|Satisfies|Refines|Verifies)\s+", re.I)
LABELS = {
    "dẫn xuất từ": "derives",
    "đáp ứng": "satisfies",
    "chi tiết hoá": "refines",
    "chi tiết hóa": "refines",
    "kiểm chứng": "verifies",
    "derives from": "derives",
    "satisfies": "satisfies",
    "refines": "refines",
    "verifies": "verifies",
}
KIND = {
    "User_Requirement": ("UR", "User Requirement"),
    "System_Requirement": ("SR", "System Requirement"),
    "Architecture": ("AD", "Software Design"),
    "Software_Design": ("AD", "Software Spec"),
    "Software_Spec": ("AD", "Software Spec"),
    "Detail_Design": ("DD", "Software Detail Design"),
    "Unit_Test": ("UT", "Unit Test"),
    "Intergration_Test": ("IT", "Integration Test"),
    "Integration_Test": ("IT", "Integration Test"),
    "System_Test": ("ST", "System Test"),
    "Acceptance_Test": ("AT", "Acceptance Test"),
}


class GeneratorError(Exception):
    pass


def command(*argv: str) -> bytes:
    try:
        return subprocess.run(argv, check=True, capture_output=True).stdout
    except FileNotFoundError as error:
        raise GeneratorError(f"Thiếu công cụ: {argv[0]}") from error
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode("utf-8", "replace").strip()
        raise GeneratorError(f"Lệnh {argv[0]} lỗi: {detail}") from error


def pdfs_in(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise GeneratorError(f"Thư mục không tồn tại: {folder}")
    files = sorted((p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"), key=lambda p: str(p).casefold())
    if not files:
        raise GeneratorError(f"Không tìm thấy PDF trong: {folder}")
    return files


def title_for(path: Path) -> tuple[str, str]:
    stem = path.stem
    for pattern, result in KIND.items():
        if pattern.casefold() in stem.casefold():
            return result
    return "DOC", re.sub(r"[_-]+", " ", stem)


def pdf_info(path: Path) -> tuple[int, str]:
    info = command("pdfinfo", str(path)).decode("utf-8", "replace")
    match = re.search(r"^Pages:\s*(\d+)$", info, re.M)
    if not match or int(match.group(1)) < 1:
        raise GeneratorError(f"PDF không có trang hợp lệ: {path}")
    title = re.search(r"^Title:\s*(.*)$", info, re.M)
    return int(match.group(1)), title.group(1).strip() if title else ""


def page_texts(path: Path, pages: int) -> list[str]:
    text = command("pdftotext", "-layout", str(path), "-").decode("utf-8", "replace")
    # Tables in the reference layout wrap the public prefix itself (for
    # example ``UBOOT-`` on one line and ``UR-001`` on the next). Normalize
    # those boundaries before ID extraction.
    for _ in range(4):
        text = re.sub(r"(UBOOT(?:-[A-Z]+){0,3}-)\s*\n\s*", r"\1", text)
    # In narrow summary-table columns the prefix and suffix can occupy
    # adjacent rows while the first row also contains the other columns:
    # ``UBOOT-   <title>`` followed by ``UR-001   <statement>``. Reattach a
    # suffix line when a nearby preceding line carries the public prefix.
    page_chunks = text.split("\f")
    suffix = re.compile(r"^\s*((?:UR|SWS|AT|IT|SR|SDD|UT|ST)-(?:[A-Z]+-)?\d{3})\b")
    normalized_pages = []
    for page_text in page_chunks:
        lines = page_text.splitlines()
        for index, line in enumerate(lines):
            match = suffix.match(line)
            if not match:
                continue
            nearby = " ".join(lines[max(0, index - 3):index])
            if "UBOOT-" in nearby:
                lines[index] = line[:match.start(1)] + "UBOOT-" + match.group(1) + line[match.end(1):]
        normalized_pages.append("\n".join(lines))
    text = "\f".join(normalized_pages)
    # Long public IDs may be hyphenated at a PDF line boundary. Join only the
    # numeric suffix so extraction sees the same ID that appears in YAML.
    text = re.sub(r"(UBOOT-[A-Z]+-[A-Z]+-)\s+([^\n]*)\n\s*(\d{3})",
                  r"\1\3  \2", text)
    chunks = text.split("\f")
    if len(chunks) == pages + 1 and not chunks[-1].strip():
        chunks.pop()
    if len(chunks) != pages:
        raise GeneratorError(f"Số trang text không khớp PDF ({len(chunks)}/{pages}): {path}")
    return [chunk.strip() for chunk in chunks]


def page_images(path: Path, pages: int, max_size: int) -> list[str]:
    with tempfile.TemporaryDirectory(prefix="vmodel-html-pages-") as temp:
        prefix = Path(temp) / "page"
        command("pdftoppm", "-jpeg", "-jpegopt", "quality=72", "-scale-to", str(max_size), str(path), str(prefix))
        images = sorted(prefix.parent.glob("page-*.jpg"), key=lambda p: int(p.stem.split("-")[-1]))
        if len(images) != pages:
            raise GeneratorError(f"Số ảnh không khớp PDF ({len(images)}/{pages}): {path}")
        return [base64.b64encode(image.read_bytes()).decode("ascii") for image in images]


def extract_codes(texts: list[str], expected_prefix: str) -> tuple[list[dict], list[dict]]:
    definitions: dict[str, dict] = {}
    relations: set[tuple[str, str, str]] = set()
    active = None
    active_relation = None
    relation_text = ""
    for page, text in enumerate(texts, 1):
        active_relation = None
        relation_text = ""
        relation_column = 0
        title_item = None
        title_column = 0
        for line in text.splitlines():
            definition = DEFINITION.match(line)
            if definition:
                code, title = definition.groups()
                public_prefix = {"AD": "SWS", "DD": "SDD"}.get(expected_prefix, expected_prefix)
                if (expected_prefix == "DOC" or code.startswith(expected_prefix + "-") or
                        code.startswith("UBOOT-" + public_prefix + "-") or
                        f"_{expected_prefix}_" in code):
                    # Reference-style documents repeat an ID in a summary index
                    # and in its detailed record. Keep the later definition so
                    # the detailed title is canonical while relations remain
                    # collected from every occurrence.
                    candidate = title.strip()
                    current = definitions.get(code)
                    # Summary tables put the description and other columns on
                    # the same line as the ID. The detailed record has the
                    # canonical short title, so retain the shorter candidate.
                    selected = current is None or len(candidate) < len(current["title"])
                    if selected:
                        definitions[code] = {"id": code, "title": candidate, "page": page}
                        title_item = definitions[code]
                        title_column = definition.start(2)
                    else:
                        title_item = None
                    active = code
                else:
                    active = None
                    title_item = None
                active_relation = None
                relation_text = ""
                continue
            if title_item is not None:
                leading = len(line) - len(line.lstrip())
                if line.strip() and leading >= title_column - 2:
                    part = line.strip()
                    joiner = "" if title_item["title"].endswith("-") else " "
                    title_item["title"] += joiner + part
                    continue
                title_item = None
            relation = RELATION.match(line)
            if relation and active:
                active_relation = LABELS[relation.group(1).casefold()]
                relation_column = relation.end()
                relation_text = line[relation.end():].strip()
            elif active_relation and line.strip() and len(line) - len(line.lstrip()) >= relation_column - 4:
                relation_text += ("" if relation_text.endswith("-") else " ") + line.strip()
            else:
                active_relation = None
                relation_text = ""
                continue
            for target in CODE.findall(relation_text):
                if target != active:
                    relations.add((active, target, active_relation))
    return list(definitions.values()), [dict(source=a, target=b, kind=kind) for a, b, kind in sorted(relations)]


def document(path: Path, folder: Path, group: str, max_size: int) -> tuple[dict, dict, list[dict]]:
    pages, pdf_title = pdf_info(path)
    texts = page_texts(path, pages)
    symbol, short = title_for(path)
    definitions, relations = extract_codes(texts, symbol)
    doc_id = "doc-" + hashlib.sha256(f"{group}/{path.relative_to(folder)}".encode()).hexdigest()[:12]
    mentions = {code: page for page, text in enumerate(texts, 1) for code in CODE.findall(text)}
    toc = []
    for page, text in enumerate(texts, 1):
        for line in text.splitlines():
            match = re.match(r"^ {0,3}(\d+(?:\.\d+)*\.)\s+([A-ZÀ-Ỹ][^\n]{3,85})\s*$", line)
            if match:
                entry = [f"{match.group(1)} {match.group(2).strip()}", page]
                if entry not in toc:
                    toc.append(entry)
    meta = {
        "id": doc_id, "group": group, "symbol": symbol, "short": short,
        "title": pdf_title or short, "filename": path.name,
        "source": f"{group}/{path.relative_to(folder).as_posix()}", "pages": pages,
        "toc": toc[:60], "codes": definitions, "mentions": mentions,
    }
    payload = {"texts": texts, "images": page_images(path, pages, max_size), "pdf": base64.b64encode(path.read_bytes()).decode("ascii")}
    return meta, payload, relations


def safe_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def build(spec_dir: Path, test_dir: Path, output: Path, title: str, max_size: int,
          brand: str = "V-Model") -> tuple[int, int, int]:
    if spec_dir.resolve() == test_dir.resolve():
        raise GeneratorError("Hai thư mục spec và test phải khác nhau")
    if output.suffix.lower() != ".html" or output.resolve() == (ROOT / "shell.html").resolve():
        raise GeneratorError("Đầu ra phải là file .html khác shell.html")
    if max_size < 400 or max_size > 2500:
        raise GeneratorError("--max-size phải trong khoảng 400..2500")
    paths = [(p, spec_dir, "spec") for p in pdfs_in(spec_dir)] + [(p, test_dir, "test") for p in pdfs_in(test_dir)]
    metadata, payload, relations = [], {}, []
    for index, (path, folder, group) in enumerate(paths, 1):
        print(f"[{index}/{len(paths)}] {path}", file=sys.stderr)
        meta, content, links = document(path, folder, group, max_size)
        metadata.append(meta)
        payload[meta["id"]] = content
        relations.extend(links)
    defined = {entry["id"] for doc in metadata for entry in doc["codes"]}
    if len(defined) != sum(len(doc["codes"]) for doc in metadata):
        raise GeneratorError("ID định nghĩa bị trùng giữa các PDF")
    # Preserve unresolved targets for review, without treating them as verified coverage.
    css = STYLE.read_text(encoding="utf-8")
    shell = (ROOT / "shell.html").read_text(encoding="utf-8")
    script = (ROOT / "app.js").read_text(encoding="utf-8")
    tree_script = (ROOT / "trace_tree.js").read_text(encoding="utf-8")
    # Embed the trace workbook when it is next to the HTML output.  This keeps
    # the library offline while still giving reviewers a one-click workbook.
    xlsx_candidates = sorted((output.parent.parent / "xlsx").glob("*.xlsx"))
    xlsx_data = ""
    xlsx_name = "Traceability_Matrix.xlsx"
    if xlsx_candidates:
        xlsx_path = xlsx_candidates[-1]
        xlsx_data = base64.b64encode(xlsx_path.read_bytes()).decode("ascii")
        xlsx_name = xlsx_path.name
    replacements = {
        "@@TITLE@@": html.escape(title), "@@BRAND@@": html.escape(brand), "@@CSS@@": css,
        "@@META@@": safe_json(metadata), "@@PAYLOAD@@": safe_json(payload),
        "@@RELATIONS@@": safe_json(relations), "@@SCRIPT@@": script,
        "@@TREE_SCRIPT@@": tree_script,
        "@@XLSX_DATA@@": xlsx_data,
        "@@XLSX_NAME@@": html.escape(xlsx_name),
    }
    for marker, value in replacements.items():
        shell = shell.replace(marker, value)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output.parent, prefix=".html-", suffix=".tmp", delete=False) as temp:
        temp.write(shell)
        staged = Path(temp.name)
    staged.chmod(0o644)
    staged.replace(output)
    return len(metadata), sum(doc["pages"] for doc in metadata), sum(1 for rel in relations if rel["target"] not in defined)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec_dir", type=Path, help="Thư mục PDF specification")
    parser.add_argument("test_dir", type=Path, help="Thư mục PDF test case")
    parser.add_argument("-o", "--output", type=Path, default=ROOT.parent / "output/html/VModel_Library_V0.1.html")
    parser.add_argument("--title", default="V-Model | Thư viện Test & Spec")
    parser.add_argument("--brand", default="V-Model", help="Tên dự án hiển thị trong giao diện")
    parser.add_argument("--max-size", type=int, default=1100, help="Kích thước cạnh dài ảnh trang (pixel)")
    args = parser.parse_args(argv)
    try:
        docs, pages, missing = build(args.spec_dir, args.test_dir, args.output, args.title,
                                     args.max_size, args.brand)
    except (GeneratorError, OSError) as error:
        parser.exit(1, f"Lỗi: {error}\n")
    print(f"Đã sinh {args.output} ({docs} PDF, {pages} trang, {missing} liên kết chưa tìm thấy ID đích)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
