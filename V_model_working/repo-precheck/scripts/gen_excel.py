"""(cicdx.stdspec.excel: bản trong nền tảng của tools/gen_excel.py của chuẩn BBSOC_EVT_CICD_Module-CI-Standard.)

Sinh các file Excel của chuẩn bàn giao module CI/CD, theo thể thức tài liệu kỹ thuật của công ty
(QĐ 408/QĐ-VSI-TH: Times New Roman, đơn vị ban hành, khung mức mật, kiểm soát tài liệu) và tên file theo
REPO-NAMING-STD.

    python3 tools/gen_excel.py [<thư mục của chuẩn>]     (cần openpyxl; mặc định: thư mục cha của tools/)

Ghi:
    templates/excel/MASANPHAM_GiaiDoan_Module_<TenHoSo>_V0.1.xlsx   mẫu trống
        Unit-, Integration-, System-Test-Specification   đặc tả test (UTS, ITS, STS), team viết
        HW-CI-Data                                       thông tin phần cứng để CI dựng simulation và chạy board
    templates/repo-*/docs/testspecs/BBSOC_EVT_NPU_<TenHoSo>_V0.1.xlsx   bản đã điền cho từng repo mẫu (D-43)

Báo cáo (UTR, ITR, STR) không có mẫu riêng: to_report() điền kết quả của một lần chạy vào file đặc tả.
"""
from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.page import PageMargins


# ---------------------------------------------------------------------------------------------- thể thức
FONT = "Times New Roman"
ORG_PARENT = "TẬP ĐOÀN CÔNG NGHIỆP - VIỄN THÔNG QUÂN ĐỘI"
ORG = "TRUNG TÂM BÁN DẪN VIETTEL"
CLASSIFICATION = "LƯU HÀNH NỘI BỘ"
NOTICE = "Tài liệu này thuộc sở hữu của Viettel. Việc phát tán, sử dụng trái phép bị nghiêm cấm"

NAVY = "1F3A68"
SLATE = "5B6B83"                                          # nhãn dòng do CI điền ở trang Bìa
BLUE, BLUE_CI = "2F5597", "4A7CC9"                        # tiêu đề bảng: team điền, CI điền
GREY_TEXT = "595959"
LINE = Side(style="thin", color="7F7F7F")
BOX = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)
MEDIUM = Side(style="medium", color="000000")
FILL_HEAD = PatternFill("solid", fgColor=BLUE)
FILL_CI = PatternFill("solid", fgColor=BLUE_CI)
FILL_PASS = PatternFill("solid", fgColor="00B050", bgColor="00B050")       # Đạt: xanh lá
FILL_FAIL = PatternFill("solid", fgColor="E02B2B", bgColor="E02B2B")       # Lỗi, Không đạt: đỏ
FILL_WARN = PatternFill("solid", fgColor="FFC000", bgColor="FFC000")       # Bỏ qua, Chưa chạy, Chưa đủ: vàng
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
SAMPLE = "Dòng mẫu, xoá trước khi push"                   # đánh dấu dòng mẫu ở các bảng team điền (DOC-SAMPLE)
TOP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(wrap_text=True, horizontal="center", vertical="center")
CENTER_TOP = Alignment(wrap_text=True, horizontal="center", vertical="top")
LEFT_MID = Alignment(wrap_text=True, vertical="center")
TAB_TEAM, TAB_CI, TAB_INFO = NAVY, "A6A6A6", "D9D9D9"     # màu tab: team điền, CI điền, chỉ đọc


def font(size=11, bold=False, italic=False, color="000000"):
    return Font(name=FONT, size=size, bold=bold, italic=italic, color=color)


def grey(ws, first: int, last: int, ncols: int, size: int = 11):
    """Chữ xám nghiêng cho các dòng mẫu."""
    for r in range(first, last + 1):
        for c in range(1, ncols + 1):
            ws.cell(row=r, column=c).font = font(size, italic=True, color=GREY_TEXT)


def whiten(wb, extra: int = 30):
    """Nền trắng cho mọi trang: lưới đã tắt, thêm nền trắng ở các cột và ô để trình xem nào cũng hiện như trang giấy."""
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        for i in range(1, ws.max_column + extra + 1):
            cd = ws.column_dimensions[get_column_letter(i)]
            cd.fill = FILL_WHITE
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
            for c in row:
                if c.fill is None or c.fill.fill_type is None:
                    c.fill = FILL_WHITE


# ---------------------------------------------------------------------------------------------- tên file
# REPO-NAMING-STD: MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.xlsx
DOC_NAMES = {"UT": ("Unit-Test-Specification", "Unit-Test-Report"),
             "IT": ("Integration-Test-Specification", "Integration-Test-Report"),
             "ST": ("System-Test-Specification", "System-Test-Report")}
HW_DOC = "HW-CI-Data"
EXAMPLE_PREFIX = "BBSOC_EVT_NPU"            # repo mẫu: sản phẩm BBSOC, giai đoạn EVT, subsystem NPU
TEMPLATE_PREFIX = "MASANPHAM_GiaiDoan_Module"


def doc_file(prefix: str, doc_name: str, version: str = "V0.1") -> str:
    return f"{prefix}_{doc_name}_{version}.xlsx"


# mức: (viết tắt, tên tiếng Anh, tên tiếng Việt, env được phép, loại ID được kiểm, tài liệu thiết kế, phạm vi)
LEVELS = {
    "UT": ("UTS", "Unit Test Specification", "Đặc tả unit test", ["host", "sim"], "DD", "DDS",
           "Test đúng một hàm. Mọi hàm mà hàm đó gọi (cùng module, module khác, HAL, thanh ghi) là stub. "
           "Chạy trên host bằng make ut; test cần simulator riêng của module (sim) chạy bằng make ut-sim."),
    "IT": ("ITS", "Integration Test Specification", "Đặc tả integration test", ["host", "sim", "gsim", "fpga"], "AD", "SAD",
           "Các hàm và module gọi nhau thật qua giao diện, không stub giữa chúng. Các tầng chạy lần lượt: host (gọi hàm, "
           "phần cứng là stub; make it) → sim (simulator riêng của module; make it-sim) → gsim → fpga (make "
           "it-programs, mỗi test là build/it/<mã test>.elf); tầng sau chỉ chạy khi tầng trước đạt."),
    "ST": ("STS", "System Test Specification", "Đặc tả system test", ["sim", "gsim", "fpga"], "SR", "SRS",
           "Chạy đủ quy trình của hệ thống end-to-end: trên simulator riêng của module (sim; make st-sim), trên GSIM "
           "rồi trên FPGA (make st-programs, mỗi test là build/st/<mã test>.elf)."),
}
REPORTS = {"UT": ("UTR", "Unit Test Report", "Báo cáo unit test"),
           "IT": ("ITR", "Integration Test Report", "Báo cáo integration test"),
           "ST": ("STR", "System Test Report", "Báo cáo system test")}
DESIGN_DOC = {"UR": "URS", "SR": "SRS", "AD": "SAD", "DD": "DDS"}

# ---------------------------------------------------------------------------------------------- giá trị cố định
PRIORITIES = ["Cao", "Trung bình", "Thấp"]
TEST_TYPES = ["Chức năng", "Giá trị biên", "Xử lý lỗi", "Hiệu năng", "Tải và độ bền", "Regression"]
MODES = ["Tự động", "Thủ công"]
STATUSES = ["Đạt", "Lỗi", "Bỏ qua", "Chưa chạy"]
STATUS_VI = {"pass": "Đạt", "fail": "Lỗi", "skipped": "Bỏ qua", "not_run": "Chưa chạy"}
CONCLUSIONS = ["Đạt", "Không đạt", "Chưa đủ"]
SEVERITIES = ["Nghiêm trọng", "Cao", "Trung bình", "Thấp"]
DEFECT_STATES = ["Mở", "Đang xử lý", "Đã sửa", "Đóng"]
# Board and Bitstream: what a run used, written into the report by CI (the platform picks them, Platform-Redesign-Plan
# 4.3); a specification that names them gets the warning TS-ENV-BOARD
ENV_KINDS = ["Image CI", "Host", "Simulation", "Platform", "Board", "Bitstream", "Công cụ"]
ENV_RUN_ONLY = ("Platform", "Board", "Bitstream")
DOC_STATES = ["Bản nháp", "Đang xem xét", "Đã duyệt"]

# ---------------------------------------------------------------------------------------------- tên trang, tên cột
# Đặc tả (UTS, ITS, STS) và báo cáo (UTR, ITR, STR) có cùng bộ trang và cùng bộ cột: đặc tả là file có các cột
# và trang kết quả còn trống; CI điền kết quả vào thì file thành báo cáo. Bộ import của CI đọc đúng các tên này.
S_COVER, S_CONTROL, S_GUIDE = "Bìa", "Kiểm soát tài liệu", "Hướng dẫn"
S_SCOPE, S_ENV, S_TESTS = "Phạm vi và tiêu chí", "Môi trường test", "Test case"
S_SUMMARY, S_COV, S_TRACE, S_DEFECTS = "Tóm tắt kết quả", "Coverage", "Truy vết", "Lỗi và vấn đề"
S_REFS = "Tài liệu tham chiếu"
TEST_SHEETS = (S_COVER, S_CONTROL, S_SUMMARY, S_SCOPE, S_TESTS, S_COV, S_DEFECTS, S_REFS,
               S_GUIDE, S_ENV, S_TRACE)
CI_SHEETS = (S_SUMMARY, S_COV, S_DEFECTS)                 # CI điền toàn bộ

# (tên cột, khoá nội bộ, bắt buộc, độ rộng). Cột đặc tả: team điền. Cột kết quả: CI hoặc người chạy test tay.
TEST_COLS = [
    ("Mã test", "id", True, 15),
    ("Tên test", "title", True, 24),
    ("Kiểm chứng", "verifies", True, 15),
    ("Môi trường", "env", True, 11),
    ("Ưu tiên", "priority", True, 11),
    ("Loại test", "type", True, 13),
    ("Cách chạy", "mode", True, 10),
    ("Mục tiêu", "objective", True, 28),
    ("Điều kiện trước", "precondition", True, 24),
    ("Dữ liệu vào", "data", False, 20),
    ("Các bước", "steps", True, 32),
    ("Kết quả mong đợi", "expected", True, 30),
    ("Ghi chú", "notes", False, 16),
]
RESULT_COLS = [
    ("Kết quả", "_status", False, 11),
    ("Kết quả thực tế", "_actual", False, 30),
    ("Thời gian (s)", "_time", False, 10),
    ("Ngày chạy", "_date", False, 12),
    ("Lần chạy", "_run", False, 14),
    ("Issue", "_issue", False, 12),
]
ALL_TEST_COLS = TEST_COLS + RESULT_COLS
COL_INDEX = {c[1]: i for i, c in enumerate(ALL_TEST_COLS, 1)}

# Trang Phạm vi và tiêu chí: (khoá, mục, bắt buộc, hướng dẫn điền)
SCOPE_KEYS = [
    ("object", "Đối tượng test", "Có", "Module, thành phần và phiên bản được test.\n"
     "Ví dụ: npu_queue trong src/npu_queue.c, commit được test ghi ở trang Bìa của báo cáo."),
    ("objective", "Mục tiêu", "Có", "Bộ test này chứng minh điều gì.\n"
     "Ví dụ: chứng minh npu_queue_submit và npu_queue_init đúng theo NPU_DD_0001."),
    ("in_scope", "Trong phạm vi", "Có", "Các chức năng, giao diện, mã thiết kế được kiểm.\n"
     "Ví dụ: npu_queue_init, npu_queue_submit với tham số hợp lệ, tham số sai, queue đầy."),
    ("out_scope", "Ngoài phạm vi", "Có", "Phần không kiểm ở mức này và mức nào kiểm phần đó.\n"
     "Ví dụ: ghi thanh ghi thật qua HAL, kiểm ở IT trên simulation (NPU_IT_0001)."),
    ("approach", "Phương pháp", "Có", "Framework, cách stub, cách đo coverage, nơi chạy.\n"
     "Ví dụ: CMocka 1.1.7; hal_write32 là stub; coverage bằng gcovr; chạy trên host bằng make ut."),
    ("entry", "Tiêu chí bắt đầu", "Có", "Điều kiện để bắt đầu chạy.\n"
     "Ví dụ: code build sạch trong image CI; đặc tả đã được người phụ trách review."),
    ("exit", "Tiêu chí đạt", "Có", "Điều kiện để kết luận Đạt.\n"
     "Ví dụ: mọi test Đạt; coverage không dưới ngưỡng; không còn lỗi Nghiêm trọng hoặc Cao đang mở."),
    ("cov_line", "Ngưỡng coverage dòng (%)", "Khi UT phần mềm",
     "Số từ 0 đến 100. Bắt buộc với UT của repo phần mềm, firmware; để trống nếu mức này không đo coverage.\n"
     "Ví dụ: 90"),
    ("cov_branch", "Ngưỡng coverage nhánh (%)", "Không", "Số từ 0 đến 100; để trống nếu không đặt ngưỡng.\n"
     "Ví dụ: 80"),
    ("suspend", "Tiêu chí tạm dừng và chạy lại", "Không", "Khi nào dừng chạy và điều kiện chạy lại.\n"
     "Ví dụ: dừng khi build lỗi hoặc board hỏng; chạy lại toàn bộ sau khi sửa."),
    ("risks", "Rủi ro và giả định", "Không", "Giới hạn của môi trường test, phần chưa kiểm được.\n"
     "Ví dụ: stub HAL không mô phỏng độ trễ ghi thanh ghi."),
]
SCOPE_COLS = [("Mục", "", False, 28), ("Nội dung", "", False, 60), ("Bắt buộc", "", False, 10),
              ("Hướng dẫn điền và ví dụ", "", False, 54)]
