# Bộ tool tạo tài liệu V-model dùng chung

Thư mục này chứa pipeline dùng cho nhiều thiết kế. Người dùng chuẩn bị **một workspace riêng** với `input/README.md` liệt kê yêu cầu/test case theo tám tầng, không cần ID; có thể thêm tài liệu tham khảo vào `input/`. Bốn tool dùng chung sinh 8 tài liệu V-model dạng DOCX/PDF, bảng trace XLSX và HTML offline. Dữ liệu SOVRA/U-Boot đang có trong thư mục này chỉ là một bộ đầu vào mẫu, đầu ra vẫn là **Draft V0.1**.

| Thư mục | Vai trò |
|---|---|
| [input/](input/) | Đầu vào của bộ mẫu SOVRA: README, đặc tả PDF/DOCX, ghi chú, cấu hình và sơ đồ; nội dung biên tập nằm trong `sovra_content.py` (tên và tiêu chí SR, môi trường, nhóm, AT) và `sovra_tests_st.py`, `sovra_tests_it.py`, `sovra_tests_ut.py` (kịch bản test). Thiết kế mới chỉ cần `input/README.md` trong workspace của mình. |
| [yaml/](yaml/) | 8 YAML do `gen_yaml.py` tạo; nguồn chung của DOCX/PDF và XLSX. `id_map.json` giữ ID ổn định cho workspace mới. |
| [doc_generator/](doc_generator/) | Engine và runner dùng chung để lint, sinh và kiểm tra DOCX/PDF. |
| [xlsx_generator/](xlsx_generator/) | Tạo bảng trace tám sheet từ YAML. |
| [html_generator/](html_generator/) | Tạo HTML tự chứa từ tám PDF, với tìm kiếm và cây trace. |
| [script/](script/) | Bốn lệnh `gen_yaml.py`, `gen_doc.py`, `gen_xlsx.py`, `gen_html.py` cùng audit đầu ra và audit trace. |
| [tests/](tests/) | 9 host source-contract unit test cho các DD U-Boot `BASELINE_MAPPED`; sinh JUnit/JSON và không ghi phần cứng. |
| [output/](output/) | Đầu ra của bộ mẫu: `spec/`, `test/`, `xlsx/`, `html/`, báo cáo audit và manifest; `release_doc/` chỉ dùng sau khi verify. |

```text
input/README.md + tài liệu tham khảo (nếu có)
    │
    └── gen_yaml ──> 8 YAML ──┬── gen_doc ──> 8 DOCX + 8 PDF
                             └── gen_xlsx ──> 1 XLSX
                                      8 PDF ── gen_html ──> 1 HTML
                                 toàn bộ ── audit_outputs ──> báo cáo + manifest
```

YAML của thiết kế mới được tạo với ID theo tầng và trường `TBD` cho thông tin chưa có. Tool **không suy đoán** quan hệ cha/con hoặc kết quả thực thi test. `output/trace_gaps.json` chỉ ra tầng trống, mục chưa phân rã, test thiếu liên kết và spec chưa có test. Tài liệu PDF/DOCX/TXT/Markdown bổ sung được trích text để đối chiếu và ghi là tham khảo; nội dung của chúng không tự được biến thành yêu cầu đã duyệt.

Bộ mẫu SOVRA có nội dung thiết kế bổ sung trong `input/sovra_legacy.py` và `diagram/`. Hai tài liệu thiết kế mở đầu bằng tóm tắt trạng thái và quyết định cần chốt; phần thân trình bày giao tiếp, thuật toán và sơ đồ; danh sách ID/trace nằm trong phụ lục. Software Spec giải thích chuỗi boot, driver, layout DDR/QSPI và xác thực FIT. Software Detail Design giải thích ba đường copy, thuật toán QSPI, redundant Environment, manifest 0x40 byte và giao tiếp CSU. Với workspace mới chỉ có README liệt kê tám tầng, bộ sinh chỉ tạo cấu trúc ban đầu; tác giả phải bổ sung quyết định, sơ đồ và hợp đồng kỹ thuật của thiết kế đó.

Cấu trúc bảng của bộ mẫu bám theo `Reference/Version 0.2`: bảng danh mục ID ở đầu mỗi tầng, sau đó là bảng chi tiết từng ID; S4 có bảng `File | Vai trò | Module (UBOOT-SWS) | DD`; các tầng test có bảng môi trường và danh mục testcase. Phần lý thuyết/diagram không lấy từ PMU reference mà được xây dựng riêng theo source U-Boot.

Trong bộ mẫu, “thiết bị khởi động được hệ điều hành Linux” là kết quả acceptance end-to-end, không phải tuyên bố U-Boot cấu hình Linux. Phạm vi U-Boot kết thúc ở chọn boot profile/source, nạp và kiểm tra artifact, chuẩn bị FDT/bootargs/initramfs rồi bàn giao hợp lệ. Trạng thái current/conditional/TBD và các blocker nội dung được ghi chi tiết trong `WORKING.md`.

Các SPEC ID không dùng một mẫu trường chung. Bảng chi tiết được định nghĩa trong
`input/id_table_schema.yaml`: UR dùng `ID, Detail, Loại, Phát biểu, Ưu tiên`; SR
dùng `ID, Detail, Phát biểu, Dẫn xuất từ`; Software Spec dùng `ID,
Detail, Loại thiết kế, Giao diện cung cấp, Đáp ứng`; Software Detail Design dùng
`ID, Detail, Vị trí mã, Khai báo, Tham số, Phát biểu, Giá trị trả về, Ngữ cảnh gọi,
Thuật toán, Hình vẽ (nếu có), Chi tiết hóa`. Trường chưa được review giữ thông báo
“Chưa hoàn thiện” hoặc `TBD`, không sinh nội dung giả. TEST ID dùng mẫu riêng gồm
mục tiêu, môi trường, điều kiện trước, bước thử, kết quả mong đợi và bằng chứng cần thu.

Test specification T4 đánh dấu 9 case là `AUTOMATED_HOST`; implementation nằm trong `tests/unit/` và được chạy qua
`tests/run_unit_tests.py`. Đây là kiểm tra source/configuration read-only. Các case `PARTIAL_TBD` hoặc
`TARGET_BLOCKED` vẫn giữ `NOT RUN/BLOCKED`, không được suy diễn PASS từ kết quả host.

Xem [QUICK_USE.md](QUICK_USE.md) để chạy trên workspace mới và [WORKING.md](WORKING.md) để xem chi tiết triển khai, audit và trạng thái bộ SOVRA hiện tại.
