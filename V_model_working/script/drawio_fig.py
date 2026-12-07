"""Thư viện dựng hình draw.io theo STD-FLOWCHART-01 v1.3 (diagram/drawio/standard-flowchart).

Fig: flowchart, sơ đồ khối, máy trạng thái. Seq: sequence diagram. Toạ độ đặt tay theo lưới; thư viện lo style,
nhãn cạnh đường (cách 8 px), metadata flowType và cảnh báo chữ tràn khối.
"""
import html
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import ImageFont

_FONT_DIR = "/usr/share/fonts/truetype/liberation/"
BOLD = ImageFont.truetype(_FONT_DIR + "LiberationSans-Bold.ttf", 14)
REG = ImageFont.truetype(_FONT_DIR + "LiberationSans-Regular.ttf", 13)

ROLE = {"blue": ("#DAE8FC", "#1F4E79"), "green": ("#D5E8D4", "#1E5631"),
        "orange": ("#FFE6CC", "#A04000"), "yellow": ("#FFF2CC", "#7F6000")}
BASE = ("whiteSpace=wrap;html=1;shadow=0;glass=0;fontFamily=Arial;fontSize=14;fontStyle=1;strokeColor=#000000;"
        "strokeWidth=1.5;align=center;verticalAlign=middle;")
ROUND = "rounded=1;absoluteArcSize=1;arcSize=16;"
SHAPE = {"block": "shape=rectangle;" + ROUND, "process": "shape=rectangle;" + ROUND, "state": "shape=rectangle;" + ROUND,
         "subprocess": "shape=process;" + ROUND, "decision": "rhombus;perimeter=rhombusPerimeter;",
         "data": "shape=parallelogram;perimeter=parallelogramPerimeter;fixedSize=1;size=14;",
         "start": "ellipse;perimeter=ellipsePerimeter;", "end": "ellipse;perimeter=ellipsePerimeter;",
         "onpage": "ellipse;perimeter=ellipsePerimeter;aspect=fixed;"}
TEXTW = {"block": 0.92, "process": 0.92, "state": 0.92, "subprocess": 0.84, "decision": 0.62, "data": 0.82,
         "start": 0.74, "end": 0.74, "onpage": 0.6}
EDGE = ("edgeStyle=orthogonalEdgeStyle;rounded=0;curved=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=block;"
        "endFill=1;endSize=8;jumpStyle=arc;jumpSize=8;strokeColor=#000000;strokeWidth=1.5;fontFamily=Arial;"
        "fontSize=13;fontStyle=0;fontColor=#000000;labelBackgroundColor=none;")
SIDE = {"right": "align=left;verticalAlign=middle;spacingLeft=10;",
        "left": "align=right;verticalAlign=middle;spacingRight=10;",
        "above": "align=center;verticalAlign=bottom;spacingBottom=8;",
        "below": "align=center;verticalAlign=top;spacingTop=8;"}
PORT = {"b": (0.5, 1), "t": (0.5, 0), "l": (0, 0.5), "r": (1, 0.5)}
NOTE = ("shape=note;size=10;whiteSpace=wrap;html=1;align=left;verticalAlign=middle;spacingLeft=8;spacingRight=6;"
        "fontFamily=Arial;fontSize=12;fontStyle=0;fontColor=#7F6000;fillColor=#FFF2CC;strokeColor=#000000;strokeWidth=1;")


def esc(text):
    return "<br>".join(html.escape(line) for line in text.split("\n"))


