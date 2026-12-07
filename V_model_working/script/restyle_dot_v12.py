#!/usr/bin/env python3
"""Chuyển style các hình Graphviz (diagram/*.dot) sang STD-FLOWCHART-01 v1.2.

- 4 nền nhạt: xanh dương (baseline, dữ liệu), vàng (chưa tích hợp, TBD, RoT mục tiêu), xanh lá (thành công),
  cam (lỗi). Chữ trong khối in đậm, màu đậm đi cặp với nền.
- Mọi viền, đường nối, nhãn đường nối màu đen. Cluster không nền, viền đen, tên in đậm.
Dùng một lần cho bộ màu cũ; chạy lại trên file đã chuyển không đổi gì thêm.
Dùng: python3 script/restyle_dot_v12.py [--out DIR] diagram/s2_1.dot ...
"""
import argparse, re, sys
from pathlib import Path

BLUE, GREEN, ORANGE, YELLOW, WHITE = "#DAE8FC", "#D5E8D4", "#FFE6CC", "#FFF2CC", "#FFFFFF"
FONT_OF = {BLUE: "#1F4E79", GREEN: "#1E5631", ORANGE: "#A04000", YELLOW: "#7F6000", WHITE: "#000000"}
BLACK = "#000000"
FILL_MAP = {
    "#EAF1F8": BLUE, "#F2F5F8": BLUE, "#F4F7FB": BLUE, "#D9E2F3": BLUE, "#FBE9D0": BLUE, "#21436B": BLUE,
    "#A86A20": BLUE, "#FFF5E7": BLUE, "#FFF8EE": YELLOW, "#F5F7F9": YELLOW, "#FAFBFC": YELLOW, "#FFFBF5": YELLOW,
    "#E8F4EA": GREEN, "#40845B": GREEN, "#FFEFEC": ORANGE, "#FFF8E1": YELLOW,
    BLUE: BLUE, GREEN: GREEN, ORANGE: ORANGE, YELLOW: YELLOW, WHITE: WHITE, "WHITE": WHITE,
}
# Hình mà nền #FFF5E7 mang nghĩa RoT/secure boot mục tiêu (chưa tích hợp).
ROT_FILES = {"s3_1", "s3_7", "s3_9", "s4_5", "s4_8"}
OVERRIDE = {"s4_1": {"#F5F7F9": BLUE, "#FFEFEC": YELLOW}, "s3_3": {"#FFEFEC": YELLOW}}


def fmap(c, stem):
    c = c.upper()
    if stem in OVERRIDE and c in OVERRIDE[stem]:
        return OVERRIDE[stem][c]
    if c == "#FFF5E7" and stem in ROT_FILES:
        return YELLOW
    return FILL_MAP.get(c, BLUE)


def set_attr(body, key, val):
    """Đặt key=val trong danh sách thuộc tính (chuỗi không có [])."""
    pat = re.compile(rf'(?<![\w]){key}\s*=\s*("[^"]*"|[^,;\]\s]+)', re.I)
    if pat.search(body):
        return pat.sub(f'{key}="{val}"', body)
    return (body.rstrip() + (", " if body.strip() else "") + f'{key}="{val}"')


def get_attr(body, key):
    m = re.search(rf'(?<![\w]){key}\s*=\s*"?([^",;\]\s]+)"?', body, re.I)
    return m.group(1) if m else None


def restyle_html(html, stem, inherited):
    """Bảng HTML: nền theo bảng màu, viền đen, chữ đậm cùng tông."""
    tbl_bg = [inherited]

    def table(m):
        tag = m.group(0)
        bg = re.search(r'bgcolor="([^"]+)"', tag, re.I)
        nb = fmap(bg.group(1), stem) if bg else None
        if bg:
            tag = re.sub(r'bgcolor="[^"]+"', f'bgcolor="{nb}"', tag, flags=re.I)
        tag = re.sub(r'(?<![a-z])color="[^"]+"', f'color="{BLACK}"', tag, flags=re.I)
        tbl_bg.append(nb or tbl_bg[-1])
        return tag
    html = re.sub(r"<table\b[^>]*>", table, html, flags=re.I)

    def td(m):
        open_tag, content, close = m.group(1), m.group(2), m.group(3)
        bg = re.search(r'bgcolor="([^"]+)"', open_tag, re.I)
        nb = fmap(bg.group(1), stem) if bg else (tbl_bg[-1] or WHITE)
        if bg:
            open_tag = re.sub(r'bgcolor="[^"]+"', f'bgcolor="{nb}"', open_tag, flags=re.I)
        open_tag = re.sub(r'(?<![a-z])color="[^"]+"', f'color="{BLACK}"', open_tag, flags=re.I)
        if re.search(r'\balign="left"', open_tag, re.I) and not re.search(r"balign", open_tag, re.I):
            open_tag = open_tag[:-1] + (' BALIGN="LEFT">' if open_tag[1:3].isupper() else ' balign="left">')
        fc = FONT_OF[nb]
        if re.search(r"<table", content, re.I):
            return open_tag + content + close
        # Bỏ font/b cũ rồi bọc lại một lớp thống nhất.
        inner = re.sub(r"</?font[^>]*>", "", content, flags=re.I)
        inner = re.sub(r"</?b>", "", inner, flags=re.I)
        if inner.strip():
            inner = f'<font color="{fc}"><b>{inner}</b></font>'
        return f"{open_tag}{inner}{close}"
    html = re.sub(r"(<td\b[^>]*>)(.*?)(</td>)", td, html, flags=re.I | re.S)
    return html