# ví dụ cho bảng thông tin ở trang Bìa (cột Ví dụ, chỉ có trong mẫu trống; báo cáo bỏ cột này)
COVER_EXAMPLE = {"title": "npu_queue", "number": "BBSOC_EVT_NPU_Unit-Test-Specification", "doc_version": "V0.1",
                 "date": "2026-11-09", "status": "Bản nháp", "classification": CLASSIFICATION, "project": "BBSOC",
                 "stage": "EVT", "subsystem": "NPU", "ip": "NPU", "repo": "locnq/npu-queue-c",
                 "owner": "Nguyễn Văn A", "commit": "3f2a9c1 (CI điền)", "ref": "main (CI điền)",
                 "run": "#215 (CI điền)", "conclusion": "Đạt (CI điền)"}
ENV_COLS = [("Loại", "kind", True, 14), ("Thành phần", "item", True, 28), ("Phiên bản", "version", True, 22),
            ("Ghi chú", "note", False, 44)]
# Test trong code: CI tìm theo quy ước, không có trang cấu hình. Thư mục theo mức; một test có code khi tên hàm
# test hoặc tên file (bỏ đuôi) đúng bằng mã test.
TEST_DIRS = {"UT": ("tests/unit", "tb"), "IT": ("tests/it",), "ST": ("tests/st",)}
REF_COLS = [("Mã", "id", True, 10), ("Tên tài liệu", "title", True, 52), ("Phiên bản", "version", True, 11),
            ("Ghi chú", "note", False, 30)]
COV_COLS = [("Tệp", "", False, 40), ("Số dòng", "", False, 10), ("Dòng đã chạy", "", False, 12),
            ("Coverage dòng (%)", "", False, 13), ("Số nhánh", "", False, 10), ("Nhánh đã chạy", "", False, 12),
            ("Coverage nhánh (%)", "", False, 13)]
TRACE_COLS = [("Mã thiết kế", "", False, 16), ("Tài liệu", "", False, 10), ("Các test kiểm chứng", "", False, 46),
              ("Số test", "", False, 9), ("Kết quả", "", False, 12)]
DEFECT_COLS = [("STT", "", False, 6), ("Mã test", "", False, 15), ("Mô tả", "", False, 52), ("Mức độ", "", False, 13),
               ("Issue", "", False, 14), ("Người xử lý", "", False, 16), ("Trạng thái", "", False, 13),
               ("Ghi chú", "", False, 24)]

# bảng thông tin ở trang bìa: (nhãn, khoá nội bộ). Các dòng lần chạy để trống trong đặc tả, CI điền.
COVER_FIELDS = [("Tên module", "title"), ("Mã tài liệu", "number"), ("Phiên bản", "doc_version"), ("Ngày", "date"),
                ("Trạng thái", "status"), ("Mức mật", "classification"), ("Sản phẩm", "project"),
                ("Giai đoạn", "stage"), ("Module/Subsystem", "subsystem"), ("Mã IP", "ip"), ("Repo", "repo"),
                ("Người phụ trách", "owner")]
COVER_RUN = [("Commit được test", "commit"), ("Branch hoặc tag", "ref"), ("Lần chạy CI", "run"),
             ("Kết luận", "conclusion")]
COVER_SPEC = COVER_FIELDS
RUN_FIELDS = [("Commit được test", "commit"), ("Branch hoặc tag", "ref"), ("Lần chạy CI", "run"),
              ("Ngày chạy", "date"), ("Thời lượng (s)", "duration"), ("Người hoặc hệ thống chạy", "runner")]
METRICS = [("Tổng số test trong đặc tả", "total"), ("Đạt", "passed"), ("Lỗi", "failed"), ("Bỏ qua", "skipped"),
           ("Chưa chạy", "not_run"), ("Tỉ lệ đạt (%)", "pass_rate"), ("Coverage dòng (%)", "coverage_line"),
           ("Coverage nhánh (%)", "coverage_branch"), ("Mã thiết kế được kiểm", "design_total"),
           ("Mã thiết kế đạt", "design_passed"), ("Lỗi Nghiêm trọng hoặc Cao đang mở", "open_major")]


# ---------------------------------------------------------------------------------------------- khung trang
def page_setup(ws, number: str, version: str, landscape: bool = True, a3: bool = False):
    ws.sheet_view.showGridLines = False
    ws.page_setup.paperSize = ws.PAPERSIZE_A3 if a3 else ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.page_margins = PageMargins(left=0.6, right=0.5, top=0.75, bottom=0.7, header=0.3, footer=0.3)
    ws.oddHeader.left.text = f"{number}  {version}"
    ws.oddHeader.left.size = 8
    ws.oddHeader.left.font = f"{FONT},Regular"
    ws.oddHeader.center.text = "Trang &P/&N"
    ws.oddHeader.center.size = 9
    ws.oddHeader.center.font = f"{FONT},Regular"
    ws.oddHeader.right.text = CLASSIFICATION
    ws.oddHeader.right.size = 8
    ws.oddHeader.right.font = f"{FONT},Bold"
    ws.oddFooter.center.text = NOTICE
    ws.oddFooter.center.size = 8
    ws.oddFooter.center.font = f"{FONT},Italic"


def sheet_heading(ws, title: str, number: str, version: str, ncols: int, note: str = ""):
    ws.cell(row=1, column=1, value=title.upper()).font = font(14, bold=True, color=NAVY)
    ws.cell(row=2, column=1, value=f"{number}   {version}   |   {CLASSIFICATION}").font = font(10, italic=True,
                                                                                               color=GREY_TEXT)
    ws.row_dimensions[1].height = 24
    for c in range(1, ncols + 1):
        ws.cell(row=2, column=c).border = Border(bottom=Side(style="thin", color=NAVY))
    if note:
        ws.cell(row=3, column=1, value=note).font = font(10, italic=True, color=GREY_TEXT)


def head_cell(ws, r: int, c: int, text: str, fill=None, size: int = 11):
    """Ô tiêu đề bảng: nền xanh dương, chữ trắng đậm."""
    cell = ws.cell(row=r, column=c, value=text)
    cell.font = font(size, bold=True, color="FFFFFF")
    cell.fill = fill or FILL_HEAD
    cell.alignment, cell.border = CENTER, BOX
    return cell


def table(ws, top: int, cols, rows=(), blank: int = 0, center_cols=(), colored: bool = False, ci_from: int = 0,
          size: int = 11, freeze: str | None = None):
    """Bảng có tiêu đề cột ở dòng `top` (nền xanh dương; cột CI điền từ `ci_from` xanh nhạt hơn); cột bắt buộc có
    dấu *. Trả dòng cuối."""
    for i, (name, _key, req, width) in enumerate(cols, 1):
        fill = FILL_CI if ci_from and i >= ci_from else FILL_HEAD
        head_cell(ws, top, i, name + (" *" if req else ""), fill, size)
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.row_dimensions[top].height = 32
    data = [list(r) for r in rows] + [[None] * len(cols) for _ in range(max(0, blank - len(rows)))]
    for r, row in enumerate(data, top + 1):
        for i in range(1, len(cols) + 1):
            v = row[i - 1] if i - 1 < len(row) else None
            c = ws.cell(row=r, column=i, value=v)
            c.font, c.border = font(size), BOX
            c.alignment = CENTER_TOP if i in center_cols else TOP
            if not isinstance(v, (int, float)):
                c.number_format = "@"
        ws.row_dimensions[r].height = row_height(row, [c[3] for c in cols], 13.5 if size <= 10 else 15.0)
    ws.freeze_panes = freeze or ws.cell(row=top + 1, column=1).coordinate
    ws.print_title_rows = f"{top}:{top}"
    return top + len(data)


def row_height(row, widths, line_pt: float = 15.0) -> float:
    """Chiều cao dòng đủ cho chữ xuống dòng (Excel và LibreOffice không tự giãn dòng của file sinh ra)."""
    lines = 1
    for v, w in zip(row, widths):
        if v is None:
            continue
        chars = max(1.0, w * 0.85)
        lines = max(lines, sum(max(1, -(-len(seg) // int(chars))) for seg in str(v).split("\n")))
    return max(18.0, lines * line_pt + 4)


def dropdown(ws, col: int, first: int, values, last: int = 1000):
    dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
    dv.error, dv.errorTitle = "Chỉ nhận: " + ", ".join(values), "Giá trị không hợp lệ"
    dv.showErrorMessage = True
    ws.add_data_validation(dv)
    dv.add(f"{get_column_letter(col)}{first}:{get_column_letter(col)}{last}")


def number_range(ws, col: int, first: int, last: int, low=0, high=100):
    dv = DataValidation(type="decimal", operator="between", formula1=str(low), formula2=str(high), allow_blank=True)
    dv.error, dv.errorTitle = f"Nhập số từ {low} đến {high}", "Giá trị không hợp lệ"
    dv.showErrorMessage = True
    ws.add_data_validation(dv)
    dv.add(f"{get_column_letter(col)}{first}:{get_column_letter(col)}{last}")


def status_colors(ws, ref: str):
    white, dark = Font(name=FONT, bold=True, color="FFFFFF"), Font(name=FONT, bold=True, color="000000")
    for text, fill, f in (("Đạt", FILL_PASS, white), ("Lỗi", FILL_FAIL, white), ("Không đạt", FILL_FAIL, white),
                          ("Chưa chạy", FILL_WARN, dark), ("Bỏ qua", FILL_WARN, dark), ("Chưa đủ", FILL_WARN, dark)):
        ws.conditional_formatting.add(ref, CellIsRule(operator="equal", formula=[f'"{text}"'], fill=fill, font=f))


# ---------------------------------------------------------------------------------------------- trang chung
def cover(ws, kind_vi: str, kind_en: str, number: str, version: str, values: dict, fields, report: bool = False,
          example: dict | None = None):
    for col, w in zip("ABCDEF", (3, 26, 16, 16, 16, 16)):
        ws.column_dimensions[col].width = w
    page_setup(ws, number, version, landscape=False)
    ws.oddHeader.center.text = ws.oddHeader.left.text = ws.oddHeader.right.text = ""   # bìa: không header
    ws.sheet_properties.tabColor = TAB_TEAM

    def line(row, text, size, bold=False, italic=False, height=None):
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
        c = ws.cell(row=row, column=2, value=text)
        c.font, c.alignment = font(size, bold=bold, italic=italic), CENTER
        if height:
            ws.row_dimensions[row].height = height

    line(2, ORG_PARENT, 13)
    line(3, ORG, 13, bold=True)
    for col in (3, 4, 5):                                        # gạch dưới đơn vị, dài một nửa dòng
        ws.cell(row=4, column=col).border = Border(top=Side(style="thin", color="000000"))
    ws.merge_cells("C6:E6")
    c = ws["C6"]
    c.value, c.font, c.alignment = CLASSIFICATION, font(13, bold=True), CENTER
    for col in "CDE":
        ws[f"{col}6"].border = Border(top=MEDIUM, bottom=MEDIUM, left=MEDIUM if col == "C" else None,
                                      right=MEDIUM if col == "E" else None)
    ws.row_dimensions[6].height = 22
    line(10, kind_vi.upper(), 18, bold=True, height=30)
    line(11, kind_en, 13, italic=True)
    line(12, values.get("title") or "<Tên module>", 14, bold=True, height=22)
    first = 15
    ws.cell(row=first - 1, column=2, value="THÔNG TIN TÀI LIỆU").font = font(11, bold=True, color=NAVY)
    if example:
        ws.cell(row=first - 1, column=5, value="Ví dụ").font = font(11, bold=True, color=GREY_TEXT)
    run_keys = {k for _, k in COVER_RUN}
    for r, (label, key) in enumerate(fields, first):
        a = ws.cell(row=r, column=2, value=label)
        a.font, a.border, a.alignment = font(11, bold=True), BOX, LEFT_MID
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4 if example else 6)
        if example:
            ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=6)
            e = ws.cell(row=r, column=5, value=example.get(key))
            e.font, e.alignment = font(10, italic=True, color=GREY_TEXT), LEFT_MID
        v = {"classification": CLASSIFICATION, "number": number, "doc_version": version}.get(key, values.get(key))
        b = ws.cell(row=r, column=3, value=v if v not in ("",) else None)
        b.font, b.alignment, b.number_format = font(11), LEFT_MID, "@"
        if key in run_keys:                                      # CI điền: chữ nghiêng xám khi còn trống
            a.font = font(11, bold=True, color=SLATE)
        for col in range(3, 7):
            ws.cell(row=r, column=col).border = BOX
        ws.row_dimensions[r].height = 32 if example and key == "number" else 19
        if key == "status" and not report:
            dropdown(ws, 3, r, DOC_STATES, last=r)
        if key == "conclusion":
            b.font = font(12, bold=True)
            status_colors(ws, f"C{r}")
    note = first + len(fields) + 1
    if not report:
        ws.cell(row=note, column=2, value="Mã tài liệu và phiên bản lấy theo tên file; team điền các ô còn lại."
                + (" Các dòng chữ xám (lần chạy, kết luận) do CI điền khi sinh báo cáo."
                   if any(k in run_keys for _l, k in fields) else "")
                + (" Cột Ví dụ chỉ để tham khảo; báo cáo do CI sinh không có cột này." if example else "")
                ).font = font(10, italic=True, color=GREY_TEXT)
        ws.merge_cells(start_row=note, start_column=2, end_row=note + 1, end_column=6)
        ws.cell(row=note, column=2).alignment = TOP


def control(ws, number: str, version: str, date: str = "", author: str = "", change: str = ""):
    page_setup(ws, number, version, landscape=False)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, "Kiểm soát tài liệu", number, version, 4)
    ws.cell(row=4, column=1, value="Phê duyệt").font = font(12, bold=True)
    end = table(ws, 5, [("Vai trò", "", False, 20), ("Họ tên", "", False, 30), ("Chữ ký", "", False, 20),
                        ("Ngày", "", False, 50)],
                [["Người soạn", author or None, None, date or None], ["Người kiểm tra", None, None, None],
                 ["Người phê duyệt", None, None, None]])
    for r in range(6, end + 1):
        ws.row_dimensions[r].height = 30
        ws.cell(row=r, column=1).font = font(11, bold=True)
    top = end + 2
    ws.cell(row=top, column=1, value="Lịch sử sửa đổi").font = font(12, bold=True)
    table(ws, top + 1, [("Phiên bản", "", False, 20), ("Ngày", "", False, 30), ("Người sửa", "", False, 20),
                        ("Nội dung thay đổi", "", False, 50)],
          [[version, date or None, author or None, change or None]], blank=6, center_cols=(1, 2))
    ws.cell(row=top + 9, column=1, value="Bản V1.0, V2.0 là bản đã duyệt: phải có họ tên và ngày của người kiểm "
            "tra và người phê duyệt. Mỗi lần đổi phiên bản thêm một dòng lịch sử.").font = font(10, italic=True,
                                                                                               color=GREY_TEXT)
    ws.freeze_panes = None
    ws.print_title_rows = None


def guide(ws, number: str, version: str, rows, values=()):
    """Trang Hướng dẫn: Mục, Hướng dẫn, Ví dụ; bảng giá trị được phép: Cột, Giá trị, Ví dụ và cách chọn."""
    page_setup(ws, number, version)
    ws.sheet_properties.tabColor = TAB_INFO
    sheet_heading(ws, "Hướng dẫn", number, version, 3)
    end = table(ws, 4, [("Mục", "", False, 22), ("Hướng dẫn", "", False, 78), ("Ví dụ", "", False, 60)], rows)
    for r in range(5, end + 1):
        ws.cell(row=r, column=1).font = font(11, bold=True)
        ws.cell(row=r, column=3).font = font(11, italic=True, color=GREY_TEXT)
    if values:
        top = end + 2
        ws.cell(row=top, column=1, value="Giá trị được phép").font = font(12, bold=True)
        end2 = table(ws, top + 1, [("Cột", "", False, 22), ("Giá trị", "", False, 78), ("Ví dụ và cách chọn", "", False, 60)],
                     values)
        for r in range(top + 2, end2 + 1):
            ws.cell(row=r, column=1).font = font(11, bold=True)
            ws.cell(row=r, column=3).font = font(11, italic=True, color=GREY_TEXT)
    ws.freeze_panes = None
    ws.print_title_rows = None


def kv_rows(ws, top: int, keys, values: dict, number_keys=()):
    """Trang dạng trường: Mục, Nội dung, Bắt buộc, Hướng dẫn điền. Trả dòng cuối."""
    rows = [[label, (values or {}).get(k), req, hint] for k, label, req, hint in keys]
    end = table(ws, top, SCOPE_COLS, rows, center_cols=(3,))
    for r, (k, _label, req, _hint) in zip(range(top + 1, end + 1), keys):
        ws.cell(row=r, column=1).font = font(11, bold=True)
        ws.cell(row=r, column=4).font = font(10, italic=True, color=GREY_TEXT)
        ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 0, 34)
        if k in number_keys:
            number_range(ws, 2, r, r)
            ws.cell(row=r, column=2).number_format = "General"
            ws.cell(row=r, column=2).alignment = Alignment(horizontal="left", vertical="top")
    ws.freeze_panes = None
    return end