class Fig:
    def __init__(self, name, kind="block"):
        self.name, self.kind = name, kind
        self.cells, self.geo, self.problems, self.n = [], {}, [], 0
        self.points = []

    # ------------------------------------------------------------------ đỉnh
    def _vertex(self, vid, label, style, x, y, w, h, ftype, parent="1", extra=None):
        o = ET.Element("object", id=vid, label=label, flowType=ftype, **(extra or {}))
        c = ET.SubElement(o, "mxCell", style=style, vertex="1", parent=parent)
        ET.SubElement(c, "mxGeometry", x=f"{x:.0f}", y=f"{y:.0f}", width=f"{w:.0f}", height=f"{h:.0f}", **{"as": "geometry"})
        self.cells.append(o)
        if parent == "1":
            self.geo[vid] = (x, y, w, h)
        return vid

    def node(self, vid, text, x, y, w=200, h=56, role="blue", ftype=None, dashed=False):
        ftype = ftype or ("process" if self.kind == "flowchart" else "state" if self.kind == "state" else "block")
        fill, font = ROLE[role]
        for line in text.split("\n"):
            if BOLD.getlength(line) > w * TEXTW[ftype]:
                self.problems.append(f"{self.name}/{vid}: '{line}' rộng {BOLD.getlength(line):.0f} > {w * TEXTW[ftype]:.0f}")
        if len(text.split("\n")) > 2:
            self.problems.append(f"{self.name}/{vid}: quá 2 dòng")
        style = BASE + SHAPE[ftype] + f"fillColor={fill};fontColor={font};" + ("dashed=1;dashPattern=6 4;" if dashed else "")
        return self._vertex(vid, esc(text), style, x, y, w, h, ftype)

    def group(self, vid, title, x, y, w, h, dashed=False):
        style = ("rounded=1;absoluteArcSize=1;arcSize=16;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#000000;"
                 "strokeWidth=1.5;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontFamily=Arial;"
                 "fontSize=14;fontStyle=1;fontColor=#000000;" + ("dashed=1;dashPattern=6 4;" if dashed else ""))
        self.cells.insert(0, None)  # chỗ giữ để group nằm dưới cùng
        self.cells.pop(0)
        o = ET.Element("object", id=vid, label=esc(title), flowType="group")
        c = ET.SubElement(o, "mxCell", style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", x=f"{x:.0f}", y=f"{y:.0f}", width=f"{w:.0f}", height=f"{h:.0f}", **{"as": "geometry"})
        self.cells.insert(0, o)
        self.geo[vid] = (x, y, w, h)
        return vid

    def initial(self, vid, x, y):
        style = "ellipse;aspect=fixed;html=1;fillColor=#000000;strokeColor=#000000;"
        return self._vertex(vid, "", style, x, y, 16, 16, "initial")

    def note(self, vid, text, x, y, w, h):
        return self._vertex(vid, esc(text), NOTE, x, y, w, h, "note")

    def text(self, vid, text, x, y, w, h, align="left", bold=True):
        style = (f"text;html=1;whiteSpace=wrap;align={align};verticalAlign=middle;fontFamily=Arial;fontSize=13;"
                 f"fontStyle={1 if bold else 0};fontColor=#000000;")
        return self._vertex(vid, esc(text), style, x, y, w, h, "note")

    # ------------------------------------------------------------------ cạnh
    def edge(self, a, b, label="", ex="b", en="t", side=None, pos=0.0, both=False, dashed=False, points=None):
        self.n += 1
        ex_ = PORT[ex] if isinstance(ex, str) else ex
        en_ = PORT[en] if isinstance(en, str) else en
        style = EDGE + f"exitX={ex_[0]};exitY={ex_[1]};exitDx=0;exitDy=0;entryX={en_[0]};entryY={en_[1]};entryDx=0;entryDy=0;"
        style += ("startArrow=block;startFill=1;startSize=8;" if both else "startArrow=none;")
        if dashed:
            style += "dashed=1;dashPattern=6 4;"
        if label:
            if side is None:
                side = "right" if ex_[1] in (0, 1) and ex_[0] == 0.5 else "above"
            style += SIDE[side]
        c = ET.Element("mxCell", id=f"{self.name}-e{self.n}", value=esc(label), style=style, edge="1", parent="1",
                       source=a, target=b)
        g = ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})
        if label and pos:
            g.set("x", str(pos))
        if points:
            arr = ET.SubElement(g, "Array", **{"as": "points"})
            for px, py in points:
                ET.SubElement(arr, "mxPoint", x=f"{px:.0f}", y=f"{py:.0f}")
                self.points.append((px, py))
        self.cells.append(c)

    # ------------------------------------------------------------------ ghi file
    def bounds(self):
        xs, ys = [], []
        for x, y, w, h in self.geo.values():
            xs += [x, x + w]; ys += [y, y + h]
        for px, py in self.points:
            xs.append(px); ys.append(py)
        return min(xs), min(ys), max(xs), max(ys)

    def save(self, path):
        x0, y0, x1, y1 = self.bounds()
        mf = ET.Element("mxfile", host="app.diagrams.net", compressed="false", agent="STD-FLOWCHART-01 v1.3")
        d = ET.SubElement(mf, "diagram", id=self.name, name=self.name)
        m = ET.SubElement(d, "mxGraphModel", dx="1000", dy="900", grid="1", gridSize="10", guides="1", tooltips="1",
                          connect="1", arrows="1", fold="1", page="1", pageScale="1",
                          pageWidth=str(int(x1 + 40)), pageHeight=str(int(y1 + 40)), math="0", shadow="0")
        root = ET.SubElement(m, "root")
        ET.SubElement(root, "mxCell", id="0"); ET.SubElement(root, "mxCell", id="1", parent="0")
        for c in self.cells:
            root.append(c)
        ET.indent(mf, space="  ")
        Path(path).write_text("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(mf, encoding="unicode") + "\n",
                              encoding="utf-8")
        return x1 - x0, y1 - y0


