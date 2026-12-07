# Dùng nhanh bộ tool V-model

## Thiết kế mới

Trong một workspace mới, chỉ cần tạo `input/README.md`. README là danh sách bullet/đánh số, chia theo tám tiêu đề `User Requirements`, `System Requirements`, `Software Design`, `Detail Design`, `Acceptance Test`, `System Test`, `Integration Test`, `Unit Test`. Mỗi dòng là một yêu cầu hoặc test case; **không cần đặt ID**. Có thể đặt thêm PDF, DOCX, TXT, Markdown trong `input/` làm tài liệu tham khảo.

Ví dụ:

```markdown
# Bộ điều khiển nhiệt độ
## User Requirements
- Người vận hành xem được nhiệt độ hiện tại.
## System Requirements
- Hệ thống cung cấp số đo nhiệt độ cho giao diện.
## Software Design
- Thành phần giao diện nhận số đo từ thành phần đo.
## Detail Design
- Hàm đọc số đo trả về giá trị hợp lệ.
## Acceptance Test
- Kiểm tra người vận hành xem được nhiệt độ.
## System Test
- Kiểm tra giao diện hiển thị số đo.
## Integration Test
- Kiểm tra đường truyền giữa thành phần đo và giao diện.
## Unit Test
- Kiểm tra hàm đọc số đo.
```

Chạy bộ tool dùng chung từ thư mục này; thay đường dẫn workspace cho thiết kế của bạn:

```bash
cd /workspaces-ssd/khoand30/working/V_model_working
python3 script/gen_yaml.py --workspace /path/to/design_workspace
python3 script/gen_doc.py --workspace /path/to/design_workspace
python3 script/gen_xlsx.py --workspace /path/to/design_workspace
python3 script/gen_html.py --workspace /path/to/design_workspace
xlsx_generator/.venv/bin/python script/audit_outputs.py --workspace /path/to/design_workspace
```

Kết quả nằm trong workspace đó: `yaml/` có 8 YAML và `id_map.json`; `output/spec/` và `output/test/` có **8 DOCX + 8 PDF**; `output/xlsx/` có bảng trace 8 sheet; `output/html/` có thư viện offline. `output/import_review.json` ghi cách nhập README và tài liệu tham khảo; `output/trace_gaps.json` ghi ID/tầng/quan hệ còn thiếu; `output/manifest.json` ghi hash 18 file đầu ra.

`PASS artifacts` xác nhận file sinh ra nhất quán. `REVIEW trace` nghĩa là bộ tám tài liệu vẫn còn thiếu yêu cầu, phân rã hoặc test đối ứng; đây là kết quả dự kiến khi README chỉ cung cấp danh sách. Sau khi review, bổ sung các quan hệ trong `yaml/*.yaml` rồi chạy lại ba lệnh `gen_doc`, `gen_xlsx`, `gen_html` và audit. Không chạy lại `gen_yaml` sau khi sửa YAML thủ công vì nó sẽ tạo lại nội dung từ README. Các tài liệu sinh ra là **Draft V0.1** cho đến khi được người dùng verify.

## Bộ U-Boot mẫu hiện tại

`input/` của thư mục này là dữ liệu SOVRA/U-Boot có sẵn. Để tạo lại bộ mẫu, bỏ `--workspace` ở năm lệnh trên. Bộ mẫu giữ tên file hiện có và audit nghiêm ngặt 186 ID, 308 liên kết; trong đó chỉ có 4 User Requirement và 4 Acceptance Test. Không dùng cấu hình hoặc các file đầu vào SOVRA cho thiết kế mới.

Chạy 9 host source-contract test cho các DD `BASELINE_MAPPED`:

```bash
python3 tests/run_unit_tests.py \
  --source-root /workspaces-ssd/khoand30/working/u-boot_working
```

JUnit XML và JSON summary được ghi vào `output/test-results/`. PASS ở bước này chỉ chứng minh source/configuration
khớp hợp đồng trong Detail Design; không thay thế build, reset/readback, board runtime hoặc Linux boot evidence.

## Công cụ cần có

Python 3.10+, Docker image `techdocs-env:local` và Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`). `gen_xlsx.py` tự tạo `xlsx_generator/.venv/` và cài các thư viện ở lần chạy đầu. Xem [README.md](README.md) và [WORKING.md](WORKING.md) để biết luồng và phạm vi audit.
