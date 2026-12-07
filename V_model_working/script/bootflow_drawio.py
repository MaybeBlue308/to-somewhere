"""bootflow.drawio theo skill standard-flowchart (STD-FLOWCHART-01): một lưu đồ logic, 5 trang A4, off-page connector."""
import html, sys
import xml.etree.ElementTree as ET
from PIL import ImageFont

FONT, FS = "Arial", 14
MEAS = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", FS)  # chữ trong khối in đậm
# STD-FLOWCHART-01 v1.2: (nền nhạt, chữ đậm cùng tông)
PAL = {"blue": ("#DAE8FC", "#1F4E79"), "green": ("#D5E8D4", "#1E5631"),
       "orange": ("#FFE6CC", "#A04000"), "yellow": ("#FFF2CC", "#7F6000")}
SIZE = {"start": (200, 64), "end": (200, 64), "process": (240, 64), "data": (240, 64), "subprocess": (240, 64),
        "decision": (230, 96), "onpage": (40, 40), "offpage": (120, 72)}
TEXTW = {"start": 0.72, "end": 0.72, "process": 0.9, "data": 0.8, "subprocess": 0.82, "decision": 0.62, "onpage": 0.6, "offpage": 0.85}
COLX = {"m": 205, "b": 520, "c": 727}
PW, PH, MARGIN, GAP, TOP = 827, 1169, 40, 26, 96
COMMON = f"whiteSpace=wrap;html=1;shadow=0;glass=0;fontFamily={FONT};fontSize={FS};fontStyle=1;strokeColor=#000000;strokeWidth=1.5;align=center;verticalAlign=middle;"
SHAPE = {"start": "ellipse;perimeter=ellipsePerimeter;", "end": "ellipse;perimeter=ellipsePerimeter;",
         "process": "shape=rectangle;rounded=1;absoluteArcSize=1;arcSize=16;", "data": "shape=parallelogram;perimeter=parallelogramPerimeter;fixedSize=1;size=14;",
         "subprocess": "shape=process;rounded=1;absoluteArcSize=1;arcSize=16;", "decision": "rhombus;perimeter=rhombusPerimeter;",
         "onpage": "ellipse;perimeter=ellipsePerimeter;aspect=fixed;", "offpage": "shape=offPageConnector;"}
EDGE = (f"edgeStyle=orthogonalEdgeStyle;rounded=0;curved=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=block;"
        f"endFill=1;endSize=8;startArrow=none;jumpStyle=arc;jumpSize=8;strokeColor=#000000;strokeWidth=1.5;fontFamily={FONT};"
        f"fontSize={FS};fontStyle=0;fontColor=#000000;labelBackgroundColor=none;")
SIDE = {"b": (0.5, 1), "t": (0.5, 0), "r": (1, 0.5), "l": (0, 0.5)}

