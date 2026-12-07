"""Project configuration (docs.config.yaml), tool discovery, and controlled-document naming.

Naming follows REPO-NAMING-STD V1.0 (SoC/ASIC repository naming convention):
    MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y
Vx.0 = approved, Vx.y (y > 0) = edited and not yet approved; V0.y = draft before first approval.
"""
from __future__ import annotations

import copy
import glob
import os
import re
import shutil
import subprocess
from pathlib import Path

import yaml

SKILL_DIR = Path(__file__).resolve().parents[2]          # <root>/scripts/techdocs/config.py
ASSETS = SKILL_DIR / "assets"
REFERENCES = SKILL_DIR / "references"
CONFIG_NAME = "docs.config.yaml"

STAGES = ("EVT", "DVT", "MP", "AS")
STATUSES = ("Draft", "In review", "Approved")
VERSION_RE = re.compile(r"^V(\d+)\.(\d+)$")
FORBIDDEN_NAME_WORDS = ("final", "latest", "new", "final2", "approved_final", "copy", "old")

DEFAULTS = {
    "language": "vi",
    "project": {
        "name": "",
        "product_code": "",       # MASANPHAM, <= 8, approved product code
        "stage": "EVT",           # GiaiDoan: EVT | DVT | MP | AS
        "subsystem": "",          # Module-Subsystem, <= 10, optional
        "ip_core": "",            # IPCore, <= 10, optional
        "organization_parent": "",  # cover line 1 (e.g. parent corporation), capitals
        "organization": "",         # cover line 2: issuing unit, capitals, bold
        "classification": "Internal",
        "footer_notice": "",        # optional line on every page (e.g. ownership notice)
        "logo": "",               # optional image shown on the cover
    },
    "paths": {"src": "docs/src", "diagrams": "docs/diagrams", "out": "docs/out", "build": "build/techdocs"},
    "template": "",               # optional company .docx/.dotx; default = skill assets/template.docx
    "glossary": [],               # project glossary files, merged over the skill base glossary
    "ids": {"pattern": "", "example": ""},
    "link_fields": ["derives", "satisfies", "refines", "implements", "verifies"],
    "item_fields": None,          # [[key, label], ...]; None = engine default for the language
    "code_roots": [],             # directories searched to confirm `identifiers` quoted in docs exist
    "output_names": {},           # optional per-document literal file stems (project convention)
    "output_subdirs": {},         # optional doc_type -> one output subdirectory
    "acronym_ok": [],             # project words in capitals that are not glossary terms (state names…)
    "approvers": {"prepared": "", "reviewed": "", "approved": ""},
    "chapter_page_break": False,
    "end_mark": False,            # "./." after the main content (QĐ 408/QĐ-VSI-TH Điều 12.2)
    "font": "",                   # body font; "" = Times New Roman (QĐ 408 Điều 6.6), "Roboto" for
                                  # customer-facing deliverables (brand fonts, Chỉ thị 7507/CT-CNVTQĐ)
}


class ConfigError(Exception):
    pass


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def find_config(start: Path) -> Path:
    for d in [start, *start.parents]:
        p = d / CONFIG_NAME
        if p.is_file():
            return p
    raise ConfigError(f"{CONFIG_NAME} not found from {start} upward; run `techdocs.py init` first")


class Config:
    def __init__(self, path: Path):
        self.path = path.resolve()
        self.root = self.path.parent
        with self.path.open(encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}
        self.data = _merge(DEFAULTS, raw)
        if self.data["language"] not in ("vi", "en"):
            raise ConfigError("language must be 'vi' or 'en'")

    def __getitem__(self, key):
        return self.data[key]

    @property
    def project(self) -> dict:
        return self.data["project"]

    def path_of(self, key: str) -> Path:
        return (self.root / self.data["paths"][key]).resolve()

    def output_path(self, meta: dict, suffix: str) -> Path:
        group = self.data.get("output_subdirs", {}).get(str(meta.get("doc_type", "")).upper(), "")
        if group and not re.fullmatch(r"[a-z][a-z0-9_]*", str(group)):
            raise ConfigError(f"invalid output_subdirs value {group!r}: use one lower_snake_case directory")
        return self.path_of("out") / group / f"{file_stem(self, meta)}.{suffix}"

    @property
    def template(self) -> Path:
        t = self.data.get("template")
        return (self.root / t).resolve() if t else ASSETS / "template.docx"

    @property
    def id_re(self):
        pat = self.data["ids"].get("pattern")
        return re.compile(rf"\b(?:{pat})\b") if pat else None

    def glossary_files(self) -> list[Path]:
        files = [REFERENCES / "glossary_base.yaml"]
        files += [(self.root / g).resolve() for g in self.data.get("glossary") or []]
        return files


