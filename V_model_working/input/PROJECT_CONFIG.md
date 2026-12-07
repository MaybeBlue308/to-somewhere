# Cấu hình tài liệu của thiết kế SOVRA U-Boot

Các file trong thư mục này là **đầu vào theo dự án**, không do `doc_generator` tự sinh:

| Đường dẫn | Vai trò |
|---|---|
| [docs.config.yaml](docs.config.yaml) | Metadata sản phẩm, quy tắc ID, tên tài liệu, thư mục YAML và đầu ra. |
| [glossary.yaml](glossary.yaml) | Thuật ngữ và chữ viết tắt dùng khi lint và render. |
| [diagrams/](diagrams/) | Sơ đồ PlantUML được YAML tham chiếu. |
| [README.md](README.md) | Danh mục 186 mục của bộ V-model hiện tại, gồm 4 User Requirement. |

`doc_generator/run.py` đọc cấu hình này, 8 YAML trong [yaml/](../yaml/) và tạo DOCX/PDF trong [output/](../output/). Với thiết kế mới, chỉ cần README liệt kê theo tám tầng trong `input/` của workspace riêng; `script/gen_yaml.py --workspace ...` tự tạo YAML và cấu hình mặc định. Có thể bổ sung glossary, sơ đồ và tài liệu tham khảo khi cần. `doc_generator/tech-docs/` là engine dùng chung.

Các tên file, số lượng mục và nội dung SOVRA trong bộ này chỉ thuộc bản Draft V0.1 hiện tại. Xem [WORKING.md](../WORKING.md) cho luồng tái sinh và giới hạn kiểm chứng.