# node: (id, flowType, color, label, col, row, extra-attrs)
PAGES = [
 ("p1", "1. Khởi động", "Bootflow U-Boot SOVRA (DRAFT) - trang 1/5: entry và board_init_f", [
   ("s", "start", "blue", "Bắt đầu: OpenSBI\nchuyển quyền", "m", 0, {}),
   ("in", "data", "blue", "Nhận hart ID (a0)\nvà địa chỉ FDT (a1)", "m", 1, {}),
   ("d_h", "decision", "blue", "Là hart chính?", "m", 2, {}),
   ("e_h", "end", "blue", "Kết thúc: hart phụ\nchờ IPI", "b", 2, {}),
   ("dt", "process", "blue", "Thiết lập control DTB\n(fdtdec_setup)", "m", 3, {}),
   ("uart", "process", "blue", "Khởi tạo UART console\nvà in banner", "m", 4, {}),
   ("ddr", "process", "blue", "Khởi tạo DDR\ntheo Device Tree", "m", 5, {}),
   ("d_f", "decision", "blue", "Console và DDR\nhoạt động?", "m", 6, {}),
   ("e_f", "end", "orange", "Kết thúc: treo sớm\nhoặc panic", "b", 6, {}),
   ("rel", "process", "blue", "Relocate U-Boot\nlên đỉnh DDR", "m", 7, {}),
   ("o12", "offpage", "blue", "Sang trang 2", "m", 8, {"connectorRole": "send", "linkId": "L12"}),
  ], [("s", "in", "", "b", "t"), ("in", "d_h", "", "b", "t"), ("d_h", "e_h", "Không", "r", "l"), ("d_h", "dt", "Có", "b", "t"),
      ("dt", "uart", "", "b", "t"), ("uart", "ddr", "", "b", "t"), ("ddr", "d_f", "", "b", "t"),
      ("d_f", "e_f", "Không", "r", "l"), ("d_f", "rel", "Có", "b", "t"), ("rel", "o12", "", "b", "t")],
  ["Phạm vi: riêng U-Boot, từ OpenSBI handoff tới bàn giao Linux; thiết kế không dùng SPL.",
   "Nguồn: arch/riscv/cpu/start.S, common/board_f.c của SW_U-boot (U-Boot v2024.01, RISC-V S-mode).",
   "Màu: xanh dương = xử lý; xanh lá = thành công; cam = lỗi; vàng = can thiệp thủ công, chờ."]),
 ("p2", "2. board_init_r", "Bootflow U-Boot SOVRA (DRAFT) - trang 2/5: board_init_r và REPORT", [
   ("i12", "offpage", "blue", "Từ trang 1", "m", 0, {"connectorRole": "receive", "linkId": "L12"}),
   ("dm", "process", "blue", "Bind driver theo DT\n(Driver Model)", "m", 1, {}),
   ("env", "data", "blue", "Đọc Environment\ntừ SPI NOR", "m", 2, {}),
   ("d_e", "decision", "blue", "Environment\nCRC hợp lệ?", "m", 3, {}),
   ("def", "process", "yellow", "Nạp Environment\nmặc định", "b", 3, {}),
   ("a_s", "onpage", "blue", "A", "b", 4, {"connectorRole": "send"}),
   ("a_r", "onpage", "blue", "A", "m", 4, {"connectorRole": "receive"}),
   ("mbx", "process", "blue", "Khởi tạo driver\nmailbox RoT", "m", 5, {}),
   ("rep", "process", "blue", "Gửi lệnh\nREPORT_STAGE_COMPLETE", "m", 6, {}),
   ("d_r", "decision", "blue", "REPORT PASS\nvà info bằng 0?", "m", 7, {}),
   ("l_r", "process", "orange", "Ghi log lỗi REPORT\n(STATUS, ERR_CAT)", "b", 7, {}),
   ("e_r", "end", "orange", "Kết thúc: chặn\nsecure boot", "b", 8, {}),
   ("o23", "offpage", "blue", "Sang trang 3", "m", 8, {"connectorRole": "send", "linkId": "L23"}),
  ], [("i12", "dm", "", "b", "t"), ("dm", "env", "", "b", "t"), ("env", "d_e", "", "b", "t"),
      ("d_e", "def", "Không", "r", "l"), ("def", "a_s", "", "b", "t"), ("d_e", "a_r", "Có", "b", "t"),
      ("a_r", "mbx", "", "b", "t"), ("mbx", "rep", "", "b", "t"), ("rep", "d_r", "", "b", "t"),
      ("d_r", "l_r", "Không", "r", "l"), ("l_r", "e_r", "", "b", "t"), ("d_r", "o23", "Có", "b", "t")],
  ["Environment: SPI NOR bus 1 CS 0, bản chính 0x00700000, bản dự phòng 0x00780000. Connector A hợp nhất hai nhánh.",
   "REPORT_STAGE_COMPLETE là giao dịch mailbox đầu tiên; step của U-Boot theo boot profile RoT thật (TBD, spec ghi 3).",
   "Driver mailbox và REPORT chưa có trong baseline; vị trí hook (board_late_init hay lệnh boot) TBD."]),
 ("p3", "3. Autoboot", "Bootflow U-Boot SOVRA (DRAFT) - trang 3/5: autoboot và kiểm tra trước VERIFY", [
   ("i23", "offpage", "blue", "Từ trang 2", "m", 0, {"connectorRole": "receive", "linkId": "L23"}),
   ("d_k", "decision", "blue", "Người dùng nhấn\nphím khi bootdelay?", "m", 1, {}),
   ("e_k", "end", "yellow", "Kết thúc: vào CLI\nhoặc bootmenu", "b", 1, {}),
   ("bc", "process", "blue", "Chạy bootcmd\n(distro_bootcmd)", "m", 2, {}),
   ("d_p", "decision", "blue", "Profile\nsecure boot?", "m", 3, {}),
   ("raw", "subprocess", "blue", "Boot raw QSPI\nbằng booti", "b", 3, {}),
   ("e_raw", "end", "blue", "Kết thúc: đường raw\n(phát triển)", "b", 4, {}),
   ("st", "process", "blue", "Đọc version và\nboot state từ RoT", "m", 4, {}),
   ("d_s", "decision", "blue", "Version và\nstate khớp?", "m", 5, {}),
   ("e_s", "end", "orange", "Kết thúc: dừng boot\n(sai state)", "b", 5, {}),
   ("hdr", "data", "blue", "Đọc header FIT\ntừ PS QSPI", "m", 6, {}),
   ("i43", "offpage", "yellow", "Từ trang 4\n(thử lại)", "b", 6, {"connectorRole": "receive", "linkId": "R43"}),
   ("d_a", "decision", "blue", "load_address và\nrange hợp lệ?", "m", 7, {}),
   ("e_a", "end", "orange", "Kết thúc: dừng boot\n(sai địa chỉ)", "b", 7, {}),
   ("o34", "offpage", "blue", "Sang trang 4", "m", 8, {"connectorRole": "send", "linkId": "L34"}),
  ], [("i23", "d_k", "", "b", "t"), ("d_k", "e_k", "Có", "r", "l"), ("d_k", "bc", "Không", "b", "t"),
      ("bc", "d_p", "", "b", "t"), ("d_p", "raw", "Không", "r", "l"), ("raw", "e_raw", "", "b", "t"),
      ("d_p", "st", "Có", "b", "t"), ("st", "d_s", "", "b", "t"), ("d_s", "e_s", "Không", "r", "l"),
      ("d_s", "hdr", "Có", "b", "t"), ("i43", "hdr", "", "l", "r"), ("hdr", "d_a", "", "b", "t"),
      ("d_a", "e_a", "Không", "r", "l"), ("d_a", "o34", "Có", "b", "t")],
  ["bootdelay = 1 s; CLI ở production TBD_PRODUCT. Đường raw (boot_qspi, cp.b, booti) chỉ dùng phát triển.",
   "Kiểm tra load_address = fit_addr, region_len + image_size không tràn, không chồng vùng U-Boot và đích bootm."]),
 ("p4", "4. VERIFY_IMAGE", "Bootflow U-Boot SOVRA (DRAFT) - trang 4/5: VERIFY_IMAGE với RoT", [
   ("i34", "offpage", "blue", "Từ trang 3", "m", 0, {"connectorRole": "receive", "linkId": "L34"}),
   ("cp", "process", "blue", "Copy file FIT tới\nfit_addr - region_len", "m", 1, {}),
   ("cl", "process", "blue", "Đẩy D-cache\nvùng FIT ra DDR", "m", 2, {}),
   ("vr", "process", "blue", "Gửi VERIFY_IMAGE\n(KERNEL, START 0)", "m", 3, {}),
   ("d_t", "decision", "blue", "Có RSP_READY\ntrước timeout?", "m", 4, {}),
   ("ab", "process", "orange", "Ghi CTRL.ABORT\nvà chờ kênh IDLE", "b", 4, {}),
   ("e_t", "end", "orange", "Kết thúc: dừng boot\n(timeout)", "b", 5, {}),
   ("rd", "process", "blue", "Đọc STATUS và\ngửi RSP_ACK", "m", 5, {}),
   ("d_ok", "decision", "blue", "STATUS sạch\nvà info bằng 0?", "m", 6, {}),
   ("d_rt", "decision", "yellow", "Policy cho\nthử lại?", "b", 6, {}),
   ("o43", "offpage", "yellow", "Sang trang 3\n(thử lại)", "c", 6, {"connectorRole": "send", "linkId": "R43"}),
   ("e_v", "end", "orange", "Kết thúc: dừng boot\n(RoT từ chối)", "b", 7, {}),
   ("o45", "offpage", "blue", "Sang trang 5", "m", 7, {"connectorRole": "send", "linkId": "L45"}),
  ], [("i34", "cp", "", "b", "t"), ("cp", "cl", "", "b", "t"), ("cl", "vr", "", "b", "t"), ("vr", "d_t", "", "b", "t"),
      ("d_t", "ab", "Không", "r", "l"), ("ab", "e_t", "", "b", "t"), ("d_t", "rd", "Có", "b", "t"),
      ("rd", "d_ok", "", "b", "t"), ("d_ok", "d_rt", "Không", "r", "l"), ("d_rt", "o43", "Có", "r", "l"),
      ("d_rt", "e_v", "Không", "b", "t"), ("d_ok", "o45", "Có", "b", "t")],
  ["region_len = 0x80 khi khóa trong efuse, 0xA0 khi đính kèm public key. ADDR1 = fit_addr - region_len, căn 8 byte.",
   "Thử lại: nạp lại cùng file và gửi VERIFY_IMAGE mới, không chuyển sang image khác; số lần thử TBD_PRODUCT.",
   "RoT-FW hiện giới hạn image 64 KiB và window DDR: chưa chứa được FIT thật (chờ nhóm RoT)."]),
 ("p5", "5. bootm", "Bootflow U-Boot SOVRA (DRAFT) - trang 5/5: bootm và bàn giao Linux", [
   ("i45", "offpage", "blue", "Từ trang 4", "m", 0, {"connectorRole": "receive", "linkId": "L45"}),
   ("bm", "process", "blue", "Nạp Kernel, DTB,\ninitramfs bằng bootm", "m", 1, {}),
   ("d_b", "decision", "blue", "bootm chuẩn bị\nthành công?", "m", 2, {}),
   ("l_b", "process", "orange", "Ghi log lỗi bootm\nkhông thử booti raw", "b", 2, {}),
   ("e_b", "end", "orange", "Kết thúc: dừng boot\nvề CLI", "b", 3, {}),
   ("fx", "process", "blue", "Cập nhật FDT /chosen\nvà dọn cache", "m", 3, {}),
   ("e_ok", "end", "green", "Kết thúc: bootm go\nsang Linux", "m", 4, {}),
  ], [("i45", "bm", "", "b", "t"), ("bm", "d_b", "", "b", "t"), ("d_b", "l_b", "Không", "r", "l"),
      ("l_b", "e_b", "", "b", "t"), ("d_b", "fx", "Có", "b", "t"), ("fx", "e_ok", "", "b", "t")],
  ["Từ PASS tới khi bootm copy xong không được ghi vào vùng FIT (RoT không khóa vùng loại KERNEL).",
   "bootm go: a0 = hart ID, a1 = FDT đã fixup; chữ ký FIT của U-Boot kiểm thêm nếu policy giữ."]),
]

