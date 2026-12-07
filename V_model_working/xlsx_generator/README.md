# Excel traceability matrix

Tool đọc cùng 8 YAML nguồn của bộ DOCX/PDF tại `../yaml/`, rồi ghi trực tiếp `../output/xlsx/SOVRA_EVT_UBOOT_Traceability_Matrix_V0.1.xlsx` cho bộ mẫu hiện tại. Workbook có 8 sheet `UR`, `SR`, `AD`, `DD`, `AT`, `ST`, `IT`, `UT`; mỗi dòng có ID, parent IDs, mô tả/mục tiêu, điều kiện, bước test, kỳ vọng và bằng chứng cần thu.

`vmodel_schema.py` khai báo input, sheet và cột; `vmodel_source.py` đọc YAML và kiểm tra ID trùng, parent thiếu, cấp trên không có con/test; `workbook.py` định dạng và ghi file bằng atomic replace; `cli.py` xử lý tham số. Workbook không đọc DOCX/PDF và không chứa verdict thực thi.

```bash
cd /workspaces-ssd/khoand30/working/V_model_working
python3 script/gen_xlsx.py
xlsx_generator/.venv/bin/python -m unittest discover -s xlsx_generator/tests -v
```

`gen_xlsx.py` tự tạo `.venv/` và cài dependency ở lần chạy đầu. Có thể gọi trực tiếp `xlsx_generator/generate.py --docs-dir ... --output ...` để chọn nguồn/đích khác. Kết quả hiện tại: 186 dòng mục và 8 sheet; các quan hệ cấp trên đều có ít nhất một mục con hoặc test đối ứng. Khi README đổi, chạy `script/gen_yaml.py` trước khi sinh lại workbook.

Với thiết kế mới, chạy `python3 script/gen_xlsx.py --workspace /path/to/design_workspace`. Wrapper tự chọn YAML, tên workbook và chế độ `--allow-gaps` để vẫn xuất bảng review khi README chưa có quan hệ. `script/audit_outputs.py --workspace ...` ghi `output/trace_gaps.json`, chỉ rõ ID thiếu cha, spec chưa được phân rã và spec chưa có test. CLI thấp hơn vẫn hỗ trợ `--docs-dir`, `--output`, `--project-name` và kiểm tra liên kết chặt khi không có `--allow-gaps`.