class Seq(Fig):
    """Sequence diagram: participant là umlLifeline; thông điệp nối lifeline tại toạ độ y."""

    def __init__(self, name, parts, xs, top=20, head=52, pw=130):
        super().__init__(name, "sequence")
        self.parts = {p[0]: p for p in parts}
        self.order = [p[0] for p in parts]
        self.x = dict(zip(self.order, xs))
        self.top, self.head, self.pw = top, head, pw
        self.y = top + head + 30
        self.msgs, self.frames, self.stack, self.extra = [], [], [], []

    def msg(self, a, b, label, dashed=False):
        lines = label.count("\n") + 1
        self.y += 16 * lines + 2
        self.msgs.append(("msg", a, b, self.y, label, dashed))
        self.y += 16

    def self_(self, a, label):
        lines = label.count("\n") + 1
        self.y += 16 * lines + 2
        self.msgs.append(("self", a, a, self.y, label, False))
        self.y += 18 + 16

    def note(self, text, a, b=None, w=None, h=None):
        self.y += 4
        xa, xb = self.x[a], self.x[b or a]
        width = w or max(xb - xa + 60, 200)
        height = h or (18 * (text.count("\n") + 1) + 12)
        self.extra.append(("note", text, (xa + xb) / 2 - width / 2, self.y, width, height))
        self.y += height + 14

    def alt(self, guard, a, b, kind="alt"):
        self.y += 8
        self.stack.append({"kind": kind, "guard": guard, "a": a, "b": b, "y": self.y, "elses": []})
        self.y += 40

    def else_(self, guard):
        self.y += 6
        self.stack[-1]["elses"].append((self.y, guard))
        self.y += 34

    def end(self, pad=None):
        fr = self.stack.pop()
        self.y += 6
        fr["y1"] = self.y
        fr["depth"] = len(self.stack)
        self.frames.append(fr)
        self.y += 14

    def save(self, path):
        bottom = self.y + 20
        lid = {}
        # khung alt nằm dưới lifeline để không che đầu participant
        for fr in sorted(self.frames, key=lambda f: f["depth"]):
            inset = 12 * fr["depth"]
            right = self.x[fr["b"]] + self.pw / 2 + 12
            for kind, a, b, y, label, _ in self.msgs:
                if fr["y"] <= y <= fr["y1"] and kind == "self":
                    right = max(right, self.x[a] + 8 + max(REG.getlength(l) for l in label.split("\n")) + 14)
            xa, xb = self.x[fr["a"]] - self.pw / 2 - 12 + inset, right - inset
            tab = BOLD.getlength(fr["kind"]) + 26
            style = ("shape=umlFrame;whiteSpace=wrap;html=1;pointerEvents=0;width=%d;height=24;fillColor=#DAE8FC;"
                     "swimlaneFillColor=none;strokeColor=#000000;strokeWidth=1.5;fontFamily=Arial;fontSize=13;fontStyle=1;"
                     "fontColor=#1F4E79;" % tab)
            self._vertex(f"{self.name}-fr{len(self.geo)}", html.escape(fr["kind"]), style, xa, fr["y"], xb - xa,
                         fr["y1"] - fr["y"], "frame")
            self.text(f"{self.name}-g{len(self.geo)}", f"[{fr['guard']}]", xa + tab + 8, fr["y"], xb - xa - tab - 16, 24)
            for ey, g in fr["elses"]:
                self._vertex(f"{self.name}-el{len(self.geo)}", "",
                             "line;strokeWidth=1.5;dashed=1;dashPattern=6 4;html=1;strokeColor=#000000;",
                             xa, ey - 5, xb - xa, 10, "note")
                self.text(f"{self.name}-g{len(self.geo)}", f"[{g}]", xa + 8, ey + 4, xb - xa - 16, 22)
        for pid in self.order:
            _, label, role = self.parts[pid]
            fill, font = ROLE[role]
            style = ("shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=1;dropTarget=0;"
                     "collapsible=0;recursiveResize=0;outlineConnect=0;portConstraint=eastwest;rounded=1;"
                     f"size={self.head};fillColor={fill};fontColor={font};strokeColor=#000000;strokeWidth=1.5;"
                     "fontFamily=Arial;fontSize=14;fontStyle=1;")
            for line in label.split("\n"):
                if BOLD.getlength(line) > self.pw - 12:
                    self.problems.append(f"{self.name}/{pid}: '{line}' rộng {BOLD.getlength(line):.0f}")
            lid[pid] = self._vertex(pid, esc(label), style, self.x[pid] - self.pw / 2, self.top, self.pw,
                                    bottom - self.top, "participant")
        span = bottom - self.top
        for kind, a, b, y, label, dashed in self.msgs:
            self.n += 1
            rel = (y - self.top) / span
            style = EDGE + "align=left;verticalAlign=bottom;spacingBottom=6;startArrow=none;"
            style += f"exitX=0.5;exitY={rel:.5f};exitDx=0;exitDy=0;exitPerimeter=0;"
            if dashed:
                style += "dashed=1;dashPattern=6 4;"
            c = ET.Element("mxCell", id=f"{self.name}-m{self.n}", value=esc(label), edge="1", parent="1",
                           source=a, target=b)
            g = ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})
            xa, xb = self.x[a], self.x[b]
            if kind == "self":
                y1 = y + 18
                rel1 = (y1 - self.top) / span
                style += f"entryX=0.5;entryY={rel1:.5f};entryDx=0;entryDy=0;entryPerimeter=0;"
                arr = ET.SubElement(g, "Array", **{"as": "points"})
                ET.SubElement(arr, "mxPoint", x=f"{xa + 36:.0f}", y=f"{y:.0f}")
                ET.SubElement(arr, "mxPoint", x=f"{xa + 36:.0f}", y=f"{y1:.0f}")
                # Điểm giữa đường gấp khúc: giữa đoạn dọc; nhãn đặt trên đoạn trên, bắt đầu cách lifeline 8 px.
                mx, my = xa + 36, y + 9
                ET.SubElement(g, "mxPoint", x=f"{xa + 8 - mx:.0f}", y=f"{y - my:.0f}", **{"as": "offset"})
                width = max(REG.getlength(l) for l in label.split("\n"))
                self.points.append((xa + 8 + width, y))
            else:
                style += f"entryX=0.5;entryY={rel:.5f};entryDx=0;entryDy=0;entryPerimeter=0;"
                mid = (xa + xb) / 2
                width = max(REG.getlength(l) for l in label.split("\n"))
                # Nhãn bám phía bên gửi để không đè lên lifeline ở giữa.
                xs = sorted(self.x.values())
                if xb > xa:
                    anchor = xa + 10
                    nxt = min([v for v in xs if v > xa] or [xb])
                    room = nxt - xa - 20
                else:
                    anchor = xa - 10
                    style = style.replace("align=left;", "align=right;")
                    prv = max([v for v in xs if v < xa] or [xb])
                    room = xa - prv - 20
                if width > room:
                    self.problems.append(f"{self.name}: nhãn '{label[:30]}' rộng {width:.0f} > {room:.0f}, đè lifeline kề")
                ET.SubElement(g, "mxPoint", x=f"{anchor - mid:.0f}", y="0", **{"as": "offset"})
            c.set("style", style)
            self.cells.append(c)
        for _, text, x, y, w, h in self.extra:
            Fig.note(self, f"{self.name}-n{len(self.geo)}", text, x, y, w, h)
        return super().save(path)