def esc(t): return "<br>".join(html.escape(l) for l in t.split("\n"))
problems = []
mf = ET.Element("mxfile", host="app.diagrams.net", compressed="false", agent="standard-flowchart skill")
for pid, name, title, nodes, edges, notes in PAGES:
    d = ET.SubElement(mf, "diagram", id=pid, name=name)
    m = ET.SubElement(d, "mxGraphModel", dx="1000", dy="900", grid="1", gridSize="10", guides="1", tooltips="1", connect="1",
                      arrows="1", fold="1", page="1", pageScale="1", pageWidth=str(PW), pageHeight=str(PH), math="0", shadow="0")
    root = ET.SubElement(m, "root")
    ET.SubElement(root, "mxCell", id="0"); ET.SubElement(root, "mxCell", id="1", parent="0")
    def obj(oid, lab, ftype, style, x, y, w, h, **extra):
        o = ET.SubElement(root, "object", id=oid, label=lab, flowType=ftype, **extra)
        c = ET.SubElement(o, "mxCell", style=style, vertex="1", parent="1")
        ET.SubElement(c, "mxGeometry", x=f"{x:.0f}", y=f"{y:.0f}", width=f"{w:.0f}", height=f"{h:.0f}", **{"as": "geometry"})
    obj(f"{pid}-title", f"<b>{html.escape(title)}</b>", "note",
        f"text;html=1;align=left;verticalAlign=middle;whiteSpace=wrap;fontFamily={FONT};fontSize=16;fontColor=#000000;",
        MARGIN, 36, PW - 2 * MARGIN, 36)
    rowh = {}
    for nid, ft, col_, lab, c, r, ex in nodes:
        rowh[r] = max(rowh.get(r, 0), SIZE[ft][1])
    ys, y = {}, TOP
    for r in sorted(rowh):
        ys[r] = y; y += rowh[r] + GAP
    for nid, ft, colr, lab, c, r, ex in nodes:
        w, h = SIZE[ft]
        x = COLX[c] - w / 2
        yy = ys[r] + (rowh[r] - h) / 2
        if x < MARGIN or x + w > PW - MARGIN: problems.append(f"{pid}/{nid}: vượt lề ngang")
        for line in lab.split("\n"):
            if MEAS.getlength(line) > w * TEXTW[ft]: problems.append(f"{pid}/{nid}: dòng '{line}' rộng {MEAS.getlength(line):.0f} > {w*TEXTW[ft]:.0f}")
        f, s = PAL[colr]
        obj(nid, esc(lab), ft, COMMON + SHAPE[ft] + f"fillColor={f};fontColor={s};", x, yy, w, h, **ex)
    bottom = y - GAP
    nh = 14 + 18 * len(notes) + 12
    obj(f"{pid}-notes", "<b>Ghi chú</b><br>" + "<br>".join("• " + html.escape(n) for n in notes), "note",
        f"rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=8;spacingTop=4;fontFamily={FONT};"
        f"fontSize=11;fontColor=#7F6000;fillColor=#FFF2CC;strokeColor=#000000;", MARGIN, bottom + 24, PW - 2 * MARGIN, nh)
    if bottom + 24 + nh > PH - MARGIN: problems.append(f"{pid}: vượt chiều cao A4 ({bottom + 24 + nh:.0f})")
    for i, (a, b, lab, ex, en) in enumerate(edges):
        exx, exy = SIDE[ex]; enx, eny = SIDE[en]
        # Nhãn nhánh đặt cạnh đường: đoạn dọc thì bên phải, đoạn ngang thì phía trên (STD-FLOWCHART-01 v1.1).
        lpos = ""
        if lab:
            lpos = "align=left;verticalAlign=middle;spacingLeft=10;" if ex in ("b", "t") else "align=center;verticalAlign=bottom;spacingBottom=8;"
        c = ET.SubElement(root, "mxCell", id=f"{pid}-e{i}", value=lab,
                          style=EDGE + lpos + f"exitX={exx};exitY={exy};exitDx=0;exitDy=0;entryX={enx};entryY={eny};entryDx=0;entryDy=0;",
                          edge="1", parent="1", source=a, target=b)
        g = ET.SubElement(c, "mxGeometry", relative="1", **{"as": "geometry"})
        if lab:
            g.set("x", "-0.4")
for p in problems: print("LAYOUT:", p)
ET.indent(mf, space="  ")
open(sys.argv[1], "w", encoding="utf-8").write("<?xml version='1.0' encoding='utf-8'?>\n" + ET.tostring(mf, encoding="unicode") + "\n")
print("written", sys.argv[1], "problems", len(problems))