# ---------------------------------------------------------------------------------------------- UTS/ITS/STS và UTR/ITR/STR
# ví dụ theo mức: (mã test, mã thiết kế, môi trường, phạm vi, quy tắc tìm test)
LEVEL_EXAMPLE = {
    "UT": ("NPU_UT_0001", "NPU_DD_0001", "host",
           "Test npu_queue_submit; hal_write32 là stub ghi lại địa chỉ và giá trị.",
           "C (CMocka): static void NPU_UT_0001(void **state)\nPython (pytest): def NPU_UT_0001():\n"
           "C++ (GoogleTest): TEST(Queue, NPU_UT_0001)\nRTL: tb/NPU_UT_0001.sv"),
    "IT": ("NPU_IT_0001", "NPU_AD_0001", "gsim",
           "npu_queue gọi HAL MMIO thật, chạy build/it/NPU_IT_0001.elf trên simulation NPU_HW v1.0.1.",
           "tests/it/NPU_IT_0001.c: mỗi file một chương trình, tên file là mã test"),
    "ST": ("NPU_ST_0001", "NPU_SR_0001", "fpga",
           "Nạp firmware, chạy suy luận model tham chiếu từ đầu đến cuối trên board mục tiêu.",
           "tests/st/NPU_ST_0001.c: tên file là mã test"),
}


REF_EXAMPLE = {"DDS": "FW-Detailed-Design", "SAD": "FW-Architecture", "SRS": "System-Requirements"}


def test_guide(level: str):
    code, en, vi, envs, kind, ddoc, scope = LEVELS[level]
    rcode, _ren, rvi = REPORTS[level]
    tid, did, env, ex_scope, ex_code = LEVEL_EXAMPLE[level]
    dirs = " hoặc ".join(f"{d}/" for d in TEST_DIRS[level])
    spec_name, rep_name = DOC_NAMES[level]
    return [
        ("Tài liệu", f"{vi} ({code}) và {rvi.lower()} ({rcode}) dùng chung một bộ trang. Team viết đặc tả; sau mỗi "
                     f"lần chạy, CI điền kết quả vào bản đặc tả của commit được test và lưu thành {rcode}.",
         f"Team viết {code} của npu_queue và commit vào docs/testspecs/. Push lên main: CI chạy test và đính kèm {rcode} vào "
         "lần chạy."),
        ("Phạm vi mức test", scope, ex_scope),
        ("Tên file", f"Đặc tả: docs/testspecs/MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_{spec_name}_Vx.y.xlsx. "
                     f"Báo cáo: cùng tiền tố và phiên bản, TenHoSo là {rep_name}. Theo REPO-NAMING-STD; "
                     "docs/testspecs/ chỉ giữ bản hiện hành, đổi phiên bản là đổi tên file (git mv) trong cùng commit.",
         f"docs/testspecs/BBSOC_EVT_NPU_{spec_name}_V0.1.xlsx\nBáo cáo: BBSOC_EVT_NPU_{rep_name}_V0.1.xlsx"),
        ("Ai điền gì", "Tab xanh đậm: team điền. Tab xám đậm: CI điền khi sinh báo cáo. Tab xám nhạt: chỉ đọc. "
                       "Trong trang Test case, cột tiêu đề xanh đậm là đặc tả (team), cột tiêu đề xanh nhạt là kết quả (CI). "
                       "Cột có dấu * là bắt buộc.",
         "Trang Test case: cột Mã test đến Ghi chú team điền; cột Kết quả đến Issue CI điền."),
        ("Dòng mẫu", f"Mẫu trống có sẵn dòng mẫu chữ xám, cột Ghi chú ghi '{SAMPLE}'. Xoá cả dòng (Delete row) "
                     "rồi nhập dữ liệu thật; precheck và CI báo DOC-SAMPLE nếu còn dòng mẫu. Ở trang CI điền, dòng "
                     "chữ xám là ví dụ, CI xoá khi sinh báo cáo.",
         f"Trang Test case dòng 6, 7 là {tid} mẫu: xem cách viết rồi xoá hai dòng này."),
        (S_COVER, "Điền bảng thông tin tài liệu. Sản phẩm phải trùng MASANPHAM, Phiên bản phải trùng Vx.y trong tên "
                  "file. Các dòng lần chạy và Kết luận để trống, CI điền.",
         "Sản phẩm BBSOC, Giai đoạn EVT, Mã IP NPU, Repo locnq/npu-queue-c, Trạng thái Bản nháp."),
        (S_CONTROL, "Người soạn, người kiểm tra, người phê duyệt và lịch sử sửa đổi. Bản V1.0, V2.0 phải có tên và "
                    "ngày phê duyệt.",
         "Lịch sử: V0.1 | 2026-11-09 | Nguyễn Văn A | Bản đầu tiên.\nBản V1.0: thêm họ tên và ngày của người kiểm tra "
         "và người phê duyệt."),
        (S_SUMMARY, "CI điền: kết luận, thông tin lần chạy, các chỉ số so với ngưỡng, số test theo môi trường, ưu tiên "
                    "và cách chạy.",
         "Kết luận Không đạt: 3/4 test Đạt, 1 Lỗi; coverage dòng 95 % (ngưỡng 90 %)."),
        (S_SCOPE, "Đối tượng, mục tiêu, phạm vi, phương pháp, tiêu chí bắt đầu và tiêu chí đạt. CI đọc ngưỡng coverage "
                  "ở trang này để kết luận báo cáo. Cột Hướng dẫn điền có ví dụ cho từng mục.",
         "Ngưỡng coverage dòng 90, nhánh 80.\nTiêu chí đạt: mọi test Đạt, không còn lỗi Cao đang mở."),
        (S_TESTS, f"Mỗi test một dòng, không để dòng trống ở giữa. Mã test dạng <Mã IP>_{level}_<4 chữ số>, duy nhất, "
                  "không dùng lại mã đã bỏ; hàm test trong code đặt đúng tên này. Kiểm chứng ghi mã "
                  f"{kind} trong {ddoc}, nhiều mã ngăn bằng dấu ;. Các bước: mỗi bước một dòng trong ô (Alt+Enter). "
                  "Cách chạy Thủ công: CI không chạy, người chạy test điền các cột kết quả.",
         f"{tid} | Gửi job hợp lệ | {did} | {env} | Cao | Chức năng | Tự động\n"
         "Các bước: 1. Gọi npu_queue_init. 2. Gọi npu_queue_submit với job 0x42 (mỗi bước một dòng)."),
        ("Test trong code", f"CI tự tìm test trong {dirs} (thư mục tb/ dành cho repo phần cứng). Một test có code khi "
                            "tên hàm test hoặc tên file (bỏ đuôi) đúng bằng mã test. Mỗi test Tự động phải có code; "
                            "mỗi test trong code phải có một dòng ở trang Test case.", ex_code),
        (S_COV, "CI điền coverage từng file khi lần chạy có đo.", "src/npu_queue.c: 40 dòng, 38 đã chạy, 95.0 %."),
        (S_DEFECTS, "CI thêm một dòng cho mỗi test Lỗi hoặc Chưa chạy; team cập nhật mức độ, người xử lý, trạng thái.",
         f"1 | {tid} | Trả NPU_OK thay vì NPU_E_INVAL | Cao | #12 | Nguyễn Văn A | Mở"),
        (S_REFS, f"Tài liệu thiết kế mà các test kiểm chứng ({ddoc} và tài liệu liên quan), ghi mã tài liệu theo "
                 "REPO-NAMING-STD và phiên bản.",
         f"{ddoc} | BBSOC_EVT_NPU_{REF_EXAMPLE[ddoc]} | V0.1"),
        (S_ENV, "Mỗi công cụ một dòng, có phiên bản cụ thể (không ghi latest): image CI, compiler, framework. Không "
                "ghi platform, board, bitstream: platform tự chọn release của IP và board, rồi ghi vào báo cáo của "
                "từng lần chạy.",
         "Image CI | cicdx | theo lần chạy\nCông cụ | gcc | 13.3"),
        (S_TRACE, f"Mỗi mã {kind} được kiểm và các test kiểm nó, lấy từ cột Kiểm chứng; cột Kết quả CI điền.",
         f"{did} | {ddoc} | {tid}, {tid[:-1]}2 | 2 | Đạt"),
        ("Không làm", "Không đổi tên trang, tên cột, thứ tự cột; không gộp ô trong bảng; không chèn dòng tiêu đề nhóm "
                      "giữa các test; không dùng công thức, macro, liên kết ra file khác; không ẩn dòng hay cột.",
         "Muốn nhóm test: dùng cột Loại test hoặc Ưu tiên và bộ lọc ở dòng tiêu đề, không chèn dòng tiêu đề nhóm."),
    ]


