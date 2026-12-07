"""Load a document source (YAML) and pre-compute everything the builder and the lint share:
section numbers and inherited roles, figure/table numbers, cross-reference targets, text corpus.

Source schema (see references/yaml_schema.md for the full description):
    meta keys at top level, `sections: [{heading, level?, id?, role?, items?, body?}]`
    blocks: p | list | steps | note | warning | code | table | figure | allocation
            | glossary: auto | references: auto | todo | items: here | pagebreak
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

BLOCK_KEYS = ("p", "list", "steps", "note", "warning", "code", "table", "figure", "allocation",
              "glossary", "references", "todo", "items", "pagebreak")
REF_RE = re.compile(r"\[\[(fig|tab|sec|ref):([A-Za-z0-9_.-]+)\]\]")
HEADING_NUM_RE = re.compile(r"^\s*\d+(\.\d+)*\.?\s+")


class SourceError(Exception):
    pass


@dataclass
class Section:
    index: int
    heading: str
    level: int
    number: str
    role: str | None            # explicit or inherited from the enclosing section
    raw: dict
    appendix: bool = False


@dataclass
class Numbering:
    sections: list[Section] = field(default_factory=list)
    figures: dict = field(default_factory=dict)    # id -> number
    tables: dict = field(default_factory=dict)     # id -> number
    sec_ids: dict = field(default_factory=dict)    # id -> section number
    block_no: dict = field(default_factory=dict)   # id(block) -> ("fig"|"tab", number)


@dataclass
class Doc:
    path: Path
    meta: dict
    sections: list[dict]
    num: Numbering

    @property
    def doc_type(self) -> str:
        return str(self.meta.get("doc_type", "GENERIC")).upper()


def load(path: Path) -> Doc:
    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}
    if not isinstance(raw, dict):
        raise SourceError(f"{path}: top level must be a mapping")
    sections = raw.get("sections") or []
    meta = {k: v for k, v in raw.items() if k != "sections"}
    return Doc(path, meta, sections, number(sections))


def section_blocks(sec: dict) -> list[dict]:
    """Body in render order. Items go where `- items: here` sits, else first (legacy layout)."""
    body = list(sec.get("body") or [])
    items = sec.get("items") or []
    if any(isinstance(b, dict) and "items" in b for b in body):
        return body
    return ([{"items": "here"}] if items else []) + body


ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV")


def number(sections: list[dict]) -> Numbering:
    """Body sections: 1, 1.1, 1.1.1. Appendices (`appendix: true` on a level-1 section) are
    numbered with Roman numerals — Phụ lục I, sub-sections I.1 (QĐ 408/QĐ-VSI-TH Điều 16.1)."""
    n = Numbering()
    counters = [0] * 7
    acount, acounters, in_app = 0, [0] * 7, False
    role_stack: list[tuple[int, str | None]] = []
    fig = tab = 0
    for i, sec in enumerate(sections):
        level = int(sec.get("level", 1))
        if level == 1:
            in_app = bool(sec.get("appendix"))
        if in_app:
            if level == 1:
                acount += 1
                acounters = [0] * 7
                num = ROMAN[min(acount, len(ROMAN)) - 1]
            else:
                acounters[level - 1] += 1
                for k in range(level, len(acounters)):
                    acounters[k] = 0
                num = ROMAN[min(acount, len(ROMAN)) - 1] + "." + ".".join(str(c) for c in acounters[1:level])
        else:
            counters[level - 1] += 1
            for k in range(level, len(counters)):
                counters[k] = 0
            num = ".".join(str(c) for c in counters[:level])
        while role_stack and role_stack[-1][0] >= level:
            role_stack.pop()
        role = sec.get("role") or (role_stack[-1][1] if role_stack else None)
        role_stack.append((level, role))
        n.sections.append(Section(i, str(sec.get("heading", "")), level, num, role, sec, in_app))
        if sec.get("id"):
            n.sec_ids[sec["id"]] = num
        for b in section_blocks(sec):
            if not isinstance(b, dict):
                continue
            if "figure" in b:
                fig += 1
                fid = (b["figure"] or {}).get("id") or f"_fig{fig}"
                n.figures[fid] = fig
                n.block_no[id(b)] = ("fig", fig)
            elif any(k in b for k in ("table", "allocation")) or b.get("glossary") or b.get("references"):
                tab += 1
                spec = b.get("table") or b.get("allocation") or {}
                tid = (spec.get("id") if isinstance(spec, dict) else None) or f"_tab{tab}"
                n.tables[tid] = tab
                n.block_no[id(b)] = ("tab", tab)
    return n


def iter_items(doc: Doc):
    for sec in doc.sections:
        for it in sec.get("items") or []:
            yield it


# A requirement may list its points as lines "a) …", "b) …" in `text`. A link field then names one point
# as `<ID>.<letter>` (`NPU_UR_0003.b`); a plain `<ID>` stands for the whole item, every point included.
POINT_LINE_RE = re.compile(r"^\s*([a-z])\)\s")
POINT_REF_RE = re.compile(r"^(.+)\.([a-z])$")


def split_ref(ref) -> tuple[str, str | None]:
    """'NPU_UR_0003.b' -> ('NPU_UR_0003', 'b'); a plain ID -> (ID, None)."""
    m = POINT_REF_RE.match(str(ref))
    return (m.group(1), m.group(2)) if m else (str(ref), None)


def points(item: dict) -> list[str]:
    """Letters of the points that start a line of the item's statement, in document order."""
    return [m.group(1) for line in str(item.get("text") or "").split("\n") if (m := POINT_LINE_RE.match(line))]


def covered_points(item_id: str, item: dict, linkers) -> set[str]:
    """Points of `item` named by any link in `linkers` (iterable of link-target lists); a plain link covers all."""
    pts, out = points(item), set()
    for targets in linkers:
        for t in targets or []:
            base, pt = split_ref(t)
            if base == item_id:
                out |= {pt} if pt else set(pts)
    return out


def corpus(doc: Doc):
    """(where, text) for every prose string a reader sees; code blocks are excluded on purpose."""
    def walk(where, v):
        if isinstance(v, str):
            yield where, v
        elif isinstance(v, list):
            for j, x in enumerate(v):
                yield from walk(f"{where}[{j}]", x)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k in ("id", "src", "widths", "of", "by", "field", "lang", "width"):
                    continue
                yield from walk(f"{where}.{k}", x)

    for key in ("title", "subtitle"):
        if doc.meta.get(key):
            yield key, str(doc.meta[key])
    for s in doc.num.sections:
        where = f"§{s.number} {s.heading[:40]}"
        yield where, s.heading
        for it in s.raw.get("items") or []:
            yield from walk(f"{where} {it.get('id', '?')}", {k: v for k, v in it.items() if k != "id"})
        for b in s.raw.get("body") or []:
            if isinstance(b, dict) and "code" not in b:
                yield from walk(where, b)


def code_blocks(doc: Doc):
    for s in doc.num.sections:
        for b in s.raw.get("body") or []:
            if isinstance(b, dict) and "code" in b:
                c = b["code"]
                yield f"§{s.number} {s.heading[:40]}", c.get("text", "") if isinstance(c, dict) else str(c)
