#!/usr/bin/env python3
"""Tạo bản draw.io sửa được cho các hình trong diagram/.

- File .dot: Graphviz dàn trang với cùng font và cỡ chữ như engine (dot -Tjson). Script lấy vị trí node,
  cluster, điểm gãy của cạnh và vị trí nhãn, rồi ghi ra node và connector draw.io có nối source/target,
  nên kéo node trong draw.io thì cạnh đi theo. Nhãn HTML dạng bảng giữ nguyên thành bảng HTML.
- File .puml: chỉ hỗ trợ sequence diagram (participant, ->, -->, activate, deactivate, alt/else/end,
  note). Script tự dàn trang thành lifeline, activation bar, message, frame và note của draw.io.

Bản .drawio là bản để chỉnh tay; PNG trong tài liệu vẫn render từ .dot/.puml. Mặc định script không ghi
đè file .drawio đã có để không mất phần chỉnh tay; dùng --force để tạo lại.

Đặt tên file: hình có trong tài liệu là `<mã hình>_<caption>.drawio` (ví dụ
`s2_1_u_boot_trong_he_thong_sovra_theo_thiet_ke_secure_boot.drawio`), caption lấy từ yaml/*.yaml, viết
thường, bỏ dấu, nối bằng `_`. Hình chưa có trong tài liệu chỉ dùng tên hình (`bootflow.drawio`).

Dùng: python3 script/diagrams_to_drawio.py [--force] [s4_7.dot s3_8.puml ...]
"""
import argparse
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

VM = Path(__file__).resolve().parent.parent
DDIR = VM / "diagram"
ODIR = DDIR / "drawio"
DOT_FLAGS = ["-Gfontname=Arial", "-Nfontname=Arial", "-Efontname=Arial", "-Nfontsize=11", "-Efontsize=10"]
FONT = "Arial"
MARGIN = 20


# ----------------------------------------------------------------------------------------------
# draw.io document
# ----------------------------------------------------------------------------------------------
class Doc:
    def __init__(self):
        self.cells = []
        self.n = 1

    def nid(self, hint="c"):
        self.n += 1
        return f"{re.sub(r'[^A-Za-z0-9_]', '_', hint)}-{self.n}"

    def vertex(self, value, style, x, y, w, h, parent="1", cid=None, hint="v"):
        cid = cid or self.nid(hint)
        c = ET.Element("mxCell", id=cid, value=value, style=style, vertex="1", parent=parent)
        ET.SubElement(c, "mxGeometry", x=f"{x:.1f}", y=f"{y:.1f}", width=f"{w:.1f}", height=f"{h:.1f}",
                      **{"as": "geometry"})
        self.cells.append(c)
        return cid

    def edge(self, value, style, src=None, tgt=None, points=(), offset=None, spt=None, tpt=None,
             parent="1", hint="e"):
        cid = self.nid(hint)
        attrs = dict(id=cid, value=value, style=style, edge="1", parent=parent)
        if src:
            attrs["source"] = src
        if tgt:
            attrs["target"] = tgt
        c = ET.Element("mxCell", **attrs)
        g = ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})
        if spt:
            ET.SubElement(g, "mxPoint", x=f"{spt[0]:.1f}", y=f"{spt[1]:.1f}", **{"as": "sourcePoint"})
        if tpt:
            ET.SubElement(g, "mxPoint", x=f"{tpt[0]:.1f}", y=f"{tpt[1]:.1f}", **{"as": "targetPoint"})
        if points:
            arr = ET.SubElement(g, "Array", **{"as": "points"})
            for px, py in points:
                ET.SubElement(arr, "mxPoint", x=f"{px:.1f}", y=f"{py:.1f}")
        if offset:
            ET.SubElement(g, "mxPoint", x=f"{offset[0]:.1f}", y=f"{offset[1]:.1f}", **{"as": "offset"})
        self.cells.append(c)
        return cid

    def edge_label(self, edge_id, value, style, offset):
        cid = self.nid("lbl")
        c = ET.Element("mxCell", id=cid, value=value, style=style, vertex="1", connectable="0", parent=edge_id)
        g = ET.SubElement(c, "mxGeometry", x="0", y="0", relative="1", **{"as": "geometry"})
        ET.SubElement(g, "mxPoint", x=f"{offset[0]:.1f}", y=f"{offset[1]:.1f}", **{"as": "offset"})
        self.cells.append(c)

    def write(self, path, name, w, h):
        mf = ET.Element("mxfile", host="drawio", agent="V_model_working/script/diagrams_to_drawio.py")
        d = ET.SubElement(mf, "diagram", id=name, name=name)
        m = ET.SubElement(d, "mxGraphModel", dx="1200", dy="800", grid="1", gridSize="10", guides="1",
                          tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1",
                          pageWidth=str(int(math.ceil(w))), pageHeight=str(int(math.ceil(h))),
                          background="#FFFFFF", math="0", shadow="0")
        root = ET.SubElement(m, "root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        for c in self.cells:
            root.append(c)
        ET.indent(mf, space="  ")
        path.write_text(ET.tostring(mf, encoding="unicode") + "\n", encoding="utf-8")


def style(**kv):
    return "".join(f"{k}={v};" if v is not None else f"{k};" for k, v in kv.items())


def text_html(s):
    """Nhãn thường của Graphviz/PlantUML (\\n, \\l, \\r) sang HTML draw.io. Trả (html, align)."""
    align = "center"
    if re.search(r"\\l", s):
        align = "left"
    elif re.search(r"\\r", s):
        align = "right"
    parts = re.split(r"\\[nlr]", s)
    if parts and parts[-1] == "" and len(parts) > 1:
        parts = parts[:-1]
    return "<br>".join(html.escape(p) for p in parts), align


# ----------------------------------------------------------------------------------------------
# Graphviz HTML label -> HTML draw.io
# ----------------------------------------------------------------------------------------------
class GvHtml(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.tables = []          # stack attrs của table
        self.outer = None         # attrs của table ngoài cùng
        self.br_left = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "table":
            if self.outer is None:
                self.outer = a
                self.out.append('<table style="width:100%;height:100%;border-collapse:collapse;border:none;">')
            else:
                b = a.get("border", "1")
                col = a.get("color", "#000000")
                css = "border-collapse:collapse;"
                if b != "0":
                    css += f"border:{b}px solid {col};"
                if a.get("bgcolor"):
                    css += f"background-color:{a['bgcolor']};"
                self.out.append(f'<table style="{css}">')
            self.tables.append(a)
        elif tag == "tr":
            self.out.append("<tr>")
        elif tag == "td":
            t = self.tables[-1] if self.tables else {}
            pad = a.get("cellpadding", t.get("cellpadding", "2"))
            css = ["white-space:nowrap", f"padding:{pad}px", f"text-align:{a.get('align', 'center').lower()}",
                   f"vertical-align:{ {'top': 'top', 'bottom': 'bottom'}.get(a.get('valign', '').lower(), 'middle') }"]
            if a.get("bgcolor"):
                css.append(f"background-color:{a['bgcolor']}")
            if a.get("width"):
                css.append(f"width:{a['width']}px")
            border = a.get("border", t.get("cellborder", t.get("border", "1")))
            if border != "0":
                col = a.get("color", t.get("color", "#000000"))
                sides = a.get("sides", "ltrb").lower()
                for ch, side in (("l", "left"), ("t", "top"), ("r", "right"), ("b", "bottom")):
                    if ch in sides:
                        css.append(f"border-{side}:{border}px solid {col}")
            span = ""
            if a.get("colspan"):
                span += f' colspan="{a["colspan"]}"'
            if a.get("rowspan"):
                span += f' rowspan="{a["rowspan"]}"'
            self.out.append(f'<td{span} style="{";".join(css)};">')
        elif tag == "font":
            css = ""
            if a.get("point-size"):
                css = f' style="font-size:{a["point-size"]}px;"'
            col = f' color="{a["color"]}"' if a.get("color") else ""
            self.out.append(f"<font{col}{css}>")
        elif tag in ("b", "i", "u", "s", "sub", "sup"):
            self.out.append(f"<{tag}>")
        elif tag == "br":
            self.out.append("<br>")
        elif tag in ("hr", "vr", "img"):
            pass

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "table":
            self.tables.pop()
            self.out.append("</table>")
        elif tag in ("tr", "td", "font", "b", "i", "u", "s", "sub", "sup"):
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if data.strip() or (self.out and not self.out[-1].startswith("<t")):
            self.out.append(html.escape(data.replace("\n", " ")))


def is_html_label(s):
    return bool(re.match(r"\s*<\s*(table|font|b|i|u|br|sub|sup)\b", s, re.I))


def convert_html_label(s):
    p = GvHtml()
    p.feed(s)
    p.close()
    body = re.sub(r"\s{2,}", " ", "".join(p.out)).strip()
    return body, p.outer


# ----------------------------------------------------------------------------------------------
# DOT
# ----------------------------------------------------------------------------------------------
def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])


