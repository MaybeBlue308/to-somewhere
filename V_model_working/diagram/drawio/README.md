# Hình trong tài liệu: nguồn draw.io

Từ 2026-11-26, file `.drawio` trong thư mục này là **nguồn** của hình trong tài liệu. Hình được vẽ lại theo skill
`standard-flowchart/` (STD-FLOWCHART-01 v1.3); PNG trong `diagram/` xuất từ chính file draw.io. Nguồn Graphviz và
PlantUML cũ chỉ còn để tham khảo ở `diagram/legacy_src/`.

## Quy ước đặt tên

- Hình đã có trong tài liệu: `<mã hình>_<tên hình trong tài liệu>.drawio`. Mã hình `sX_Y` trùng tên PNG
  `diagram/sX_Y.png` mà tài liệu tham chiếu; tên hình là caption trong tài liệu, viết thường, bỏ dấu, nối bằng `_`.
  Ví dụ: `s2_1_u_boot_trong_he_thong_sovra_theo_thiet_ke_secure_boot.drawio`.
- Hình đang vẽ, chưa đưa vào tài liệu: chỉ dùng tên hình, ví dụ `bootflow.drawio`.
- Caption trong tài liệu đổi thì đổi tên file theo.
- Dữ liệu dạng bảng (layout bộ nhớ, map thanh ghi, ánh xạ nguồn và đích) không vẽ thành hình; nằm trong bảng của
  tài liệu. Các hình cũ s3_3, s3_4, s3_5, s4_1, s4_8 đã chuyển thành bảng.

## Sửa một hình

1. Mở file `.drawio` bằng draw.io desktop, app.diagrams.net hoặc extension Draw.io Integration trong VS Code, sửa và lưu
   (XML không nén).
2. Kiểm tra: `python3 standard-flowchart/scripts/validate_flowchart.py --kind <loại> <file>` với loại `flowchart`
   (s4_2, s4_3, s4_4, s4_7), `sequence` (s3_6, s3_8, s4_6), `state` (s4_5), `block` (các hình còn lại).
3. Xuất PNG: `python3 script/export_drawio_png.py diagram/drawio/<file>` (cần Chrome; draw.io viewer được lưu cache ở
   `~/.cache/vmodel`), hoặc trong draw.io: Export as PNG, zoom 250 %, border 10, rồi lưu thành `diagram/sX_Y.png`.
4. Build lại tài liệu như bình thường (`gen_yaml`, `gen_doc`, `gen_xlsx`, `gen_html`, các audit).

## Tạo lại từ script

`script/figures_drawio.py` chứa bản vẽ lại ban đầu của 14 hình (toạ độ đặt tay, style từ `script/drawio_fig.py`).
Script không ghi đè file đã có; `--force` ghi đè và **mất phần chỉnh tay**. Sau khi đã sửa bằng draw.io, coi file
`.drawio` là bản chuẩn và không chạy lại script cho hình đó.

| Hình | Loại | Ghi chú |
|---|---|---|
| s2_1, s2_2 | Sơ đồ khối | Nguồn vào bên trái, U-Boot ở giữa, đầu ra bên phải |
| s3_1 | Sơ đồ khối | Không SPL; boot state RoT, stage theo privilege mode; step của U-Boot TBD |
| s3_2 | Sơ đồ khối | Trục điều khiển giữa, lưu trữ trái, lỗi và console phải |
| s3_6, s3_8, s4_6 | Sequence | s3_8 không SPL; nhãn thông điệp bám phía bên gửi |
| s3_7 | Sơ đồ khối | Chuỗi tin cậy OTP, bundle, FIT, quyết định |
| s3_9 | Sơ đồ khối | U-Boot, DDR và mailbox, RoT-FW |
| s4_2, s4_3, s4_4, s4_7 | Flowchart | Start/End, Decision Có/Không |
| s4_5 | Máy trạng thái | Bốn trạng thái kênh mailbox |

## bootflow.drawio

Flowchart bootflow riêng U-Boot SOVRA (không SPL), chưa đưa vào tài liệu. Một lưu đồ logic (1 Start) trải trên 5 trang
A4, nối bằng off-page connector: entry và board_init_f; board_init_r và REPORT; autoboot và kiểm tra trước VERIFY;
VERIFY_IMAGE; bootm và bàn giao Linux. Sinh ban đầu bằng `script/bootflow_drawio.py`; kiểm tra:
`python3 standard-flowchart/scripts/validate_flowchart.py bootflow.drawio`.
