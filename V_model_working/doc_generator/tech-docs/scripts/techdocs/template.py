"""Build assets/template.docx: page setup and every style the builder uses.

House style = VSI "Quy định về thể thức và kỹ thuật trình bày văn bản hành chính trong Trung tâm Bán dẫn
Viettel" (QĐ 408/QĐ-VSI-TH, 08/08/2026) applied to technical documents, plus the brand-font directive
(Chỉ thị 7507/CT-CNVTQĐ) for diagrams and customer deliverables (see references/company_style.md):
  A4 portrait; margins top/bottom 20 mm, left 30 mm, right 15 mm (Điều 6.5); Times New Roman,
  black (Điều 6.6); body 14 pt, justified, first line indented 1.27 cm, ≥ 6 pt between paragraphs,
  line spacing between single and 1.5 (Điều 12.2); page number Arabic, 14 pt, centred, 1 cm from
  the top edge, hidden on page 1 (Điều 6.9).

The template is generated, not hand-edited, so its look is reviewable in code and reproducible.
A company template can replace it (docs.config.yaml: template); missing styles are then added
with these definitions so the builder still works.
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Times New Roman"
MONO = "Courier New"                         # LibreOffice substitutes metric-compatible Liberation Mono
BLACK = RGBColor(0, 0, 0)                     # all text is black (Điều 6.6)
HEAD_FILL = "D9D9D9"                          # table header row
LABEL_FILL = "F2F2F2"                         # record-table label column
CODE_FILL = "F5F5F5"
NOTE_FILL = "F2F2F2"
WARN_FILL = "FBE9E7"

BODY_PT = 14                                  # Điều 12.2
TABLE_PT = 12
CODE_PT = 10.5
CAPTION_PT = 12
FIRST_LINE_CM = 1.27
LINE = 1.15                                   # between single and 1.5 lines

PAGE_W, MARGIN_L, MARGIN_R = 21.0, 3.0, 1.5
MARGIN_T, MARGIN_B = 2.0, 2.0
HEADER_FROM_TOP_CM = 1.0                      # page number 1 cm from the top edge
TEXT_WIDTH_CM = PAGE_W - MARGIN_L - MARGIN_R  # 16.5 cm


def set_font(style_or_run_rpr_owner, name: str = FONT) -> None:
    """Set ascii/hAnsi/cs fonts and drop theme fonts, which otherwise win over the name."""
    rpr = style_or_run_rpr_owner.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(a)) is not None:
            del rf.attrib[qn(a)]
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), name)


# OOXML is order-sensitive: Word rejects a pPr whose children are out of schema order.
PPR_AFTER_SHD = ("w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
                 "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
                 "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
                 "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment", "w:textboxTightWrap",
                 "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr", "w:pPrChange")


def _replace(parent, tag: str) -> None:
    for e in parent.findall(qn(tag)):
        parent.remove(e)


def shade_ppr(ppr, fill: str) -> None:
    _replace(ppr, "w:shd")
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.insert_element_before(shd, *PPR_AFTER_SHD)


def border_ppr(ppr, sides: dict) -> None:
    """sides: {"left": (size_eighths, color, space_pt), ...}"""
    _replace(ppr, "w:pBdr")
    bdr = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        if side in sides:
            sz, color, space = sides[side]
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(sz))
            e.set(qn("w:space"), str(space))
            e.set(qn("w:color"), color)
            bdr.append(e)
    ppr.insert_element_before(bdr, "w:shd", *PPR_AFTER_SHD)


def _style(doc, name: str, kind=WD_STYLE_TYPE.PARAGRAPH, base: str | None = "Normal"):
    try:
        st = doc.styles[name]
    except KeyError:
        st = doc.styles.add_style(name, kind)
        if base:
            st.base_style = doc.styles[base]
    return st


def _para(st, size=None, bold=None, italic=None, caps=None, before=None, after=None, keep_next=None,
          align=None, line=None, indent=None, first=None, font=FONT):
    set_font(st, font)
    st.font.color.rgb = BLACK
    if size is not None:
        st.font.size = Pt(size)
    if bold is not None:
        st.font.bold = bold
    if italic is not None:
        st.font.italic = italic
    if caps is not None:
        st.font.all_caps = caps
    pf = st.paragraph_format
    if before is not None:
        pf.space_before = Pt(before)
    if after is not None:
        pf.space_after = Pt(after)
    if keep_next is not None:
        pf.keep_with_next = keep_next
    if align is not None:
        pf.alignment = align
    if line is not None:
        pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        pf.line_spacing = line
    if indent is not None:
        pf.left_indent = Cm(indent)
    if first is not None:
        pf.first_line_indent = Cm(first)
    return st


def ensure_styles(doc, language: str = "vi") -> None:
    J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    normal = _para(doc.styles["Normal"], size=BODY_PT, before=0, after=6, line=LINE, align=J, first=FIRST_LINE_CM)
    rpr = normal.element.get_or_add_rPr()
    _replace(rpr, "w:lang")
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "vi-VN" if language == "vi" else "en-US")
    rpr.insert_element_before(lang, "w:eastAsianLayout", "w:specVanish", "w:oMath")

    # Numbered headings, all 14 pt like the body (Điều 12.5): level 1 in capitals.
    heads = {1: dict(bold=True, italic=False, caps=True, before=18, after=6),
             2: dict(bold=True, italic=False, caps=False, before=12, after=6),
             3: dict(bold=True, italic=True, caps=False, before=10, after=4),
             4: dict(bold=False, italic=True, caps=False, before=8, after=4)}
    for lvl, kw in heads.items():
        st = _para(_style(doc, f"Heading {lvl}"), size=BODY_PT, keep_next=True, align=L, first=0, indent=0,
                   line=LINE, **kw)
        st.paragraph_format.page_break_before = False
    _para(_style(doc, "Title"), size=18, bold=True, caps=True, before=0, after=8, align=C, first=0)
    title = doc.styles["Title"].element.get_or_add_pPr()
    _replace(title, "w:pBdr")
    _para(_style(doc, "Subtitle"), size=BODY_PT, bold=False, italic=False, before=0, after=24, align=C, first=0)
    _para(_style(doc, "Caption"), size=CAPTION_PT, bold=False, italic=True, before=4, after=10, align=C, first=0,
          line=1.0)
    _para(_style(doc, "Front Heading"), size=BODY_PT, bold=True, caps=True, before=0, after=12, keep_next=True,
          align=C, first=0)
    _para(_style(doc, "Cover Org"), size=13, bold=False, caps=True, before=0, after=0, align=C, first=0, line=1.0)
    _para(_style(doc, "Cover Unit"), size=13, bold=True, caps=True, before=0, after=0, align=C, first=0, line=1.0)
    # Empty paragraph whose bottom border is the line under the issuing unit (Điều 8.3); the builder sets its
    # indents so the line is half as long as the unit name.
    rule = _para(_style(doc, "Cover Rule"), size=2, before=0, after=40, align=C, first=0, line=1.0)
    border_ppr(rule.element.get_or_add_pPr(), {"bottom": (8, "000000", 1)})
    _para(_style(doc, "Cover Classification"), size=13, bold=True, caps=True, before=2, after=2, align=C,
          first=0, line=1.0)
    _para(_style(doc, "Table Text"), size=TABLE_PT, before=1, after=1, line=LINE, align=L, first=0)
    _para(_style(doc, "Table Head"), size=TABLE_PT, bold=True, before=1, after=1, line=LINE, keep_next=True,
          align=L, first=0)
    _para(_style(doc, "Figure"), before=6, after=0, keep_next=True, align=C, first=0)

    code = _para(_style(doc, "Code"), size=CODE_PT, before=0, after=0, line=1.0, align=L, first=0, indent=0.2,
                 font=MONO)
    cp = code.element.get_or_add_pPr()
    shade_ppr(cp, CODE_FILL)
    border_ppr(cp, {s: (4, "BFBFBF", 4) for s in ("top", "left", "bottom", "right")})

    for name, fill, color in (("Note", NOTE_FILL, "595959"), ("Warning Note", WARN_FILL, "C00000")):
        st = _para(_style(doc, name), size=BODY_PT, before=4, after=8, line=LINE, align=J, first=0, indent=0.3)
        pp = st.element.get_or_add_pPr()
        shade_ppr(pp, fill)
        border_ppr(pp, {"left": (18, color, 6)})

    for lvl in (1, 2, 3):
        st = _para(_style(doc, f"toc {lvl}"), size=13, bold=(lvl == 1), before=(4 if lvl == 1 else 0), after=0,
                   align=L, first=0, line=1.0)
        st.paragraph_format.left_indent = Cm(0.6 * (lvl - 1))
    # LibreOffice uses this style for both the list of figures and the list of tables.
    # Match TOC level 1's 4 pt before each entry so the lists have the same row spacing.
    _para(_style(doc, "table of figures"), size=13, before=4, after=0, align=L, first=0, line=1.0)
    _para(_style(doc, "List Bullet"), size=BODY_PT, before=0, after=3, align=J, first=None)
    _para(_style(doc, "Header Text"), size=10, before=0, after=0, align=L, first=0, line=1.0)
    _para(_style(doc, "Page Number"), size=BODY_PT, before=0, after=0, align=C, first=0, line=1.0)


def apply_font(doc, font: str) -> None:
    """Use another body font (e.g. a brand font for a customer deliverable); code keeps the monospace font."""
    for st in doc.styles:
        if st.type in (WD_STYLE_TYPE.PARAGRAPH, WD_STYLE_TYPE.CHARACTER) and st.name != "Code":
            set_font(st, font)


def page_setup(doc) -> None:
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21.0), Cm(29.7)
        s.left_margin, s.right_margin = Cm(MARGIN_L), Cm(MARGIN_R)
        s.top_margin, s.bottom_margin = Cm(MARGIN_T), Cm(MARGIN_B)
        s.header_distance, s.footer_distance = Cm(HEADER_FROM_TOP_CM), Cm(1.0)


def make(path: Path, language: str = "vi") -> Path:
    doc = Document()
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    page_setup(doc)
    ensure_styles(doc, language)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)
    return path
