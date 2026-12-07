# Thư viện HTML Test & Spec

Tool nhận **hai folder PDF** (Spec và Test) và tạo một file HTML tự chứa. `style.css` lưu phong cách đã rút từ HTML tham chiếu ban đầu; bản HTML cũ không còn là dependency. HTML chứa PDF gốc, ảnh từng trang, text tìm kiếm, bảng trace hai chiều và cây `UR → SR → AD → DD` với AT/ST/IT/UT ở tầng kiểm chứng đối ứng.

Thanh bên trái hiển thị SPEC trước TEST. Trong SPEC: User Requirement → System Requirement → Software Spec → Software Detail Design. Trong TEST: Acceptance Test → System Test → Integration Test → Unit Test.

```bash
cd /workspaces-ssd/khoand30/working/V_model_working
python3 script/gen_html.py
python3 -m unittest discover -s html_generator/tests -v
```

Cần Python 3.10+ và Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`). `generate.py` tìm PDF đệ quy, trích ID và các nhãn `Dẫn xuất từ`, `Đáp ứng`, `Chi tiết hoá`, `Kiểm chứng`; `shell.html` là khung giao diện, `app.js` xử lý đọc/tìm kiếm/điều hướng, `trace_tree.js` dựng cây. ID chỉ xuất hiện trong văn xuôi không được tính là quan hệ. Nếu PDF scan không có text, cần OCR để truy tìm và trích ID.

Với dự án khác, chạy `script/gen_html.py --workspace /path/to/design_workspace --brand "Tên thiết kế"`; wrapper đọc PDF trong `output/spec/`, `output/test/` của workspace đó. Có thể chỉ định `--output`. Tên dự án trong thanh bên, phần đầu và chân trang được lấy từ `--brand`.

Kết quả Draft V0.1 hiện có tại [output/html/SOVRA_UBOOT_Library_V0.1.html](../output/html/SOVRA_UBOOT_Library_V0.1.html): 8 PDF, 130 trang, 186 ID, 308 quan hệ, 0 ID đích thiếu. Cây hiển thị 4 User Requirement phân rã tới 31 System Requirement và các tầng dưới, cùng test đối ứng. Bảng tra cứu trace có header bám mép vùng cuộn và chuyển thành các thẻ có nhãn trên màn hình hẹp. Các số này chỉ xác nhận trace tài liệu, không phải test đã chạy hoặc đạt.
