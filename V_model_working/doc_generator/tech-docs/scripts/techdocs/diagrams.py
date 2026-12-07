"""Diagram sources → PNG, cached by content hash.

All diagrams render at one DPI with one font and one style file, and the builder places them at
natural size, so text in every figure of every document has the same visual size.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import config as C

DPI = 200
PLANTUML_EXT = (".puml", ".plantuml", ".pu")
DOT_EXT = (".dot", ".gv")
IMAGE_EXT = (".png", ".jpg", ".jpeg")
SUPPORTED = PLANTUML_EXT + DOT_EXT + IMAGE_EXT
STYLE = C.ASSETS / "plantuml_style.iuml"
PREPROC = "pad-labels-2"          # bump when preprocess() changes, so cached renders are redone
NBSP2 = "\u00a0\u00a0"
# `A -> B : label`, `A -[#red]-> B: label`, `A <-- B : label`, `A ..> B : label`, `A --> B : event`
LINK_LABEL_RE = re.compile(r"^(\s*[^'\s].*?(?:-|\.)(?:\[[^\]]*\])?[-.]*(?:>|\*|o|\|)?\s*[^\s:]+\s*)(:)(.*\S)\s*$")


def preprocess(text: str) -> str:
    """Pad link labels with two no-break spaces each side: with right-angled connectors PlantUML
    puts a label flush against its line; the padding keeps it readable in every diagram."""
    out = []
    for ln in text.splitlines():
        m = LINK_LABEL_RE.match(ln)
        head = m.group(1) if m else ""
        if m and re.search(r"(?:-|\.)(?:\[[^\]]*\])?[-.]*>|<[-.]", head) \
                and not head.lstrip().lower().startswith(("note", "title", "legend", "skinparam")):
            label = m.group(3).strip()
            if not label.startswith("\u00a0"):
                # Pad the ends only: padding after a line break would indent the next line.
                label = NBSP2 + label + NBSP2
            ln = f"{head}: {label}"
        out.append(ln)
    return "\n".join(out) + "\n"


class DiagramError(Exception):
    pass


def resolve(cfg: C.Config, doc_path: Path, src: str) -> Path:
    for base in (cfg.path_of("diagrams"), doc_path.parent, cfg.root):
        p = (base / src).resolve()
        if p.is_file():
            return p
    return (cfg.path_of("diagrams") / src).resolve()


def _key(src: Path) -> str:
    h = hashlib.sha256(src.read_bytes())
    if src.suffix in PLANTUML_EXT:
        h.update(STYLE.read_bytes())
        h.update(PREPROC.encode())
    h.update(str(DPI).encode())
    return h.hexdigest()[:12]


def render(cfg: C.Config, src: Path) -> Path:
    ext = src.suffix.lower()
    if ext in IMAGE_EXT:
        return src
    if ext not in SUPPORTED:
        raise DiagramError(f"{src.name}: unsupported diagram type (use {', '.join(SUPPORTED)})")
    out_dir = cfg.path_of("build") / "diagrams"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{src.stem}-{_key(src)}.png"
    if out.is_file():
        return out
    if ext in PLANTUML_EXT:
        cmd = C.find_plantuml()
        if not cmd:
            raise DiagramError("PlantUML not found (java + ~/.local/opt/plantuml/plantuml.jar or TECHDOCS_PLANTUML)")
        env = dict(os.environ)
        if C.find_dot():
            env["GRAPHVIZ_DOT"] = C.find_dot()
        r = subprocess.run(cmd + ["-pipe", "-tpng", "-charset", "UTF-8", "-config", str(STYLE)],
                           input=preprocess(src.read_text(encoding="utf-8")).encode("utf-8"),
                           capture_output=True, env=env, timeout=180)
        if r.returncode != 0 or not r.stdout.startswith(b"\x89PNG"):
            raise DiagramError(f"{src.name}: PlantUML failed: {r.stderr.decode(errors='replace')[:400]}")
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(r.stdout)
        tmp.replace(out)
    else:
        dot = C.find_dot()
        if not dot:
            raise DiagramError("Graphviz `dot` not found")
        tmp = out.with_suffix(".tmp")
        r = subprocess.run([dot, "-Tpng", f"-Gdpi={DPI}", "-Gfontname=Arial", "-Nfontname=Arial",
                            "-Efontname=Arial", "-Nfontsize=11", "-Efontsize=10", str(src), "-o", str(tmp)],
                           capture_output=True, timeout=180)
        if r.returncode != 0:
            raise DiagramError(f"{src.name}: dot failed: {r.stderr.decode(errors='replace')[:400]}")
        tmp.replace(out)
    return out


def clean_cache(cfg: C.Config) -> None:
    shutil.rmtree(cfg.path_of("build") / "diagrams", ignore_errors=True)