def test_values(level: str):
    envs = LEVELS[level][3]
    env_hint = {"UT": "host: chạy trên máy build bằng make ut.",
                "IT": "host: make it trên máy build, phần cứng là stub. gsim: chương trình chạy trên GSIM của release "
                      "phần cứng. fpga: chạy trên board FPGA thật. Ba tầng chạy lần lượt host → gsim → fpga.",
                "ST": "gsim: chạy trên GSIM của release phần cứng. fpga: chạy trên board FPGA thật."}[level]
    return [("Môi trường", ", ".join(envs), env_hint),
            ("Ưu tiên", ", ".join(PRIORITIES), "Cao: chức năng chính, lỗi chặn release. Trung bình: biên và lỗi "
             "thường gặp. Thấp: trường hợp hiếm."),
            ("Loại test", ", ".join(TEST_TYPES), "Gửi job hợp lệ: Chức năng. Queue đầy: Giá trị biên. Tham số NULL: "
             "Xử lý lỗi. Thông lượng job/s: Hiệu năng. Chạy 10 000 job liên tục: Tải và độ bền. Lỗi đã sửa: Regression."),
            ("Cách chạy", ", ".join(MODES), "Tự động: CI chạy và điền kết quả. Thủ công: ví dụ đo bằng máy hiện sóng, "
             "người chạy test điền kết quả."),
            ("Kết quả", ", ".join(STATUSES), "Bỏ qua: test bị skip trong code. Chưa chạy: có trong đặc tả nhưng CI "
             "không thấy kết quả."),
            ("Kết luận (Bìa, Tóm tắt)", "Đạt: mọi test Đạt và đạt tiêu chí ở trang Phạm vi và tiêu chí. Không đạt: có "
             "test Lỗi hoặc coverage dưới ngưỡng. Chưa đủ: không có lỗi nhưng có test Bỏ qua hoặc Chưa chạy.",
             "4/4 Đạt, coverage 95 % (ngưỡng 90 %): Đạt. 4/4 Đạt, coverage 85 %: Không đạt. 3 Đạt, 1 Bỏ qua: Chưa đủ."),
            ("Mức độ lỗi", ", ".join(SEVERITIES), "Nghiêm trọng: treo hoặc hỏng dữ liệu. Cao: sai chức năng chính. "
             "Trung bình: sai ở trường hợp biên. Thấp: thông báo, log."),
            ("Trạng thái lỗi", ", ".join(DEFECT_STATES), "Mở khi CI tạo dòng; Đã sửa khi có commit sửa; Đóng khi lần "
             "chạy sau Đạt."),
            ("Loại môi trường", ", ".join(k for k in ENV_KINDS if k not in ENV_RUN_ONLY),
             "Image CI: cicdx. Công cụ: gcc 13.3. Platform, Board, Bitstream: CI ghi vào báo cáo theo lần chạy "
             "(release của IP, board, SHA-256 của bitstream); đặc tả không ghi."),
            ("Trạng thái tài liệu", ", ".join(DOC_STATES), "Bản nháp: V0.y. Đang xem xét: đã gửi review. Đã duyệt: "
             "chỉ với V1.0, V2.0.")]


def _summary_sheet(ws, number, version, level):
    page_setup(ws, number, version, landscape=False)
    ws.sheet_properties.tabColor = TAB_CI
    widths = (34, 13, 11, 11, 11, 13)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    sheet_heading(ws, S_SUMMARY, number, version, 6, "Trang này do CI điền khi sinh báo cáo. Số liệu chữ xám là ví "
                  "dụ, CI ghi đè.")
    # kết luận
    a = ws.cell(row=5, column=1, value="Kết luận")
    a.font, a.border, a.alignment = font(13, bold=True), BOX, CENTER
    ws.merge_cells("B5:F5")
    ws["B5"].font, ws["B5"].alignment = font(16, bold=True), CENTER
    for col in "BCDEF":
        ws[f"{col}5"].border = BOX
    ws.row_dimensions[5].height = 36
    status_colors(ws, "B5")
    ws.cell(row=6, column=1, value="Đạt: mọi test Đạt và đạt tiêu chí. Không đạt: có test Lỗi hoặc coverage dưới "
            "ngưỡng. Chưa đủ: không lỗi nhưng có test Bỏ qua hoặc Chưa chạy.").font = font(10, italic=True,
                                                                                         color=GREY_TEXT)
    # lần chạy
    r = 8
    ws.cell(row=r, column=1, value="Lần chạy").font = font(12, bold=True)
    head_cell(ws, r + 1, 1, "Mục")
    head_cell(ws, r + 1, 2, "Giá trị")
    ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=6)
    for i, (label, _k) in enumerate(RUN_FIELDS, r + 2):
        ws.cell(row=i, column=1, value=label).font = font(11, bold=True)
        ws.merge_cells(start_row=i, start_column=2, end_row=i, end_column=6)
        for c in range(1, 7):
            ws.cell(row=i, column=c).border = BOX
            ws.cell(row=i, column=c).alignment = LEFT_MID
        ws.cell(row=i, column=2).font = font(11)
        ws.row_dimensions[i].height = 19
    for c in range(3, 7):
        ws.cell(row=r + 1, column=c).border = BOX
    # chỉ số
    r = r + 2 + len(RUN_FIELDS) + 1
    ws.cell(row=r, column=1, value="Chỉ số").font = font(12, bold=True)
    for c, h in enumerate(("Chỉ số", "Giá trị", "Ngưỡng", "Đánh giá"), 1):
        head_cell(ws, r + 1, c, h)
    ws.merge_cells(start_row=r + 1, start_column=4, end_row=r + 1, end_column=6)
    for c in (5, 6):
        ws.cell(row=r + 1, column=c).border = BOX
    for i, (label, _k) in enumerate(METRICS, r + 2):
        ws.cell(row=i, column=1, value=label).font = font(11, bold=True)
        ws.merge_cells(start_row=i, start_column=4, end_row=i, end_column=6)
        for c in range(1, 7):
            ws.cell(row=i, column=c).border = BOX
            ws.cell(row=i, column=c).alignment = CENTER if c > 1 else LEFT_MID
            if c > 1:
                ws.cell(row=i, column=c).font = font(11)
        ws.row_dimensions[i].height = 19
    status_colors(ws, f"D{r + 2}:D{r + 1 + len(METRICS)}")
    # theo nhóm
    r = r + 2 + len(METRICS) + 1
    ws.cell(row=r, column=1, value="Số test theo nhóm").font = font(12, bold=True)
    for c, h in enumerate(("Nhóm", "Tổng", "Đạt", "Lỗi", "Bỏ qua", "Chưa chạy"), 1):
        head_cell(ws, r + 1, c, h)
    groups = ([f"Môi trường: {e}" for e in LEVELS[level][3]] + [f"Ưu tiên: {p}" for p in PRIORITIES]
              + [f"Cách chạy: {m}" for m in MODES])
    for i, g in enumerate(groups, r + 2):
        ws.cell(row=i, column=1, value=g).font = font(11)
        for c in range(1, 7):
            ws.cell(row=i, column=c).border = BOX
            ws.cell(row=i, column=c).alignment = CENTER if c > 1 else LEFT_MID
            if c > 1:
                ws.cell(row=i, column=c).font = font(11)
        ws.row_dimensions[i].height = 18
    _summary_example(ws, level)
    ws.freeze_panes = None


SUMMARY_EXAMPLE = {"conclusion": "Không đạt", "commit": "3f2a9c1", "ref": "main", "run": "#215", "date": "2026-11-09",
                   "duration": 14, "runner": "cicdx (Gitea Actions)",
                   "total": 4, "passed": 3, "failed": 1, "skipped": 0, "not_run": 0, "pass_rate": 75.0,
                   "coverage_line": 95.0, "coverage_branch": 83.3, "design_total": 1, "design_passed": 0,
                   "open_major": 1}
SUMMARY_EXAMPLE_TH = {"coverage_line": (90, "Đạt"), "coverage_branch": (80, "Đạt"), "pass_rate": (100, "Không đạt"),
                      "open_major": (0, "Không đạt")}


def _summary_example(ws, level):
    """Số liệu mẫu chữ xám ở trang Tóm tắt kết quả; to_report xoá trước khi điền."""
    g = font(11, italic=True, color=GREY_TEXT)
    ws["B5"].value, ws["B5"].font = SUMMARY_EXAMPLE["conclusion"], font(16, bold=True, italic=True, color=GREY_TEXT)
    rows = _label_rows(ws)
    for label, key in RUN_FIELDS + METRICS:
        r = rows.get(label)
        if r is None:
            continue
        ws.cell(row=r, column=2, value=SUMMARY_EXAMPLE.get(key)).font = g
        if key in SUMMARY_EXAMPLE_TH:
            th, verdict = SUMMARY_EXAMPLE_TH[key]
            ws.cell(row=r, column=3, value=th).font = g
            ws.cell(row=r, column=4, value=verdict).font = g
    first_env = LEVELS[level][3][0]
    for name, counts in ((f"Môi trường: {first_env}", (4, 3, 1, 0, 0)), ("Ưu tiên: Cao", (2, 1, 1, 0, 0)),
                         ("Ưu tiên: Trung bình", (2, 2, 0, 0, 0)), ("Cách chạy: Tự động", (4, 3, 1, 0, 0))):
        r = rows.get(name)
        if r is not None:
            for c, v in enumerate(counts, 2):
                ws.cell(row=r, column=c, value=v).font = g


def sample_tests(level: str):
    """Hai test mẫu cho mẫu trống, cột Ghi chú là dấu dòng mẫu."""
    tid, did, env, _scope, _disc = LEVEL_EXAMPLE[level]
    t2 = tid[:-1] + "2"
    if level == "UT":
        return [_t(tid, "Gửi job hợp lệ", did, env, "Cao", "Chức năng",
                   "npu_queue_submit nhận job hợp lệ và ghi doorbell.", "Queue vừa init; hal_write32 là stub.",
                   "job = 0x42", "Gọi npu_queue_init.\nGọi npu_queue_submit với job.",
                   "Trả NPU_OK; doorbell ghi 0x42 đúng một lần; count = 1.", notes=SAMPLE),
                _t(t2, "Từ chối tham số sai", did, env, "Cao", "Xử lý lỗi", "Job 0 hoặc queue NULL bị từ chối.",
                   "Queue vừa init; hal_write32 là stub.", "job = 0; queue = NULL",
                   "Gọi submit với job 0.\nGọi submit với queue NULL.",
                   "Cả hai lần trả NPU_E_INVAL; không ghi doorbell.", notes=SAMPLE)]
    if level == "IT":
        return [_t(tid, "Queue và HAL thật trên simulation", did, env, "Cao", "Chức năng",
                   "npu_queue chạy với HAL MMIO thật trên CPU của NPU SoC.", "Simulation NPU_HW v1.0.1 đã duyệt.",
                   None, "make it-programs.\nChạy build/it/NPU_IT_0001.elf trên simulation.",
                   "Chương trình trả 0; gửi được NPU_QUEUE_DEPTH job, job tiếp theo bị từ chối.", notes=SAMPLE),
                _t(t2, "Đo thời gian ghi doorbell", did, "fpga", "Trung bình", "Hiệu năng",
                   "Thời gian từ submit đến khi NPU nhận job.", "Bitstream v1.0.0 đã nạp; máy hiện sóng nối GPIO.",
                   "100 job", "Chạy build/it/NPU_IT_0002.elf.\nĐo độ rộng xung GPIO.",
                   "Trung bình không quá 2 us mỗi job.", mode="Thủ công", notes=SAMPLE)]
    return [_t(tid, "Suy luận model tham chiếu", did, env, "Cao", "Chức năng",
               "Chạy model tham chiếu từ đầu đến cuối và so với kết quả chuẩn.", "Board đã nạp firmware bản phát hành.",
               "Ảnh test chuẩn của model", "Nạp build/st/NPU_ST_0001.elf.\nChờ dòng kết quả trên UART.",
               "In ALL PASS; sai khác so với kết quả chuẩn bằng 0.", notes=SAMPLE),
            _t(t2, "Chạy liên tục 1 giờ", did, env, "Trung bình", "Tải và độ bền",
               "Chạy suy luận lặp lại liên tục trong 1 giờ.", "Như NPU_ST_0001.", None,
               "Nạp build/st/NPU_ST_0002.elf.\nChờ 1 giờ.", "Không treo, không lỗi; in ALL PASS.", notes=SAMPLE)]