# ---------------------------------------------------------------- naming (REPO-NAMING-STD)

def _field(meta: dict, cfg: Config, key: str) -> str:
    """Per-document override first (e.g. a DDS for one IP core), then the project default."""
    v = meta.get(key)
    return str(cfg.project.get(key, "") if v is None else v).strip()


def doc_number(cfg: Config, meta: dict) -> str:
    custom = cfg.data.get("output_names", {}).get(str(meta.get("doc_name", "")))
    if custom:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*", str(custom)):
            raise ConfigError(f"invalid output_names value {custom!r}: use ASCII letters, digits, underscores and dot-separated prefixes")
        return str(custom)
    parts = [_field(meta, cfg, "product_code"), _field(meta, cfg, "stage"),
             _field(meta, cfg, "subsystem"), _field(meta, cfg, "ip_core"), str(meta.get("doc_name", "")).strip()]
    return "_".join(p for p in parts if p)


def file_stem(cfg: Config, meta: dict) -> str:
    return f"{doc_number(cfg, meta)}_{meta.get('version', '')}"


def check_naming(cfg: Config, meta: dict) -> list[tuple[str, str]]:
    """(code, message) for every rule of REPO-NAMING-STD the document name breaks."""
    errs = []
    ascii_tok = re.compile(r"^[A-Za-z0-9-]+$")
    prod = _field(meta, cfg, "product_code")
    if not re.fullmatch(r"[A-Z0-9]{1,8}", prod):
        errs.append(("NAME-PRODUCT", f"product_code {prod!r}: approved product code, A-Z/0-9, at most 8 chars"))
    stage = _field(meta, cfg, "stage")
    if stage not in STAGES:
        errs.append(("NAME-STAGE", f"stage {stage!r} must be one of {', '.join(STAGES)}"))
    for key, lim in (("subsystem", 10), ("ip_core", 10)):
        v = _field(meta, cfg, key)
        if v and (len(v) > lim or not ascii_tok.match(v)):
            errs.append(("NAME-FIELD", f"{key} {v!r}: at most {lim} chars, ASCII letters/digits/'-' only"))
    name = str(meta.get("doc_name", ""))
    if not name or len(name) > 45 or not ascii_tok.match(name):
        errs.append(("NAME-DOC", f"doc_name {name!r}: 1-45 chars, words joined by '-', no spaces or accents "
                                 "(e.g. FW-Architecture, System-Requirements, DV-TestPlan)"))
    words = {w.lower() for w in name.split("-")}
    bad = sorted(words & set(FORBIDDEN_NAME_WORDS))
    if bad:
        errs.append(("NAME-WORD", f"doc_name uses {bad}; versions are managed by Vx.y, not by words"))
    ver = str(meta.get("version", ""))
    if not VERSION_RE.match(ver) or len(ver) > 4:
        errs.append(("NAME-VERSION", f"version {ver!r} must be Vx.y with at most 4 chars (V1.0, V1.1, V2.0)"))
    return errs


def version_parts(ver: str) -> tuple[int, int] | None:
    m = VERSION_RE.match(str(ver))
    return (int(m.group(1)), int(m.group(2))) if m else None


# ---------------------------------------------------------------- external tools

def _first(paths):
    for p in paths:
        if p and Path(p).is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


def find_soffice() -> str | None:
    home = Path.home()
    cands = [os.environ.get("TECHDOCS_SOFFICE"), shutil.which("soffice"), shutil.which("libreoffice")]
    cands += sorted(glob.glob(str(home / ".local/opt/libreoffice/opt/libreoffice*/program/soffice")), reverse=True)
    cands += sorted(glob.glob("/opt/libreoffice*/program/soffice"), reverse=True)
    return _first(cands)


def find_lo_python(soffice: str) -> str | None:
    """Find a Python with the UNO bridge, bundled or system-installed."""
    real = Path(os.path.realpath(soffice)).parent
    bundled = _first([real / "python", Path(soffice).parent / "python"])
    if bundled:
        return bundled
    system = shutil.which("python3")
    if system and subprocess.run([system, "-c", "import uno; from com.sun.star.beans import PropertyValue"],
                                 capture_output=True, timeout=10).returncode == 0:
        return system
    return None


def find_plantuml() -> list[str] | None:
    jar = os.environ.get("TECHDOCS_PLANTUML") or str(Path.home() / ".local/opt/plantuml/plantuml.jar")
    if Path(jar).is_file() and shutil.which("java"):
        return ["java", "-Djava.awt.headless=true", "-jar", jar]
    exe = shutil.which("plantuml")
    return [exe] if exe else None


def find_dot() -> str | None:
    return shutil.which("dot")
