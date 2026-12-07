# npu::Ring (repo mẫu C++)

Ring buffer FIFO có giới hạn.

| Lệnh | Làm gì |
|---|---|
| `make ut` | Unit test (GoogleTest qua CMake), JUnit vào `$CICDX_JUNIT`, coverage vào `$CICDX_COVERAGE` |

Toolchain: g++ 13.3, CMake 3.28, GoogleTest 1.15.2 (CMake tải bản ghim SHA-256), gcovr 8.6.
Đặc tả test: `docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`.