def simplify(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1e-9
    best, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * (pts[i][0] - a[0]) - dx * (pts[i][1] - a[1])) / ln
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [a, b]
    return simplify(pts[: idx + 1], tol)[:-1] + simplify(pts[idx:], tol)


def polyline_mid(path):
    segs = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]
    total = sum(segs)
    half = total / 2
    for i, s in enumerate(segs):
        if half <= s and s > 0:
            t = half / s
            return (path[i][0] + t * (path[i + 1][0] - path[i][0]), path[i][1] + t * (path[i + 1][1] - path[i][1]))
        half -= s
    return path[len(path) // 2]


def color(v, default):
    if not v:
        return default
    v = v.split(":")[0]
    return v if v.startswith("#") else v


def measure_tables(items):
    """Đo kích thước bảng HTML như draw.io hiển thị (Chrome headless). items: (html, fontsize, fontcolor, w, h).
    Trả [(w, h)]; nếu không có Chrome thì giữ kích thước Graphviz."""
    if not items:
        return []
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        return [(w, h) for *_, w, h in items]
    divs = "".join(
        f'<div class="m" style="position:absolute;left:0;top:0;width:{w}px;height:{h}px;font-family:{FONT};'
        f'font-size:{fs}px;line-height:1.2;color:{fc}">{body}</div>' for body, fs, fc, w, h in items)
    page = ('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0">' + divs +
            '<pre id="out"></pre><script>document.getElementById("out").textContent=JSON.stringify('
            '[...document.querySelectorAll(".m")].map(d=>{const t=d.firstElementChild;'
            'return [Math.max(d.offsetWidth,t.offsetWidth),Math.max(d.offsetHeight,t.offsetHeight)]}))</script>'
            '</body></html>')
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "m.html"
        f.write_text(page, encoding="utf-8")
        r = subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--dump-dom",
                            f.as_uri()], capture_output=True, text=True, timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', r.stdout, re.S)
    if not m:
        return [(w, h) for *_, w, h in items]
    return [(float(a) + 2, float(b) + 2) for a, b in json.loads(html.unescape(m.group(1)))]


