"""YAML document → .docx. Layout decisions are made here once, for every document:

cover (identification) → document control (approvals, distribution, history) → TOC / lists of
figures and tables → numbered body. Header: title | document number + version. Footer:
classification | page X/Y. Figures at natural size with numbered captions below, tables with
numbered captions above and a repeated header row. The zip is written with fixed timestamps so the
same sources give byte-identical output.
"""
from __future__ import annotations

import copy
import datetime as dt
import io
import re
import zipfile

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.image.image import Image as DocxImage
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from . import config as C
from . import diagrams as D
from . import glossary as G
from . import model as M
from . import template as T
from .doctypes import DOC_TYPES
from .i18n import ITEM_FIELDS, LABELS, SCOPE_NAMES, VALUE_NAMES

# **bold**, *italic* (a single star pair around non-space ends), `code`, [[kind:id]] cross-references.
INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|(?<![\w*])\*(?=[^\s*])[^*\n]*?(?<=[^\s*])\*(?![\w*])|`[^`]+`|"
                       r"\[\[(?:fig|tab|sec|ref):[A-Za-z0-9_.-]+\]\])")
REQUIRED_STYLES = ("Normal", "Heading 1", "Heading 2", "Heading 3", "Heading 4", "Title", "Subtitle",
                   "Caption", "Front Heading", "Cover Org", "Cover Unit", "Cover Rule", "Cover Classification", "Page Number", "Table Text", "Table Head", "Figure", "Code",
                   "Note", "Warning Note", "toc 1", "toc 2", "toc 3", "table of figures", "List Bullet",
                   "Header Text")
RPR_AFTER_SHD = ("w:fitText", "w:vertAlign", "w:rtl", "w:cs", "w:em", "w:lang", "w:eastAsianLayout",
                 "w:specVanish", "w:oMath")
TCPR_AFTER_SHD = ("w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark")
MAX_FIG_W_CM = T.TEXT_WIDTH_CM - 0.5
MAX_FIG_H_CM = 20.0


def _shade_cell(cell, fill: str) -> None:
    tcpr = cell._element.get_or_add_tcPr()
    for e in tcpr.findall(qn("w:shd")):
        tcpr.remove(e)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.insert_element_before(shd, *TCPR_AFTER_SHD)


def _row_flags(row, header: bool = False) -> None:
    trpr = row._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trpr.append(cant)
    if header:
        trpr.append(OxmlElement("w:tblHeader"))


def _field(par, instr: str, cached: str = "") -> None:
    """Complex field with a cached result, so it reads correctly even before an update."""
    def run_with(el):
        r = OxmlElement("w:r")
        r.append(el)
        par._p.append(r)
        return r
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin"); run_with(b)
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; run_with(it)
    s = OxmlElement("w:fldChar"); s.set(qn("w:fldCharType"), "separate"); run_with(s)
    t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = cached; run_with(t)
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end"); run_with(e)


def normalize_zip(data: bytes) -> bytes:
    zin = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, zin.read(info.filename))
    return out.getvalue()


class Builder:
    def __init__(self, cfg: C.Config, doc: M.Doc, items: dict, terms: dict):
        self.cfg = cfg
        self.src = doc
        self.items = items                    # id -> (item dict, doc) across the whole project
        self.terms = terms
        self.lang = cfg["language"]
        self.L = LABELS[self.lang]
        self.meta = doc.meta
        # A document may define its own ID-detail table fields.  Fall back to
        # the workspace-wide defaults only for legacy/generic documents.
        fields = doc.meta.get("item_fields") or cfg["item_fields"]
        idx = 1 if self.lang == "vi" else 2
        self.item_fields = [tuple(f) for f in fields] if fields else [(f[0], f[idx]) for f in ITEM_FIELDS]
        self.d = Document(str(cfg.template))
        if cfg.data.get("font") and cfg.data["font"] != T.FONT:      # brand font for customer deliverables
            T.apply_font(self.d, cfg.data["font"])
        self.warnings: list[str] = []
        self.used_files: set = set()

    # ------------------------------------------------------------ inline text
    def resolve_ref(self, token: str) -> str:
        kind, rid = token[2:-2].split(":", 1)
        num = self.src.num
        if kind == "fig":
            return f"{self.L['figure']} {num.figures.get(rid, '?')}"
        if kind == "tab":
            return f"{self.L['table']} {num.tables.get(rid, '?')}"
        if kind == "sec":
            n = num.sec_ids.get(rid, "?")
            label = self.L["appendix"] if n in M.ROMAN else self.L["section"]
            return f"{label} {n}"
        return f"[{rid}]"

    def inline(self, par, text, size=None, bold=False, color=None):
        for part in INLINE_RE.split(str(text)):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                run = par.add_run(part[2:-2]); run.bold = True
            elif part.startswith("*") and part.endswith("*") and len(part) > 2 and INLINE_RE.fullmatch(part):
                run = par.add_run(part[1:-1]); run.italic = True; run.bold = bold or None
            elif part.startswith("`") and part.endswith("`"):
                # Justified text must not stretch or break inside code: NBSP + non-breaking hyphens.
                run = par.add_run("")
                for j, seg in enumerate(part[1:-1].replace(" ", "\u00a0").split("-")):
                    if j:
                        run._r.append(OxmlElement("w:noBreakHyphen"))
                    if seg:
                        t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = seg
                        run._r.append(t)
                T.set_font(run, T.MONO)
                rpr = run._element.get_or_add_rPr()
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "F0F0F0")
                rpr.insert_element_before(shd, *RPR_AFTER_SHD)
                run.font.size = Pt(size or T.BODY_PT)
                run.bold = bold or None
            elif part.startswith("[[") and part.endswith("]]"):
                run = par.add_run(self.resolve_ref(part)); run.bold = bold or None
            else:
                run = par.add_run(part); run.bold = bold or None
            if size and not part.startswith("`"):
                run.font.size = Pt(size)
            if color is not None:
                run.font.color.rgb = color

    @staticmethod
    def code_heavy(text) -> bool:
        """Code spans cannot stretch, so justifying a paragraph full of them opens wide gaps."""
        spans = re.findall(r"`([^`]+)`", str(text))
        return any(len(c) > 28 for c in spans) or sum(map(len, spans)) > 0.3 * max(len(str(text)), 1)

    def para(self, text="", style="Normal", **kw):
        p = self.d.add_paragraph(style=style)
        if text:
            self.inline(p, text, **kw)
            if style in ("Normal", "List Bullet", "Note", "Warning Note") and self.code_heavy(text):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        return p

    # ------------------------------------------------------------ tables
    def _auto_widths(self, cols, rows) -> list[float]:
        def vis(v):
            s = "\n".join(map(str, v)) if isinstance(v, list) else str(v)
            return max((len(x) for x in s.split("\n")), default=0)
        lens = [max([vis(c)] + [vis(r[i]) if i < len(r) else 0 for r in rows]) for i, c in enumerate(cols)]
        weights = [min(max(n, 4), 60) ** 0.8 for n in lens]
        total = sum(weights) or 1
        w = [max(1.6, T.TEXT_WIDTH_CM * x / total) for x in weights]
        scale = T.TEXT_WIDTH_CM / sum(w)
        return [round(x * scale, 2) for x in w]

    def _widths(self, table, widths):
        table.autofit = False
        grid = table._tbl.tblGrid
        for i, col in enumerate(grid.findall(qn("w:gridCol"))):
            if i < len(widths):
                col.set(qn("w:w"), str(int(widths[i] * 567)))
        for row in table.rows:
            for i, w in enumerate(widths):
                if i < len(row.cells):
                    row.cells[i].width = Cm(w)

    def cell(self, cell, value, head=False, size=T.TABLE_PT):
        cell.text = ""
        lines = value if isinstance(value, list) else str(value if value is not None else "").split("\n")
        style = "Table Head" if head else "Table Text"
        for j, line in enumerate(lines):
            p = cell.paragraphs[0] if j == 0 else cell.add_paragraph()
            p.style = self.d.styles[style]
            self.inline(p, line, size=size, bold=head)

    def caption(self, kind: str, number: int, text: str, above: bool):
        label = self.L["figure"] if kind == "fig" else self.L["table"]
        p = self.d.add_paragraph(style="Caption")
        r = p.add_run(f"{label} "); r.bold = True
        _field(p, f"SEQ {label} \\* ARABIC", str(number))
        for el in p._p.findall(qn("w:r")):
            rpr = el.find(qn("w:rPr"))
            if el.find(qn("w:t")) is not None and rpr is None:
                b = OxmlElement("w:rPr"); b.append(OxmlElement("w:b")); el.insert(0, b)
        r = p.add_run(": "); r.bold = True
        self.inline(p, text)
        if above:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
        return p

    def table(self, cols, rows, widths=None, caption=None, number=None, size=T.TABLE_PT):
        if caption and number:
            self.caption("tab", number, caption, above=True)
        t = self.d.add_table(rows=1, cols=len(cols))
        t.style = self.d.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, c in enumerate(cols):
            self.cell(t.rows[0].cells[i], c, head=True, size=size)
            _shade_cell(t.rows[0].cells[i], T.HEAD_FILL)
        _row_flags(t.rows[0], header=True)
        for r in rows:
            cells = t.add_row().cells
            for i in range(len(cols)):
                self.cell(cells[i], r[i] if i < len(r) else "", size=size)
            _row_flags(t.rows[-1])
        self._widths(t, widths or self._auto_widths(cols, rows))
        # Short tables move as one block; long ones never leave the header with a lone row.
        keep = len(t.rows) - 1 if len(rows) <= 25 else 3
        for r in t.rows[:keep]:
            for c in r.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    # ------------------------------------------------------------ front matter
    def ident_rows(self):
        I, p, m = self.L["ident"], self.cfg.project, self.meta
        rows = [(I["doc_number"], C.doc_number(self.cfg, m))]
        if m.get("company_code"):
            rows.append((I["company_code"], m["company_code"]))
        rows += [(I["version"], m.get("version", "")),
                (I["date"], str(m.get("date", ""))),
                (I["status"], self.L["status"].get(m.get("status"), m.get("status", ""))),
                (I["classification"], m.get("classification") or p.get("classification", "")),
                (I["product"], f"{m.get('product_code') or p.get('product_code', '')}"
                               + (f" — {p['name']}" if p.get("name") else "")),
                (I["stage"], m.get("stage") or p.get("stage", ""))]
        for key in ("subsystem", "ip_core"):
            v = m.get(key) if m.get(key) is not None else p.get(key)
            if v:
                rows.append((I[key], v))
        return rows

    def cover(self):
        p = self.cfg.project
        if p.get("logo"):
            logo = (self.cfg.root / p["logo"]).resolve()
            if logo.is_file():
                self.d.add_picture(str(logo), height=Cm(1.6))
        if p.get("organization_parent"):
            self.para(p["organization_parent"], style="Cover Org")
        unit = p.get("organization") or p.get("name", "")
        self.para(unit, style="Cover Unit")
        # Solid line under the issuing unit, half as long as its line (QĐ 408/QĐ-VSI-TH Điều 8.3). The width is
        # estimated from the text: 13 pt bold capitals in Times New Roman average about 0.31 cm per character.
        rule = self.d.add_paragraph(style="Cover Rule")
        half = min(T.TEXT_WIDTH_CM, 0.31 * len(unit)) / 2
        rule.paragraph_format.left_indent = rule.paragraph_format.right_indent = Cm((T.TEXT_WIDTH_CM - half) / 2)
        cls = self.meta.get("classification") or p.get("classification", "")
        if cls:   # scope mark in a single-line rectangle, capitals 13 pt bold (Điều 16.2c)
            box = self.d.add_table(rows=1, cols=1)
            box.style = self.d.styles["Table Grid"]
            box.alignment = WD_TABLE_ALIGNMENT.CENTER
            cp = box.rows[0].cells[0].paragraphs[0]
            cp.style = self.d.styles["Cover Classification"]
            cp.add_run(cls)
            self._widths(box, [min(T.TEXT_WIDTH_CM, 0.33 * len(cls) + 0.8)])
            self.d.add_paragraph().paragraph_format.space_after = Pt(36)
        self.para(self.meta.get("title", ""), style="Title")
        sub = self.meta.get("type_name") or DOC_TYPES.get(self.src.doc_type, DOC_TYPES["GENERIC"])["name"]
        if self.meta.get("subtitle"):
            sub = f"{sub} — {self.meta['subtitle']}"
        self.para(sub, style="Subtitle")
        t = self.d.add_table(rows=0, cols=2)
        t.style = self.d.styles["Table Grid"]
        for k, v in self.ident_rows():
            cells = t.add_row().cells
            self.cell(cells[0], k, head=True)
            _shade_cell(cells[0], T.LABEL_FILL)
            self.cell(cells[1], v)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self._widths(t, [4.5, T.TEXT_WIDTH_CM - 4.5])
        self.page_break()

    def doc_control(self):
        L = self.L
        self.para(L["doc_control"], style="Front Heading")
        self.para(L["approvals"], style="Table Head")
        appr = self.meta.get("approvals") or {}
        defaults = self.cfg["approvers"]
        rows = []
        for role in ("prepared", "reviewed", "approved"):
            r = appr.get(role) or {}
            rows.append([L["roles"][role], r.get("name") or defaults.get(role, ""), "", str(r.get("date", "") or "")])
        self.table([L["role"], L["name"], L["signature"], L["date"]], rows, widths=[4.0, 5.5, 4.0, 3.0])
        if self.meta.get("distribution"):
            self.para(L["distribution"], style="Table Head")
            self.table([L["recipient"], L["purpose"]],
                       [[d.get("recipient", ""), d.get("purpose", "")] for d in self.meta["distribution"]],
                       widths=[6.0, T.TEXT_WIDTH_CM - 6.0])
        self.para(L["history"], style="Table Head")
        self.table([L["version"], L["date"], L["author"], L["change"]],
                   [[h.get("version", ""), str(h.get("date", "")), h.get("author", ""), h.get("change", "")]
                    for h in self.meta.get("history") or []], widths=[2.0, 2.7, 3.5, T.TEXT_WIDTH_CM - 8.2])
        self.page_break()

    def contents(self):
        L = self.L
        self.para(L["toc"], style="Front Heading")
        p = self.d.add_paragraph()
        _field(p, 'TOC \\o "1-3" \\h \\z \\u', L["toc_hint"])
        if self.src.num.figures:
            self.para(L["lof"], style="Front Heading").paragraph_format.space_before = Pt(18)
            p = self.d.add_paragraph()
            _field(p, f'TOC \\h \\z \\c "{L["figure"]}"', L["toc_hint"])
        if self.src.num.tables:
            self.para(L["lot"], style="Front Heading").paragraph_format.space_before = Pt(18)
            p = self.d.add_paragraph()
            _field(p, f'TOC \\h \\z \\c "{L["table"]}"', L["toc_hint"])
        self.page_break()

    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def header_footer(self):
        """Page number centred in the top margin, 1 cm from the edge, hidden on page 1 (QĐ 408/QĐ-VSI-TH Điều 6.9).
        Footer: document number + version | classification, and the optional ownership notice."""
        s = self.d.sections[0]
        s.different_first_page_header_footer = True
        hp = s.header.paragraphs[0]
        hp.style = self.d.styles["Page Number"]
        _field(hp, "PAGE", "2")
        fp = s.footer.paragraphs[0]
        fp.style = self.d.styles["Header Text"]
        fp.paragraph_format.tab_stops.add_tab_stop(Cm(T.TEXT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT)
        fp.add_run(f"{C.doc_number(self.cfg, self.meta)}  {self.meta.get('version', '')}")
        fp.add_run("\t" + (self.meta.get("classification") or self.cfg.project.get("classification", "")))
        T.border_ppr(fp._p.get_or_add_pPr(), {"top": (4, "808080", 4)})
        notice = self.cfg.project.get("footer_notice")
        if notice:
            np_ = s.footer.add_paragraph(style="Header Text")
            np_.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = np_.add_run(notice); r.italic = True; r.font.size = Pt(9)

    # ------------------------------------------------------------ body blocks
    def value_lines(self, key, value):
        if key in self.cfg["link_fields"]:
            return [", ".join(map(str, value))] if value else ["—"]
        if key == "scope":   # a plain label ("Quy trình"), not "process (Process)"
            vals = value if isinstance(value, list) else [value]
            return [", ".join(SCOPE_NAMES[self.lang].get(v, str(v)) for v in vals)]
        names = VALUE_NAMES.get(key)
        if names:
            vals = value if isinstance(value, list) else [value]
            return [", ".join(f"{v} — {names.get(v, v)}" if key == "category" else
                              (f"{v} ({names[v]})" if v in names else str(v)) for v in vals)]
        if key == "steps" and isinstance(value, list):
            return [f"{i}. {s}" for i, s in enumerate(value, 1)]
        if isinstance(value, list):
            return [f"• {v}" for v in value]
        return str(value).rstrip("\n").split("\n")

    def item(self, it: dict):
        # ST cases carry long board procedures. A slightly smaller table font
        # keeps evidence rows with their cases on A4 without shrinking body text.
        item_size = 11 if self.src.doc_type == "STS" else T.TABLE_PT
        t = self.d.add_table(rows=1, cols=2)
        t.style = self.d.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        h = t.rows[0].cells
        self.cell(h[0], it.get("id", ""), head=True, size=item_size)
        self.cell(h[1], it.get("title", ""), head=True, size=item_size)
        for c in h:
            _shade_cell(c, T.HEAD_FILL)
        _row_flags(t.rows[0])
        for key, label in self.item_fields:
            v = it.get(key)
            if v in (None, "", []):
                continue
            cells = t.add_row().cells
            self.cell(cells[0], label, head=True, size=item_size)
            _shade_cell(cells[0], T.LABEL_FILL)
            self.cell(cells[1], self.value_lines(key, v), size=item_size)
            if self.src.doc_type == "STS":
                # Table Head style normally chains every label to the next
                # row, effectively preventing long ST cases from flowing.
                for p in cells[0].paragraphs:
                    p.paragraph_format.keep_with_next = False
            _row_flags(t.rows[-1])
        rows = t.rows
        # Long ST procedures need to flow across pages; chaining every row
        # can leave an evidence-only page before the next case starts.
        kept_rows = rows[:2] if self.src.doc_type == "STS" else rows[:-1]
        for r in kept_rows:
            for c in r.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
        self._widths(t, [4.6, T.TEXT_WIDTH_CM - 4.6])
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def figure(self, spec: dict, number: int):
        src = D.resolve(self.cfg, self.src.path, spec["src"])
        png = D.render(self.cfg, src)
        self.used_files.add(png)
        img = DocxImage.from_file(str(png))
        # Rendered diagrams share one DPI (uniform text size); a supplied image uses its own,
        # with 96 assumed when the file does not say (python-docx reports 72 then).
        dpi = D.DPI if png != src else (img.horz_dpi if img.horz_dpi and img.horz_dpi != 72 else 96)
        w = img.px_width / dpi * 2.54
        h = img.px_height / dpi * 2.54
        if spec.get("width"):
            k = float(spec["width"]) / w
            w, h = w * k, h * k
        k = min(1.0, MAX_FIG_W_CM / w, MAX_FIG_H_CM / h)
        if k < 0.8:
            self.warnings.append(f"figure {spec['src']} shrunk to {k:.0%} to fit the page: its text is smaller "
                                 "than body text — split it or lay it out top-to-bottom")
        p = self.d.add_paragraph(style="Figure")
        p.add_run().add_picture(str(png), width=Cm(w * k))
        self.caption("fig", number, spec.get("caption", ""), above=False)

    def code(self, c):
        text = c.get("text", "") if isinstance(c, dict) else str(c)
        lines = text.rstrip("\n").split("\n")
        for i, line in enumerate(lines):
            p = self.d.add_paragraph(style="Code")
            r = p.add_run(line if line else " ")
            for t in r._r.findall(qn("w:t")):
                t.set(qn("xml:space"), "preserve")
            # Short blocks stay whole; long ones may split but never leave 1-2 lines alone.
            if i < len(lines) - 1 and (len(lines) <= 15 or i < 2 or i >= len(lines) - 3):
                p.paragraph_format.keep_with_next = True
        self.d.add_paragraph().paragraph_format.space_after = Pt(2)

    def allocation(self, spec: dict, number: int):
        of, by, fld = spec["of"], spec["by"], spec["field"]
        rows = []
        for iid in sorted(self.items):
            it, _ = self.items[iid]
            if not self._kind_is(iid, of) or (not spec.get("all") and it.get("scope", "product") != "product"):
                continue
            linked, linkers = [], []
            for x, (o, _) in sorted(self.items.items()):
                refs = [M.split_ref(t) for t in o.get(fld) or []]
                if not self._kind_is(x, by) or not any(base == iid for base, _ in refs):
                    continue
                linkers.append(o.get(fld))
                pts = sorted(pt for base, pt in refs if base == iid and pt)
                whole = (iid, None) in refs
                linked.append(f"{x} ({', '.join(pts)})" if pts and not whole else x)
            cell = ", ".join(linked) if linked else self.L["unallocated"]
            missing = [p for p in M.points(it) if p not in M.covered_points(iid, it, linkers)]
            if linked and missing:      # an item cited point by point shows the points still uncovered
                cell += f"\n{self.L['points_unallocated']}: {', '.join(p + ')' for p in missing)}"
            rows.append([iid, it.get("title", ""), cell])
        cols = spec.get("cols") or [of, "Title" if self.lang == "en" else "Tên", by]
        self.table(cols, rows, widths=spec.get("widths") or [3.2, 7.5, T.TEXT_WIDTH_CM - 10.7],
                   caption=spec.get("caption"), number=number)

    @staticmethod
    def _kind_is(iid: str, kind: str) -> bool:
        # IDs are publicized before rendering: UR/SR/AT/ST/IT/UT become
        # UBOOT-<stage>-..., while AD/DD become UBOOT-SWS/SDD-....
        # Allocation blocks still pass the internal short kind, so recognize
        # both forms or the rendered trace tables become empty.
        public_kind = {"AD": "SWS", "DD": "SDD"}.get(kind, kind)
        return (
            f"_{kind}_" in iid
            or iid.startswith(f"{kind}_")
            or iid.startswith(f"{kind}-")
            or iid.startswith(f"UBOOT-{public_kind}-")
        )

    def glossary_table(self, number: int):
        texts = [t for _, t in M.corpus(self.src)]
        rows = {t.term: t.definition.get(self.lang) or t.definition.get("en", "")
                for t in G.used_terms(self.terms, texts)}
        for t in self.meta.get("terms") or []:
            rows[str(t["term"])] = t.get("definition", "")
        cap = "Thuật ngữ và viết tắt" if self.lang == "vi" else "Terms and abbreviations"
        self.table([self.L["term"], self.L["definition"]],
                   [[f"**{k}**", v] for k, v in sorted(rows.items(), key=lambda kv: kv[0].lower())],
                   widths=[4.0, T.TEXT_WIDTH_CM - 4.0], caption=cap, number=number)

    def references_table(self, number: int):
        refs = self.meta.get("references") or []
        cap = "Tài liệu tham chiếu" if self.lang == "vi" else "Referenced documents"
        cols = [self.L["ref_id"], self.L["ref_doc"], self.L["version"], self.L["ref_note"]]
        rows = [[f"[{r.get('id', '')}]", r.get("title", ""), r.get("version", ""), r.get("note", "")] for r in refs]
        self.table(cols, rows, widths=self.meta.get("references_widths") or self._auto_widths(cols, rows),
                   caption=cap, number=number)

    def block(self, b: dict, sec: dict):
        no = self.src.num.block_no.get(id(b), (None, None))[1]
        if "items" in b:
            for it in sec.get("items") or []:
                self.item(it)
        elif "p" in b:
            self.para(b["p"])
        elif "list" in b:
            for e in b["list"]:
                self.para(e, style="List Bullet")
        elif "steps" in b:
            for i, e in enumerate(b["steps"], 1):
                p = self.para(f"{i}.\t{e}")
                p.paragraph_format.left_indent = Cm(0.9)
                p.paragraph_format.first_line_indent = Cm(-0.6)
                p.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))
                p.paragraph_format.space_after = Pt(3)
        elif "note" in b or "warning" in b:
            key = "note" if "note" in b else "warning"
            p = self.d.add_paragraph(style="Note" if key == "note" else "Warning Note")
            r = p.add_run(f"{self.L[key]}: "); r.bold = True
            self.inline(p, b[key])
            if self.code_heavy(b[key]):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif "code" in b:
            self.code(b["code"])
        elif "table" in b:
            t = b["table"]
            self.table(t["cols"], t.get("rows") or [], widths=t.get("widths"), caption=t.get("caption"),
                       number=no, size=t.get("font_size", T.TABLE_PT))
        elif "figure" in b:
            self.figure(b["figure"], no)
        elif "allocation" in b:
            self.allocation(b["allocation"], no)
        elif "glossary" in b:
            self.glossary_table(no)
        elif "references" in b:
            self.references_table(no)
        elif "todo" in b:
            p = self.d.add_paragraph()
            r = p.add_run(f"[{self.L['todo']}] {b['todo']}")
            r.font.highlight_color = 7     # yellow
        elif "pagebreak" in b:
            self.page_break()

    def appendix_heading(self, s):
        """Phụ lục I on its own line, the title in capitals below, centred, new page (QĐ 408/QĐ-VSI-TH Điều 16.1)."""
        self.page_break()
        p = self.d.add_paragraph(style="Heading 1")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f"{self.L['appendix']} {s.number}")
        r.font.all_caps = False
        r.add_break()
        p.add_run(M.HEADING_NUM_RE.sub("", s.heading))

    def body(self):
        main = [s for s in self.src.num.sections if not s.appendix]
        last_main = main[-1].index if main else -1
        for s in self.src.num.sections:
            if s.role == "references" and not self.meta.get("references"):
                continue
            if s.appendix and s.level == 1:
                self.appendix_heading(s)
            else:
                if s.level == 1 and self.cfg["chapter_page_break"] and s.index > 0:
                    self.page_break()
                heading = M.HEADING_NUM_RE.sub("", s.heading)
                # The number is followed by a dot: "6.", "4.1.", "I.1." (QĐ 408/QĐ-VSI-TH Điều 12.5).
                self.d.add_paragraph(f"{s.number}. {heading}", style=f"Heading {min(s.level, 4)}")
            blocks = [b for b in M.section_blocks(s.raw) if isinstance(b, dict)]
            for i, b in enumerate(blocks):
                start = len(self.d.paragraphs)
                self.block(b, s.raw)
                # A lead-in sentence stays on the page of the table/figure/code/list it introduces.
                nxt = blocks[i + 1] if i + 1 < len(blocks) else {}
                if "p" in b and any(k in nxt for k in ("table", "figure", "code", "list", "steps", "allocation")):
                    for par in self.d.paragraphs[start:]:
                        par.paragraph_format.keep_with_next = True
            if s.index == last_main and self.cfg["end_mark"]:
                end = self.d.add_paragraph("./.")
                end.paragraph_format.first_line_indent = Cm(0)

    # ------------------------------------------------------------ assembly
    def adopt_missing_styles(self):
        have = {s.name for s in self.d.styles}
        missing = [n for n in REQUIRED_STYLES if n not in have]
        if missing:
            ref = Document(str(C.ASSETS / "template.docx"))
            for n in missing:
                self.d.styles.element.append(copy.deepcopy(ref.styles[n].element))

    def properties(self):
        cp = self.d.core_properties
        m = self.meta
        date = dt.datetime.combine(dt.date.fromisoformat(str(m["date"])), dt.time(0, 0))
        prepared = ((m.get("approvals") or {}).get("prepared") or {}).get("name") or self.cfg["approvers"].get("prepared", "")
        cp.title = m.get("title", "")
        cp.subject = m.get("type_name") or DOC_TYPES.get(self.src.doc_type, DOC_TYPES["GENERIC"])["name"]
        cp.author = prepared
        cp.last_modified_by = prepared
        cp.identifier = C.doc_number(self.cfg, m)
        cp.version = str(m.get("version", ""))
        cp.content_status = str(m.get("status", ""))
        cp.keywords = C.file_stem(self.cfg, m)
        cp.created = cp.modified = date
        cp.revision = 1
        cp.comments = "Generated by techdocs — edit the YAML source, not this file."
        settings = self.d.settings.element
        zoom = settings.find(qn("w:zoom"))
        if zoom is not None and zoom.get(qn("w:percent")) is None:
            zoom.set(qn("w:percent"), "100")
        if settings.find(qn("w:updateFields")) is None:
            # Word refreshes TOC/captions/page fields on open. Schema order: before these siblings.
            after = {"hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars", "rsids", "mathPr",
                     "attachedSchema", "themeFontLang", "clrSchemeMapping", "doNotIncludeSubdocsInStats",
                     "doNotAutoCompressPictures", "forceUpgrade", "captions", "readModeInkLockDown",
                     "smartTagType", "schemaLibrary", "shapeDefaults", "doNotEmbedSmartTags",
                     "decimalSymbol", "listSeparator"}
            uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true")
            nxt = next((c for c in settings if c.tag.split("}")[-1] in after), None)
            if nxt is None:
                settings.append(uf)
            else:
                nxt.addprevious(uf)

    def build(self) -> bytes:
        body = self.d.element.body
        for child in list(body):
            if child.tag != qn("w:sectPr"):
                body.remove(child)
        self.adopt_missing_styles()
        self.properties()
        self.header_footer()
        self.cover()
        self.doc_control()
        self.contents()
        self.body()
        buf = io.BytesIO()
        self.d.save(buf)
        return normalize_zip(buf.getvalue())
