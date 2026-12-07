# npu_tool (repo mẫu Python)

Đóng gói weights: `pack`, `unpack`.

| Lệnh | Làm gì |
|---|---|
| `make ut` | Unit test (pytest), JUnit vào `$CICDX_JUNIT`, coverage vào `$CICDX_COVERAGE` |

Toolchain: Python 3.12, pytest 8.4, pytest-cov (có sẵn trong image CI).
Đặc tả test: `docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`.
