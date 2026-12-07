# Tool sinh DOCX/PDF theo V-model

`tech-docs/` là engine sinh tài liệu dùng lại được. `run.py` chạy `lint → build → check` trong Docker image `techdocs-env:local`. Tool không chứa cấu hình hay sơ đồ U-Boot.

Mỗi thiết kế cung cấp một workspace riêng với cấu trúc sau:

```text
<workspace>/
  input/docs.config.yaml   # tên sản phẩm, quy tắc ID, tên file, đường dẫn
  input/glossary.yaml      # thuật ngữ của thiết kế
  input/diagrams/          # sơ đồ được YAML tham chiếu
  yaml/                    # YAML tài liệu V-model
  output/                  # DOCX/PDF và manifest được sinh
```

Trong workspace SOVRA hiện tại, cấu hình và sơ đồ nằm ở [input/](../input/). Chúng là **dữ liệu dự án có sẵn**, không phải đầu ra được sinh từ README. 8 file YAML nằm ở [yaml/](../yaml/), còn DOCX/PDF được ghi vào [output/](../output/).

Chạy cho workspace hiện tại:

```bash
python3 doc_generator/run.py all
```

Chạy cùng engine cho một thiết kế khác đã có cấu hình và YAML theo schema của `tech-docs`:

```bash
python3 /path/to/V_model_working/doc_generator/run.py all --workspace /path/to/design_workspace
```

`--workspace` chọn thư mục chứa `input/`, `yaml/`, `output/`; runner mount riêng engine ở chế độ chỉ đọc và workspace ở chế độ ghi. Có thể chạy `--dry-run` để xem lệnh Docker. Engine chỉ kiểm tra và render nội dung YAML; `script/gen_yaml.py --workspace /path/to/design_workspace` tạo tám YAML từ README liệt kê theo tám tầng, không cần ID. Nếu chưa có `input/docs.config.yaml`, tool sẽ tạo cấu hình dùng cho workspace mới.