def restyle(text, stem):
    out, i, n = [], 0, len(text)
    default_fill = [None]          # stack theo scope {}
    while i < n:
        ch = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i); j = n if j < 0 else j
            out.append(text[i:j]); i = j; continue
        if ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            out.append(text[i:j + 1]); i = j + 1; continue
        if ch == "{":
            default_fill.append(default_fill[-1]); out.append(ch); i += 1; continue
        if ch == "}":
            if len(default_fill) > 1:
                default_fill.pop()
            out.append(ch); i += 1; continue
        if ch == "[":
            # tìm ] khớp, bỏ qua chuỗi và nhãn HTML <...> lồng nhau
            j, depth = i + 1, 0
            while j < n:
                c = text[j]
                if c == '"' and depth == 0:
                    j += 1
                    while j < n and text[j] != '"':
                        j += 2 if text[j] == "\\" else 1
                elif c == "<":
                    depth += 1
                elif c == ">":
                    depth -= 1
                elif c == "]" and depth == 0:
                    break
                j += 1
            body = text[i + 1:j]
            stmt = text[text.rfind("\n", 0, i) + 1:i]
            kind = "edge" if ("->" in stmt or re.match(r"\s*edge\b", stmt)) else (
                "graph" if re.match(r"\s*graph\b", stmt) else "node")
            out.append("[" + restyle_list(body, kind, stmt, stem, default_fill) + "]")
            i = j + 1
            continue
        # câu lệnh thuộc tính của cluster: label=...; style=...; fillcolor=...;
        if text.startswith("fillcolor", i) or text.startswith("color", i) or text.startswith("fontcolor", i):
            line_end = text.find("\n", i)
            line = text[text.rfind("\n", 0, i) + 1:line_end]
            if "[" not in line and "->" not in line:
                seg = text[i:line_end]
                seg = re.sub(r'\bfillcolor\s*=\s*"[^"]*"', f'fillcolor="{WHITE}"', seg)
                seg = re.sub(r'(?<![a-z])color\s*=\s*"[^"]*"', f'color="{BLACK}"', seg)
                seg = re.sub(r'\bfontcolor\s*=\s*"[^"]*"', f'fontcolor="{BLACK}"', seg)
                if "fontname" not in line:
                    seg = seg.rstrip() + ' fontname="Arial Bold";'
                out.append(seg); i = line_end; continue
        out.append(ch); i += 1
    return "".join(out)


def restyle_list(body, kind, stmt, stem, default_fill):
    if kind == "graph":
        return body
    if kind == "edge":
        if re.search(r'(?<![\w])color\s*=', body, re.I) or re.match(r"\s*edge\b", stmt):
            body = set_attr(body, "color", BLACK)
        if re.search(r"fontcolor", body, re.I) or re.match(r"\s*edge\b", stmt):
            body = set_attr(body, "fontcolor", BLACK)
        return body
    # node hoặc node default
    is_default = bool(re.match(r"\s*node\b", stmt))
    fill = get_attr(body, "fillcolor")
    label_html = re.search(r"label\s*=\s*<", body)
    if fill:
        nf = fmap(fill, stem)
        body = set_attr(body, "fillcolor", nf)
        if is_default:
            default_fill[-1] = nf
    else:
        nf = default_fill[-1]
    if re.search(r'(?<![\w])color\s*=', body, re.I) or is_default:
        body = set_attr(body, "color", BLACK)
    if nf and (fill or re.search(r"fontcolor", body, re.I) or is_default):
        body = set_attr(body, "fontcolor", FONT_OF[nf])
    # Engine truyền -Nfontname=Arial, ghi đè node [...] mặc định; chỉ thuộc tính trên từng node được giữ.
    if not re.search(r"fontname", body, re.I) and not label_html and re.search(r"label\s*=", body):
        body = set_attr(body, "fontname", "Arial Bold")
    if label_html:
        s = label_html.end() - 1
        # nhãn HTML: từ < tới > khớp
        depth, j = 0, s
        while j < len(body):
            if body[j] == "<":
                depth += 1
            elif body[j] == ">":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        body = body[:s] + restyle_html(body[s:j + 1], stem, nf) + body[j + 1:]
    return body


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    for f in a.files:
        new = restyle(f.read_text(encoding="utf-8"), f.stem)
        dst = (a.out / f.name) if a.out else f
        dst.write_text(new, encoding="utf-8")
        print("OK", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
