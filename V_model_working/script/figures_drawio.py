#!/usr/bin/env python3
"""Định nghĩa các hình trong tài liệu SOVRA U-Boot, vẽ lại theo STD-FLOWCHART-01 v1.3.

Mỗi hàm trả (caption, Fig). File ghi ra diagram/drawio/<mã hình>_<caption bỏ dấu>.drawio; draw.io là nguồn của hình,
PNG tài liệu xuất bằng script/export_drawio_png.py. Mặc định không ghi đè file đã có (đã chỉnh tay); --force để ghi đè.
Dùng: python3 script/figures_drawio.py [--force] [s4_6 s3_8 ...]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drawio_fig import Fig, Seq  # noqa: E402
from diagrams_to_drawio import slug  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "diagram" / "drawio"
W, H = 190, 56          # khối chuẩn
DW, DH = 220, 80        # decision


class Rows:
    """Xếp hàng dọc: mỗi hàng có tâm y; khoảng cách giữa hai hàng cố định."""
    def __init__(self, y=20, gap=30):
        self.y, self.gap, self.c = y, gap, {}

    def add(self, key, h):
        self.c[key] = self.y + h / 2
        self.y += h + self.gap
        return self.c[key]


def at(f, vid, text, cx, cy, w=W, h=H, **kw):
    return f.node(vid, text, cx - w / 2, cy - h / 2, w, h, **kw)


# --------------------------------------------------------------------------- S2
def s2_1():
    f = Fig("s2_1", "block")
    L, C, R = 105, 375, 645
    ys = [48, 132, 216, 300]
    for vid, text, y in [("sbi", "OpenSBI\nM-mode", ys[0]), ("uart", "UART console", ys[1]),
                         ("ps", "PS QSPI\nlinux.itb.signed", ys[2]), ("nor", "External SPI NOR\nEnvironment", ys[3])]:
        at(f, vid, text, L, y, 170)
    at(f, "rot", "RoT-FW\nboot mailbox", R, ys[0], 170, role="yellow", dashed=True)
    at(f, "ddr", "DDR\nvùng FIT", R, ys[1], 170)
    at(f, "lx", "Linux\nS-mode", R, ys[2], 170, role="green")
    at(f, "oth", "eMMC, Ethernet, I2C\nTBD", R, ys[3], 170, role="yellow", dashed=True)
    f.node("ub", "U-Boot\nS-mode", C - 75, 20, 150, 308)
    rel = lambda y: round((y - 20) / 308, 3)
    f.edge("sbi", "ub", "a0 hart ID\na1 FDT", "r", (0, rel(ys[0])))
    f.edge("uart", "ub", "log, lệnh", "r", (0, rel(ys[1])), both=True)
    f.edge("ps", "ub", "đọc FIT", "r", (0, rel(ys[2])))
    f.edge("nor", "ub", "load, save", "r", (0, rel(ys[3])), both=True)
    f.edge("ub", "rot", "REPORT, GET_*\nVERIFY_IMAGE", (1, rel(ys[0])), "l", both=True, dashed=True)
    f.edge("ub", "ddr", "copy FIT", (1, rel(ys[1])), "l", dashed=True)
    f.edge("ub", "lx", "bootm\nkhi PASS", (1, rel(ys[2])), "l")
    f.edge("ub", "oth", "TBD", (1, rel(ys[3])), "l", both=True, dashed=True)
    f.edge("rot", "ddr", "DMA đọc FIT", (0.75, 1), (0.75, 0), side="right", dashed=True)
    return "U-Boot trong hệ thống SOVRA theo thiết kế secure boot", f


def s2_2():
    f = Fig("s2_2", "block")
    L, C, R = 105, 375, 645
    ys = [48, 132, 216, 300]
    for vid, text, y in [("sbi", "OpenSBI\nfw_jump", ys[0]), ("uart", "UART console", ys[1]),
                         ("ps", "PS QSPI\nDTB, Image, initramfs", ys[2]), ("nor", "External SPI NOR\nEnvironment", ys[3])]:
        at(f, vid, text, L, y, 170)
    at(f, "ddr", "DDR\nImage, DTB, initramfs", R, ys[0], 170)
    at(f, "lx", "Linux\nkhông qua RoT", R, ys[1], 170, role="green")
    at(f, "fail", "boot_fail\nin lỗi, về console", R, ys[2], 170, role="orange")
    at(f, "miss", "Chưa có: RoT client\nFIT, kiểm chữ ký", R, ys[3], 170, role="yellow", dashed=True)
    f.node("ub", "U-Boot\nboot_qspi", C - 75, 20, 150, 308)
    rel = lambda y: round((y - 20) / 308, 3)
    f.edge("sbi", "ub", "a0 hart ID\na1 FDT", "r", (0, rel(ys[0])))
    f.edge("uart", "ub", "log, lệnh", "r", (0, rel(ys[1])), both=True)
    f.edge("ps", "ub", "đọc raw", "r", (0, rel(ys[2])))
    f.edge("nor", "ub", "load, save", "r", (0, rel(ys[3])), both=True)
    f.edge("ub", "ddr", "cp.b", (1, rel(ys[0])), "l")
    f.edge("ub", "lx", "booti", (1, rel(ys[1])), "l")
    f.edge("ub", "fail", "lỗi nguồn\nbooti trả về", (1, rel(ys[2])), "l")
    f.edge("ub", "miss", "chưa có", (1, rel(ys[3])), "l", dashed=True)
    return "Baseline hiện tại của U-Boot: boot raw QSPI bằng cp.b và booti", f


# --------------------------------------------------------------------------- S3
def s3_1():
    f = Fig("s3_1", "block")
    SX, TX = 120, 470          # cột boot state RoT, cột stage
    ys = [75, 175, 275, 395, 495]
    f.group("g_rot", "Boot state RoT-FW", 15, 10, 210, 528)
    f.group("g_m", "M-mode", 355, 113, 230, 205)
    f.group("g_s", "S-mode", 355, 333, 230, 205)
    at(f, "s0", "RoT-FW đã chạy\nBootROM xác thực", SX, ys[0], role="yellow")
    at(f, "s1", "STEP_1_OK\nFSBL đã xác thực", SX, ys[1], role="yellow")
    at(f, "s2", "Bundle đã xác thực\nOpenSBI, U-Boot, DTB", SX, ys[2], role="yellow", dashed=True)
    at(f, "s3", "FIT Linux\nđã xác thực", SX, ys[3], role="yellow", dashed=True)
    at(f, "s4", "OS_RUNNING", SX, ys[4], role="yellow", dashed=True)
    at(f, "fsbl", "FSBL\nstep 1", TX, ys[1])
    at(f, "sbi", "OpenSBI", TX, ys[2])
    at(f, "ub", "U-Boot\nstep TBD", TX, ys[3])
    at(f, "lx", "Linux", TX, ys[4], role="green")
    for a, b in (("s0", "s1"), ("s1", "s2"), ("s2", "s3"), ("s3", "s4")):
        f.edge(a, b)
    f.edge("s1", "fsbl", "nhả core 0", "r", "l")
    f.edge("fsbl", "s2", "REPORT\nVERIFY", (0, 0.8), (1, 0.25), side="left", dashed=True,
           points=[(295, ys[1] + 17), (295, ys[2] - 14)])
    f.edge("s2", "sbi", "nhả core", (1, 0.75), (0, 0.75))
    f.edge("sbi", "ub", "", "b", "t")
    f.edge("ub", "s3", "REPORT\nVERIFY FIT", "l", "r", dashed=True)
    f.edge("ub", "lx", "bootm go", "b", "t")
    f.edge("lx", "s4", "REPORT\n(driver TBD)", "l", "r", dashed=True)
    return "Chuỗi secure boot không SPL: stage, privilege mode và boot state RoT", f


def s3_2():
    f = Fig("s3_2", "block")
    L, C, R = 110, 380, 640
    ys = [40, 130, 220, 310, 400, 490]
    at(f, "sbi", "OpenSBI\na0 hart ID, a1 FDT", C, ys[0])
    at(f, "entry", "Entry, board init\nconsole, driver", C, ys[1])
    at(f, "pol", "Boot policy\nbootmenu, bootcmd", C, ys[2])
    at(f, "load", "QSPI loader\nkiểm tra, cp.b", C, ys[3])
    at(f, "ho", "Linux handoff\nbooti", C, ys[4])
    at(f, "lx", "Linux", C, ys[5], role="green")
    at(f, "nor", "External SPI NOR\nbus 1, CS 0", L, ys[1])
    at(f, "env", "Environment\nbiến runtime", L, ys[2])
    at(f, "ps", "PS QSPI\nDTB, Image, initramfs", L, ys[3])
    at(f, "err", "Error handler\nboot_errmsg, boot_fail", R, ys[3], role="orange")
    at(f, "uart", "UART console\nlog, lệnh, lỗi", R, ys[5])
    for a, b in (("sbi", "entry"), ("entry", "pol"), ("load", "ho"), ("ho", "lx")):
        f.edge(a, b)
    f.edge("pol", "load", "run boot_qspi")
    f.edge("nor", "env", "load, save", both=True)
    f.edge("env", "pol", "biến runtime", "r", "l")
    f.edge("ps", "load", "đọc artifact", "r", "l")
    f.edge("load", "err", "lỗi nguồn", "r", "l")
    f.edge("ho", "err", "booti trả về", "r", (0.3, 1), side="above")
    f.edge("err", "uart", "in lỗi", (0.7, 1), (0.7, 0), side="right")
    return "Sơ đồ khối đường khởi động đang có trong baseline", f


def s3_6():
    s = Seq("s3_6", [("sbi", "OpenSBI", "blue"), ("boot", "U-Boot\nboot policy", "blue"),
                     ("load", "QSPI loader\nboot_qspi", "blue"), ("lx", "Linux", "green")], [85, 265, 455, 645], pw=140)
    s.msg("sbi", "boot", "a0 hart ID, a1 FDT")
    s.self_("boot", "init console,\nEnvironment, driver")
    s.self_("boot", "distro_bootcmd,\nbootcmd_qspi")
    s.msg("boot", "load", "run boot_qspi")
    s.self_("load", "check_dtb, check_kernel,\nget_rootfs_size")
    s.alt("nguồn hợp lệ", "boot", "lx")
    s.self_("load", "cp.b DTB, Image,\ninitramfs")
    s.msg("load", "lx", "booti Kernel,\ninitrd, FDT")
    s.else_("lỗi nguồn, copy hoặc booti trả về")
    s.msg("load", "boot", "boot_errmsg,\nrun boot_fail", dashed=True)
    s.self_("boot", "in lỗi, về console")
    s.end()
    return "Trình tự boot raw QSPI của baseline phát triển, chưa có bước xác thực", s


def s3_7():
    f = Fig("s3_7", "block")
    C, R = 230, 540
    r = Rows(20, 40)
    y0 = r.add(0, H); y1 = r.add(1, H); y2 = r.add(2, H); y3 = r.add(3, DH); y4 = r.add(4, H)
    at(f, "otp", "OTP của RoT\nkhóa xác thực", C, y0, 240)
    at(f, "bun", "RoT xác thực bundle\nOpenSBI, U-Boot, DTB", C, y1, 240, role="yellow", dashed=True)
    at(f, "fit", "RoT xác thực toàn bộ FIT\nKernel, DTB, initramfs", C, y2, 240, role="yellow", dashed=True)
    f.note("sig", "Chữ ký FIT của U-Boot là lớp\nkiểm tra tùy chọn trong bootm", R - 115, y2 - 26, 230, 52)
    at(f, "dec", "RoT trả PASS?", C, y3, DW, DH, ftype="decision")
    at(f, "stop", "Dừng boot\nkhông fallback", R, y3, 220, role="orange")
    at(f, "boot", "bootm trên vùng\nđã xác thực", C, y4, 240, role="green")
    f.note("gap", "Từ PASS tới khi bootm copy xong\nkhông ghi vào vùng FIT", R - 115, y4 - 26, 230, 52)
    f.edge("otp", "bun", "kiểm chữ ký")
    f.edge("bun", "fit", "U-Boot tin cậy\ngửi VERIFY_IMAGE")
    f.edge("fit", "dec")
    f.edge("dec", "boot", "Có", pos=-0.3)
    f.edge("dec", "stop", "Không", "r", "l")
    return "Chuỗi tin cậy: RoT xác thực bundle OpenSBI, U-Boot và toàn bộ FIT Linux", f


def s3_8():
    s = Seq("s3_8", [("rot", "RoT-FW", "yellow"), ("fsbl", "FSBL\nM-mode", "blue"), ("sbi", "OpenSBI\nM-mode", "blue"),
                     ("ub", "U-Boot\nS-mode", "blue"), ("lx", "Linux\nS-mode", "green")],
            [70, 215, 360, 505, 650], pw=124)
    s.self_("rot", "xác thực FSBL")
    s.msg("rot", "fsbl", "nhả core 0")
    s.msg("fsbl", "rot", "REPORT\n(step FSBL)")
    s.msg("fsbl", "rot", "VERIFY\nbundle")
    s.note("Bundle: OpenSBI, U-Boot, DTB.\nRoT-FW chưa hỗ trợ FIT_META", "rot", "fsbl", w=230)
    s.msg("rot", "fsbl", "info 0,\nkhóa bundle", dashed=True)
    s.msg("fsbl", "sbi", "chuyển\nđiều khiển")
    s.msg("sbi", "ub", "a0 hart ID\na1 FDT")
    s.msg("ub", "rot", "REPORT\n(step TBD)")
    s.msg("ub", "rot", "GET_VERSION\nGET_BOOT_STATE")
    s.self_("ub", "nạp FIT đã ký\nvào DDR")
    s.msg("ub", "rot", "VERIFY FIT\n(KERNEL)")
    s.msg("rot", "ub", "info 0, PASS", dashed=True)
    s.msg("ub", "lx", "bootm go")
    s.msg("lx", "rot", "REPORT\n(driver TBD)")
    s.self_("rot", "OS_RUNNING")
    return "Trình tự secure boot toàn hệ thống không SPL; số step theo boot profile RoT là TBD", s


def s3_9():
    f = Fig("s3_9", "block")
    U, M, R = 120, 410, 690
    ys = [80, 170, 260, 350]
    f.group("g_ub", "U-Boot, S-mode", 20, 10, 200, 382)
    f.group("g_rot", "RoT-FW", 600, 10, 180, 382)
    at(f, "loader", "Image Loader\nnạp FIT đã ký", U, ys[0], 170, role="yellow", dashed=True)
    at(f, "gate", "Security Gate\nPASS mới bootm", U, ys[1], 170, role="yellow", dashed=True)
    at(f, "bsc", "Boot Service\nClient", U, ys[2], 170, role="yellow", dashed=True)
    at(f, "mc", "Mailbox Client\npolling, timeout", U, ys[3], 170, role="yellow", dashed=True)
    at(f, "ddr", "DDR dùng chung\nheader và FIT", M, ys[0], 170)
    at(f, "mbx", "Boot mailbox n = 0\nthanh ghi MMIO", M, ys[3], 170)
    at(f, "sec", "sec_image\nheader, chữ ký", R, ys[0], 160)
    at(f, "svc", "svc_boot\nverify, report", R, ys[1], 160)
    at(f, "disp", "mbx_dispatch\nkiểm CMD", R, ys[2], 160)
    at(f, "tr", "mbx_transport", R, ys[3], 160)
    for a, b in (("loader", "gate"), ("gate", "bsc"), ("bsc", "mc")):
        f.edge(a, b)
    for a, b in (("tr", "disp"), ("disp", "svc"), ("svc", "sec")):
        f.edge(a, b, ex="t", en="b")
    f.edge("loader", "ddr", "ghi FIT\nclean cache", "r", "l")
    f.edge("sec", "ddr", "DMA đọc", "l", "r")
    f.edge("mc", "mbx", "MMIO 32-bit", "r", "l")
    f.edge("mbx", "tr", "request\nresponse", "r", "l", both=True)
    return "Kết nối U-Boot S-mode với RoT-FW qua boot mailbox và DDR dùng chung", f


# --------------------------------------------------------------------------- S4
def s4_2():
    f = Fig("s4_2", "flowchart")
    C, R = 190, 480
    r = Rows(20, 30)
    y = [r.add(0, H), r.add(1, H), r.add(2, DH), r.add(3, H), r.add(4, DH), r.add(5, H), r.add(6, DH), r.add(7, H)]
    at(f, "s", "Bắt đầu: run\nboot_qspi", C, y[0], 200, ftype="start")
    at(f, "chk", "Kiểm tra DTB, Image\nvà initramfs tại QSPI", C, y[1], 220)
    at(f, "d1", "Metadata nguồn\nhợp lệ?", C, y[2], DW, DH, ftype="decision")
    at(f, "cp", "Tính kích thước\nvà cp.b ba artifact", C, y[3], 220)
    at(f, "d2", "cp.b thành công?", C, y[4], DW, DH, ftype="decision")
    at(f, "bi", "Gọi booti Kernel,\ninitramfs, FDT", C, y[5], 220)
    at(f, "d3", "booti trả quyền\nvề U-Boot?", C, y[6], DW, DH, ftype="decision")
    at(f, "ok", "Kết thúc: Linux\nnhận quyền", C, y[7], 200, role="green", ftype="end")
    at(f, "fail", "Kết thúc: boot_fail\nin lỗi, về console", R, y[4], 210, 64, role="orange", ftype="end")
    f.note("tok", "Token lỗi: no_valid_dtb_at_,\nno_riscv_image_at_,\ninitrd_size_missing_in_source_dtb,\nbooti_returned",
           R - 125, y[0] - 24, 250, 92)
    for a, b in (("s", "chk"), ("chk", "d1"), ("cp", "d2"), ("bi", "d3")):
        f.edge(a, b)
    f.edge("d1", "cp", "Có", pos=-0.3)
    f.edge("d2", "bi", "Có", pos=-0.3)
    f.edge("d3", "ok", "Không", pos=-0.3)
    f.edge("d1", "fail", "Không", "r", "t", side="above", pos=-0.6)
    f.edge("d2", "fail", "Không", "r", "l")
    f.edge("d3", "fail", "Có", "r", "b", side="above", pos=-0.6)
    return "Kiểm tra, copy và handoff trên đường raw QSPI", f


def s4_3():
    f = Fig("s4_3", "flowchart")
    C, R = 190, 470
    r = Rows(20, 28)
    y = [r.add(i, h) for i, h in enumerate([H, H, DH, H, 34, DH, H, DH, H, H])]
    at(f, "s", "Bắt đầu: khởi tạo\nEnvironment", C, y[0], 200, ftype="start")
    at(f, "rd", "Đọc bản A 0x00700000\nvà bản B 0x00780000", C, y[1], 230, ftype="data")
    at(f, "d1", "Có bản CRC\nhợp lệ?", C, y[2], DW, DH, ftype="decision")
    at(f, "sel", "Chọn bản active\nhợp lệ", C, y[3], 210)
    at(f, "def", "Dùng Environment\nmặc định", R, y[2], 210, role="yellow")
    f.node("a_s", "A", R - 17, y[4] - 17, 34, 34, ftype="onpage")
    f.node("a_r", "A", C - 17, y[4] - 17, 34, 34, ftype="onpage")
    f.cells[-1].set("connectorRole", "receive"); f.cells[-2].set("connectorRole", "send")
    at(f, "d2", "Có lệnh saveenv?", C, y[5], DW, DH, ftype="decision")
    at(f, "use", "Kết thúc: dùng\nEnvironment đã nạp", R, y[5], 210, 64, ftype="end")
    at(f, "wr", "Xoá và ghi bản\nkhông active", C, y[6], 210)
    at(f, "d3", "Readback đúng?", C, y[7], DW, DH, ftype="decision")
    at(f, "keep", "Kết thúc: giữ bản\nactive cũ", R, y[7], 210, 64, role="orange", ftype="end")
    at(f, "flag", "Đổi cờ active\nsang bản mới", C, y[8], 210)
    at(f, "ok", "Kết thúc: lưu xong", C, y[9], 210, role="green", ftype="end")
    for a, b in (("s", "rd"), ("rd", "d1"), ("sel", "a_r"), ("a_r", "d2"), ("wr", "d3"), ("flag", "ok")):
        f.edge(a, b)
    f.edge("d1", "sel", "Có", pos=-0.3)
    f.edge("d1", "def", "Không", "r", "l")
    f.edge("def", "a_s")
    f.edge("d2", "wr", "Có", pos=-0.3)
    f.edge("d2", "use", "Không", "r", "l")
    f.edge("d3", "flag", "Có", pos=-0.3)
    f.edge("d3", "keep", "Không", "r", "l")
    return "Nguyên lý chọn và cập nhật redundant Environment", f


def s4_4():
    f = Fig("s4_4", "flowchart")
    C, R = 225, 520
    r = Rows(52, 26)
    y = [r.add(i, h) for i, h in enumerate([H, H, H, H, H])]
    r.y += 44
    y += [r.add(5, H), r.add(6, DH), r.add(7, H)]
    f.group("g_host", "Host", 20, 14, 610, y[4] + H / 2 + 16 - 14)
    f.group("g_tgt", "Target: U-Boot với RoT", 20, y[5] - H / 2 - 40, 610, y[7] + H / 2 + 16 - (y[5] - H / 2 - 40))
    at(f, "s", "Bắt đầu: build\ntrên host", C, y[0], 210, ftype="start")
    at(f, "its", "Viết linux.its: Kernel,\nDTB, initramfs", C, y[1], 250)
    at(f, "mk", "Tạo FIT bằng mkimage\n(tùy chọn ký U-Boot)", C, y[2], 250)
    at(f, "sign", "Ký RoT: make_manifest.py\nrồi sign_image.py", C, y[3], 250)
    at(f, "fl", "Ghi linux.itb.signed\nvào PS QSPI", C, y[4], 250)
    at(f, "ver", "Nạp file ký vào DDR\nvà gửi VERIFY_IMAGE", C, y[5], 250, role="yellow", dashed=True)
    at(f, "dec", "RoT trả PASS?", C, y[6], DW, DH, ftype="decision")
    at(f, "ok", "Kết thúc: bootm\nfit_addr#conf", C, y[7], 220, role="green", ftype="end")
    at(f, "stop", "Kết thúc: dừng boot\nkhông fallback", R, y[6], 210, 64, role="orange", ftype="end")
    for a, b in (("s", "its"), ("its", "mk"), ("mk", "sign"), ("sign", "fl"), ("fl", "ver"), ("ver", "dec")):
        f.edge(a, b)
    f.edge("dec", "ok", "Có", pos=-0.3)
    f.edge("dec", "stop", "Không", "r", "l")
    return "Chuỗi tạo FIT trên host, ký RoT, ghi QSPI, rồi U-Boot verify và bootm", f


def s4_5():
    f = Fig("s4_5", "state")
    C, LX, RX = 385, 175, 595
    SW, SH = 230, 60
    f.initial("i0", C - 8, 20)
    at(f, "idle", "IDLE\nU-Boot được ghi request", C, 90, SW, SH)
    at(f, "busy", "BUSY\nchỉ đọc STATUS, ABORT", C, 240, SW, SH)
    at(f, "rsp", "RSP_READY\nđọc RDATA rồi RSP_ACK", LX, 400, SW, SH)
    at(f, "ab", "ABORT_PEND\nchờ BUSY 0, timeout", RX, 400, SW, SH, role="orange")
    f.edge("i0", "idle")
    f.edge("idle", "busy", "U-Boot ghi CMD")
    f.edge("busy", "rsp", "RoT ghi\nresponse", "l", "t", side="above", pos=-0.4)
    f.edge("busy", "ab", "timeout: U-Boot\nghi ABORT", "r", "t", side="above", pos=-0.4)
    f.edge("rsp", "idle", "U-Boot ghi\nRSP_ACK", "l", "l", side="right", points=[(30, 400), (30, 90)])
    f.edge("ab", "idle", "RoT xác nhận\nabort", "r", "r", side="left", points=[(740, 400), (740, 90)])
    f.edge("ab", "rsp", "response tới\ntrước abort (OP-01)", (0, 0.75), (1, 0.75), side="below", dashed=True)
    return "Trạng thái kênh boot mailbox và hành động U-Boot được phép ở từng trạng thái", f


def s4_6():
    s = Seq("s4_6", [("ub", "U-Boot\nrot_submit()", "blue"), ("mbx", "Boot mailbox", "blue"),
                     ("rot", "RoT-FW", "yellow"), ("ddr", "DDR", "blue")], [85, 290, 495, 660], pw=140)
    s.self_("ub", "clean cache vùng RoT đọc")
    s.msg("ub", "mbx", "đọc STATUS tới BUSY = 0")
    s.msg("ub", "mbx", "ghi PARAM, ADDR1, ADDR2")
    s.msg("ub", "mbx", "fence, ghi CMD sau cùng")
    s.msg("mbx", "rot", "request, BUSY = 1")
    s.msg("rot", "ddr", "DMA đọc header\nvà payload")
    s.self_("rot", "kiểm header,\nchữ ký")
    s.msg("rot", "mbx", "RSP_READY\nRDATA, STATUS", dashed=True)
    s.note("U-Boot polling STATUS, không IRQ", "ub", "mbx")
    s.alt("RSP_READY trước timeout", "ub", "mbx")
    s.msg("ub", "mbx", "đọc STATUS, RDATA")
    s.msg("ub", "mbx", "ghi CTRL.RSP_ACK")
    s.msg("mbx", "ub", "BUSY = 0, IDLE", dashed=True)
    s.else_("hết timeout")
    s.msg("ub", "mbx", "ghi CTRL.ABORT")
    s.msg("mbx", "ub", "BUSY = 0", dashed=True)
    s.self_("ub", "trả timeout,\nchặn handoff")
    s.end()
    return "Trình tự một giao dịch Boot Service do rot_submit thực hiện", s


def s4_7():
    f = Fig("s4_7", "flowchart")
    C, R, FAR = 210, 505, 680
    r = Rows(20, 26)
    hs = [H, H, DH, H, DH, H, DH, H, H, DH, H, H]
    y = [r.add(i, h) for i, h in enumerate(hs)]
    at(f, "s", "Bắt đầu: U-Boot\nkhởi tạo xong", C, y[0], 210, ftype="start")
    at(f, "rep", "Gửi lệnh\nREPORT_STAGE_COMPLETE", C, y[1], 240)
    at(f, "d1", "REPORT PASS?", C, y[2], DW, DH, ftype="decision")
    at(f, "st", "Đọc GET_VERSION\nvà GET_BOOT_STATE", C, y[3], 240)
    at(f, "d2", "Version và\nstate khớp?", C, y[4], DW, DH, ftype="decision")
    at(f, "hdr", "Đọc header FIT\ntừ PS QSPI", C, y[5], 240, ftype="data")
    at(f, "d3", "load_address và\nrange hợp lệ?", C, y[6], DW, DH, ftype="decision")
    at(f, "cp", "Copy FIT, đẩy\nD-cache ra DDR", C, y[7], 240)
    at(f, "vr", "Gửi VERIFY_IMAGE\n(KERNEL, START 0)", C, y[8], 240)
    at(f, "d4", "STATUS sạch,\ninfo bằng 0?", C, y[9], DW, DH, ftype="decision")
    at(f, "bm", "Chạy bootm\nfit_addr#conf", C, y[10], 240, role="green")
    at(f, "ok", "Kết thúc: bootm go\nsang Linux", C, y[11], 220, role="green", ftype="end")
    at(f, "f1", "Kết thúc: dừng boot\nfail-closed", R, y[3], 210, 64, role="orange", ftype="end")
    at(f, "rt", "Policy cho\nthử lại?", R, y[9], 190, DH, role="yellow", ftype="decision")
    at(f, "f2", "Kết thúc: dừng boot\nkhông fallback", R, y[7], 210, 64, role="orange", ftype="end")
    for a, b in (("s", "rep"), ("rep", "d1"), ("st", "d2"), ("hdr", "d3"), ("cp", "vr"), ("vr", "d4"), ("bm", "ok")):
        f.edge(a, b)
    f.edge("d1", "st", "Có", pos=-0.3)
    f.edge("d2", "hdr", "Có", pos=-0.3)
    f.edge("d3", "cp", "Có", pos=-0.3)
    f.edge("d4", "bm", "Có", pos=-0.3)
    f.edge("d1", "f1", "Không", "r", "t", side="above", pos=-0.6)
    f.edge("d2", "f1", "Không", "r", "b", side="above", pos=-0.6)
    f.edge("d3", "f2", "Không", "r", "t", side="above", pos=-0.6)
    f.edge("d4", "rt", "Không", "r", "l")
    f.edge("rt", "f2", "Không", "t", "b", side="right")
    f.edge("rt", "hdr", "Có: nạp lại,\nVERIFY lại", "r", "r", side="left",
           points=[(FAR, y[9]), (FAR, y[5])], pos=0.15)
    return "Secure boot trong U-Boot: REPORT trước, RoT xác thực toàn bộ FIT, rồi mới bootm", f


FIGS = {k: v for k, v in globals().items() if k[:1] == "s" and k[1:2].isdigit() and callable(v)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rc = 0
    for name in a.names or sorted(FIGS):
        caption, fig = FIGS[name]()
        dst = a.out / f"{name}_{slug(caption)}.drawio"
        if dst.exists() and not a.force:
            print(f"SKIP {dst.name}: đã có, dùng --force"); continue
        w, h = fig.save(dst)
        for p in fig.problems:
            print("  LAYOUT:", p); rc = 1
        print(f"OK   {name} {w:.0f}x{h:.0f} -> {dst.name}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
