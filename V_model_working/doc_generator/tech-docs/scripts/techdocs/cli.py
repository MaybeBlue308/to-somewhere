"""Command line: techdocs.py <command> [...]. Run `techdocs.py -h` for the list."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import yaml

from . import VERSION
from . import config as C
from . import diagrams as D
from . import glossary as G
from . import lint as LINT
from . import model as M
from . import readme_import as RI
from . import render as R
from . import template as TPL
from .docx_build import Builder
from .doctypes import DOC_TYPES, ROLE_HINTS

ROLE_HEADINGS = {
    "introduction": ("Giới thiệu", "Introduction"),
    "context": ("Bối cảnh và ranh giới hệ thống", "Context and system boundary"),
    "requirements": ("Yêu cầu", "Requirements"),
    "out_of_scope": ("Ngoài phạm vi", "Out of scope"),
    "overview": ("Tổng quan kiến trúc", "Architecture overview"),
    "components": ("Thành phần", "Components"),
    "interfaces": ("Giao diện", "Interfaces"),
    "data": ("Dữ liệu", "Data"),
    "dynamic_behavior": ("Hành vi động", "Dynamic behavior"),
    "allocation": ("Phân bổ yêu cầu", "Requirement allocation"),
    "risks": ("Rủi ro và giả định", "Risks and assumptions"),
    "conventions": ("Quy ước", "Conventions"),
    "design": ("Thiết kế chi tiết", "Detailed design"),
    "environment": ("Môi trường", "Environment"),
    "test_cases": ("Test case", "Test cases"),
    "summary": ("Tóm tắt kết quả", "Summary"),
    "results": ("Kết quả chi tiết", "Results"),
    "issues": ("Vấn đề và mục mở", "Issues and open items"),
    "prerequisites": ("Điều kiện cần", "Prerequisites"),
    "procedures": ("Hướng dẫn thực hiện", "Procedures"),
    "troubleshooting": ("Xử lý sự cố", "Troubleshooting"),
    "contents": ("Nội dung phát hành", "Release contents"),
    "changes": ("Thay đổi", "Changes"),
    "known_issues": ("Vấn đề đã biết", "Known issues"),
    "glossary": ("Thuật ngữ và viết tắt", "Terms and abbreviations"),
    "references": ("Tài liệu tham chiếu", "References"),
}
STARTER_PUML = """@startuml
' Starter diagram for {doc} / {role}: replace with the real {what}.
title {title}
component "Component A" as A
component "Component B" as B
A --> B : interface
@enduml
"""


def load_cfg(args) -> C.Config:
    return C.Config(Path(args.config)) if args.config else C.Config(C.find_config(Path.cwd()))


def load_docs(cfg: C.Config) -> list[M.Doc]:
    src = cfg.path_of("src")
    if not src.is_dir():
        raise C.ConfigError(f"source dir {src} does not exist")
    return [M.load(p) for p in sorted(src.glob("*.yaml"))]


def select(docs: list[M.Doc], files: list[str]) -> list[M.Doc]:
    if not files:
        return docs
    want = {Path(f).resolve() for f in files}
    names = {Path(f).name for f in files}
    sel = [d for d in docs if d.path.resolve() in want or d.path.name in names]
    missing = names - {d.path.name for d in sel}
    if missing:
        raise C.ConfigError(f"not in the source dir: {', '.join(sorted(missing))}")
    return sel


def source_hash(cfg: C.Config, doc: M.Doc) -> str:
    h = hashlib.sha256(VERSION.encode())
    h.update(doc.path.read_bytes())
    h.update(cfg.path.read_bytes())
    for g in cfg.glossary_files():
        if g.is_file():
            h.update(g.read_bytes())
    for s in doc.num.sections:
        for b in s.raw.get("body") or []:
            if isinstance(b, dict) and "figure" in b:
                p = D.resolve(cfg, doc.path, (b["figure"] or {}).get("src", ""))
                if p.is_file():
                    h.update(p.read_bytes())
    return h.hexdigest()


def manifest_path(cfg: C.Config) -> Path:
    return cfg.path_of("out") / ".techdocs" / "manifest.json"


def read_manifest(cfg: C.Config) -> dict:
    p = manifest_path(cfg)
    return json.loads(p.read_text()) if p.is_file() else {}


def write_manifest(cfg: C.Config, data: dict) -> None:
    p = manifest_path(cfg)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


def run_lint(cfg, docs, targets, terms, quiet_warnings=False) -> int:
    linter = LINT.Linter(cfg, docs, terms)
    n_err = 0
    for d in targets:
        fs = linter.lint(d)
        errs = [f for f in fs if f.severity == "error"]
        warns = [f for f in fs if f.severity == "warning"]
        n_err += len(errs)
        print(f"== {d.path.name}: {len(errs)} error(s), {len(warns)} warning(s)")
        for f in errs + ([] if quiet_warnings else warns):
            print("  ", f)
    return n_err


# ---------------------------------------------------------------- commands

def cmd_lint(args):
    cfg = load_cfg(args)
    docs = load_docs(cfg)
    n = run_lint(cfg, docs, select(docs, args.files), G.load(cfg.glossary_files()), args.errors_only)
    return 1 if n else 0


def cmd_build(args):
    cfg = load_cfg(args)
    docs = load_docs(cfg)
    targets = select(docs, args.files)
    terms = G.load(cfg.glossary_files())
    if run_lint(cfg, docs, targets, terms, quiet_warnings=True):
        print("build stopped: fix the lint errors above (warnings: `techdocs.py lint`)")
        return 1
    items = {it["id"]: (it, d) for d in docs for it in M.iter_items(d) if it.get("id")}
    out_dir = cfg.path_of("out")
    out_dir.mkdir(parents=True, exist_ok=True)
    active_sources = {d.path.name for d in docs}
    man = {name: rec for name, rec in read_manifest(cfg).items() if name in active_sources}
    changed, rc, used = [], 0, set()
    for d in targets:
        out = cfg.output_path(d.meta, "docx")
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            builder = Builder(cfg, d, items, terms)
            data = builder.build()
            used |= builder.used_files
            for w in builder.warnings:
                print(f"WARN  {d.path.name}: {w}")
        except D.DiagramError as e:
            print(f"FAIL  {d.path.name}: {e}")
            rc = 1
            continue
        major, minor = C.version_parts(d.meta["version"])
        if out.exists() and out.read_bytes() != data and minor == 0 and major >= 1:
            print(f"FROZEN {out.name}: approved baseline exists with different content; it is never overwritten "
                  f"(REPO-NAMING-STD §31.12). Bump the version (V{major}.1) to revise.")
            rc = 1
            continue
        if out.exists() and out.read_bytes() == data:
            print(f"same  {out.name}")
        else:
            out.write_bytes(data)
            print(f"wrote {os.path.relpath(out, cfg.root)}")
            changed.append(out)
        man[d.path.name] = {"output": str(out.relative_to(out_dir)), "doc_number": C.doc_number(cfg, d.meta),
                            "version": d.meta["version"], "status": d.meta.get("status"),
                            "source_sha256": source_hash(cfg, d), "docx_sha256": hashlib.sha256(data).hexdigest(),
                            "engine": VERSION}
        pdf = out.with_suffix(".pdf")
        if pdf.exists() and pdf.stat().st_mtime >= out.stat().st_mtime:
            man[d.path.name]["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        older = sorted(p.name for p in out.parent.glob(f"{C.doc_number(cfg, d.meta)}_V*.docx") if p != out)
        if older:
            print(f"      superseded versions kept (not overwritten): {', '.join(older)}")
    write_manifest(cfg, man)
    if not args.files and rc == 0:          # full build: drop diagram renders nothing uses any more
        for png in (cfg.path_of("build") / "diagrams").glob("*.png"):
            if png not in used:
                png.unlink()
    pdf_targets = [cfg.output_path(d.meta, "docx") for d in targets]
    pdf_targets = [p for p in pdf_targets if p.exists() and (p in changed or not p.with_suffix(".pdf").exists())]
    if not args.no_pdf and pdf_targets:
        rc = max(rc, render_pdfs(cfg, pdf_targets))
    return rc


def render_pdfs(cfg, docx_files) -> int:
    groups = {}
    for path in docx_files:
        groups.setdefault(path.parent, []).append(path)
    try:
        pdfs = []
        for directory, files in groups.items():
            pdfs.extend(R.to_pdf(cfg, files, directory))
    except R.RenderError as e:
        print(f"PDF   skipped: {e}")
        return 1
    man = read_manifest(cfg)
    for pdf in pdfs:
        relative_docx = str(pdf.with_suffix(".docx").relative_to(cfg.path_of("out")))
        for rec in man.values():
            if rec.get("output") == relative_docx:
                rec["pdf_sha256"] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        print(f"pdf   {os.path.relpath(pdf, cfg.root)}")
        try:
            sheets = R.previews(cfg, pdf)
            print(f"      preview: {', '.join(os.path.relpath(s, cfg.root) for s in sheets)}")
        except R.RenderError as e:
            print(f"      preview skipped: {e}")
    write_manifest(cfg, man)
    return 0


def cmd_render(args):
    cfg = load_cfg(args)
    docs = select(load_docs(cfg), args.files)
    files = [cfg.output_path(d.meta, "docx") for d in docs]
    missing = [f.name for f in files if not f.exists()]
    if missing:
        print(f"not built yet: {', '.join(missing)} (run build)")
        return 1
    return render_pdfs(cfg, files)


def cmd_check(args):
    cfg = load_cfg(args)
    docs = load_docs(cfg)
    man = read_manifest(cfg)
    bad = 0
    for d in docs:
        out = cfg.output_path(d.meta, "docx")
        rec = man.get(d.path.name)
        if not out.exists():
            state = "MISSING (not built)"
        elif not rec or rec.get("output") != str(out.relative_to(cfg.path_of("out"))):
            state = "UNTRACKED (built outside techdocs?)"
        elif rec["source_sha256"] != source_hash(cfg, d):
            major, minor = C.version_parts(d.meta.get("version", "")) or (0, 1)
            state = (f"FROZEN-CHANGED (approved V{major}.0 edited: bump to V{major}.1)" if minor == 0 and major >= 1
                     else "STALE (sources changed since build)")
        elif hashlib.sha256(out.read_bytes()).hexdigest() != rec["docx_sha256"]:
            state = "MODIFIED (the .docx was edited by hand; edit the YAML instead)"
        else:
            pdf = out.with_suffix(".pdf")
            if not pdf.exists():
                state = "MISSING PDF"
            elif pdf.stat().st_mtime < out.stat().st_mtime:
                state = "STALE PDF"
            elif not rec.get("pdf_sha256"):
                state = "UNTRACKED PDF (run build or render)"
            elif hashlib.sha256(pdf.read_bytes()).hexdigest() != rec["pdf_sha256"]:
                state = "MODIFIED PDF"
            else:
                state = "OK"
        bad += not state.startswith("OK")
        print(f"{state:58} {out.relative_to(cfg.path_of('out'))}")
    return 1 if bad else 0


def cmd_types(args):
    for t, spec in DOC_TYPES.items():
        if args.type and t != args.type.upper():
            continue
        print(f"{t:8} {spec['name']}")
        for r in spec["roles"]:
            fig = "  [figure required]" if r in spec["figures"] else ""
            print(f"         - {r:18} {ROLE_HINTS.get(r, '')}{fig}")
    return 0


def cmd_new(args):
    cfg = load_cfg(args)
    t = args.type.upper()
    if t not in DOC_TYPES:
        raise C.ConfigError(f"unknown type {t}; one of {', '.join(DOC_TYPES)}")
    lang = 0 if cfg["language"] == "vi" else 1
    today = dt.date.today().isoformat()
    slug = args.name.lower().replace("-", "_")
    path = cfg.path_of("src") / f"{t.lower()}_{slug}.yaml"
    if path.exists():
        raise C.ConfigError(f"{path} exists")
    sections = []
    for role in DOC_TYPES[t]["roles"]:
        body = []
        if role == "glossary":
            body = [{"glossary": "auto"}]
        elif role == "references":
            body = [{"references": "auto"}]
        elif role == "allocation":
            links = {"SAD": "SR đến SD", "UTS": "DD đến UT", "ITS": "SD đến IT", "STS": "SR đến ST"}
            body = [{"todo": f"Bổ sung bảng truy vết {links.get(t, 'giữa các ID liên quan')}."}]
        else:
            heading = ROLE_HEADINGS[role][lang]
            body = [{"todo": f"Bổ sung nội dung {heading.lower()} từ nguồn đã kiểm chứng."}]
        if role in DOC_TYPES[t]["figures"]:
            puml = cfg.path_of("diagrams") / f"{slug}_{role}.puml"
            puml.parent.mkdir(parents=True, exist_ok=True)
            if not puml.exists():
                puml.write_text(STARTER_PUML.format(doc=args.name, role=role, what="diagram",
                                                    title=ROLE_HEADINGS[role][lang]), encoding="utf-8")
            body.append({"figure": {"id": f"{role}", "src": puml.name, "caption": ROLE_HEADINGS[role][lang]}})
        sections.append({"heading": ROLE_HEADINGS[role][lang], "role": role, "body": body})
    author = cfg["approvers"].get("prepared") or "TBD_OWNER"
    doc = {
        "doc_type": t, "doc_name": args.name, "title": args.title or args.name.replace("-", " "),
        "version": "V0.1", "status": "Draft", "date": today,
        "approvals": {"prepared": {"name": cfg["approvers"].get("prepared", ""), "date": ""},
                      "reviewed": {"name": "", "date": ""}, "approved": {"name": "", "date": ""}},
        "history": [{"version": "V0.1", "date": today, "author": author,
                     "change": "Initial draft" if lang else "Bản nháp đầu tiên"}],
        "references": [], "sections": sections,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
    print(f"created {os.path.relpath(path, cfg.root)}  →  {C.file_stem(cfg, doc)}.docx")
    return 0


def cmd_from_readme(args):
    cfg = load_cfg(args)
    readme = Path(args.readme).resolve()
    entries = RI.inventory(readme)
    catalog = cfg.data.get("readme_documents") or {}
    if not isinstance(catalog, dict):
        raise C.ConfigError("readme_documents must be a mapping in docs.config.yaml")
    existing = load_docs(cfg)
    planned = []
    targets = set()
    for key, skipped in entries:
        spec = catalog.get(key)
        if not isinstance(spec, dict):
            raise C.ConfigError(f"{key}: missing readme_documents mapping in {cfg.path}")
        if skipped:
            print(f"skip  {key} (README marks it as skipped)")
            continue
        if spec.get("skip"):
            raise C.ConfigError(f"{key}: README requests this document but readme_documents marks it skipped")
        kind, name = str(spec.get("doc_type", "")).upper(), str(spec.get("doc_name", ""))
        if kind not in DOC_TYPES or not name:
            raise C.ConfigError(f"{key}: doc_type and doc_name must identify a supported document")
        if (kind, name) in targets:
            raise C.ConfigError(f"{key}: two README entries map to {kind}/{name}")
        targets.add((kind, name))
        slug = name.lower().replace("-", "_")
        expected = cfg.path_of("src") / f"{kind.lower()}_{slug}.yaml"
        matching = [d for d in existing if d.doc_type == kind and d.meta.get("doc_name") == name]
        if len(matching) > 1:
            raise C.ConfigError(f"{key}: multiple YAML sources match {kind}/{name}")
        if not matching and expected.exists():
            raise C.ConfigError(f"{key}: {expected} exists with a different type or name")
        planned.append((key, kind, name, str(spec.get("title") or name.replace("-", " ")), matching))
    if not planned:
        raise C.ConfigError(f"{readme}: no active documents to generate")
    for key, kind, name, title, matching in planned:
        if matching:
            print(f"keep  {key}: {os.path.relpath(matching[0].path, cfg.root)}")
        else:
            cmd_new(argparse.Namespace(config=str(cfg.path), type=kind, name=name, title=title))
    if args.no_build:
        return 0
    return cmd_build(argparse.Namespace(config=str(cfg.path), files=[], no_pdf=False))


def cmd_init(args):
    root = Path(args.dir).resolve()
    p = root / C.CONFIG_NAME
    if p.exists():
        raise C.ConfigError(f"{p} exists")
    company_file = C.ASSETS / "company.yaml"
    company = yaml.safe_load(company_file.read_text(encoding="utf-8")) if company_file.is_file() else {}
    cfg = {
        "language": args.language,
        "project": {"name": args.project_name, "product_code": args.product, "stage": args.stage,
                    "subsystem": args.subsystem or "", "ip_core": args.ip_core or "",
                    "organization_parent": args.org_parent or company.get("organization_parent", ""),
                    "organization": args.org or company.get("organization", ""),
                    "classification": company.get("classification", "Internal"),
                    "footer_notice": args.footer_notice or company.get("footer_notice", ""), "logo": ""},
        "paths": {"src": f"{args.docs}/src", "diagrams": f"{args.docs}/diagrams", "out": f"{args.docs}/out",
                  "build": "build/techdocs"},
        "glossary": [f"{args.docs}/glossary.yaml"],
        "ids": {"pattern": args.id_pattern or "", "example": ""},
        "code_roots": [],
        "approvers": {"prepared": "", "reviewed": "", "approved": ""},
        "end_mark": bool(company.get("end_mark", False)),
    }
    for sub in ("src", "diagrams", "out"):
        (root / args.docs / sub).mkdir(parents=True, exist_ok=True)
    g = root / args.docs / "glossary.yaml"
    if not g.exists():
        g.write_text("# Project terms, merged over the skill base glossary. Keep the English term, define it\n"
                     "# in Vietnamese, list Vietnamese renderings to avoid. Example:\n"
                     "# - term: BIB\n#   definition_vi: \"Boot Info Block: khối tham số host ghi cho FW lúc khởi động.\"\n"
                     "#   definition_en: \"Boot Info Block.\"\n[]\n", encoding="utf-8")
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"created {p} (add build/techdocs/ to .gitignore)")
    return 0


def cmd_doctor(args):
    print(f"techdocs {VERSION} at {C.SKILL_DIR}")
    so = C.find_soffice()
    print(f"  LibreOffice : {so or 'NOT FOUND (no PDF/preview)'}")
    print(f"  LO python   : {C.find_lo_python(so) if so else '-'}")
    print(f"  PlantUML    : {' '.join(C.find_plantuml() or ['NOT FOUND'])}")
    print(f"  Graphviz dot: {C.find_dot() or 'NOT FOUND'}")
    print(f"  pdftoppm    : {shutil.which('pdftoppm') or 'NOT FOUND'}")
    print(f"  template    : {C.ASSETS / 'template.docx'}")
    return 0


def cmd_vendor(args):
    dest = Path(args.dest).resolve()
    if dest.exists() and any(dest.iterdir()) and not args.force:
        raise C.ConfigError(f"{dest} is not empty (use --force to refresh the vendored copy)")
    for sub in ("scripts", "assets", "references"):
        if (dest / sub).exists():
            shutil.rmtree(dest / sub)
        shutil.copytree(C.SKILL_DIR / sub, dest / sub, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (dest / "VERSION").write_text(f"techdocs {VERSION}\n")
    print(f"vendored techdocs {VERSION} into {dest}; run: python3 {dest / 'scripts' / 'techdocs.py'} build")
    return 0


def cmd_make_template(args):
    print(f"wrote {TPL.make(C.ASSETS / 'template.docx', args.language)}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="techdocs.py", description=__doc__)
    ap.add_argument("--config", help=f"path to {C.CONFIG_NAME} (default: search upward from cwd)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init", help="create docs.config.yaml + docs folders in a project")
    s.add_argument("--dir", default=".")
    s.add_argument("--product", required=True, help="MASANPHAM: approved product code (<= 8)")
    s.add_argument("--stage", default="EVT", choices=C.STAGES)
    s.add_argument("--subsystem")
    s.add_argument("--ip-core")
    s.add_argument("--project-name", default="")
    s.add_argument("--org", help="issuing unit (cover line 2)")
    s.add_argument("--org-parent", help="parent organisation (cover line 1)")
    s.add_argument("--footer-notice", help="line printed on every page, e.g. ownership notice")
    s.add_argument("--docs", default="docs", help="docs root folder (lower_snake_case)")
    s.add_argument("--language", default="vi", choices=("vi", "en"))
    s.add_argument("--id-pattern", help="regex for traceable item IDs")
    s.set_defaults(fn=cmd_init)
    s = sub.add_parser("new", help="scaffold a document source with every required section")
    s.add_argument("type")
    s.add_argument("--name", required=True, help="TenHoSo, e.g. FW-Architecture")
    s.add_argument("--title")
    s.set_defaults(fn=cmd_new)
    s = sub.add_parser("from-readme", help="create missing YAML from a README inventory, then build DOCX/PDF")
    s.add_argument("readme", help="README with SW_* document names; names map via readme_documents")
    s.add_argument("--no-build", action="store_true", help="only create missing YAML sources")
    s.set_defaults(fn=cmd_from_readme)
    s = sub.add_parser("types", help="list document types and their required section roles")
    s.add_argument("type", nargs="?")
    s.set_defaults(fn=cmd_types)
    s = sub.add_parser("lint", help="check sources against the format/naming/terminology rules")
    s.add_argument("files", nargs="*")
    s.add_argument("--errors-only", action="store_true")
    s.set_defaults(fn=cmd_lint)
    s = sub.add_parser("build", help="lint, render diagrams, write .docx (+ .pdf and previews)")
    s.add_argument("files", nargs="*")
    s.add_argument("--no-pdf", action="store_true")
    s.set_defaults(fn=cmd_build)
    s = sub.add_parser("render", help="PDF + preview sheets from already built .docx")
    s.add_argument("files", nargs="*")
    s.set_defaults(fn=cmd_render)
    s = sub.add_parser("check", help="report stale, missing or hand-edited outputs")
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("doctor", help="show engine version and external tools found")
    s.set_defaults(fn=cmd_doctor)
    s = sub.add_parser("vendor", help="copy the engine into a project (e.g. tools/techdocs)")
    s.add_argument("dest")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_vendor)
    s = sub.add_parser("make-template", help="regenerate assets/template.docx")
    s.add_argument("--language", default="vi", choices=("vi", "en"))
    s.set_defaults(fn=cmd_make_template)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except (C.ConfigError, M.SourceError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