def test_doc(path: Path, level: str, ident: dict | None = None, scope: dict | None = None, envs=(), tests=(),
             refs=()):
    """Đặc tả UTS, ITS hoặc STS: cùng bộ trang với báo cáo, các cột và trang kết quả để trống.

    Không truyền tests: mẫu trống, có cột Ví dụ ở trang Bìa và dòng mẫu chữ xám ở các bảng team điền."""
    code, en, vi, allowed, kind, ddoc, _scope = LEVELS[level]
    number, version = path.stem.rsplit("_", 1)
    ident = ident or {}
    blank_tpl = not tests
    tid, did, env_ex, _s, _code = LEVEL_EXAMPLE[level]
    if blank_tpl:
        tests = sample_tests(level)
        envs = envs or [["Image CI", "cicdx", "theo lần chạy", SAMPLE], ["Công cụ", "gcc", "13.3", SAMPLE]]
        refs = refs or [[ddoc, f"BBSOC_EVT_NPU_{REF_EXAMPLE[ddoc]}", "V0.1", SAMPLE]]
    wb = Workbook()
    wb.properties.title = f"{vi} ({code})"
    wb.properties.subject = ident.get("title") or ""
    wb.properties.creator = ident.get("owner") or ""
    wb.properties.keywords = f"{number} {version}"
    wb.active.title = S_COVER
    cover(wb.active, vi, en, number, version, ident, COVER_FIELDS + COVER_RUN,
          example=dict(COVER_EXAMPLE, number=f"BBSOC_EVT_NPU_{DOC_NAMES[level][0]}") if blank_tpl else None)
    control(wb.create_sheet(S_CONTROL), number, version, ident.get("date", ""), ident.get("owner", ""),
            "Bản đầu tiên" if ident else "")
    _summary_sheet(wb.create_sheet(S_SUMMARY), number, version, level)

    ws = wb.create_sheet(S_SCOPE)
    page_setup(ws, number, version)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, S_SCOPE, number, version, len(SCOPE_COLS))
    kv_rows(ws, 4, SCOPE_KEYS, scope or {}, number_keys=("cov_line", "cov_branch"))

    # Test case: A3 ngang; dòng 4 là nhóm cột, dòng 5 là tên cột, dữ liệu từ dòng 6.
    ws = wb.create_sheet(S_TESTS)
    page_setup(ws, number, version, a3=True)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, f"{vi}: {S_TESTS}", number, version, len(ALL_TEST_COLS),
                  "Cột có dấu * là bắt buộc. Cột tiêu đề xanh đậm: team điền. Cột tiêu đề xanh nhạt: CI hoặc người chạy "
                  "test tay điền." + (" Dòng chữ xám là dòng mẫu: xoá cả dòng trước khi push." if blank_tpl else ""))
    n_spec = len(TEST_COLS)
    ws.merge_cells(start_row=4, start_column=1, end_row=4, end_column=n_spec)
    head_cell(ws, 4, 1, "ĐẶC TẢ (team điền)", FILL_HEAD)
    ws.merge_cells(start_row=4, start_column=n_spec + 1, end_row=4, end_column=len(ALL_TEST_COLS))
    head_cell(ws, 4, n_spec + 1, "KẾT QUẢ (CI điền)", FILL_CI)
    for c in range(1, len(ALL_TEST_COLS) + 1):
        ws.cell(row=4, column=c).border = BOX
    ws.row_dimensions[4].height = 20
    rows = [list(t) + [None] * len(RESULT_COLS) for t in tests]
    status_col = COL_INDEX["_status"]
    centered = tuple(COL_INDEX[k] for k in ("env", "priority", "type", "mode", "_status", "_time", "_date"))
    end = table(ws, 5, ALL_TEST_COLS, rows, blank=max(0, 25 - len(rows)) + len(rows), center_cols=centered,
                colored=True, ci_from=status_col, size=10, freeze="C6")
    if blank_tpl:
        grey(ws, 6, 5 + len(rows), len(ALL_TEST_COLS), 10)
    ws.print_title_rows = "4:5"
    dropdown(ws, COL_INDEX["env"], 6, allowed)
    dropdown(ws, COL_INDEX["priority"], 6, PRIORITIES)
    dropdown(ws, COL_INDEX["type"], 6, TEST_TYPES)
    dropdown(ws, COL_INDEX["mode"], 6, MODES)
    dropdown(ws, status_col, 6, STATUSES)
    status_colors(ws, f"{get_column_letter(status_col)}6:{get_column_letter(status_col)}1000")
    ws.cell(row=6, column=COL_INDEX["_time"]).number_format = "0.00"
    ws.auto_filter.ref = f"A5:{get_column_letter(len(ALL_TEST_COLS))}{end}"

    ws = wb.create_sheet(S_COV)
    page_setup(ws, number, version)
    ws.sheet_properties.tabColor = TAB_CI
    sheet_heading(ws, S_COV, number, version, len(COV_COLS), "Trang này do CI điền khi lần chạy có đo coverage. "
                  "Dòng chữ xám là ví dụ, CI xoá khi sinh báo cáo.")
    table(ws, 4, COV_COLS, [["src/npu_queue.c", 40, 38, 95.0, 12, 10, 83.3], ["Tổng", 40, 38, 95.0, 12, 10, 83.3]],
          blank=6, center_cols=(2, 3, 4, 5, 6, 7))
    grey(ws, 5, 6, len(COV_COLS))

    ws = wb.create_sheet(S_DEFECTS)
    page_setup(ws, number, version)
    ws.sheet_properties.tabColor = TAB_CI
    sheet_heading(ws, S_DEFECTS, number, version, len(DEFECT_COLS),
                  "CI thêm một dòng cho mỗi test Lỗi hoặc Chưa chạy; team cập nhật mức độ, người xử lý và trạng thái. "
                  "Dòng chữ xám là ví dụ, CI xoá khi sinh báo cáo.")
    table(ws, 4, DEFECT_COLS, [[1, tid[:-1] + "2", "Trả NPU_OK thay vì NPU_E_INVAL khi job = 0.", "Cao", "#12",
                                "Nguyễn Văn A", "Mở", "Ví dụ"]], blank=6, center_cols=(1, 4, 7))
    grey(ws, 5, 5, len(DEFECT_COLS))
    dropdown(ws, 4, 5, SEVERITIES)
    dropdown(ws, 7, 5, DEFECT_STATES)

    ws = wb.create_sheet(S_REFS)
    page_setup(ws, number, version, landscape=False)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, S_REFS, number, version, len(REF_COLS))
    table(ws, 4, REF_COLS, refs, blank=5, center_cols=(1, 3))
    if blank_tpl:
        grey(ws, 5, 4 + len(refs), len(REF_COLS))

    guide(wb.create_sheet(S_GUIDE), number, version, test_guide(level), test_values(level))

    ws = wb.create_sheet(S_ENV)
    page_setup(ws, number, version, landscape=False)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, S_ENV, number, version, len(ENV_COLS))
    table(ws, 4, ENV_COLS, envs, blank=8)
    if blank_tpl:
        grey(ws, 5, 4 + len(envs), len(ENV_COLS))
    dropdown(ws, 1, 5, ENV_KINDS)

    by_req: dict = {}
    for t in tests:
        for req in str(t[2] or "").split(";"):
            if req.strip():
                by_req.setdefault(req.strip(), []).append(t[0])
    ws = wb.create_sheet(S_TRACE)
    page_setup(ws, number, version, landscape=False)
    ws.sheet_properties.tabColor = TAB_INFO
    sheet_heading(ws, S_TRACE, number, version, len(TRACE_COLS),
                  "Lấy từ cột Kiểm chứng của trang Test case. Cột Kết quả do CI điền."
                  + (" Dòng chữ xám lấy từ test mẫu." if blank_tpl else ""))
    rows = [[k, _design_doc(k), ", ".join(v), len(v), "Đạt" if blank_tpl else None] for k, v in sorted(by_req.items())]
    end = table(ws, 4, TRACE_COLS, rows, blank=6, center_cols=(2, 4, 5))
    if blank_tpl:
        grey(ws, 5, 4 + len(rows), len(TRACE_COLS))
    status_colors(ws, f"E5:E{max(end, 5)}")
    wb.active = 0
    whiten(wb)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


spec = test_doc                            # tên cũ


def _design_doc(design_id: str) -> str | None:
    for kind, doc in DESIGN_DOC.items():
        if f"_{kind}_" in design_id:
            return doc
    return None


def header_row(ws, first: str, start: int = 1) -> int:
    for r in range(start, 30):
        if str(ws.cell(row=r, column=1).value or "").rstrip(" *") == first:
            return r
    raise ValueError(f"{ws.title}: không thấy dòng tiêu đề cột '{first}'")


def _put(ws, r: int, values, widths=None, center=(), size: int = 11):
    for i, v in enumerate(values, 1):
        c = ws.cell(row=r, column=i, value=v)
        c.font, c.border = font(size), BOX
        c.alignment = CENTER_TOP if i in center else TOP
    if widths:
        ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 0, row_height(values, widths))


def _fill_table(ws, cols, rows, center=()):
    top = header_row(ws, cols[0][0])
    for k, row in enumerate(rows):
        _put(ws, top + 1 + k, row, [c[3] for c in cols], center)


def _trim(ws, top: int, keep: int = 1):
    """Xoá các dòng trống ở cuối bảng có tiêu đề ở dòng `top`; giữ `keep` dòng trống khi bảng không có dữ liệu."""
    last = top
    for r in range(top + 1, ws.max_row + 1):
        if any(ws.cell(row=r, column=c).value not in (None, "") for c in range(1, ws.max_column + 1)):
            last = r
    first_blank = max(last + 1, top + 1 + keep) if last == top else last + 1
    if ws.max_row >= first_blank:
        ws.delete_rows(first_blank, ws.max_row - first_blank + 1)
    if ws.auto_filter.ref:
        ws.auto_filter.ref = f"A{top}:{get_column_letter(ws.max_column)}{max(last, top + 1)}"


def _clear_table(ws, cols):
    top = header_row(ws, cols[0][0])
    for r in range(top + 1, ws.max_row + 1):
        for c in range(1, len(cols) + 1):
            cell = ws.cell(row=r, column=c)
            cell.value, cell.font = None, font(cell.font.sz or 11)


def _drop_cover_example(ws):
    """Bỏ cột Ví dụ của trang Bìa (E:F): gộp lại ô giá trị C:F như bìa không có ví dụ."""
    for rng in list(ws.merged_cells.ranges):
        if rng.min_col == 5 and rng.max_col == 6 and rng.min_row == rng.max_row:
            r = rng.min_row
            ws.unmerge_cells(str(rng))
            for c in (5, 6):
                ws.cell(row=r, column=c).value = None
            for other in list(ws.merged_cells.ranges):
                if other.min_row == r and other.min_col == 3 and other.max_col == 4:
                    ws.unmerge_cells(str(other))
            ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=6)
            for c in range(3, 7):
                ws.cell(row=r, column=c).border = BOX
    for r in range(1, ws.max_row + 1):
        if ws.cell(row=r, column=5).value == "Ví dụ":
            ws.cell(row=r, column=5).value = None


def add_tests(src: Path, rows) -> tuple[bytes | None, list[str], list[str]]:
    """A repository's own specification `src` with the test rows (TEST_COLS order) whose id it does not hold yet
    written under its last test in the sheet Test case, by the sheet's own column titles, in the style of its last
    row; every other cell, sheet and row is left as its owner wrote it. Returns (the workbook's bytes, or None when
    nothing is added; the ids added; the ids it already had).

    The user, 2026-11-10 (D-26): a repository that already has unit tests or a UT specification keeps them and the
    platform generates only the missing part. A second workbook of the same level would be DOC-DUP
    (vund19/PMU_SW_BOOTROM: SpecGate wrote BBSOC_EVT_PMU_Unit-Test-Specification_V0.1.xlsx next to the owner's
    SOVRA_EVT_PMU_BR_Unit-Test-Specification_V0.2.xlsx)."""
    import io
    from copy import copy

    from openpyxl import load_workbook
    wb = load_workbook(src)
    if S_TESTS not in wb.sheetnames:
        raise ValueError(f"{Path(src).name}: không có trang '{S_TESTS}' để thêm test")
    ws = wb[S_TESTS]
    top = header_row(ws, TEST_COLS[0][0])
    head = {str(ws.cell(row=top, column=c).value or "").strip().rstrip(" *").strip(): c
            for c in range(1, ws.max_column + 1)}
    cols = [head.get(name) for name, *_ in TEST_COLS]
    if cols[0] is None:
        raise ValueError(f"{Path(src).name}!{S_TESTS}: không thấy cột '{TEST_COLS[0][0]}'")
    had, last = [], top
    for r in range(top + 1, ws.max_row + 1):
        if any(ws.cell(row=r, column=c).value not in (None, "") for c in cols if c):
            last = r
            v = str(ws.cell(row=r, column=cols[0]).value or "").strip()
            if v:
                had.append(v)
    new = [list(row) for row in rows if str(row[0] or "").strip() and str(row[0]).strip() not in had]
    if not new:
        return None, [], had
    widths = [w for *_, w in TEST_COLS]
    for k, row in enumerate(new, last + 1):
        for i, c in enumerate(cols):
            if not c:
                continue
            cell = ws.cell(row=k, column=c, value=row[i] if i < len(row) else None)
            if last > top:                                  # the owner's style, from the row above the new ones
                cell._style = copy(ws.cell(row=last, column=c)._style)
            else:
                cell.font, cell.border, cell.alignment = font(), BOX, TOP
        ws.row_dimensions[k].height = row_height(row, widths)
    end = last + len(new)
    if ws.auto_filter.ref:
        ws.auto_filter.ref = f"A{top}:{get_column_letter(max(c for c in cols if c))}{end}"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue(), [str(r[0]).strip() for r in new], had


def _label_rows(ws, col: int = 1) -> dict:
    return {str(ws.cell(row=r, column=col).value or "").strip(): r for r in range(1, ws.max_row + 1)}


