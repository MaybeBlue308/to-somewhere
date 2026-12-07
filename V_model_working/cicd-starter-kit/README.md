# Bộ kit đưa repo lên CI/CD

Đọc file này trước. Làm đủ 6 bước dưới đây thì mỗi lần push, CI tự kiểm repo, chạy test và sinh báo cáo.
Hướng dẫn đầy đủ, có hình: `BBSOC_EVT_CICD_Repo-Setup-Guide_V0.2.vi.pdf` (bản tiếng Anh `.en.pdf`).

## Trong kit có gì

| Đường dẫn | Dùng để |
|---|---|
| `templates/repo-c/` | Repo mẫu C đầy đủ: thiết kế, UT (CMocka), IT trên simulation, ST trên board |
| `templates/repo-cpp/`, `repo-python/`, `repo-hw/` | Repo mẫu C++ (GoogleTest), Python (pytest), phần cứng (Verilator) |
| `templates/word/` | Mẫu Word URS, SRS, SAD, DDS (bản NPU đã điền, để xem cách viết) |
| `templates/excel/` | Mẫu Excel trống: UTS, ITS, STS, HW-CI-Data |
| `tools/precheck.py` | Kiểm repo trên máy, đúng các quy định CI kiểm, thêm kiểm bảng thiết kế trong `doc/` |
| `tools/design_check.py` | Chỉ kiểm thiết kế trong `doc/` |

Mọi repo mẫu đều qua `precheck` (ĐẠT). Muốn biết một repo "đúng chuẩn" trông thế nào thì mở `templates/repo-c/`.

## 6 bước

**1. Xin thêm repo vào IP.** PM hoặc Lead mở CI/CD Console (http://172.19.25.2:1180), trang Cấu hình module, thêm repo
vào IP của dự án. Chưa làm bước này thì push không có gì chạy.

**2. Sắp lại folder** theo repo mẫu cùng loại:

| Đường dẫn | Nội dung |
|---|---|
| `README.md` | Module làm gì, build thế nào |
| `Makefile` | Target `ut`; thêm `it`, `it-programs`, `st-programs` khi có IT, ST |
| `.gitignore` | Có dòng `build/` |
| `src/` | Code (repo phần cứng: `rtl/`) |
| `tests/unit/`, `tests/stubs/` | Unit test và stub (repo phần cứng: `tb/`) |
| `tests/it/`, `tests/st/` | Integration test, system test: mỗi file `<mã test>.c` là một chương trình |
| `doc/` | Thiết kế Word: URS, SRS, SAD, DDS |
| `docs/` | Đặc tả test Excel: UTS, ITS, STS |

Không commit `build/`, không tạo `.gitea/workflows/` (nền tảng tự sinh).

**3. Viết thiết kế trong `doc/`.** Mỗi hạng mục là **một bảng riêng**:

| `NPU_DD_0001` | `npu_queue_init, npu_queue_submit` |
|---|---|
| Phát biểu | ... |
| Chi tiết hoá | `NPU_AD_0001` |
| Hiện thực | `NPU_SR_0001, NPU_SR_0002` |
| Vị trí mã | `src/npu_queue.c` |

- Ô đầu tiên chỉ ghi mã `<Module>_<UR|SR|AD|DD>_<4 số>`, tên để ô bên cạnh.
- Tên trường viết đúng, không dấu hai chấm, không dịch: Phát biểu; Dẫn xuất từ (SR ghi UR); Đáp ứng (AD ghi SR);
  Chi tiết hoá (DD ghi AD); Hiện thực (DD ghi SR); Vị trí mã (DD ghi file code). SR thêm Phương pháp kiểm, Tiêu chí đạt.
- Bảng ngang (mỗi hàng một hạng mục), hàng nhãn "Mã | ...", hay viết hạng mục thành đoạn văn: nền tảng **không đọc được**.
- Trong code, ghi `/* @trace NPU_DD_0001 */` ngay trên hàm hiện thực hạng mục đó.

**4. Viết đặc tả test trong `docs/`.** Chép mẫu trong `templates/excel/`, đổi tên, ví dụ
`BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`. Mỗi test một dòng, mã `NPU_UT_0001`; cột Kiểm chứng ghi mã DD (UTS),
AD (ITS), SR (STS). Trong code, **tên hàm test hoặc tên file test đúng bằng mã test**. Xoá dòng mẫu chữ xám.
Repo chưa có test thì bỏ qua bước này: push `doc/` lên, SpecGate tự mở pull request có UTS, test khung, `Makefile`.

**5. Kiểm trên máy** (Python 3.10+, `pip install openpyxl pyyaml`):

```sh
python3 tools/precheck.py <repo>          # cấu trúc, tên file, Excel, thiết kế trong doc/
python3 tools/precheck.py <repo> --run    # thêm: chạy make ut như CI
```

Sửa đến khi ra **ĐẠT**. Mỗi lỗi có mã (REPO-*, MAKE-*, DOC-*, TS-*, VM-*) và cách sửa ngay trên dòng báo lỗi.

**6. Push**, mở pull request vào `main`. Kết quả xem ở Console (trang Pipelines) và ở Issues của repo: bước nào bị
chặn thì nền tảng mở issue `[CICD][<bước>] ...`, tag người push.

## CI chạy gì hôm nay

| Mức | Chạy khi | Trạng thái |
|---|---|---|
| Kiểm chuẩn (`static.standard`) | Mỗi push, mỗi pull request | Chạy |
| UT (`make ut`) | Mỗi push, mỗi pull request | Chạy, có báo cáo UTR |
| IT trên host (`make it`) | Mỗi push, mỗi pull request | Chạy |
| IT trên simulation (`make it-programs`) | Mỗi push, mỗi pull request | Chạy khi IP có simulation đã duyệt (hiện có NPU_HW v1.0.1, VtRPU v1.1.0) |
| ST trên board (`make st-programs`) | Theo lịch chạy board | Đang làm: Console sẽ cho chọn board (lab hoặc máy CI), chạy ngay khi board trống, chờ khi board bận. Trước đó, `precheck` vẫn kiểm STS và tên chương trình ST |

Thắc mắc: hỏi trợ lý ở cột phải của Console, hoặc báo team nền tảng kèm link run hay issue.
