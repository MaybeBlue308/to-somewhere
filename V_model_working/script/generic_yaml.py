"""Create draft V-model YAML from a Markdown list without assuming trace links."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import unicodedata
import zipfile
from datetime import date
from pathlib import Path
from xml.etree import ElementTree

import yaml


STAGES = ("UR", "SR", "AD", "DD", "AT", "ST", "IT", "UT")
DOCS = {
    "UR": ("URS", "User-Requirements", "urs_user_requirements.yaml", "User Requirement", "User_Requirement"),
    "SR": ("SRS", "System-Requirements", "srs_system_requirements.yaml", "System Requirement", "System_Requirement"),
    "AD": ("SAD", "SW-Software-Spec", "sad_sw_architecture.yaml", "Software Spec", "Software_Design"),
    "DD": ("DDS", "SW-Software-Detailed-Design", "dds_sw_detailed_design.yaml", "Software Detail Design", "Detail_Design"),
    "AT": ("ATS", "Acceptance-Test-Specification", "ats_acceptance_test_specification.yaml", "Acceptance Test", "Acceptance_Test"),
    "ST": ("STS", "System-Test-Specification", "sts_system_test_specification.yaml", "System Test", "System_Test"),
    "IT": ("ITS", "Integration-Test-Specification", "its_integration_test_specification.yaml", "Integration Test", "Integration_Test"),
    "UT": ("UTS", "Unit-Test-Specification", "uts_unit_test_specification.yaml", "Unit Test", "Unit_Test"),
}
HEADING = re.compile(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$")
BULLET = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)(.+?)\s*$")
STAGE_TAG = re.compile(r"^\[(UR|SR|AD|DD|AT|ST|IT|UT)\]\s*", re.I)


def plain(value: str) -> str:
    value = unicodedata.normalize("NFD", value)
    return "".join(char for char in value if unicodedata.category(char) != "Mn").lower()


def stage_for_heading(label: str) -> str | None:
    value = plain(label).replace("_", " ").replace("-", " ")
    value = re.sub(r"^\s*\d+(?:\.\d+)*[.)]?\s*", "", value).strip()
    terms = {
        "UR": ("user requirement", "yeu cau nguoi dung", "nhu cau nguoi dung"),
        "SR": ("system requirement", "yeu cau he thong"),
        "AD": ("software spec", "software design", "architecture design", "software architecture", "sw architecture", "thiet ke phan mem", "kien truc"),
        "DD": ("software detail design", "detail design", "detailed design", "thiet ke chi tiet"),
        "AT": ("acceptance test", "kiem thu nghiem thu"),
        "ST": ("system test", "kiem thu he thong"),
        "IT": ("integration test", "kiem thu tich hop"),
        "UT": ("unit test", "kiem thu don vi"),
    }
    for stage, phrases in terms.items():
        if any(phrase in value for phrase in phrases):
            return stage
    if value in {"requirements", "requirement", "yeu cau"}:
        return "UR"
    if value in {"test cases", "testcase", "tests", "kiem thu"}:
        return "AT"
    return None


def parse_readme(path: Path) -> tuple[str, dict[str, list[str]], list[dict]]:
    title = path.parent.parent.name
    entries: dict[str, list[str]] = {stage: [] for stage in STAGES}
    assumptions = []
    stage = None
    stage_depth = 0
    fenced = False
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        heading = HEADING.match(line)
        if heading:
            if line.lstrip().startswith("# ") and title == path.parent.parent.name:
                title = heading.group(1).strip()
            depth = len(line.lstrip()) - len(line.lstrip().lstrip("#"))
            found = stage_for_heading(heading.group(1))
            if found:
                stage, stage_depth = found, depth
            elif depth <= stage_depth:
                stage, stage_depth = None, 0
            continue
        bullet = BULLET.match(line)
        if not bullet:
            continue
        wording = re.sub(r"\s+", " ", bullet.group(1)).strip()
        wording = re.sub(r"^\[[ xX]\]\s*", "", wording)
        tag = STAGE_TAG.match(wording)
        target = tag.group(1).upper() if tag else stage
        if tag:
            wording = wording[tag.end():].strip()
        if not wording:
            continue
        if target is None:
            target = "AT" if re.match(r"^(?:test|verify|kiem tra|kiểm tra|xac nhan|xác nhận)\b", wording, re.I) else "UR"
            assumptions.append({"line": line_number, "stage": target, "text": wording})
        entries[target].append(wording)
    if not any(entries.values()):
        raise ValueError(f"README has no list items: {path}")
    for stage, items in entries.items():
        if len(items) != len(set(items)):
            raise ValueError(f"Duplicate {stage} list item in {path}; clarify the repeated statement")
    return title, entries, assumptions


def assign_ids(workspace: Path, entries: dict[str, list[str]]) -> dict[str, list[tuple[str, str]]]:
    target = workspace / "yaml/id_map.json"
    old = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    current: dict[str, str] = dict(old)
    result = {}
    for stage, items in entries.items():
        used = {int(value[-3:]) for value in current.values() if value.startswith(stage + "-") and value[-3:].isdigit()}
        rows = []
        for wording in items:
            key = stage + ":" + hashlib.sha256(wording.casefold().encode()).hexdigest()
            if key not in current:
                number = max(used, default=0) + 1
                if number > 999:
                    raise ValueError(f"Too many {stage} items for three-digit IDs")
                current[key] = f"{stage}-{number:03}"
                used.add(number)
            rows.append((current[key], wording))
        result[stage] = rows
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def configure(workspace: Path, title: str) -> None:
    config_path = workspace / "input/docs.config.yaml"
    if not config_path.exists():
        code = re.sub(r"[^A-Z0-9]", "", plain(workspace.name).upper())[:8] or "PROJECT"
        prefixes = {stage: f"{index}.{code}" for index, stage in enumerate(STAGES[:4], 1)}
        prefixes.update({stage: f"T{index}.{code}" for index, stage in enumerate(STAGES[4:], 1)})
        stems = {doc_name: f"{prefixes[stage]}_EVT_SW_{suffix}" for stage, (_typ, doc_name, _file, _label, suffix) in DOCS.items()}
        config = {
            "language": "vi", "project": {"name": title, "product_code": code,
                                               "stage": "EVT", "subsystem": "SW", "classification": "Internal"},
            "paths": {"src": "../yaml", "diagrams": "../output/.techdocs/diagrams",
                      "out": "../output", "build": "../output/.techdocs/build"},
            "ids": {"pattern": r"^(?:UR|SR|AD|DD|AT|ST|IT|UT)-[0-9]{3}$", "example": "UR-001"},
            "output_names": stems,
            "output_subdirs": {"URS": "spec", "SRS": "spec", "SAD": "spec", "DDS": "spec",
                               "ATS": "test", "STS": "test", "ITS": "test", "UTS": "test"},
            "approvers": {"prepared": "", "reviewed": "", "approved": ""},
        }
        config_path.write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    diagram = workspace / "output/.techdocs/diagrams/placeholder.puml"
    diagram.parent.mkdir(parents=True, exist_ok=True)
    if not diagram.exists():
        diagram.write_text('@startuml\nrectangle "TBD: bổ sung sơ đồ thiết kế" as TBD\n@enduml\n', encoding="utf-8")


def title_text(value: str) -> str:
    value = value.rstrip(".").replace("/", " và ").replace("&", " và ")
    return re.sub(r"\s+", " ", value).strip()


def supplemental_documents(workspace: Path) -> list[dict]:
    """Extract optional source text for review without inventing requirement IDs or links."""
    results = []
    extract_dir = workspace / "output/.techdocs/input_extract"
    extract_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted((workspace / "input").iterdir()):
        suffix = path.suffix.lower()
        if suffix not in {".pdf", ".docx", ".txt", ".md"} or path.name == "README.md":
            continue
        if suffix == ".pdf":
            process = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                                     capture_output=True, text=True)
            if process.returncode:
                raise ValueError(f"Cannot extract PDF text: {path}: {process.stderr.strip()}")
            content = process.stdout
        elif suffix == ".docx":
            with zipfile.ZipFile(path) as package:
                root = ElementTree.fromstring(package.read("word/document.xml"))
            ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            content = "\n".join("".join(node.text or "" for node in para.iter(ns + "t"))
                                for para in root.iter(ns + "p"))
        else:
            content = path.read_text(encoding="utf-8")
        target = extract_dir / (path.name + ".txt")
        target.write_text(content, encoding="utf-8")
        results.append({"source": str(path.relative_to(workspace)),
                        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "extracted_text": str(target.relative_to(workspace)),
                        "characters": len(content),
                        "note": "Reference material; review extracted text against README and YAML."})
    return results


def sections(stage: str, items: list[dict], title: str) -> list[dict]:
    intro = [{"heading": "Giới thiệu", "role": "introduction",
              "body": [{"p": f"Bản dự thảo của {title}. Nội dung được nhập từ danh sách đầu vào; liên kết và tiêu chí còn thiếu cần review."}]}]
    ending = [{"heading": "Thuật ngữ", "role": "glossary", "body": [{"glossary": "auto"}]},
              {"heading": "Tài liệu tham chiếu", "role": "references", "body": [{"references": "auto"}]}]
    fig = lambda caption: [{"figure": {"src": "placeholder.puml", "caption": caption, "width": 12.0}}]
    if stage == "UR":
        body = [{"heading": "Bối cảnh sử dụng", "role": "context", "body": [{"p": "TBD: bổ sung bối cảnh người dùng."}]},
                {"heading": "Yêu cầu người dùng", "role": "requirements", "items": items},
                {"heading": "Ngoài phạm vi", "role": "out_of_scope", "body": [{"p": "TBD: xác nhận phạm vi với chủ thiết kế."}]}]
    elif stage == "SR":
        body = [{"heading": "Bối cảnh hệ thống", "role": "context", "body": fig("Sơ đồ bối cảnh cần bổ sung")},
                {"heading": "Yêu cầu hệ thống", "role": "requirements", "items": items}]
    elif stage == "AD":
        body = [{"heading": "Tổng quan", "role": "overview", "body": fig("Sơ đồ kiến trúc cần bổ sung")},
                {"heading": "Thành phần", "role": "components", "items": items},
                {"heading": "Giao diện", "role": "interfaces", "body": [{"p": "TBD: bổ sung các giao diện."}]},
                {"heading": "Dữ liệu", "role": "data", "body": [{"p": "TBD: bổ sung mô hình dữ liệu."}]},
                {"heading": "Hoạt động động", "role": "dynamic_behavior", "body": fig("Sơ đồ hoạt động cần bổ sung")},
                {"heading": "Phân bổ yêu cầu", "role": "allocation", "body": [{"p": "TBD: liên kết đến yêu cầu hệ thống cần review."}]}]
    elif stage == "DD":
        body = [{"heading": "Quy ước", "role": "conventions", "body": [{"p": "TBD: bổ sung quy ước thiết kế."}]},
                {"heading": "Thiết kế chi tiết", "role": "design", "items": items}]
    else:
        body = [{"heading": "Môi trường và bằng chứng", "role": "environment", "body": [{"p": "Chưa thực thi: cần xác định môi trường, test vector và bằng chứng."}]},
                {"heading": "Các test case", "role": "test_cases", "items": items},
                {"heading": "Đối chiếu yêu cầu", "role": "allocation", "body": [{"p": "TBD: liên kết test với spec cần review."}]}]
    return intro + body + ending


def generate(workspace: Path) -> dict:
    workspace = workspace.resolve()
    readme = workspace / "input/README.md"
    if not readme.is_file():
        raise ValueError(f"Missing input README: {readme}")
    title, entries, assumptions = parse_readme(readme)
    ids = assign_ids(workspace, entries)
    configure(workspace, title)
    source_documents = supplemental_documents(workspace)
    references = [{"id": "INPUT_README", "title": "README yêu cầu và test case", "version": "Draft",
                   "note": "input/README.md"}]
    for index, source in enumerate(source_documents, 1):
        path = Path(source["source"])
        references.append({"id": f"INPUT_{index:03}", "title": path.stem, "version": "TBD",
                           "note": source["source"]})
    for stage, rows in ids.items():
        doc_type, doc_name, filename, label, _suffix = DOCS[stage]
        items = []
        for item_id, wording in rows:
            item = {"id": item_id, "title": title_text(wording)}
            if stage in {"UR", "SR", "AD", "DD"}:
                item["text"] = wording
                item["acceptance"] = "TBD: bổ sung tiêu chí kiểm chứng cụ thể."
            else:
                item.update({"objective": wording, "env": "TBD: xác định môi trường kiểm thử.",
                             "precond": "Chưa thực thi: cần hoàn thiện điều kiện trước.",
                             "steps": ["TBD: chuẩn bị dữ liệu đầu vào.", "TBD: thực hiện test case.",
                                       "TBD: ghi log và đánh giá kết quả."],
                             "expected": "TBD: bổ sung kết quả mong đợi.",
                             "evidence_required": "TBD: bổ sung bằng chứng cần thu."})
            items.append(item)
        document = {"doc_type": doc_type, "doc_name": doc_name,
                    "title": f"{label} - {title}", "version": "V0.1", "status": "Draft",
                    "date": str(date.today()),
                    "approvals": {name: {"name": "", "date": ""} for name in ("prepared", "reviewed", "approved")},
                    "history": [{"version": "V0.1", "date": str(date.today()), "author": "TBD_OWNER",
                                 "change": "Tạo bản nháp từ danh sách README; cần review nội dung và trace"}],
                    "references": references, "sections": sections(stage, items, title)}
        target = workspace / "yaml" / filename
        target.write_text(yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    report = {"mode": "generic", "source": "input/README.md", "title": title,
              "readme_sha256": hashlib.sha256(readme.read_bytes()).hexdigest(),
              "counts": {stage: len(rows) for stage, rows in ids.items()},
              "assumed_stage": assumptions,
              "supplemental_documents": source_documents,
              "note": "No trace links were inferred. Review YAML and output/trace_gaps.json before approval."}
    target = workspace / "output/import_review.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report