def to_report(spec_path: Path, out: Path, level: str, summary: dict, results: dict, coverage=(), trace=None,
              defects=(), run_env=(), groups=None) -> Path:
    """Điền kết quả vào file đặc tả và lưu thành báo cáo: cùng bộ trang, đổi tên file và tên tài liệu.

    summary: conclusion, commit, ref, run, date, duration, runner và các khoá của METRICS; summary['thresholds']
             (khoá -> ngưỡng) và summary['verdicts'] (khoá -> Đạt/Không đạt) cho các dòng có ngưỡng.
    results: mã test -> {status, actual, time, date, run, issue}; trace: mã thiết kế -> kết quả;
    groups: tên nhóm (như ở trang Tóm tắt) -> [tổng, đạt, lỗi, bỏ qua, chưa chạy]."""
    from openpyxl import load_workbook
    spec_doc, report_doc = DOC_NAMES[level]
    out = out / spec_path.name.replace(spec_doc, report_doc)
    number, version = out.stem.rsplit("_", 1)
    _code, en, vi = REPORTS[level]
    spec_vi = LEVELS[level][2]
    wb = load_workbook(spec_path)
    wb.properties.title = f"{vi} ({_code})"
    wb.properties.keywords = f"{number} {version}"
    for ws in wb.worksheets:                                     # mã tài liệu ở header và dòng 2 của mỗi trang
        if ws.title != S_COVER:
            ws.oddHeader.left.text = f"{number}  {version}"
            if ws.cell(row=2, column=1).value:
                ws.cell(row=2, column=1).value = f"{number}   {version}   |   {CLASSIFICATION}"
            v = ws.cell(row=1, column=1).value
            if isinstance(v, str):
                ws.cell(row=1, column=1).value = v.replace(spec_vi.upper(), vi.upper())
    ws = wb[S_COVER]
    ws.cell(row=10, column=2).value, ws.cell(row=11, column=2).value = vi.upper(), en
    values = {"number": number, "date": summary.get("date"), "status": "Bản nháp", "commit": summary.get("commit"),
              "ref": summary.get("ref"), "run": summary.get("run"), "conclusion": summary.get("conclusion")}
    labels = {label: key for label, key in COVER_FIELDS + COVER_RUN}
    for r in range(1, ws.max_row + 1):
        key = labels.get(str(ws.cell(row=r, column=2).value or ""))
        if key in values and values[key] is not None:
            ws.cell(row=r, column=3).value = values[key]
        if str(ws.cell(row=r, column=2).value or "").startswith("Mã tài liệu và phiên bản lấy theo"):
            ws.cell(row=r, column=2).value = (f"Báo cáo do CI sinh từ {spec_path.name} ở commit được test, điền kết "
                                              "quả của lần chạy ghi ở trên.")
    ws.data_validations.dataValidation = []
    _drop_cover_example(ws)
    ws = wb[S_CONTROL]
    for r, (name, date) in zip(range(6, 9), (("CI/CD", summary.get("date")), (None, None), (None, None))):
        ws.cell(row=r, column=2).value, ws.cell(row=r, column=4).value = name, date
    top = header_row(ws, "Phiên bản", 8)
    for r in range(top + 1, top + 8):
        for c in range(1, 5):
            ws.cell(row=r, column=c).value = None
    ws.cell(row=top + 1, column=1).value = version
    ws.cell(row=top + 1, column=2).value = summary.get("date")
    ws.cell(row=top + 1, column=3).value = "CI/CD"
    ws.cell(row=top + 1, column=4).value = (f"Kết quả lần chạy {summary.get('run') or ''} điền vào "
                                            f"{spec_path.name}").replace("  ", " ")
    ws.row_dimensions[top + 1].height = row_height([ws.cell(row=top + 1, column=c).value for c in range(1, 5)],
                                                   [20, 30, 20, 50])
    ws = wb[S_TESTS]
    top = header_row(ws, TEST_COLS[0][0])
    widths = [c[3] for c in ALL_TEST_COLS]
    for r in range(top + 1, ws.max_row + 1):
        tid = str(ws.cell(row=r, column=1).value or "").strip()
        if tid in results:
            res = results[tid]
            for key in ("status", "actual", "time", "date", "run", "issue"):
                c = ws.cell(row=r, column=COL_INDEX["_" + key])
                c.value = res.get(key)
                if key == "time" and isinstance(res.get(key), (int, float)):
                    c.number_format = "0.00"
            row = [ws.cell(row=r, column=c).value for c in range(1, len(ALL_TEST_COLS) + 1)]
            ws.row_dimensions[r].height = max(ws.row_dimensions[r].height or 0, row_height(row, widths, 13.5))
    ws = wb[S_SUMMARY]
    rows = _label_rows(ws)
    value_rows = {lb for lb, _k in RUN_FIELDS + METRICS}
    for label, r in rows.items():                               # xoá số liệu mẫu chữ xám
        if label in value_rows or label.startswith(("Môi trường: ", "Ưu tiên: ", "Cách chạy: ")):
            for c in range(2, 7):
                cell = ws.cell(row=r, column=c)
                if type(cell).__name__ != "MergedCell":
                    cell.value, cell.font = None, font(11)
    ws["B5"].value, ws["B5"].font = summary.get("conclusion"), font(16, bold=True)
    for line in range(2, 4):
        v = ws.cell(row=line, column=1).value
        if isinstance(v, str) and "Số liệu chữ xám" in v:
            ws.cell(row=line, column=1).value = "Trang này do CI điền khi sinh báo cáo."
    for label, key in RUN_FIELDS:
        if label in rows:
            ws.cell(row=rows[label], column=2).value = summary.get(key)
    th, verdicts = summary.get("thresholds") or {}, summary.get("verdicts") or {}
    for label, key in METRICS:
        r = rows.get(label)
        if r is None:
            continue
        v = summary.get(key)
        ws.cell(row=r, column=2).value = v if v is not None else "Không đo"
        ws.cell(row=r, column=3).value = th.get(key)
        ws.cell(row=r, column=4).value = verdicts.get(key)
    for g, counts in (groups or {}).items():
        r = rows.get(g)
        if r is not None:
            for k, v in enumerate(counts, 2):
                ws.cell(row=r, column=k).value = v
    for label in ("Thời lượng (s)",):
        if label in rows:
            ws.cell(row=rows[label], column=2).alignment = Alignment(horizontal="left", vertical="center")
    for name, cols in ((S_COV, COV_COLS), (S_DEFECTS, DEFECT_COLS)):          # xoá dòng ví dụ chữ xám
        _clear_table(wb[name], cols)
    ws = wb[S_COV]
    _fill_table(ws, COV_COLS, coverage, center=(2, 3, 4, 5, 6, 7))
    if coverage and coverage[-1][0] == "Tổng":
        r = header_row(ws, COV_COLS[0][0]) + len(coverage)
        for c in range(1, len(COV_COLS) + 1):
            ws.cell(row=r, column=c).font = font(11, bold=True)
    # Truy vết dựng lại từ cột Kiểm chứng của trang Test case (đặc tả có thể đã thêm test sau khi file được tạo)
    tws = wb[S_TESTS]
    ttop = header_row(tws, TEST_COLS[0][0])
    by_req: dict = {}
    for r in range(ttop + 1, tws.max_row + 1):
        tid = str(tws.cell(row=r, column=1).value or "").strip()
        for req in str(tws.cell(row=r, column=COL_INDEX["verifies"]).value or "").replace(",", ";").split(";"):
            if tid and req.strip():
                by_req.setdefault(req.strip(), []).append(tid)
    ws = wb[S_TRACE]
    top = header_row(ws, TRACE_COLS[0][0])
    for r in range(top + 1, ws.max_row + 1):
        for c in range(1, len(TRACE_COLS) + 1):
            ws.cell(row=r, column=c).value = None
    _fill_table(ws, TRACE_COLS, [[k, _design_doc(k), ", ".join(v), len(v), (trace or {}).get(k)]
                                 for k, v in sorted(by_req.items())], center=(2, 4, 5))
    _fill_table(wb[S_DEFECTS], DEFECT_COLS, defects, center=(1, 4, 7))
    ws = wb[S_ENV]
    top = header_row(ws, ENV_COLS[0][0])
    r = top + 1
    while ws.cell(row=r, column=2).value:
        r += 1
    for k, row in enumerate(run_env):
        _put(ws, r + k, row, [c[3] for c in ENV_COLS])
    # báo cáo: bỏ các dòng trống còn lại ở cuối bảng của đặc tả
    for name, first in ((S_TESTS, TEST_COLS[0][0]), (S_ENV, ENV_COLS[0][0]), (S_COV, COV_COLS[0][0]),
                        (S_TRACE, TRACE_COLS[0][0]), (S_DEFECTS, DEFECT_COLS[0][0]),
                        (S_REFS, REF_COLS[0][0])):
        _trim(wb[name], header_row(wb[name], first))
    for w in wb.worksheets:                                       # bỏ câu "dòng chữ xám là ví dụ" ở dòng ghi chú
        v = w.cell(row=3, column=1).value
        if isinstance(v, str):
            for txt in (" Dòng chữ xám là ví dụ, CI xoá khi sinh báo cáo.", " Dòng chữ xám lấy từ test mẫu.",
                        " Dòng chữ xám là dòng mẫu: xoá cả dòng trước khi push."):
                v = v.replace(txt, "")
            w.cell(row=3, column=1).value = v
    wb.active = wb.sheetnames.index(S_SUMMARY)
    for w in wb.worksheets:
        w.sheet_view.tabSelected = w.title == S_SUMMARY
    whiten(wb)
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


# ---------------------------------------------------------------------------------------------- HW-CI-Data
S_DESIGN, S_DEPS, S_ABI, S_DEFAULT, S_BOARD, S_ARTIFACTS, S_STEPS = (
    "Thiết kế", "Phụ thuộc", "ABI", "Test mặc định", "Board", "File nạp board", "Các bước trên board")
HW_SHEETS = (S_COVER, S_CONTROL, S_DESIGN, S_DEPS, S_ABI, S_DEFAULT, S_BOARD, S_ARTIFACTS, S_STEPS, S_REFS, S_GUIDE)
KV_COLS = [("Mã trường", "", False, 18), ("Thông tin", "", False, 30), ("Bắt buộc", "", False, 13),
           ("Giá trị", "", False, 30), ("Hướng dẫn điền và ví dụ", "", False, 54)]
# (mã trường, thông tin, bắt buộc, hướng dẫn)
DESIGN_KEYS = [
    ("source_type", "Loại source", "Có", "rtl (Verilog, SystemVerilog và filelist), chipyard (Chisel qua Chipyard) hoặc firrtl"),
    ("top_module", "Module top", "Có", "Module top của thiết kế cần mô phỏng. Ví dụ: npu_top"),
    ("filelist", "Filelist", "Khi rtl", "Đường dẫn file .f (danh sách file, +incdir+, +define+). Ví dụ: rtl/files.f"),
    ("config_class", "Config class", "Khi chipyard", "Tên config class của Chipyard. Ví dụ: NpuRocketConfig"),
    ("config_file", "File config", "Khi chipyard", "File chứa config class. Ví dụ: generators/npu/src/main/scala/Configs.scala"),
    ("clock_port", "Cổng clock", "Có", "Nhiều clock thì ngăn bằng dấu ;. Ví dụ: clk hoặc clk_core;clk_bus"),
    ("clock_mhz", "Tần số clock (MHz)", "Có", "Cùng thứ tự với cổng clock. Ví dụ: 100 hoặc 100;50"),
    ("reset_port", "Cổng reset", "Có", "Ví dụ: rst_n"),
    ("reset_active", "Mức tích cực của reset", "Có", "low hoặc high"),
    ("reset_cycles", "Số cycle giữ reset", "Có", "Ví dụ: 10"),
    ("memory_gb", "RAM khi build (GB)", "Không", "Mặc định 8"),
    ("timeout_s", "Timeout build và test (s)", "Không", "Mặc định 14400"),
]
ABI_KEYS = [
    ("arch", "ISA", "Có", "Ví dụ rv64imac"),
    ("abi", "ABI của compiler", "Có", "Ví dụ lp64"),
    ("load", "Cách nạp chương trình", "Có", "loadmem (simulation nạp ELF vào DRAM), jtag hoặc bootrom"),
    ("dram_base", "Địa chỉ đầu DRAM", "Có", "Chương trình link vào địa chỉ này. Ví dụ: 0x80000000"),
    ("entry", "Địa chỉ bắt đầu chạy", "Có", "Ví dụ: 0x80000000"),
    ("result", "Cách báo kết quả", "Có", "tohost (ghi (code<<1)|1, 0 là đạt), uart_line hoặc mem_word"),
    ("result_addr", "Địa chỉ word kết quả", "Khi mem_word", "0 là đạt. Ví dụ: 0x80001000"),
    ("pass_regex", "Regex dòng đạt", "Khi uart_line", "Ví dụ: ALL PASS"),
    ("fail_regex", "Regex dòng lỗi", "Khi uart_line", "Ví dụ: FAIL|panic"),
    ("uart_base", "Địa chỉ UART", "Khi in UART", "Ví dụ: 0x10000000"),
    ("uart_baud", "Baud rate UART", "Khi in UART", "Ví dụ: 115200"),
    ("max_cycles", "Số cycle tối đa", "Không", "Giới hạn một chương trình trên simulation. Ví dụ: 50000000"),
    ("abi_version", "Phiên bản ABI", "Không", "Tăng khi bản đồ bộ nhớ, cách nạp hoặc cách báo kết quả đổi. Repo phần "
     "mềm ghi platform.abi trong ci.yaml thì bị từ chối ngay khi lệch, không xếp hàng. Ví dụ: 1"),
]
BOARD_KEYS = [
    ("board", "Board", "Có", "Loại board (zcu102, vcu118, kv260) để CI chọn con đang trống, hoặc tên một board (zcu102-2)"),
    ("jtag", "Công cụ JTAG", "Có", "vivado (hw_server, xsdb) hoặc openocd"),
    ("openocd_cfg", "File cấu hình OpenOCD", "Khi openocd_run", "Adapter rồi target, cách nhau bằng dấu cách: ci/<đường "
     "dẫn> hoặc repo:<đường dẫn> (file của repo này). Serial adapter do nền tảng điền theo board đang giữ. Ví dụ: "
     "repo:fpga/zcu102/debug/adapter_hn.cfg repo:fpga/zcu102/debug/vtrpu_target.cfg"),
    ("uart", "Interface UART", "Có", "if00 hoặc if01"),
    ("uart_baud", "Baud rate", "Có", "Ví dụ: 115200"),
    ("pass_regex", "Regex dòng đạt", "Có", "Ví dụ: ALL PASS"),
    ("fail_regex", "Regex dòng lỗi", "Có", "Dòng lỗi được ưu tiên khi cả hai xuất hiện. Ví dụ: FAIL|panic|abort"),
    ("timeout_s", "Timeout một test (s)", "Có", "Ví dụ: 600"),
    ("board_minutes", "Thời gian giữ board tối đa (phút)", "Có", "Cho cả lần chạy. Ví dụ: 30"),
]
DEP_COLS = [("Đường dẫn trong repo", "", True, 30), ("URL", "", True, 46), ("Commit", "", True, 44),
            ("Ghi chú", "", False, 30)]