def convert_dot(src: Path, dst: Path):
    r = subprocess.run(["dot", "-Tjson", *DOT_FLAGS, str(src)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)
    g = json.loads(r.stdout)
    x0, y0, x1, y1 = map(float, g["bb"].split(","))
    H = y1

    def T(p):
        return (p[0] - x0 + MARGIN, H - p[1] + MARGIN)

    ortho = g.get("splines", "") == "ortho"
    objs = g.get("objects", [])
    nsub = g.get("_subgraph_cnt", 0)
    doc = Doc()
    gid = {}      # gvid -> drawio id
    boxes = {}    # gvid -> (x, y, w, h)
    cluster_id = {}

    # Cluster: vẽ trước (nằm dưới), lớn trước nhỏ.
    clusters = [o for o in objs[:nsub] if o.get("name", "").startswith("cluster") and "bb" in o]
    def area(o):
        a, b, c, d = map(float, o["bb"].split(","))
        return (c - a) * (d - b)
    for o in sorted(clusters, key=area, reverse=True):
        a, b, c, d = map(float, o["bb"].split(","))
        st = set(s.strip() for s in o.get("style", "").split(","))
        lj = {"l": "left", "r": "right"}.get(o.get("labeljust", ""), "center")
        lab, _ = text_html(o.get("label", ""))
        s = style(rounded=1 if "rounded" in st else 0, absoluteArcSize=1, arcSize=20, whiteSpace="nowrap", html=1,
                  fillColor=color(o.get("fillcolor") or o.get("bgcolor"), "#FFFFFF") if "filled" in st else "none",
                  strokeColor=color(o.get("pencolor") or o.get("color"), "#000000"),
                  dashed=1 if "dashed" in st else 0, fontColor=color(o.get("fontcolor"), "#000000"),
                  fontFamily=FONT, fontSize=o.get("fontsize", "14"), verticalAlign="top", align=lj,
                  fontStyle=1 if "bold" in o.get("fontname", "").lower() else 0,
                  spacingLeft=8, spacingRight=8, spacingTop=2, container=0, collapsible=0)
        tl = T((a, d))
        cid = doc.vertex(lab, s, tl[0], tl[1], c - a, d - b, hint=o["name"])
        cluster_id[o["name"]] = cid

    # Node
    node_cells = []
    html_nodes = []
    helpers = {}
    for o in objs[nsub:]:
        gv = o["_gvid"]
        if "pos" not in o:
            continue
        cx, cy = map(float, o["pos"].split(","))
        w, h = float(o.get("width", 0.75)) * 72, float(o.get("height", 0.5)) * 72
        cx, cy = T((cx, cy))
        x, y = cx - w / 2, cy - h / 2
        boxes[gv] = (x, y, w, h)
        st = set(s.strip() for s in o.get("style", "").split(","))
        shape = o.get("shape", "ellipse")
        label = o.get("label", "\\N")
        label = label.replace("\\N", o["name"])
        fc = color(o.get("fontcolor"), "#000000")
        fs = o.get("fontsize", "11")
        pw = o.get("penwidth", "1")
        if "invis" in st or shape == "point" or (label == "" and float(o.get("width", 1)) < 0.05):
            helpers[gv] = (cx, cy, o["name"])
            boxes[gv] = (cx - 0.5, cy - 0.5, 1, 1)
            continue
        if is_html_label(label):
            body, outer = convert_html_label(label)
            outer = outer or {}
            ob = outer.get("border", "1")
            rounded = "rounded" in outer.get("style", "").lower()
            s = style(html=1, overflow="fill", whiteSpace="wrap", spacing=0, rounded=1 if rounded else 0,
                      absoluteArcSize=1, arcSize=16,
                      fillColor=outer.get("bgcolor") or "none",
                      strokeColor=(outer.get("color") or "#000000") if ob != "0" else "none",
                      strokeWidth=ob if ob != "0" else 1,
                      fontFamily=FONT, fontSize=fs, fontColor=fc, align="center", verticalAlign="middle")
            node_cells.append([gv, body, s, x, y, w, h, o["name"]])
            html_nodes.append((len(node_cells) - 1, body, fs, fc, w, h))
            continue
        lab, al = text_html(label)
        common = dict(html=1, whiteSpace="nowrap", fontFamily=FONT, fontSize=fs, fontColor=fc, align=al,
                      fontStyle=1 if "bold" in o.get("fontname", "").lower() else 0,
                      spacingLeft=4, spacingRight=4,
                      strokeColor=color(o.get("color"), "#000000"), strokeWidth=pw,
                      fillColor=color(o.get("fillcolor") or o.get("color"), "#D3D3D3") if "filled" in st else "none")
        if "dashed" in st:
            common["dashed"] = 1
        if "dotted" in st:
            common.update(dashed=1, dashPattern="1 2")
        if "bold" in st:
            common["strokeWidth"] = 2
        if shape in ("plain", "plaintext", "none"):
            s = "text;" + style(**{**common, "strokeColor": "none", "fillColor": "none"})
        elif shape == "diamond":
            s = "rhombus;" + style(**common)
        elif shape in ("ellipse", "oval", "circle", "doublecircle"):
            s = "ellipse;" + style(**common)
        elif shape == "note":
            s = "shape=note;size=10;" + style(**common)
        elif shape == "cylinder":
            s = "shape=cylinder3;boundedLbl=1;size=8;" + style(**common)
        else:
            s = style(rounded=1 if "rounded" in st else 0, absoluteArcSize=1, arcSize=20, **common)
        node_cells.append([gv, lab, s, x, y, w, h, o["name"]])

    # Bảng HTML: trình duyệt đo chữ hơi khác Graphviz, nên đo kích thước thật và nới node nếu cần.
    sizes = measure_tables([(body, fs, fc, w, h) for _, body, fs, fc, w, h in html_nodes])
    for (i, *_), (mw, mh) in zip(html_nodes, sizes):
        gv, body, s, x, y, w, h, name = node_cells[i]
        nw, nh = max(w, mw), max(h, mh)
        node_cells[i] = [gv, body, s, x - (nw - w) / 2, y - (nh - h) / 2, nw, nh, name]
        boxes[gv] = tuple(node_cells[i][3:7])

    for gv, lab, s, x, y, w, h, name in node_cells:
        gid[gv] = doc.nid(name)

    # Cạnh: gom thành bản ghi trước, rồi nối các cặp cạnh đi qua node phụ vô hình thành một connector.
    recs = []
    for e in g.get("edges", []):
        st = set(s.strip() for s in e.get("style", "").split(","))
        if "invis" in st or "pos" not in e:
            continue
        sp = e["pos"].split(";")[0]
        start = end = None
        pts = []
        for tok in sp.split():
            if tok.startswith("s,"):
                start = tuple(map(float, tok[2:].split(",")))
            elif tok.startswith("e,"):
                end = tuple(map(float, tok[2:].split(",")))
            else:
                pts.append(tuple(map(float, tok.split(","))))
        pts = [T(p) for p in pts]
        p_start = T(start) if start else pts[0]
        p_end = T(end) if end else pts[-1]
        tail, head = e["tail"], e["head"]
        scell, tcell = gid.get(tail), gid.get(head)
        tbox, hbox = boxes.get(tail), boxes.get(head)
        if e.get("lhead") in cluster_id:
            tcell = cluster_id[e["lhead"]]
            o = next(c for c in clusters if c["name"] == e["lhead"])
            a, b, c, d = map(float, o["bb"].split(","))
            hbox = (*T((a, d)), c - a, d - b)
        if e.get("ltail") in cluster_id:
            scell = cluster_id[e["ltail"]]
            o = next(c for c in clusters if c["name"] == e["ltail"])
            a, b, c, d = map(float, o["bb"].split(","))
            tbox = (*T((a, d)), c - a, d - b)
        if ortho:
            inner = []
            for q in pts:
                if not inner or math.dist(q, inner[-1]) > 0.5:
                    inner.append(q)
        else:
            inner = [pts[0]]
            for i in range(0, len(pts) - 3, 3):
                for k in range(1, 9):
                    inner.append(bezier(pts[i], pts[i + 1], pts[i + 2], pts[i + 3], k / 8))
        path = [p_start, *inner[1:-1], p_end]

        sty = dict(html=1, fontFamily=FONT, fontSize=e.get("fontsize", "10"),
                   fontColor=color(e.get("fontcolor"), "#000000"), strokeColor=color(e.get("color"), "#000000"),
                   strokeWidth=e.get("penwidth", "1"), labelBackgroundColor="none")
        if "dashed" in st:
            sty["dashed"] = 1
        if "dotted" in st:
            sty.update(dashed=1, dashPattern="1 3")
        dirn = e.get("dir", "forward")
        labels = []
        for key, pkey in (("label", "lp"), ("xlabel", "xlp"), ("headlabel", "head_lp"), ("taillabel", "tail_lp")):
            if e.get(key) and e.get(pkey):
                labels.append((text_html(e[key])[0], T(tuple(map(float, e[pkey].split(","))))))
        recs.append(dict(t=tail, h=head, tcell=scell, hcell=tcell, tbox=tbox, hbox=hbox, path=path,
                         sa=dirn in ("back", "both") and e.get("arrowtail", "normal") not in ("none", ""),
                         ea=dirn in ("forward", "both") and e.get("arrowhead", "normal") not in ("none", ""),
                         size=round(10 * float(e.get("arrowsize", "1")), 1), sty=sty, labels=labels))

    def rev(r):
        return dict(r, t=r["h"], h=r["t"], tcell=r["hcell"], hcell=r["tcell"], tbox=r["hbox"], hbox=r["tbox"],
                    path=r["path"][::-1], sa=r["ea"], ea=r["sa"])
    for hv in list(helpers):
        inc = [r for r in recs if hv in (r["t"], r["h"])]
        if len(inc) != 2 or any(r["t"] == r["h"] for r in inc):
            continue
        r1, r2 = inc
        r1 = r1 if r1["h"] == hv else rev(r1)
        r2 = r2 if r2["t"] == hv else rev(r2)
        base = r1 if r1["labels"] or not r2["labels"] else r2
        merged = dict(base, t=r1["t"], h=r2["h"], tcell=r1["tcell"], hcell=r2["hcell"], tbox=r1["tbox"],
                      hbox=r2["hbox"], path=r1["path"] + r2["path"][1:], sa=r1["sa"], ea=r2["ea"],
                      labels=r1["labels"] + r2["labels"])
        recs = [r for r in recs if hv not in (r["t"], r["h"])] + [merged]
        del helpers[hv]
    for hv, (cx, cy, name) in helpers.items():
        s = style(shape="waypoint", fillStyle="solid", size=1, pointerEvents=1, points="[]", fillColor="none",
                  strokeColor="none", resizable=0, rotatable=0, perimeter="centerPerimeter", snapToPoint=1)
        gid[hv] = doc.vertex("", s, cx - 0.5, cy - 0.5, 1, 1, hint=name)
        for r in recs:
            if r["t"] == hv:
                r["tcell"] = gid[hv]
            if r["h"] == hv:
                r["hcell"] = gid[hv]

    def rel(q, box):
        bx, by, bw, bh = box
        return (min(1, max(0, (q[0] - bx) / bw)) if bw > 1 else 0.5,
                min(1, max(0, (q[1] - by) / bh)) if bh > 1 else 0.5)

    # Cạnh vẽ trước node để node nằm trên.
    for r in recs:
        path = r["path"]
        way = simplify(path, 0.8 if ortho else 5.0)[1:-1]
        sty = dict(r["sty"])
        if ortho:
            sty.update(edgeStyle="orthogonalEdgeStyle", rounded=0)
        else:
            sty.update(rounded=0, curved=1 if way else 0)
        sty.update(endArrow="block" if r["ea"] else "none", endFill=1, endSize=r["size"],
                   startArrow="block" if r["sa"] else "none", startFill=1, startSize=r["size"])
        if r["tcell"] and r["tbox"] and r["tbox"][2] > 1:
            ex, ey = rel(path[0], r["tbox"])
            sty.update(exitX=round(ex, 3), exitY=round(ey, 3), exitDx=0, exitDy=0)
        if r["hcell"] and r["hbox"] and r["hbox"][2] > 1:
            nx, ny = rel(path[-1], r["hbox"])
            sty.update(entryX=round(nx, 3), entryY=round(ny, 3), entryDx=0, entryDy=0)
        mid = polyline_mid([path[0], *way, path[-1]])
        labels = [(v, (q[0] - mid[0], q[1] - mid[1])) for v, q in r["labels"]]
        value, off = labels[0] if labels else ("", None)
        eid = doc.edge(value, style(**sty), r["tcell"], r["hcell"], way, offset=off, hint=f"e_{r['t']}_{r['h']}")
        for v, o in labels[1:]:
            doc.edge_label(eid, v, style(edgeLabel=None, html=1, align="center", verticalAlign="middle",
                                         resizable=0, points="[]", fontFamily=FONT, fontSize=sty["fontSize"],
                                         fontColor=sty["fontColor"], labelBackgroundColor="none"), o)

    for gv, lab, s, x, y, w, h, name in node_cells:
        doc.vertex(lab, s, x, y, w, h, cid=gid[gv])

    doc.write(dst, src.stem, x1 - x0 + 2 * MARGIN, y1 + 2 * MARGIN)


# ----------------------------------------------------------------------------------------------
# PlantUML sequence
# ----------------------------------------------------------------------------------------------
try:
    from PIL import ImageFont
    _FONTS = {}

    def text_w(s, size, bold=False):
        key = (size, bold)
        if key not in _FONTS:
            name = "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"
            _FONTS[key] = ImageFont.truetype(f"/usr/share/fonts/truetype/liberation/{name}", size)
        return _FONTS[key].getlength(s)
except Exception:  # noqa: BLE001
    def text_w(s, size, bold=False):
        return len(s) * size * (0.6 if bold else 0.55)

# STD-FLOWCHART-01 v1.2: nền nhạt, chữ khối in đậm cùng tông đậm, viền và mũi tên đen.
P_FILL, P_STROKE, P_FONT = "#DAE8FC", "#000000", "#1F4E79"
ARROW = "#000000"
NOTE_FILL, NOTE_STROKE, NOTE_FONT = "#FFF2CC", "#000000", "#7F6000"
BAR_FILL, BAR_STROKE = "#DAE8FC", "#000000"
GROUP_STROKE, GROUP_FILL, GROUP_FONT = "#000000", "#DAE8FC", "#1F4E79"
MSG_FS, P_FS, NOTE_FS = 10, 11, 10
LH = 13          # chiều cao một dòng chữ 10 px


def lines_of(s):
    return [x for x in re.split(r"\\n", s.strip())] if s.strip() else []


def block_w(lines, size, bold=False):
    return max((text_w(l, size, bold) for l in lines), default=0)


def parse_puml(text):
    parts, alias, events = [], {}, []
    autonum = False
    it = iter(text.splitlines())
    for raw in it:
        ln = raw.strip()
        if not ln or ln.startswith("'") or ln.startswith("@") or ln.startswith("hide ") or ln.startswith("skinparam"):
            continue
        m = re.match(r'(participant|actor|database|entity|control|boundary|collections|queue)\s+"([^"]+)"\s+as\s+(\w+)', ln)
        if m:
            parts.append(m.group(3)); alias[m.group(3)] = m.group(2); continue
        m = re.match(r'(participant|actor|database|entity|control|boundary|collections|queue)\s+(\w+)(?:\s+as\s+"([^"]+)")?', ln)
        if m:
            parts.append(m.group(2)); alias[m.group(2)] = m.group(3) or m.group(2); continue
        if ln.startswith("autonumber"):
            autonum = True; continue
        m = re.match(r"(activate|deactivate)\s+(\w+)", ln)
        if m:
            events.append((m.group(1), m.group(2))); continue
        m = re.match(r"(alt|opt|loop|par|critical|break|group)\b\s*(.*)", ln)
        if m:
            events.append(("group", m.group(1), m.group(2))); continue
        m = re.match(r"else\b\s*(.*)", ln)
        if m:
            events.append(("else", m.group(1))); continue
        if ln == "end":
            events.append(("end",)); continue
        m = re.match(r"note\s+(left|right)\s+of\s+(\w+)\s*(?::\s*(.*))?$", ln)
        if m:
            body = m.group(3)
            if body is None:
                buf = []
                for r2 in it:
                    if r2.strip() == "end note":
                        break
                    buf.append(r2.strip())
                body = "\\n".join(buf)
            events.append(("note", m.group(1), [m.group(2)], body)); continue
        m = re.match(r"note\s+over\s+([\w\s,]+?)\s*(?::\s*(.*))?$", ln)
        if m:
            body = m.group(2)
            if body is None:
                buf = []
                for r2 in it:
                    if r2.strip() == "end note":
                        break
                    buf.append(r2.strip())
                body = "\\n".join(buf)
            events.append(("note", "over", [p.strip() for p in m.group(1).split(",")], body)); continue
        m = re.match(r"(\w+)\s*(<?-{1,2}>{1,2}|<-{1,2})\s*(\w+)\s*(?::\s*(.*))?$", ln)
        if m:
            a, arrow, b, lab = m.group(1), m.group(2), m.group(3), m.group(4) or ""
            if arrow.startswith("<"):
                a, b = b, a
            events.append(("msg", a, b, "--" in arrow, ">>" in arrow, lab))
            for p in (a, b):
                if p not in alias:
                    parts.append(p); alias[p] = p
            continue
        m = re.match(r"==\s*(.*?)\s*==", ln)
        if m:
            events.append(("divider", m.group(1))); continue
        print(f"  bỏ qua dòng PlantUML không hỗ trợ: {ln}", file=sys.stderr)
    return parts, alias, events, autonum


def convert_puml(src: Path, dst: Path):
    text = src.read_text(encoding="utf-8")
    if "@startuml" not in text:
        raise RuntimeError("không phải PlantUML")
    parts, alias, events, autonum = parse_puml(text)
    idx = {p: i for i, p in enumerate(parts)}
    n = len(parts)
    plines = {p: lines_of(alias[p]) for p in parts}
    pw = {p: max(80, block_w(plines[p], P_FS, True) + 24) for p in parts}
    head_h = max(len(v) for v in plines.values()) * 14 + 16

    # Đánh số message
    num = 0
    labels = []
    for ev in events:
        if ev[0] == "msg":
            num += 1
            labels.append(num)

    def msg_lines(ev, k):
        ls = lines_of(ev[5])
        if autonum:
            ls = [f"{k}  " + (ls[0] if ls else "")] + ls[1:]
        return ls

    # Khoảng cách cột
    need = {}
    def req(i, j, d):
        if i > j:
            i, j = j, i
        need[(i, j)] = max(need.get((i, j), 0), d)
    for i in range(n - 1):
        req(i, i + 1, (pw[parts[i]] + pw[parts[i + 1]]) / 2 + 24)
    right_extra = 0
    k = 0
    for ev in events:
        if ev[0] == "msg":
            k += 1
            w = block_w(msg_lines(ev, k), MSG_FS) + 30
            a, b = idx[ev[1]], idx[ev[2]]
            if a == b:
                if a < n - 1:
                    req(a, a + 1, max(w, 45) + 10)
                else:
                    right_extra = max(right_extra, max(w, 45))
            else:
                req(a, b, w)
        elif ev[0] == "note":
            w = block_w(lines_of(ev[3]), NOTE_FS) + 24
            if ev[1] == "right":
                a = idx[ev[2][0]]
                if a < n - 1:
                    req(a, a + 1, w + 30)
                else:
                    right_extra = max(right_extra, w + 30)
            elif ev[1] == "left":
                a = idx[ev[2][0]]
                if a > 0:
                    req(a - 1, a, w + 30)
    cx = [0.0] * n
    cx[0] = MARGIN + 20 + max(pw[parts[0]] / 2, max((block_w(lines_of(ev[3]), NOTE_FS) + 54 for ev in events
                                                    if ev[0] == "note" and ev[1] == "left" and idx[ev[2][0]] == 0), default=0))
    for j in range(1, n):
        cx[j] = max(cx[i] + d for (i, jj), d in need.items() if jj == j)
    X = {p: cx[idx[p]] for p in parts}

    # Dàn dọc
    top = MARGIN
    y = top + head_h + 24
    items = []          # (kind, data)
    act = {p: [] for p in parts}    # stack thời điểm bắt đầu activation
    bars = []           # (p, y0, y1, depth)
    last_y = {p: None for p in parts}
    groups = []         # stack: dict(kind, label, y, else=[(y, label)], xmin, xmax)
    frames = []
    k = 0

    def extend(xa, xb):
        for gr in groups:
            gr["xmin"] = min(gr["xmin"], xa)
            gr["xmax"] = max(gr["xmax"], xb)

    def bar_edge(p, yy, side):
        """x của mép activation bar đang mở tại p, hoặc tâm lifeline."""
        d = len(act[p])
        if d == 0:
            return X[p]
        return X[p] + (d - 1) * 5 + (5 if side > 0 else -5)

    for ev in events:
        kind = ev[0]
        if kind == "msg":
            k += 1
            _, a, b, dashed, open_arrow, _lab = ev
            ls = msg_lines(ev, k)
            lh = len(ls) * LH
            if a == b:
                y += lh + 2
                y0, y1 = y, y + 16
                xr = bar_edge(a, y0, 1)
                items.append(("self", a, y0, y1, ls, dashed, open_arrow, xr))
                lw = block_w(ls, MSG_FS)
                extend(X[a] - 20, xr + max(lw + 8, 35) + 10)
                y = y1 + 12
            else:
                y += lh + 2
                items.append(("msg", a, b, y, ls, dashed, open_arrow))
                extend(min(X[a], X[b]) - 20, max(X[a], X[b]) + 20)
                y += 12
            last_y[a] = last_y[b] = y
        elif kind == "activate":
            p = ev[1]
            # Bar bắt đầu tại message gần nhất tới p.
            ystart = y - 12
            act[p].append(ystart)
        elif kind == "deactivate":
            p = ev[1]
            if act[p]:
                y0 = act[p].pop()
                bars.append((p, y0, y - 10, len(act[p])))
        elif kind == "group":
            y += 6
            groups.append(dict(kind=ev[1], label=ev[2], y=y, elses=[], xmin=1e9, xmax=-1e9))
            y += 34
        elif kind == "else":
            y += 4
            groups[-1]["elses"].append((y, ev[1]))
            y += 28
        elif kind == "end":
            gr = groups.pop()
            y += 4
            gr["y1"] = y
            depth = len(groups)
            frames.append((gr, depth))
            pad = 12
            if groups:
                extend(gr["xmin"] - pad - 8, gr["xmax"] + pad + 8)
            y += 10
        elif kind == "note":
            _, where, ps, body = ev
            ls = lines_of(body)
            w = block_w(ls, NOTE_FS) + 20
            h = len(ls) * LH + 12
            y += 4
            if where == "right":
                x = bar_edge(ps[0], y, 1) + 10
            elif where == "left":
                x = bar_edge(ps[0], y, -1) - 10 - w
            else:
                xa, xb = min(X[p] for p in ps), max(X[p] for p in ps)
                cw = max(w, xb - xa + 40)
                x, w = (xa + xb) / 2 - cw / 2, cw
            items.append(("note", x, y, w, h, ls))
            extend(x, x + w)
            y += h + 10
        elif kind == "divider":
            y += 6
            items.append(("divider", ev[1], y))
            y += 26
    for p in parts:
        while act[p]:
            y0 = act[p].pop()
            bars.append((p, y0, y - 6, len(act[p])))
    bottom = y + 16

    doc = Doc()
    # Lifeline
    lid = {}
    for p in parts:
        w = pw[p]
        s = style(shape="umlLifeline", perimeter="lifelinePerimeter", whiteSpace="wrap", html=1, container=1,
                  dropTarget=0, collapsible=0, recursiveResize=0, outlineConnect=0, portConstraint="eastwest",
                  size=head_h, fillColor=P_FILL, strokeColor=P_STROKE, fontStyle=1, fontFamily=FONT,
                  fontSize=P_FS, fontColor=P_FONT)
        lab = "<br>".join(html.escape(l) for l in plines[p])
        lid[p] = doc.vertex(lab, s, X[p] - w / 2, top, w, bottom - top, hint=p)

    # Activation bar (con của lifeline)
    bar_cells = []
    for p, y0, y1, depth in bars:
        bx = X[p] - 5 + depth * 5
        s = style(html=1, points="[]", perimeter="orthogonalPerimeter", outlineConnect=0,
                  targetShapes="umlLifeline", portConstraint="eastwest", fillColor=BAR_FILL, strokeColor=BAR_STROKE)
        cid = doc.vertex("", s, bx - (X[p] - pw[p] / 2), y0 - top, 10, max(y1 - y0, 10), parent=lid[p], hint=f"bar_{p}")
        bar_cells.append((p, bx, y0, max(y1, y0 + 10), cid))

    # Frame alt/opt nằm trên lifeline và bar, thân trong suốt; message và note nằm trên frame
    pad = 12
    for gr, depth in sorted(frames, key=lambda f: f[1]):
        fx0, fx1 = gr["xmin"] - pad, gr["xmax"] + pad
        tab = text_w(gr["kind"], MSG_FS, True) + 22
        fs = style(shape="umlFrame", whiteSpace="wrap", html=1, pointerEvents=0, width=round(tab), height=20,
                   fillColor=GROUP_FILL, swimlaneFillColor="none", strokeColor=GROUP_STROKE, fontStyle=1,
                   fontFamily=FONT, fontSize=MSG_FS, fontColor=GROUP_FONT)
        doc.vertex(html.escape(gr["kind"]), fs, fx0, gr["y"], fx1 - fx0, gr["y1"] - gr["y"], hint="frame")
        ts = style(text=None, html=1, align="left", verticalAlign="middle", fontFamily=FONT, fontSize=MSG_FS,
                   fontStyle=1, fontColor="#000000", spacingLeft=4)
        if gr["label"]:
            doc.vertex(html.escape(f"[{gr['label']}]"), ts, fx0 + tab + 4, gr["y"], fx1 - fx0 - tab - 8, 20, hint="guard")
        for ey, elab in gr["elses"]:
            ls = style(line=None, strokeWidth=1, dashed=1, dashPattern="6 4", html=1, strokeColor=GROUP_STROKE)
            doc.vertex("", ls, fx0, ey - 5, fx1 - fx0, 10, hint="else")
            if elab:
                doc.vertex(html.escape(f"[{elab}]"), ts, fx0 + 4, ey + 4, fx1 - fx0 - 8, 18, hint="guard")

    def anchor(p, yy, toward_right):
        """(cell, style dict) cho đầu message tại p, ưu tiên bar đang mở."""
        cands = [b for b in bar_cells if b[0] == p and b[2] - 0.5 <= yy <= b[3] + 0.5]
        if cands:
            b = max(cands, key=lambda b: b[1])
            return b[4], (1 if toward_right else 0), (yy - b[2]) / (b[3] - b[2]), b[1] + (10 if toward_right else 0)
        return lid[p], 0.5, (yy - top) / (bottom - top), X[p]

    def msg_style(dashed, open_arrow, **extra):
        return style(html=1, align="left", verticalAlign="bottom", endArrow="open" if open_arrow else "block", endFill=0 if open_arrow else 1,
                     endSize=8, strokeColor=ARROW, strokeWidth=1.3, fontFamily=FONT, fontSize=MSG_FS,
                     fontColor="#000000", labelBackgroundColor="none", dashed=1 if dashed else 0, rounded=0, **extra)

    def label_html(ls):
        out = []
        for i, l in enumerate(ls):
            if autonum and i == 0:
                m = re.match(r"(\d+)\s+(.*)", l)
                out.append(f"<b>{m.group(1)}</b>&nbsp;&nbsp;{html.escape(m.group(2))}" if m else html.escape(l))
            else:
                out.append(html.escape(l))
        return "<br>".join(out)

    for it_ in items:
        if it_[0] == "msg":
            _, a, b, yy, ls, dashed, open_arrow = it_
            right = X[b] > X[a]
            sc, sx, sy, spx = anchor(a, yy, right)
            tc, tx, ty, tpx = anchor(b, yy, not right)
            s = msg_style(dashed, open_arrow, exitX=round(sx, 4), exitY=round(sy, 5), exitDx=0, exitDy=0,
                          exitPerimeter=0, entryX=round(tx, 4), entryY=round(ty, 5), entryDx=0, entryDy=0,
                          entryPerimeter=0)
            lh = len(ls) * LH
            # Nhãn căn trái, nằm ngay trên mũi tên, bắt đầu gần đầu trái như PlantUML.
            lx = min(spx, tpx) + (8 if right else 18)
            doc.edge(label_html(ls), s, sc, tc, offset=(lx - (spx + tpx) / 2, -1), hint=f"m_{a}_{b}")
        elif it_[0] == "self":
            _, a, y0, y1, ls, dashed, open_arrow, xr = it_
            sc, sx, sy, spx = anchor(a, y0, True)
            tc, tx, ty, tpx = anchor(a, y1, True)
            lw = block_w(ls, MSG_FS)
            lh = len(ls) * LH
            way = [(spx + 35, y0), (spx + 35, y1)]
            s = msg_style(dashed, open_arrow, exitX=round(sx, 4), exitY=round(sy, 5), exitDx=0, exitDy=0,
                          exitPerimeter=0, entryX=round(tx, 4), entryY=round(ty, 5), entryDx=0, entryDy=0,
                          entryPerimeter=0)
            mid = polyline_mid([(spx, y0), *way, (tpx, y1)])
            # Nhãn nằm ngay trên đoạn trên của vòng, căn trái.
            off = (spx + 8 - mid[0], y0 - 1 - mid[1])
            doc.edge(label_html(ls), s, sc, tc, points=way, offset=off, hint=f"self_{a}")
        elif it_[0] == "note":
            _, x, yy, w, h, ls = it_
            s = style(shape="note", size=8, whiteSpace="wrap", html=1, align="left", spacingLeft=6,
                      fillColor=NOTE_FILL, strokeColor=NOTE_STROKE, fontFamily=FONT, fontSize=NOTE_FS,
                      fontColor=NOTE_FONT)
            doc.vertex("<br>".join(html.escape(l) for l in ls), s, x, yy, w, h, hint="note")
        elif it_[0] == "divider":
            _, lab, yy = it_
            x0, x1 = MARGIN, cx[-1] + pw[parts[-1]] / 2
            doc.vertex("", style(line=None, strokeWidth=1, html=1, strokeColor=GROUP_STROKE), x0, yy + 5, x1 - x0, 10)
            tw = text_w(lab, MSG_FS, True) + 20
            doc.vertex(html.escape(lab), style(rounded=0, html=1, fillColor=GROUP_FILL, strokeColor=GROUP_STROKE, fontColor=GROUP_FONT,
                                               fontStyle=1, fontFamily=FONT, fontSize=MSG_FS),
                       (x0 + x1) / 2 - tw / 2, yy, tw, 20)

    page_w = max([cx[-1] + pw[parts[-1]] / 2 + right_extra] +
                 [gr["xmax"] + pad for gr, _ in frames] +
                 [it_[1] + it_[3] for it_ in items if it_[0] == "note"]) + MARGIN
    doc.write(dst, src.stem, page_w, bottom + MARGIN)


def slug(text):
    """Caption tiếng Việt sang tên file: chữ thường, bỏ dấu, ký tự khác chữ/số thành `_`."""
    import unicodedata
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def figure_captions():
    """{mã hình: caption} của mọi figure trong yaml/*.yaml; thiếu PyYAML thì trả rỗng."""
    try:
        import yaml
    except ImportError:
        return {}
    caps = {}

    def walk(o):
        if isinstance(o, dict):
            fig = o.get("figure")
            if isinstance(fig, dict) and fig.get("src") and fig.get("caption"):
                caps[Path(fig["src"]).stem] = fig["caption"]
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for f in sorted((VM / "yaml").glob("*.yaml")):
        walk(yaml.safe_load(f.read_text(encoding="utf-8")))
    return caps


def drawio_name(stem, caps):
    return f"{stem}_{slug(caps[stem])}.drawio" if stem in caps else f"{stem}.drawio"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="tên file trong diagram/, mặc định mọi .dot và .puml")
    ap.add_argument("--force", action="store_true", help="ghi đè .drawio đã có")
    ap.add_argument("--out", type=Path, default=ODIR)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    srcs = [DDIR / f for f in args.files] if args.files else sorted(
        [*DDIR.glob("*.dot"), *DDIR.glob("*.puml")])
    caps = figure_captions()
    rc = 0
    for src in srcs:
        dst = args.out / drawio_name(src.stem, caps)
        old = [p for p in [args.out / f"{src.stem}.drawio", *args.out.glob(f"{src.stem}_*.drawio")]
               if p.exists() and p != dst]
        if old:
            # Caption đổi hoặc tên cũ: không tự đổi tên để tránh mất phần chỉnh tay.
            print(f"WARN {src.name}: đang có {old[0].name}, tên theo caption hiện tại là {dst.name}; đổi tên tay nếu cần")
        if (dst.exists() or old) and not args.force:
            print(f"SKIP {src.name}: {(dst if dst.exists() else old[0]).name} đã có, dùng --force để tạo lại")
            continue
        try:
            (convert_dot if src.suffix == ".dot" else convert_puml)(src, dst)
            print(f"OK   {src.name} -> {dst}")
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {src.name}: {exc}")
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