DEFAULT_COLS = [("Chương trình", "", True, 40), ("Kết quả mong đợi", "", True, 16), ("Timeout (s)", "", True, 12),
                ("Ghi chú", "", False, 40)]
ARTIFACT_COLS = [("Tên file", "", True, 20), ("Loại", "", True, 12), ("Nguồn", "", True, 34),
                 ("SHA-256", "", True, 68), ("Ghi chú", "", False, 26)]
STEP_COLS = [("Bước", "", True, 8), ("Thao tác", "", True, 20), ("File", "", False, 26), ("Địa chỉ", "", False, 13),
             ("Giá trị", "", False, 13), ("Tham số", "", False, 16), ("Timeout (s)", "", True, 12),
             ("Ghi chú", "", False, 34)]
ACTIONS = ["program_bitstream", "load_elf", "write_reg", "reset", "run_script", "wait_uart", "openocd_run"]
HW_GUIDE = [
    ("Tài liệu", "Thông tin của repo phần cứng để CI tự dựng simulation từ RTL (trang Thiết kế, Phụ thuộc, ABI, "
                 "Test mặc định) và tự chạy test IT, ST trên board (trang Board, File nạp board, Các bước trên board).",
     "Repo locnq/NPU_HW: CI dựng simulation từ rtl/, chạy smoke.elf rồi đưa simulation vào catalog."),
    ("Tên file", "docs/MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_HW-CI-Data_Vx.y.xlsx theo REPO-NAMING-STD.",
     "docs/BBSOC_EVT_NPU_HW-CI-Data_V0.1.xlsx"),
    ("Ai viết", "Team phần cứng. Các file máy đọc (ci/simulation.yaml, file mô tả thiết kế, check board trong "
                "ci.yaml) do agent sinh từ file này và mở pull request; team không viết tay.",
     "Sửa tần số clock ở trang Thiết kế, push: agent mở pull request cập nhật ci/simulation.yaml."),
    ("Dòng mẫu", f"Mẫu trống có sẵn dòng mẫu chữ xám, cột Ghi chú ghi '{SAMPLE}'. Xoá cả dòng rồi nhập dữ liệu thật.",
     "Trang Các bước trên board: xem 3 bước mẫu rồi xoá."),
    ("Trang dạng trường", "Thiết kế, ABI, Board: điền cột Giá trị. Cột Bắt buộc ghi khi nào phải điền; cột Hướng "
                          "dẫn điền có ví dụ.", "Thiết kế: Module top = npu_top; Cổng reset = rst_n; Mức tích cực = low."),
    (S_DEPS, "Source ngoài repo (submodule, IP core): đường dẫn, URL, commit ghim. Không dùng tên branch.",
     "third_party/cva6 | http://172.19.25.2:1111/locnq/cva6-origin | commit 40 ký tự"),
    (S_DEFAULT, "Ít nhất một chương trình kiểm chính simulation; CI chạy trước khi duyệt simulation vào catalog.",
     "sw/smoke/smoke.elf | Đạt | 600"),
    (S_ARTIFACTS, "Để trống. Bitstream, XSA, FSBL do nền tảng dựng hoặc gắn vào release (cicdx hw build, cicdx hw "
                  "attach) và tự tính SHA-256 trong platform-manifest.json; bước trên board gọi chúng là {bitstream}, "
                  "{xsa}, {fsbl}. Chỉ file của repo không có trong release mới ghi ở đây (repo:<đường dẫn> + SHA-256).",
     "psu_init.tcl | other | repo:ci/board/psu_init.tcl | <SHA-256>"),
    (S_STEPS, "Mỗi dòng một bước, theo thứ tự cột Bước. {program} là ELF của test đang chạy; {bitstream}, {fsbl}... "
              "là file của release phần cứng cho đúng loại board. Thao tác riêng của module viết thành script trong "
              "ci/board/ và gọi bằng run_script.",
     "1 program_bitstream {bitstream}; 2 load_elf {program} tại 0x40000000; 3 wait_uart ALL PASS"),
    ("Không làm", "Không đổi tên trang, tên cột, mã trường; không gộp ô; không dùng công thức, macro, liên kết ra file "
                  "khác.", "Thêm thông tin riêng: ghi vào cột Ghi chú, không thêm cột."),
]


def kv_sheet(ws, title, keys, values, number, version):
    page_setup(ws, number, version)
    ws.sheet_properties.tabColor = TAB_TEAM
    sheet_heading(ws, title, number, version, len(KV_COLS))
    rows = [[k, label, req, (values or {}).get(k), hint] for k, label, req, hint in keys]
    end = table(ws, 4, KV_COLS, rows, center_cols=(3,))
    for r in range(5, end + 1):
        ws.cell(row=r, column=1).font = Font(name="Consolas", size=10)
        ws.cell(row=r, column=5).font = font(10, italic=True, color=GREY_TEXT)
        if ws.cell(row=r, column=3).value == "Có":
            ws.cell(row=r, column=2).font = font(11, bold=True)
    ws.freeze_panes = None


def hw_ci(path: Path, ident=None, design=None, deps=(), abi=None, default_tests=(), board=None, artifacts=(),
          steps=(), refs=()):
    number, version = path.stem.rsplit("_", 1)
    blank_tpl = not ident
    ident = ident or {}
    if blank_tpl:                          # mẫu trống: dòng mẫu chữ xám ở các bảng
        deps = deps or [["third_party/cva6", "http://172.19.25.2:1111/locnq/cva6-origin",
                         "<commit 40 ký tự>", SAMPLE]]
        default_tests = default_tests or [["sw/smoke/smoke.elf", "Đạt", "600", SAMPLE]]
        artifacts = artifacts or [["npu_top.bit", "bitstream", "release:v1.0.0/npu_top.bit", "<SHA-256 của file>",
                                   SAMPLE]]
        steps = steps or [["1", "program_bitstream", "npu_top.bit", None, None, None, "120", SAMPLE],
                          ["2", "load_elf", "{program}", "0x40000000", None, None, "60", SAMPLE],
                          ["3", "wait_uart", None, None, None, "ALL PASS", "600", SAMPLE]]
        refs = refs or [["SAD", "BBSOC_EVT_NPU_HW-Architecture", "V0.1", SAMPLE]]
    wb = Workbook()
    wb.properties.title = "Thông tin phần cứng cho CI/CD"
    wb.properties.keywords = f"{number} {version}"
    wb.active.title = S_COVER
    cover(wb.active, "Thông tin phần cứng cho CI/CD", "HW CI Data", number, version, ident, COVER_FIELDS,
          example=dict(COVER_EXAMPLE, title="npu_top", repo="locnq/NPU_HW", number="BBSOC_EVT_NPU_HW-CI-Data")
          if blank_tpl else None)
    control(wb.create_sheet(S_CONTROL), number, version, ident.get("date", ""), ident.get("owner", ""),
            "Bản đầu tiên" if ident else "")

    def sheet(name, cols, rows, blank, center=(), landscape=True):
        ws = wb.create_sheet(name)
        page_setup(ws, number, version, landscape=landscape)
        ws.sheet_properties.tabColor = TAB_TEAM
        sheet_heading(ws, name, number, version, len(cols))
        table(ws, 4, cols, rows, blank=blank, center_cols=center)
        if blank_tpl and rows:
            grey(ws, 5, 4 + len(rows), len(cols))
        return ws

    kv_sheet(wb.create_sheet(S_DESIGN), S_DESIGN, DESIGN_KEYS, design, number, version)
    sheet(S_DEPS, DEP_COLS, deps, 5)
    kv_sheet(wb.create_sheet(S_ABI), S_ABI, ABI_KEYS, abi, number, version)
    ws = sheet(S_DEFAULT, DEFAULT_COLS, default_tests, 5, (2, 3))
    dropdown(ws, 2, 5, ["Đạt", "Lỗi"])
    kv_sheet(wb.create_sheet(S_BOARD), S_BOARD, BOARD_KEYS, board, number, version)
    ws = sheet(S_ARTIFACTS, ARTIFACT_COLS, artifacts, 6, (2,))
    dropdown(ws, 2, 5, ["bitstream", "xsa", "fsbl", "pmufw", "elf", "dtb", "other"])
    ws = sheet(S_STEPS, STEP_COLS, steps, 10, (1, 7))
    dropdown(ws, 2, 5, ACTIONS)
    sheet(S_REFS, REF_COLS, refs, 5, (1, 3), landscape=False)
    guide(wb.create_sheet(S_GUIDE), number, version, HW_GUIDE)
    wb.active = 0
    whiten(wb)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


# ---------------------------------------------------------------------------------------------- repo mẫu
def _t(id_, title, verifies, env, priority, type_, objective, pre, data, steps, expected, mode="Tự động", notes=None):
    return [id_, title, verifies, env, priority, type_, mode, objective, pre, data, steps, expected, notes]


def _ident(module, repo):
    return {"title": module, "date": "2026-11-09", "status": "Bản nháp", "project": "BBSOC", "stage": "EVT",
            "subsystem": "NPU", "ip": "NPU", "repo": repo, "owner": "locnq"}


def _scope(obj, objective, in_s, out_s, approach, cov_line=None, cov_branch=None, entry=None, exit_=None,
           suspend=None, risks=None):
    return {"object": obj, "objective": objective, "in_scope": in_s, "out_scope": out_s, "approach": approach,
            "entry": entry or "Code build sạch trong image CI; đặc tả đã được người phụ trách review.",
            "exit": exit_ or ("Mọi test có kết quả Đạt; coverage không thấp hơn ngưỡng; không còn lỗi Nghiêm trọng "
                              "hoặc Cao đang mở."),
            "cov_line": cov_line, "cov_branch": cov_branch,
            "suspend": suspend or "Dừng khi build lỗi hoặc image CI thiếu công cụ; chạy lại toàn bộ sau khi sửa.",
            "risks": risks}


IMG = ["Image CI", "cicdx", "theo lần chạy", "CI ghi tag image của lần chạy vào báo cáo"]
REFS = [["DDS", "BBSOC_EVT_NPU_FW-Detailed-Design", "V0.1", None]]


def templates(out: Path, prefix: str = TEMPLATE_PREFIX) -> list[Path]:
    """The blank workbooks of the standard (UTS, ITS, STS, HW-CI-Data) into `out`: what a team copies into docs/."""
    paths = []
    for lv in LEVELS:
        paths.append(out / doc_file(prefix, DOC_NAMES[lv][0]))
        test_doc(paths[-1], lv)
    paths.append(out / doc_file(prefix, HW_DOC))
    hw_ci(paths[-1])
    return paths


def _refs(kind: str) -> list:
    """The UTS reference row of a template repository: its DDS (FW, SW or HW)."""
    return [["DDS", f"BBSOC_EVT_NPU_{kind}-Detailed-Design", "V0.1", None]]


def examples(root: Path) -> None:
    """The blank templates and the filled workbooks of the template repositories, under <root>/templates/."""
    T = root / "templates"
    for lv in LEVELS:                        # báo cáo không có mẫu riêng: là file đặc tả đã điền kết quả
        test_doc(T / "excel" / doc_file(TEMPLATE_PREFIX, DOC_NAMES[lv][0]), lv)
    hw_ci(T / "excel" / doc_file(TEMPLATE_PREFIX, HW_DOC))
    D = lambda lv: doc_file(EXAMPLE_PREFIX, DOC_NAMES[lv][0])            # noqa: E731
    ident_c = _ident("npu_queue (repo mẫu C)", "locnq/npu-queue-c")

    test_doc(T / "repo-c/docs/testspecs" / D("UT"), "UT", ident_c,
             _scope("npu_queue trong src/npu_queue.c, commit được test ghi ở trang Bìa của báo cáo.",
                    "Chứng minh npu_queue_submit và npu_queue_init đúng theo NPU_DD_0001.",
                    "npu_queue_init, npu_queue_submit: tham số hợp lệ, tham số sai, queue đầy.",
                    "Ghi thanh ghi thật qua HAL (IT kiểm trên GSIM, NPU_IT_0001).",
                    "CMocka 1.1.7; hal_write32 là stub ghi lại địa chỉ và giá trị; coverage bằng gcovr; chạy trên host "
                    "bằng make ut.", 90, 80),
             [["Image CI", "cicdx", "theo lần chạy", "CI ghi tag image vào báo cáo"], ["Công cụ", "gcc", "13.3", None],
              ["Công cụ", "CMocka", "1.1.7", None], ["Công cụ", "gcovr", "8.6", None]],
             [_t("NPU_UT_0001", "Gửi job hợp lệ", "NPU_DD_0001", "host", "Cao", "Chức năng",
                 "npu_queue_submit nhận job hợp lệ và ghi doorbell.", "Queue vừa init; hal_write32 là stub.",
                 "job = 0x42", "Gọi npu_queue_init.\nGọi npu_queue_submit với job.",
                 "Trả NPU_OK; doorbell ghi 0x42 tại offset 0x10 đúng một lần; count = 1."),
              _t("NPU_UT_0002", "Từ chối tham số sai", "NPU_DD_0001", "host", "Cao", "Xử lý lỗi",
                 "Job 0 hoặc queue NULL bị từ chối.", "Queue vừa init; hal_write32 là stub.",
                 "job = 0; queue = NULL", "Gọi submit với job 0.\nGọi submit với queue NULL.",
                 "Cả hai lần trả NPU_E_INVAL; không ghi doorbell; count giữ 0."),
              _t("NPU_UT_0003", "Queue đầy", "NPU_DD_0001", "host", "Trung bình", "Giá trị biên",
                 "Lần gửi thứ NPU_QUEUE_DEPTH + 1 bị từ chối.", "Queue vừa init; hal_write32 là stub.",
                 "NPU_QUEUE_DEPTH + 1 job", "Gửi NPU_QUEUE_DEPTH job.\nGửi thêm một job.",
                 "Lần cuối trả NPU_E_FULL; doorbell ghi đúng NPU_QUEUE_DEPTH lần.")], REFS)
    test_doc(T / "repo-c/docs/testspecs" / D("IT"), "IT", ident_c,
             _scope("npu_queue với HAL MMIO thật, chạy trên CPU của NPU SoC.",
                    "Chứng minh npu_queue và HAL ghép đúng qua giao diện MMIO theo NPU_AD_0001.",
                    "Đường gửi job từ npu_queue_submit đến thanh ghi doorbell qua HAL thật.",
                    "Logic từng hàm (UT); tầng host và fpga của IT (repo mẫu chỉ ghi tầng gsim).",
                    "Bare-metal C build bằng make it-programs theo ABI của NPU_HW; chạy trên GSIM của release "
                    "NPU_HW."),
             [IMG, ["Công cụ", "riscv64-unknown-elf-gcc", "16.1", None],
              ["Simulation", "locnq/NPU_HW", "v1.0.1", "GSIM của release NPU_HW"]],
             [_t("NPU_IT_0001", "Queue và HAL thật trên GSIM", "NPU_AD_0001", "gsim", "Cao", "Chức năng",
                 "npu_queue chạy với HAL MMIO thật trên CPU của NPU SoC.", "GSIM của NPU_HW v1.0.1.",
                 None, "make it-programs.\nChạy build/it/NPU_IT_0001.elf trên GSIM.",
                 "Chương trình trả 0 (tohost = 1); gửi được NPU_QUEUE_DEPTH job, job tiếp theo bị từ chối.")],
             [["SAD", "BBSOC_EVT_NPU_FW-Architecture", "V0.1", None]])
    test_doc(T / "repo-c/docs/testspecs" / D("ST"), "ST", ident_c,
             _scope("Firmware dùng npu_queue chạy trên NPU thật, trên GSIM rồi trên board FPGA.",
                    "Chứng minh yêu cầu NPU_SR_0001 đạt trên hệ thống: hàng đợi nhận đủ 4 job và từ chối job thứ 5.",
                    "Đường gửi job end-to-end: firmware, HAL MMIO, thanh ghi doorbell của NPU.",
                    "Logic từng hàm (UT); ghép module (IT).",
                    "Bare-metal C build bằng make st-programs theo ABI của repo phần cứng; nền tảng chọn GSIM và "
                    "bitstream theo release phần cứng; kết quả đọc qua UART."),
             [IMG, ["Công cụ", "riscv64-unknown-elf-gcc", "16.1", None]],
             [_t("NPU_ST_0001", "Hàng đợi job trên board", "NPU_SR_0001", "fpga", "Cao", "Chức năng",
                 "Firmware gửi 4 job cho NPU trên board, job thứ 5 bị từ chối.",
                 "Board FPGA đã nạp bitstream của release NPU_HW; UART nối với host CI.", None,
                 "make st-programs.\nNạp build/st/NPU_ST_0001.elf lên board.\nĐọc UART.",
                 "UART in 'NPU_ST_0001 PASS' và 'ALL PASS'; chương trình trả 0.")],
             [["SRS", "BBSOC_EVT_NPU_System-Requirements", "V0.1", None]])
    test_doc(T / "repo-python/docs/testspecs" / D("UT"), "UT", _ident("npu_tool (repo mẫu Python)", "locnq/npu-tool-python"),
             _scope("Gói npu_tool trong src/npu_tool/.", "Chứng minh pack và unpack đúng theo NPU_DD_0101.",
                    "pack, unpack: dữ liệu hợp lệ, input rỗng, blob sai magic.", "Đọc file weights thật (IT).",
                    "pytest 8.4, pytest-cov; không dùng mạng hay file ngoài repo.", 90, None),
             [IMG, ["Công cụ", "Python", "3.12", None], ["Công cụ", "pytest", "8.4", None]],
             [_t("NPU_UT_0101", "pack rồi unpack", "NPU_DD_0101", "host", "Cao", "Chức năng",
                 "Dữ liệu qua pack và unpack giữ nguyên.", "Không cần phần cứng.", "16 byte 0x00 đến 0x0F",
                 "Gọi pack với 16 byte.\nGọi unpack kết quả.", "Trả lại đúng 16 byte ban đầu."),
              _t("NPU_UT_0102", "Weights rỗng", "NPU_DD_0101", "host", "Trung bình", "Xử lý lỗi",
                 "pack từ chối input rỗng.", "Không cần phần cứng.", "b''", "Gọi pack với b''.",
                 "ValueError EMPTY_INPUT; không tạo blob."),
              _t("NPU_UT_0103", "Blob sai magic", "NPU_DD_0101", "host", "Trung bình", "Xử lý lỗi",
                 "unpack từ chối blob sai magic.", "Không cần phần cứng.", "12 byte 0", "Gọi unpack với 12 byte 0.",
                 "ValueError BAD_BLOB; không trả dữ liệu.")], _refs("SW"))
    test_doc(T / "repo-cpp/docs/testspecs" / D("UT"), "UT", _ident("npu::Ring (repo mẫu C++)", "locnq/npu-ring-cpp"),
             _scope("Lớp npu::Ring trong src/ring.hpp.", "Chứng minh Ring giữ thứ tự FIFO và giới hạn theo NPU_DD_0201.",
                    "push, pop: thứ tự, ring đầy, ring rỗng.", "Dùng Ring từ nhiều thread (IT).",
                    "GoogleTest 1.15.2 qua CMake FetchContent; coverage bằng gcovr.", 90, None),
             [IMG, ["Công cụ", "g++", "13.3", None], ["Công cụ", "CMake", "3.28", None],
              ["Công cụ", "GoogleTest", "1.15.2", None], ["Công cụ", "gcovr", "8.6", None]],
             [_t("NPU_UT_0201", "FIFO đúng thứ tự", "NPU_DD_0201", "host", "Cao", "Chức năng",
                 "Ring trả phần tử theo thứ tự đẩy vào.", "Ring rỗng.", "1, 2", "push 1, push 2.\npop hai lần.",
                 "pop trả 1 rồi 2; size về 0."),
              _t("NPU_UT_0202", "Ring đầy và rỗng", "NPU_DD_0201", "host", "Trung bình", "Giá trị biên",
                 "push khi đầy và pop khi rỗng bị từ chối.", "Ring rỗng.", "kDepth + 1 phần tử",
                 "push kDepth lần, push thêm.\npop trên ring rỗng.",
                 "push cuối trả false; pop trả nullopt; không ghi đè phần tử cũ.")], _refs("SW"))
    hw_id = _ident("npu_counter (repo mẫu phần cứng)", "locnq/npu-counter-hw")
    test_doc(T / "repo-hw/docs/testspecs" / D("UT"), "UT", hw_id,
             _scope("Module npu_counter trong rtl/npu_counter.sv.", "Chứng minh bộ đếm đúng theo NPU_DD_0301.",
                    "Reset, đếm, giữ, wrap.", "Ghép với bus (IT).",
                    "Testbench tự kiểm chạy bằng Verilator 5.050; không đo coverage.", None, None,
                    exit_="Mọi testbench in PASS."),
             [IMG, ["Công cụ", "Verilator", "5.050", None]],
             [_t("NPU_UT_0301", "Reset, đếm, giữ", "NPU_DD_0301", "host", "Cao", "Chức năng",
                 "Bộ đếm về 0 khi reset, tăng khi en, giữ khi en = 0.", "Testbench tb/NPU_UT_0301.sv.", None,
                 "Reset.\nen = 1 trong 3 cạnh clock.\nen = 0 trong 2 cạnh clock.",
                 "count = 0, rồi 3, rồi vẫn 3; in NPU_UT_0301 PASS."),
              _t("NPU_UT_0302", "Wrap về 0", "NPU_DD_0301", "host", "Trung bình", "Giá trị biên",
                 "Bộ đếm 4 bit wrap sau 16 lần đếm.", "Testbench tb/NPU_UT_0302.sv.", None,
                 "Reset.\nen = 1 trong 16 cạnh clock.", "count = 0; in NPU_UT_0302 PASS.")], _refs("HW"))
    hw_ci(T / "repo-hw/docs" / doc_file(EXAMPLE_PREFIX, HW_DOC), hw_id,
          design={"source_type": "rtl", "top_module": "npu_top", "filelist": "rtl/files.f", "clock_port": "clk",
                  "clock_mhz": "100", "reset_port": "rst_n", "reset_active": "low", "reset_cycles": "10",
                  "memory_gb": "4", "timeout_s": "3600"},
          abi={"arch": "rv64imac", "abi": "lp64", "load": "loadmem", "dram_base": "0x40000000",
               "entry": "0x40000000", "result": "tohost", "max_cycles": "50000000"},
          default_tests=[["sw/smoke/smoke.elf", "Đạt", "600", "Chương trình smoke của bản phát hành"]],
          board={"board": "zcu102", "jtag": "vivado", "uart": "if01", "uart_baud": "115200",
                 "pass_regex": "ALL PASS", "fail_regex": "FAIL|panic|abort", "timeout_s": "600", "board_minutes": "30"},
          artifacts=[["npu_top.bit", "bitstream", "release:v1.0.0/npu_top.bit", "<SHA-256 của file>"],
                     ["pmufw.elf", "pmufw", "release:v1.0.0/pmufw.elf", "<SHA-256 của file>"],
                     ["fsbl.elf", "fsbl", "release:v1.0.0/fsbl.elf", "<SHA-256 của file>"]],
          steps=[["1", "program_bitstream", "npu_top.bit", None, None, None, "120", "Nạp PL"],
                 ["2", "load_elf", "pmufw.elf", None, None, None, "60", "PMU firmware chạy trước psu_init"],
                 ["3", "load_elf", "fsbl.elf", None, None, None, "60", "Khởi tạo PS và DDR"],
                 ["4", "run_script", "ci/board/init_npu.sh", None, None, None, "60", "Thao tác riêng của module"],
                 ["5", "load_elf", "{program}", "0x40000000", None, None, "60", "ELF của test IT hoặc ST"],
                 ["6", "reset", None, None, None, "soft", "10", "Chạy từ entry"],
                 ["7", "wait_uart", None, None, None, "ALL PASS", "600", "Đọc kết quả theo regex đạt và lỗi"]],
          refs=[["SAD", "BBSOC_EVT_NPU_HW-Architecture", "V0.1", None]])


def main(argv=None) -> int:
    """python3 tools/gen_excel.py [<standard folder>]   (the folder that holds templates/; default: the kit)."""
    import sys
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[0]) if args else Path(__file__).resolve().parent.parent
    examples(root)
    for p in sorted((root / "templates").rglob("*.xlsx")):
        print(p.relative_to(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
